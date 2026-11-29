#!/usr/bin/env python3
"""A/B compare two final JSONs for the SAME Ang (e.g. the published V4
final vs a fresh run of the streamlined pipeline) and report per-word
start-time deltas.

Words are matched by line number, then by position within the line;
the word text must also match (mismatches are reported separately and
excluded from the delta stats).

Deltas are reported in two accounts: SPOKEN words and verse MARKERS
(lib/markers.is_marker — ॥੧॥ and friends). By owner rule markers own
no time, so they are excluded from accuracy accounting: the verdict
and the exit code rest on the spoken words alone, while the marker
account is printed for visibility.

Usage:
  python compare_finals.py OLD.json NEW.json [--identical-ms 10] [--bad-ms 50]

Exit code: 0 when every compared SPOKEN word is within --bad-ms and
there are no structural problems (missing lines/words, text
mismatches); 1 otherwise — so it can gate a Colab A/B cell.
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib"))
from markers import is_marker


def load_lines(path):
    d = json.load(open(path, encoding="utf-8"))
    lines = d["lines"] if isinstance(d, dict) else d
    out = {}
    for i, L in enumerate(lines):
        out[L.get("line", i + 1)] = L["words"]
    return out


def main():
    ap = argparse.ArgumentParser(description="Compare per-word starts of two finals.")
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--identical-ms", type=float, default=10.0,
                    help="delta at or below this counts as identical (default 10)")
    ap.add_argument("--bad-ms", type=float, default=50.0,
                    help="delta above this counts as off (default 50)")
    args = ap.parse_args()

    old = load_lines(args.old)
    new = load_lines(args.new)

    problems = []
    spoken = []   # (abs_ms, line, word_idx, word, old_start, new_start, signed_ms)
    markers = []  # same shape; reported, never part of the verdict
    for ln in sorted(set(old) | set(new)):
        if ln not in old:
            problems.append(f"line {ln}: only in NEW")
            continue
        if ln not in new:
            problems.append(f"line {ln}: only in OLD")
            continue
        ow, nw = old[ln], new[ln]
        if len(ow) != len(nw):
            problems.append(f"line {ln}: word count differs ({len(ow)} vs {len(nw)})")
        for i, (a, b) in enumerate(zip(ow, nw)):
            if a["word"] != b["word"]:
                problems.append(f"line {ln} word {i}: text differs "
                                f"({a['word']!r} vs {b['word']!r})")
                continue
            d_ms = (b["start"] - a["start"]) * 1000.0
            row = (abs(d_ms), ln, i, a["word"], a["start"], b["start"], d_ms)
            (markers if is_marker(a["word"]) else spoken).append(row)

    def report(label, deltas):
        n = len(deltas)
        n_ident = sum(1 for d in deltas if d[0] <= args.identical_ms)
        n_bad = sum(1 for d in deltas if d[0] > args.bad_ms)
        n_mid = n - n_ident - n_bad
        max_d = max((d[0] for d in deltas), default=0.0)
        mean_d = sum(d[0] for d in deltas) / n if n else 0.0
        print(f"{label}: {n}")
        print(f"identical (<= {args.identical_ms:.0f} ms): {n_ident}"
              + (f"  ({100.0 * n_ident / n:.2f}%)" if n else ""))
        print(f"between ({args.identical_ms:.0f}-{args.bad_ms:.0f} ms): {n_mid}")
        print(f"off (> {args.bad_ms:.0f} ms): {n_bad}")
        print(f"max delta: {max_d:.1f} ms · mean |delta|: {mean_d:.2f} ms")
        return n, n_bad

    n, n_bad = report("compared spoken words", spoken)
    print()
    report("marker words (excluded from the verdict — markers own no time)",
           markers)
    if problems:
        print(f"\nstructural problems ({len(problems)}):")
        for p in problems[:20]:
            print(f"  {p}")
    worst = [d for d in sorted(spoken, reverse=True) if d[0] > 0][:10]
    if worst:
        print("\nworst 10 spoken words by |delta|:")
        for abs_ms, ln, i, w, sa, sb, signed in worst:
            print(f"  line {ln:>3} word {i:>2} {w!r}: {sa:.3f} -> {sb:.3f}  ({signed:+.1f} ms)")
    worst_m = [d for d in sorted(markers, reverse=True) if d[0] > 0][:10]
    if worst_m:
        print("\nmarker deltas (informational):")
        for abs_ms, ln, i, w, sa, sb, signed in worst_m:
            print(f"  line {ln:>3} word {i:>2} {w!r}: {sa:.3f} -> {sb:.3f}  ({signed:+.1f} ms)")

    ok = n_bad == 0 and not problems and n > 0
    print("\nVERDICT:", "MATCH (all spoken words within "
          f"{args.bad_ms:.0f} ms, no structural problems)" if ok
          else "DIFFERS — see above")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
