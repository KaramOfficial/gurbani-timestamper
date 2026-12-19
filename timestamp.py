#!/usr/bin/env python3
"""Timestamper — per-word timestamps for any recitation audio+text pair.

One pipeline, three ways to point it at work:

  any pair   python timestamp.py --audio FILE.mp3 --text FILE.json --out FINAL.json
             (the text JSON uses the app_data shape: {"lines": [{"line",
             "start", "end", "text", "words": [{"word", "start",
             "end"}, ...]}, ...} — the written lines with a rough
             baseline timing per word; the pair is staged into the
             workdir under a job stem, --name, defaulting to the
             audio file's basename)

  SGGS Ang   python timestamp.py --ang 216 [--checker-dir DIR]
             preset: app_data/ang216.json + audio/ang216.mp3 in the
             workdir, exactly as the pipeline has always run

  Bani       python timestamp.py --bani japji --workdir DIR
             preset: DIR holds app_data/japji.json + audio/japji.mp3
             (the Bani's written lines + its joined recitation),
             laid out exactly like an Ang's files

`python run.py ...` still works: run.py is a thin wrapper over this
module, with the same flags it always had.

The pipeline (each stage is a readable script under stages/):

  1 emissions   wav2vec2 CTC posteriors for the whole text, cached
  2 align_v2    per-line forced alignment (MID/WIDE windows) + energy
                snap  ->  the V2 timestamps
  3 detect      free decode (IndicConformer) -> detector anchors
  4 onsets      acoustic onset correction for post-pause words, each
                onset cross-checked against its own pause + stage 3
                ->  the V3 timestamps
  5 famap       ordered Viterbi char-map alignment (IndicConformer)
                with the granth's spoken-form grammar (rules/) — this
                is where title digits get their sung words; verse
                markers get no token path here at all
  6 build_v5    V3's onset-fixed words keep V3; every other word takes
                its stage-5 start, calibrated by the median FA lag;
                the orphan-syllable rescue runs here. Verse markers
                are transparent to this stage's spacing chain
                (lib/markers.py): they own no time.
  7 finalize    optional human overrides + the unspoken-marker
                zero-width pass -> final JSON (+ Checker copy for Ang
                jobs: data/ang<N>.v4.json, the "V4 final" dataset)

Workdir layout (all data lives in the workdir, NOT in git):
  app_data/<stem>.json   written lines + baseline word timings
  audio/<stem>.mp3       the recitation audio
  text/<stem>.txt        derived from app_data when missing
  output/                every stage's products, named by stem

Runs are resumable: a stage whose output already exists is skipped
(delete the file, or pass --force, to redo it).

Models (see README): wav2vec2-large-xlsr-punjabi (HF, stages 1-2) and
the IndicConformer Punjabi CTC ONNX (stages 3+5, env GTS_MODEL).
The IndicConformer session (lib/detect_ic.make_session) uses CUDA when
available with CPU fallback; GTS_ORT_PROVIDERS overrides the provider
list (e.g. =CPUExecutionProvider forces CPU). The wav2vec2 emissions
(lib/ctc_align.select_w2v_device) likewise use CUDA when available;
GTS_W2V_DEVICE (cuda/cpu) overrides the device (=cpu reproduces the
old all-CPU path exactly). Every stage's wall time is printed, plus
per-job and whole-run totals.
"""
import argparse, json, os, re, shutil, subprocess, sys, time

REPO = os.path.dirname(os.path.abspath(__file__))


def stage_specs(stem):
    """(name, script, (args, outputs, any_ok)) for one job stem —
    spec outputs are workdir-relative; any_ok=True means ANY one of
    the outputs proves the stage ran (emissions is cached as .npy OR
    .npz depending on the writer)."""
    return [
        ("emissions", "1_emissions.py", (["--audio", f"audio/{stem}.mp3", "--out", f"output/{stem}.ctc"],
                                         [f"output/{stem}.ctc.emissions.npy", f"output/{stem}.ctc.emissions.npz"], True)),
        ("align_v2",  "2_align_v2.py",  ([stem], [f"output/{stem}.v2.json"], False)),
        ("detect",    "3_detect.py",    (["--audio", f"audio/{stem}.mp3", "--out", f"output/{stem}.detected.json"],
                                         [f"output/{stem}.detected.json"], False)),
        ("onsets",    "4_onsets.py",    ([stem], [f"output/{stem}.v3.json"], False)),
        ("famap",     "5_famap.py",     ([stem], [f"output/{stem}.famap.json"], False)),
        ("build_v5",  "6_build_v5.py",  ([stem], [f"output/{stem}.v5.json"], False)),
        ("finalize",  "7_finalize.py",  ([stem], [f"output/{stem}.final.json"], False)),
        ("refine",    "8_refine.py",    ([stem], [f"output/{stem}.refined.json",
                                                  f"output/{stem}.review.json"], False)),
    ]


class Job:
    """One unit of work: a stem naming every file of the job in the
    workdir, plus where its final JSON goes when it isn't the
    workdir default."""

    def __init__(self, stem, kind, out=None):
        self.stem = stem        # e.g. "ang216", "japji", "kirtan-sohila"
        self.kind = kind        # "ang" | "bani" | "pair"
        self.out = out          # explicit final-JSON destination (pair mode)

    def __repr__(self):
        return f"Job(stem={self.stem!r}, kind={self.kind!r}, out={self.out!r})"


def _pair_stem(args):
    if args.name:
        return args.name
    base = os.path.splitext(os.path.basename(args.audio))[0]
    return re.sub(r"[^A-Za-z0-9_-]+", "_", base).strip("_") or "job"


def resolve_jobs(args):
    """Map parsed CLI args to the jobs to run. Pure routing — no
    filesystem access (staging and existence checks live in main)."""
    if args.ang or args.angs:
        nums = [args.ang] if args.ang else \
            [int(x) for x in (args.angs or "").split(",") if x.strip()]
        return [Job(f"ang{n}", "ang") for n in nums]
    if args.bani:
        return [Job(args.bani, "bani")]
    if args.audio or args.text:
        if not (args.audio and args.text):
            raise ValueError("give --audio and --text together")
        if not args.out:
            raise ValueError("--out is required with --audio/--text")
        return [Job(_pair_stem(args), "pair", out=args.out)]
    return []


def job_files(job, workdir):
    """The two input files a job needs in the workdir."""
    return (os.path.join(workdir, "app_data", f"{job.stem}.json"),
            os.path.join(workdir, "audio", f"{job.stem}.mp3"))


def stage_pair(job, args, workdir):
    """Copy an --audio/--text pair into the workdir under the job
    stem (copies, not links: stages must see plain files whatever
    filesystem the sources live on)."""
    app_dst, audio_dst = job_files(job, workdir)
    os.makedirs(os.path.dirname(app_dst), exist_ok=True)
    os.makedirs(os.path.dirname(audio_dst), exist_ok=True)
    d = json.load(open(args.text, encoding="utf-8"))
    if "lines" not in d:
        raise ValueError(f"{args.text}: not an app_data-shaped JSON (no 'lines')")
    shutil.copyfile(args.text, app_dst)
    shutil.copyfile(args.audio, audio_dst)
    print(f"staged {args.text} -> app_data/{job.stem}.json, "
          f"{args.audio} -> audio/{job.stem}.mp3")


def ensure_text(stem, workdir):
    """Stages read text/<stem>.txt; if it is missing, rebuild it from
    app_data/<stem>.json (lines sorted by line number)."""
    tp = os.path.join(workdir, "text", f"{stem}.txt")
    if os.path.exists(tp):
        return
    ap = os.path.join(workdir, "app_data", f"{stem}.json")
    if not os.path.exists(ap):
        return
    d = json.load(open(ap, encoding="utf-8"))
    lines = sorted(d["lines"], key=lambda L: L["line"])
    os.makedirs(os.path.dirname(tp), exist_ok=True)
    with open(tp, "w", encoding="utf-8") as f:
        f.write("\n".join(L["text"] for L in lines) + "\n")
    print(f"text/{stem}.txt generated from app_data ({len(lines)} lines)")


def build_parser():
    ap = argparse.ArgumentParser(
        description="Run the timestamper pipeline on an Ang, a Bani, "
                    "or any audio+text pair.")
    ap.add_argument("--ang", type=int, help="a single SGGS Ang number")
    ap.add_argument("--angs", help="comma-separated Ang numbers")
    ap.add_argument("--bani", help="Bani stem: app_data/<name>.json + "
                                   "audio/<name>.mp3 in the workdir")
    ap.add_argument("--audio", help="audio file (with --text/--out: any pair)")
    ap.add_argument("--text", help="app_data-shaped text JSON (with --audio)")
    ap.add_argument("--out", help="final JSON destination (with --audio/--text)")
    ap.add_argument("--name", help="job stem for --audio/--text "
                                   "(default: the audio file's basename)")
    ap.add_argument("--workdir", default=REPO, help="data workdir (default: this repo)")
    ap.add_argument("--checker-dir", help="Ang jobs only: also write "
                                          "data/ang<N>.v4.json here at finalize")
    ap.add_argument("--from-stage", type=int, default=1, help="start at stage N (1-8)")
    ap.add_argument("--to-stage", type=int, default=8, help="stop after stage N (1-8; 8 = boundary refinement)")
    ap.add_argument("--force", action="store_true", help="redo stages even if outputs exist")
    ap.add_argument("--granth", default="sggs", help="rules module to use (default: sggs)")
    return ap


def run_job(job, args, workdir, env):
    """Run (or resume) one job through the stage chain. Returns True
    when every requested stage's outputs are in place.

    Console output is deliberately lean (owner rule, 2026-12-01): no
    per-stage chatter. One short DONE line per finished job, and loud
    FAILED / MISSING lines for anything that did not land — production
    state is read from these prints, never guessed from downloads."""
    ensure_text(job.stem, workdir)
    job_t0 = time.monotonic()
    for n, (name, script, (sargs, outs, any_ok)) in enumerate(stage_specs(job.stem), 1):
        if n < args.from_stage or n > args.to_stage:
            continue
        if name == "finalize" and args.checker_dir and job.kind == "ang":
            sargs = sargs + ["--checker-dir", os.path.abspath(args.checker_dir)]
        present = [os.path.exists(os.path.join(workdir, o)) for o in outs]
        if not args.force and (any(present) if any_ok else all(present)):
            continue
        t0 = time.monotonic()
        r = subprocess.run([sys.executable, os.path.join(REPO, "stages", script)] + sargs,
                           cwd=workdir, env=env)
        dt = time.monotonic() - t0
        if r.returncode != 0:
            print(f"FAILED {job.stem} at stage {n} ({name}), exit {r.returncode}"
                  f" after {dt:.1f}s", flush=True)
            return False
        present = [os.path.exists(os.path.join(workdir, o)) for o in outs]
        if not (any(present) if any_ok else all(present)):
            missing = [o for o, p in zip(outs, present) if not p]
            print(f"FAILED {job.stem} at stage {n} ({name}) after {dt:.1f}s"
                  f" — MISSING output: {missing}", flush=True)
            return False
    job_dt = time.monotonic() - job_t0
    if job.out:
        src = os.path.join(workdir, "output", f"{job.stem}.refined.json")
        if args.to_stage < 8 or not os.path.exists(src):
            src = os.path.join(workdir, "output", f"{job.stem}.final.json")
        if os.path.exists(src):
            dst = os.path.abspath(job.out)
            os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
            shutil.copyfile(src, dst)
    final_path = os.path.join(workdir, "output", f"{job.stem}.final.json")
    if os.path.exists(final_path):
        n_lines = None
        try:
            with open(final_path) as f:
                n_lines = len(json.load(f).get("lines", []))
        except (OSError, ValueError):
            pass
        lines_part = f" lines={n_lines}" if n_lines is not None else ""
        refined = f"output/{job.stem}.refined.json"
        ref_part = f" refined={refined}" if os.path.exists(os.path.join(workdir, refined)) else ""
        print(f"DONE {job.stem}{lines_part} final=output/{job.stem}.final.json{ref_part}"
              f" ({job_dt:.0f}s)", flush=True)
    else:
        print(f"DONE {job.stem} (stages {args.from_stage}-{args.to_stage},"
              f" no final expected) ({job_dt:.0f}s)", flush=True)
    return True


def main(argv=None):
    ap = build_parser()
    args = ap.parse_args(argv)
    try:
        jobs = resolve_jobs(args)
    except ValueError as e:
        ap.error(str(e))
    if not jobs:
        ap.error("give --ang, --angs, --bani, or --audio + --text + --out")
    workdir = os.path.abspath(args.workdir)
    os.makedirs(os.path.join(workdir, "output"), exist_ok=True)
    env = dict(os.environ, GTS_WORKDIR=workdir, GTS_GRANTH=args.granth,
               PYTHONPATH=os.path.join(REPO, "lib") + os.pathsep + REPO)

    failed = []
    run_t0 = time.monotonic()
    for job in jobs:
        if job.kind == "pair":
            try:
                stage_pair(job, args, workdir)
            except (OSError, ValueError) as e:
                print(f"{job.stem}: cannot stage pair: {e}", flush=True)
                failed.append(job.stem)
                continue
        else:
            missing = [p for p in job_files(job, workdir) if not os.path.exists(p)]
            if missing:
                print(f"MISSING INPUT {job.stem}: "
                      + ", ".join(os.path.relpath(p, workdir) for p in missing),
                      flush=True)
                failed.append(job.stem)
                continue
        if not run_job(job, args, workdir, env):
            failed.append(job.stem)
    print(f"total wall time: {time.monotonic() - run_t0:.1f}s for {len(jobs)} job(s)",
          flush=True)
    # End-of-run truth, stated plainly: which expected finals are MISSING.
    # Never report success for a partial run: the Colab session of
    # 2026-11-27 printed "done" + exit 0 for a pass in which every
    # Ang had failed at stage 1.
    missing_finals = []
    if args.to_stage >= 7:
        for job in jobs:
            if not os.path.exists(os.path.join(workdir, "output",
                                               f"{job.stem}.final.json")):
                missing_finals.append(job.stem)
    if failed or missing_finals:
        if failed:
            print(f"FAILED jobs ({len(failed)}): {failed}", flush=True)
        if missing_finals:
            print(f"MISSING finals ({len(missing_finals)}): {missing_finals}",
                  flush=True)
        sys.exit(1)
    if args.to_stage >= 7:
        print(f"all {len(jobs)} finals present", flush=True)
    print("done")


if __name__ == "__main__":
    main()
