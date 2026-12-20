#!/usr/bin/env python3
"""Build the word-boundary test set.

Three groups of lines:

  orig    the 23 lines of the "New timestamper: test lines" checker page,
          which the owner listened to word by word. Their marks become
          constraints (below); every unmarked word must stay where V4
          put it (within a tolerance) - V4 was right there.
  hard    the 23 harder lines (title lines, verse-marker endings, fast
          and stretched recitation, other reciters). Not used for
          fitting: they are the held-out check.
  ang196  the Ang 196 lines with ear-verified word starts
          (overrides/ang196.json) - exact starts, used for fitting.

Marks -> constraints. A mark stores the word's start/end as they were
when it was made; the constraint is relative to those times:
  "Sounds right", no note      -> start and end equal (+-40 ms)
  "Ends early" / cut / clipped -> end later than the marked end
  "Starts early"               -> start later than the marked start
  "Starts late"                -> start earlier than the marked start
Notes that contradict their tag ("Sounds right" + "cut in half") follow
the note; notes the owner was unsure about become loose constraints.

Inputs: the two pages' embedded data (exported to JSON) and their marks
(one JSON object per line, as the artifact DB lists them), the clips,
and app_data/ang196.json + audio/ang196.mp3 for the Ang 196 lines.

  python tools/seg_data.py --orig test.json --orig-clips DIR \
      --hard hard.json --hard-clips DIR --out segtest
writes segtest/testset.json and segtest/clips/<id>.wav
"""
import argparse, json, os, shutil, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "lib"))
from markers import is_marker  # noqa: E402

M = 0.04  # margin for directional constraints (s)

# (ang, line, k) -> list of constraints, transcribed from the owner's
# marks on the two checker pages (marked start/end in seconds).
# kind: eq_start / eq_end (value, tol), gt_start / gt_end / lt_start /
# lt_end (value): start/end must be beyond value by at least M.
MARKS = {
    # hard page (Japji, Ang 1 line 13)
    (1, 13, 6): [("eq_start", 125.49, .04), ("eq_end", 126.47, .04)],          # ਸੁਖ sounds right
    (1, 13, 7): [("lt_start", 127.67 - 0.25)],                                  # ਪਾਈਅਹਿ: only "ahe" heard
    # test page
    (144, 36, 1): [("eq_start", 200.12, .04), ("eq_end", 201.17, .04)],        # ਮਃ
    (144, 36, 2): [("eq_start", 201.31, .04), ("eq_end", 202.18, .04)],        # ੧
    (208, 18, 3): [("gt_end", 207.18)],                                         # ਤਾ ends early
    (208, 18, 4): [("gt_start", 207.24)],                                       # ਕੀ starts in the kanna
    (208, 18, 5): [("gt_start", 207.65)],                                       # ਕਾਟੀ a little early
    (242, 1, 1): [("eq_start", 1.19, .04), ("eq_end", 2.46, .04)],             # ਮਹਲਾ
    (242, 1, 2): [("eq_start", 2.55, .04), ("eq_end", 3.49, .04)],             # ੫
    (273, 48, 3): [("gt_end", 325.14 - M)],                                     # ਜੀਅ: ending maybe cut (unsure)
    (296, 30, 0): [("gt_end", 225.44)],                                         # ੴ: mukta of r cut
    (368, 2, 5): [("eq_start", 16.92, .04), ("eq_end", 18.11, .04)],           # ੬ (V4 said squeezed; it is right)
    (377, 25, 0): [("gt_end", 175.17)],                                         # ਆਸਾ ends early
    (377, 25, 1): [("gt_start", 175.18)],                                       # ਮਹਲਾ starts early
    (377, 25, 3): [("eq_start", 177.61, .08)],                                  # ਤਿਪਦੇ: probably right
    (594, 11, 0): [("gt_end", 109.59 + 0.15)],                                  # ਘਰ cut in half
    (594, 11, 1): [("gt_start", 109.59)],                                       # ਹੀ starts in ਘਰ's mukta
    (77, 11, 4): [("gt_end", 143.78)],                                          # ਵਣਜਾਰਿਆ cut sooner
    (77, 11, 5): [("gt_start", 143.78)],                                        # ਮਿਤ੍ਰਾ starts in the "aa"
    (77, 2, 0): [("gt_end", 12.61)],                                            # ਜਿਸ: sassa mukta cut
    (77, 2, 1): [("gt_start", 12.61)],                                          # ਨੋ starts in it
    (77, 9, 3): [("gt_end", 121.42 + 0.15)],                                    # ਚਉਥੈ: "chau" only
    (92, 10, 0): [("gt_end", 88.41 + 0.10)],                                    # ਹੁਕਮੁ cut in half
    (92, 10, 1): [("gt_start", 88.88)],                                         # ਪਛਾਣਿ starts in "mu"
    (92, 10, 5): [("gt_end", 95.60)],                                           # ਰਹਾਉ cut early
    (92, 10, 6): [("gt_start", 95.60)],                                         # ਦੂਜਾ starts early
    (96, 24, 0): [("gt_end", 235.39)],                                          # ਮਾਝ mukta cut
    (96, 24, 1): [("gt_start", 235.395)],                                       # ਮਹਲਾ starts early
    (96, 24, 2): [("eq_start", 236.57, .04), ("eq_end", 237.43, .04)],         # ੫
    (96, 24, 4): [("eq_start", 238.59, .04), ("eq_end", 239.34, .04)],         # ਘਰੁ
    (96, 24, 5): [("eq_start", 239.43, .04), ("eq_end", 240.57, .04)],         # ੧
    (96, 28, 7): [("gt_end", 279.66)],                                          # ਸੰਤ: trailing mukta cut
    (99, 12, 1): [("gt_end", 86.01 - M)],                                       # ਅਥਾਹ: like ਜੀਅ, milder
    (99, 12, 2): [("gt_end", 87.69)],                                           # ਬੇਅੰਤ: mukta T cut
    (99, 12, 3): [("gt_start", 87.69)],                                         # ਸੁਆਮੀ starts in it
    (99, 12, 7): [("eq_start", 93.26, .04), ("eq_end", 94.41, .04)],           # ਜੀਵਾਂ
    (99, 12, 8): [("gt_start", 94.41)],                                         # ਜੀਉ starts early
}

GUARD_TOL = 0.15   # unmarked words of checked lines: stay within this of V4


def words_from_page(item):
    out = []
    for i, t in enumerate(item["v"]["new"]):
        w, s, e, _, flags, sung, refrain, doubt = (t + [0] * 8)[:8]
        out.append({"word": w, "sung": sung or "", "refrain": bool(refrain),
                    "v4": [s, e], "v4_flags": flags})
    old = [o for o in item["v"]["old"] if not is_marker(o[0])]
    j = 0
    for w in out:
        if w["refrain"]:
            continue
        if j < len(old) and old[j][0] == w["word"]:
            w["old"] = [old[j][1], old[j][2]]
            j += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orig", required=True)
    ap.add_argument("--orig-clips", required=True)
    ap.add_argument("--hard", required=True)
    ap.add_argument("--hard-clips", required=True)
    ap.add_argument("--workdir", default=REPO)
    ap.add_argument("--out", default=os.path.join(REPO, "segtest"))
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, "clips"), exist_ok=True)
    lines = []
    for group, src, clips in (("orig", a.orig, a.orig_clips), ("hard", a.hard, a.hard_clips)):
        for i, item in enumerate(json.load(open(src))):
            lid = f"{group}{i:02d}"
            shutil.copyfile(os.path.join(clips, os.path.basename(item["clip"])),
                            os.path.join(a.out, "clips", lid + ".wav"))
            words = words_from_page(item)
            for k, w in enumerate(words):
                cons = list(MARKS.get((item["ang"], item["line"], k), []))
                if group == "orig" and not cons:
                    cons = [("guard_start", w["v4"][0], GUARD_TOL), ("guard_end", w["v4"][1], GUARD_TOL)]
                w["cons"] = cons
            lines.append({"id": lid, "group": group, "ang": item["ang"], "line": item["line"],
                          "title": item["title"], "hard": item["hard"], "text": item["text"],
                          "t0": item["t0"], "t1": item["t1"], "words": words})
    # Ang 196: ear-verified starts
    import librosa, soundfile as sf
    ov = json.load(open(os.path.join(a.workdir, "overrides", "ang196.json")))
    app = json.load(open(os.path.join(a.workdir, "app_data", "ang196.json")))["lines"]
    wav, _ = librosa.load(os.path.join(a.workdir, "audio", "ang196.mp3"), sr=16000, mono=True)
    by_line = {}
    for ln, prefix, t in ov:
        by_line.setdefault(ln, []).append((prefix, t))
    for ln, items in sorted(by_line.items()):
        L = app[ln - 1]
        t0 = app[ln - 2]["end"] if ln > 1 else 0.0
        t1 = app[ln]["start"] if ln < len(app) else len(wav) / 16000
        t0 = min(t0, L["start"] - 0.3)
        t1 = max(t1, L["end"] + 0.3)
        lid = f"a196l{ln:02d}"
        sf.write(os.path.join(a.out, "clips", lid + ".wav"), wav[int(t0 * 16000):int(t1 * 16000)], 16000)
        words = []
        for w in L["words"]:
            if is_marker(w["word"]):
                continue
            cons = [("eq_start", t, .04) for p, t in items if w["word"].startswith(p)]
            words.append({"word": w["word"], "sung": "", "refrain": False,
                          "v4": None, "old": [w["start"], w["end"]], "cons": cons})
        lines.append({"id": lid, "group": "ang196", "ang": 196, "line": ln, "title": "Ang 196 ear-checked",
                      "hard": "", "text": L["text"], "t0": round(t0, 3), "t1": round(t1, 3), "words": words})
    json.dump({"lines": lines}, open(os.path.join(a.out, "testset.json"), "w"), ensure_ascii=False, indent=1)
    n = sum(len(w["cons"]) for l in lines for w in l["words"])
    print(f"{len(lines)} lines, {n} constraints -> {a.out}/testset.json")


if __name__ == "__main__":
    main()
