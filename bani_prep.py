"""Build pipeline jobs for the 8 Nitnem Baanis from the Checker data.

Each Bani's Checker JSON (data/<folder>/<bani>.json) holds its lines
inside containers (head_lines / sections[].lines / paudis[].lines /
lines). This script flattens them in document order, records the exact
path of every line for later grafting (bani_graft.py), and emits one
app_data-shaped JSON per job into app_data/:

- Short Baanis (tav-prasad-savaiye, chaupai-sahib, kirtan-sohila) run
  whole, like an Ang.
- Long Baanis use the pre-cut ~5-min chunks in data/<folder>/chunks/
  (chunks.json manifest: pankti-boundary cuts at the deepest silence).
  Each chunk becomes one job whose line timings are shifted to
  chunk-local time; the manifest records the global offset so the
  graft can shift them back.

Audio is NOT copied: bani_jobs.json carries the live GitHub Pages URL
of every job's mp3 (the Checker repo is the source of truth).

Usage: python bani_prep.py --checker-dir ../gurbani-checker-repo/data
Writes: app_data/<stem>.json for every job + bani_jobs.json (repo root).
"""
import argparse, json, os, sys

PAGES = "https://karamofficial.github.io/gurbani-checker/data"
MODEL = "manandey/wav2vec2-large-xlsr-punjabi (CTC)"

BANIS = [  # (folder, bani json/mp3 file stem, mode)
    ("japji-sahib",        "japji_sahib",        "chunks"),
    ("jaap-sahib",         "jaap_sahib",         "chunks"),
    ("tav-prasad-savaiye", "tav_prasad_savaiye", "whole"),
    ("chaupai-sahib",      "chaupai_sahib",      "whole"),
    ("anand-sahib",        "anand_sahib",        "chunks"),
    ("rehraas-sahib",      "rehraas_sahib",      "chunks"),
    ("kirtan-sohila",      "kirtan_sohila",      "whole"),
    ("sukhmani-sahib",     "sukhmani_sahib",     "chunks"),
]


def flatten(bani):
    """All lines in document order, each with its graft path."""
    out = []
    for key, val in bani.items():
        if not isinstance(val, list) or not val:
            continue
        if isinstance(val[0], dict) and "text" in val[0] and "words" in val[0]:
            for i, line in enumerate(val):
                out.append(((key, i), line))
        elif isinstance(val[0], dict) and "lines" in val[0]:
            for si, sec in enumerate(val):
                for li, line in enumerate(sec.get("lines", [])):
                    out.append(((key, si, "lines", li), line))
    return out


def clamp(lines, duration):
    """Keep every time inside [0, duration]. After majority-overlap
    assignment (below), a line's end can still overrun its chunk's cut
    by a little when most of the line sits inside the chunk — cap it at
    the duration so align_v2 never requests audio beyond EOF (it dies
    with std::bad_alloc when a window runs past the end). A line moved
    in from the previous chunk can start slightly before 0 — floor it."""
    out = []
    for l in lines:
        l = dict(l)
        l["start"] = max(0.0, min(l["start"], duration))
        l["end"] = max(0.0, min(l["end"], duration))
        l["words"] = [dict(w, start=max(0.0, min(w["start"], duration)),
                             end=max(0.0, min(w["end"], duration)))
                      for w in l["words"]]
        out.append(l)
    return out


def app_data(stem, lines, duration, audio_name):
    return {
        "audio": audio_name,
        "text": "\n".join(l["text"] for l in lines),
        "duration": duration,
        "model": MODEL,
        "lines": clamp(lines, duration),
        "diagnostics": {"source": "bani_prep.py", "stem": stem},
    }


def shift(line, dt):
    l = dict(line)
    l["start"] = round(line["start"] - dt, 3)
    l["end"] = round(line["end"] - dt, 3)
    l["words"] = [dict(w, start=round(w["start"] - dt, 3),
                        end=round(w["end"] - dt, 3)) for w in line["words"]]
    return l


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checker-dir", required=True)
    ap.add_argument("--out-dir", default=os.path.dirname(os.path.abspath(__file__)))
    args = ap.parse_args()
    app_dir = os.path.join(args.out_dir, "app_data")
    os.makedirs(app_dir, exist_ok=True)

    jobs, banis, problems = [], {}, []
    for folder, stem, mode in BANIS:
        src = os.path.join(args.checker_dir, folder, stem + ".json")
        bani = json.load(open(src, encoding="utf-8"))
        flat = flatten(bani)
        total = bani.get("total_lines")
        if total is not None and total != len(flat):
            problems.append(f"{folder}: flattened {len(flat)} != total_lines {total}")
        banis[folder] = {"file": stem + ".json", "total_lines": len(flat),
                         "paths": [list(p) for p, _ in flat]}

        if mode == "whole":
            lines = []
            for n, (_, l) in enumerate(flat, 1):
                l = dict(l); l["line"] = n; lines.append(l)
            ad = app_data(stem, lines, bani["duration"], stem + ".mp3")
            json.dump(ad, open(os.path.join(app_dir, stem + ".json"), "w"),
                      ensure_ascii=False, indent=1)
            jobs.append({"stem": stem, "bani": folder, "mode": "whole",
                         "audio_url": f"{PAGES}/{folder}/{stem}.mp3",
                         "global_start": 0.0, "line_from": 0,
                         "n_lines": len(lines)})
        else:
            man = json.load(open(os.path.join(
                args.checker_dir, folder, "chunks", "chunks.json"),
                encoding="utf-8"))
            # Assign each line to the chunk holding the MAJORITY of its
            # span. Start-time assignment stranded Anand's chunk-final
            # lines: each starts ~0.1s before the cut but runs 9–16s
            # into the next chunk, so the earlier chunk's audio holds
            # almost none of the line and align_v2 dies trying to fit
            # all its words into a sliver (std::bad_alloc, 2026-12-01).
            # Majority overlap puts such a line whole into the chunk
            # that actually contains its singing.
            chunks = man["chunks"]
            assigned = [None] * len(flat)
            per_chunk = [[] for _ in chunks]
            for i, (_, l) in enumerate(flat):
                best, best_ov = None, 0.0
                for ci, ch in enumerate(chunks):
                    g, dur = ch["global_start"], ch["duration"]
                    ov = min(l["end"], g + dur) - max(l["start"], g)
                    if ov > best_ov:
                        best, best_ov = ci, ov
                if best is None:  # starts after the last chunk ends
                    best = len(chunks) - 1
                assigned[i] = best + 1
                per_chunk[best].append(i)
            for ci, ch in enumerate(chunks, 1):
                g, dur = ch["global_start"], ch["duration"]
                idx = per_chunk[ci - 1]
                lines = []
                for n, i in enumerate(idx, 1):
                    l = shift(flat[i][1], g); l["line"] = n; lines.append(l)
                cstem = f"{stem}_c{ci:02d}"
                ad = app_data(cstem, lines, dur, ch["file"])
                json.dump(ad, open(os.path.join(app_dir, cstem + ".json"), "w"),
                          ensure_ascii=False, indent=1)
                jobs.append({"stem": cstem, "bani": folder, "mode": "chunk",
                             "audio_url": f"{PAGES}/{folder}/chunks/{ch['file']}",
                             "global_start": g, "line_from": idx[0] if idx else -1,
                             "n_lines": len(lines)})
            missing = [i for i, a in enumerate(assigned) if a is None]
            if missing:
                problems.append(f"{folder}: {len(missing)} lines in no chunk: {missing[:5]}")

    manifest = {"jobs": jobs, "banis": banis}
    json.dump(manifest, open(os.path.join(args.out_dir, "bani_jobs.json"), "w"),
              ensure_ascii=False, indent=1)
    print(f"jobs: {len(jobs)}  lines total: {sum(j['n_lines'] for j in jobs)}")
    for j in jobs:
        print(f"  {j['stem']:28s} {j['mode']:6s} lines={j['n_lines']}")
    if problems:
        print("PROBLEMS:"); [print(" -", p) for p in problems]
        sys.exit(1)
    print("no problems")


if __name__ == "__main__":
    main()
