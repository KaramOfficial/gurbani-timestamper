#!/usr/bin/env python3
"""Back-compatible entry point.

The orchestrator lives in timestamp.py, generalized to any
audio+text pair with --ang / --bani presets. Every invocation that
worked before works exactly as before:

  python run.py --ang 216
  python run.py --angs 14,216,323,338 --checker-dir ../gurbani-checker-repo/data
  python run.py --ang 196 --from-stage 5 --force
  GTS_MODEL=/path/to/indicconformer-pa-ctc-fp32.onnx python run.py --ang 216
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timestamp import main

if __name__ == "__main__":
    main()
