#!/usr/bin/env python3
"""Stage 3 — free decode of the whole Ang with the IndicConformer
model (lib/detect_ic.py). Produces output/ang<N>.detected.json, the
detector anchors the onset stage (4) cross-checks against.

Usage: python stages/3_detect.py --audio audio/ang<N>.mp3 --out output/ang<N>.detected.json
"""
import os, runpy, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
sys.argv[0] = "detect_ic.py"
runpy.run_module("detect_ic", run_name="__main__")
