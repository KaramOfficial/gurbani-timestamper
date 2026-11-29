#!/usr/bin/env python3
"""Gurbani Timestamper — pipeline orchestrator.

Produces per-word timestamps for one Ang of a granth, in the JSON
format the Gurbani Checker and Reader consume as their "V3" layer.

The pipeline (each stage is a readable script under stages/):

  1 emissions   wav2vec2 CTC posteriors for the whole Ang, cached
  2 align_v2    per-line forced alignment (MID/WIDE windows) + energy
                snap  ->  the V2 timestamps
  3 detect      free decode (IndicConformer) -> detector anchors
  4 onsets      acoustic onset correction for post-pause words, each
                onset cross-checked against its own pause + stage 3
                ->  the V3 timestamps
  5 famap       ordered Viterbi char-map alignment (IndicConformer)
                with the granth's spoken-form grammar (rules/) — this
                is where title digits get their sung words
  6 build_v5    V3's onset-fixed words keep V3; every other word takes
                its stage-5 start, calibrated by the median FA lag
  7 finalize    optional human overrides + the unspoken-marker
                zero-width pass -> final JSON (+ Checker copy — written as ang<N>.v4.json, the "V4 final" dataset)

Workdir layout (all data lives in the workdir, NOT in git):
  app_data/ang<N>.json   CTC baseline: written lines + word timings
  audio/ang<N>.mp3       the Ang's recitation audio
  output/                every stage's products (see above)

Runs are resumable: a stage whose output already exists is skipped
(delete the file, or pass --force, to redo it).

Examples:
  python run.py --ang 216
  python run.py --angs 14,216,323,338 --checker-dir ../gurbani-checker-repo/data
  python run.py --ang 196 --from-stage 5 --force
  GTS_MODEL=/path/to/indicconformer-pa-ctc-fp32.onnx python run.py --ang 216

Models (see README): wav2vec2-large-xlsr-punjabi (HF, stage 1-2) and
the IndicConformer Punjabi CTC ONNX (stages 3+5, env GTS_MODEL).
The IndicConformer session (lib/detect_ic.make_session) uses CUDA when
available with CPU fallback; GTS_ORT_PROVIDERS overrides the provider
list (e.g. =CPUExecutionProvider forces CPU). The wav2vec2 emissions
(lib/ctc_align.select_w2v_device) likewise use CUDA when available;
GTS_W2V_DEVICE (cuda/cpu) overrides the device (=cpu reproduces the
old all-CPU path exactly). Every stage's wall time is printed, plus
per-Ang and whole-run totals.
"""
import argparse, json, os, subprocess, sys, time

REPO = os.path.dirname(os.path.abspath(__file__))
STAGES = [
    # (name, script, spec) — spec(ang) -> (args, outputs, any_ok).
    # any_ok=True means ANY one of the outputs proves the stage ran
    # (emissions is cached as .npy OR .npz depending on the writer).
    ("emissions", "1_emissions.py", lambda a: (["--audio", f"audio/ang{a}.mp3", "--out", f"output/ang{a}.ctc"],
                                               [f"output/ang{a}.ctc.emissions.npy", f"output/ang{a}.ctc.emissions.npz"], True)),
    ("align_v2",  "2_align_v2.py",  lambda a: ([str(a)], [f"output/ang{a}.v2.json"], False)),
    ("detect",    "3_detect.py",    lambda a: (["--audio", f"audio/ang{a}.mp3", "--out", f"output/ang{a}.detected.json"],
                                               [f"output/ang{a}.detected.json"], False)),
    ("onsets",    "4_onsets.py",    lambda a: ([str(a)], [f"output/ang{a}.v3.json"], False)),
    ("famap",     "5_famap.py",     lambda a: ([str(a)], [f"output/ang{a}.famap.json"], False)),
    ("build_v5",  "6_build_v5.py",  lambda a: ([str(a)], [f"output/ang{a}.v5.json"], False)),
    ("finalize",  "7_finalize.py",  lambda a: ([str(a)], [f"output/ang{a}.final.json"], False)),
]


def ensure_text(ang, workdir):
    """Stage 2 reads text/ang<N>.txt; if it is missing, rebuild it from
    app_data/ang<N>.json (lines sorted by line number)."""
    tp = os.path.join(workdir, "text", f"ang{ang}.txt")
    if os.path.exists(tp):
        return
    ap = os.path.join(workdir, "app_data", f"ang{ang}.json")
    if not os.path.exists(ap):
        return
    d = json.load(open(ap, encoding="utf-8"))
    lines = sorted(d["lines"], key=lambda L: L["line"])
    os.makedirs(os.path.dirname(tp), exist_ok=True)
    with open(tp, "w", encoding="utf-8") as f:
        f.write("\n".join(L["text"] for L in lines) + "\n")
    print(f"text/ang{ang}.txt generated from app_data ({len(lines)} lines)")


def main():
    ap = argparse.ArgumentParser(description="Run the Gurbani timestamper pipeline.")
    ap.add_argument("--ang", type=int, help="a single Ang number")
    ap.add_argument("--angs", help="comma-separated Ang numbers")
    ap.add_argument("--workdir", default=REPO, help="data workdir (default: this repo)")
    ap.add_argument("--checker-dir", help="also write data/ang<N>.v4.json here at finalize")
    ap.add_argument("--from-stage", type=int, default=1, help="start at stage N (1-7)")
    ap.add_argument("--to-stage", type=int, default=7, help="stop after stage N (1-7)")
    ap.add_argument("--force", action="store_true", help="redo stages even if outputs exist")
    ap.add_argument("--granth", default="sggs", help="rules module to use (default: sggs)")
    args = ap.parse_args()

    angs = [args.ang] if args.ang else [int(x) for x in (args.angs or "").split(",") if x.strip()]
    if not angs:
        ap.error("give --ang or --angs")
    workdir = os.path.abspath(args.workdir)
    os.makedirs(os.path.join(workdir, "output"), exist_ok=True)
    env = dict(os.environ, GTS_WORKDIR=workdir, GTS_GRANTH=args.granth,
               PYTHONPATH=os.path.join(REPO, "lib") + os.pathsep + REPO)

    failed = []
    run_t0 = time.monotonic()
    for ang in angs:
        print(f"\n===== Ang {ang} =====", flush=True)
        ensure_text(ang, workdir)
        ang_t0 = time.monotonic()
        stage_times = []
        for n, (name, script, spec) in enumerate(STAGES, 1):
            if n < args.from_stage or n > args.to_stage:
                continue
            sargs, outs, any_ok = spec(ang)
            if name == "finalize" and args.checker_dir:
                sargs += ["--checker-dir", os.path.abspath(args.checker_dir)]
            present = [os.path.exists(os.path.join(workdir, o)) for o in outs]
            if not args.force and (any(present) if any_ok else all(present)):
                print(f"  [{n} {name}] skip (exists, 0.0s)", flush=True)
                stage_times.append((name, 0.0))
                continue
            print(f"  [{n} {name}] running...", flush=True)
            t0 = time.monotonic()
            r = subprocess.run([sys.executable, os.path.join(REPO, "stages", script)] + sargs,
                               cwd=workdir, env=env)
            dt = time.monotonic() - t0
            stage_times.append((name, dt))
            if r.returncode != 0:
                print(f"  [{n} {name}] FAILED (exit {r.returncode}) after {dt:.1f}s — stopping Ang {ang}", flush=True)
                failed.append(ang)
                break
            present = [os.path.exists(os.path.join(workdir, o)) for o in outs]
            if not (any(present) if any_ok else all(present)):
                missing = [o for o, p in zip(outs, present) if not p]
                print(f"  [{n} {name}] FAILED after {dt:.1f}s — expected output missing: {missing}", flush=True)
                failed.append(ang)
                break
            print(f"  [{n} {name}] done in {dt:.1f}s", flush=True)
        ang_dt = time.monotonic() - ang_t0
        breakdown = " · ".join(f"{nm} {dt:.1f}s" for nm, dt in stage_times)
        print(f"  Ang {ang} total: {ang_dt:.1f}s  ({breakdown})", flush=True)
    print(f"total wall time: {time.monotonic() - run_t0:.1f}s for {len(angs)} Ang(s)", flush=True)
    if failed:
        # Never report success for a partial run: the Colab session of
        # 2026-11-27 printed "done" + exit 0 for a pass in which every
        # Ang had failed at stage 1.
        print(f"\ndone — FAILED Angs: {failed}")
        sys.exit(1)
    print("\ndone")

if __name__ == "__main__":
    main()
