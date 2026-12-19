#!/usr/bin/env python3
"""Stage 8 — refine word boundaries against the audio (lib/refine.py).

The stage-7 final timings stay the base. Each word gets an expected
length (syllable weight of its sung form x the reciter's pace from the
line's confident words); boundaries move only to a clear energy valley
close by, squeezed words take time from neighbours that can spare it
or from a gap V4 left unclaimed, and line-final words extend to where
the voice trails off. Where these signals disagree the boundary is not
moved: it goes to the review list with 2-3 candidate times.

Reviewed decisions (reviews/<stem>.json, a list of
{"line", "k", "kind", "t", ...}; t null = none fits, keep the boundary)
are applied on top. Words still undecided stay flagged in the review
file for a listener.

Input:  output/<stem>.final.json, audio/<stem>.mp3
Output: output/<stem>.refined.json   (same shape as the final)
        output/<stem>.review.json    (per-word report + open review list)

Usage: python stages/8_refine.py <job-stem> [--reviews-dir DIR]
       (a bare number N still means ang<N>)
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
sys.path.insert(0, os.path.join(HERE, ".."))
import refine
from rules import get_rules

_arg = sys.argv[1]
STEM = f"ang{_arg}" if _arg.isdigit() else _arg
args = sys.argv[2:]
REVIEWS = [d for d in [args[args.index("--reviews-dir") + 1] if "--reviews-dir" in args else None,
                       os.path.join(os.getcwd(), "reviews"),
                       os.path.join(HERE, "..", "reviews")] if d]

with open(f"output/{STEM}.final.json") as f:
    final = json.load(f)
wav = refine.load_audio(f"audio/{STEM}.mp3")
strip = refine.Strip(wav)
refined, report = refine.refine_job(final, strip, get_rules(os.environ.get("GTS_GRANTH", "sggs")))

decided = []
for d in REVIEWS:
    path = os.path.join(d, f"{STEM}.json")
    if os.path.exists(path):
        with open(path) as f:
            decided = json.load(f)
        refined = refine.apply_decisions(refined, decided)
        break

# an open item is one no decision covers; "none fits" keeps it open
key = lambda r: (r["line"], r["k"], r["kind"])
closed = {key(d) for d in decided if d.get("t") is not None}
report["review"] = [r for r in report["review"] if key(r) not in closed]
report["decisions"] = decided

with open(f"output/{STEM}.refined.json", "w") as f:
    json.dump(refined, f, ensure_ascii=False, indent=1)
with open(f"output/{STEM}.review.json", "w") as f:
    json.dump(report, f, ensure_ascii=False, indent=1)
