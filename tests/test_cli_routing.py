#!/usr/bin/env python3
"""CLI routing tests for timestamp.py (and the run.py wrapper).

No models, no stages run: these tests pin the argument routing —
which jobs each invocation resolves to, the stage commands a job
would execute, and where its inputs must live — so the generalized
entry point cannot silently drift from the pipeline it orchestrates.

Run: python tests/test_cli_routing.py
"""
import os, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import timestamp
from timestamp import build_parser, resolve_jobs, stage_specs, job_files


def parse(*argv):
    return build_parser().parse_args(list(argv))


def main():
    bad = 0
    total = 0

    def check(label, cond):
        nonlocal bad, total
        total += 1
        if not cond:
            bad += 1
            print(f"FAIL: {label}")

    # --- Ang presets: stems and stage commands exactly as run.py built them
    jobs = resolve_jobs(parse("--ang", "216"))
    check("one ang job", len(jobs) == 1 and jobs[0].stem == "ang216"
          and jobs[0].kind == "ang" and jobs[0].out is None)
    jobs = resolve_jobs(parse("--angs", "14,216,323"))
    check("angs list", [j.stem for j in jobs] == ["ang14", "ang216", "ang323"])

    specs = stage_specs("ang216")
    check("8 stages", len(specs) == 8)
    by_name = {name: spec for name, _, spec in specs}
    check("emissions args", by_name["emissions"][0] ==
          ["--audio", "audio/ang216.mp3", "--out", "output/ang216.ctc"])
    check("emissions outputs", by_name["emissions"][1] ==
          ["output/ang216.ctc.emissions.npy", "output/ang216.ctc.emissions.npz"])
    check("align args", by_name["align_v2"][0] == ["ang216"])
    check("detect args", by_name["detect"][0] ==
          ["--audio", "audio/ang216.mp3", "--out", "output/ang216.detected.json"])
    check("finalize output", by_name["finalize"][1] == ["output/ang216.final.json"])
    check("refine args", by_name["refine"][0] == ["ang216"])
    check("refine outputs", by_name["refine"][1] ==
          ["output/ang216.refined.json", "output/ang216.review.json"])

    # --- Bani preset: stem is the Bani's name; files laid out like an Ang's
    jobs = resolve_jobs(parse("--bani", "japji", "--workdir", "/wd"))
    check("bani job", len(jobs) == 1 and jobs[0].stem == "japji"
          and jobs[0].kind == "bani")
    app, audio = job_files(jobs[0], "/wd")
    check("bani files", app == os.path.join("/wd", "app_data", "japji.json")
          and audio == os.path.join("/wd", "audio", "japji.mp3"))
    check("bani stage stem", stage_specs("japji")[1][2][0] == ["japji"])

    # --- Any audio+text pair: stem from --name, else the audio basename
    jobs = resolve_jobs(parse("--audio", "/x/kirtan.mp3", "--text", "/x/k.json",
                              "--out", "/y/final.json", "--name", "sohila"))
    check("pair named", len(jobs) == 1 and jobs[0].stem == "sohila"
          and jobs[0].kind == "pair" and jobs[0].out == "/y/final.json")
    jobs = resolve_jobs(parse("--audio", "/x/Kirtan Sohila.mp3", "--text", "/x/k.json",
                              "--out", "/y/final.json"))
    check("pair stem from audio name", jobs[0].stem == "Kirtan_Sohila")

    # --- Routing errors are raised, not silently ignored
    for argv in [("--audio", "/x/a.mp3"),
                 ("--text", "/x/t.json", "--out", "/y/f.json"),
                 ("--audio", "/x/a.mp3", "--text", "/x/t.json")]:
        try:
            resolve_jobs(parse(*argv))
            check(f"error for {argv}", False)
        except ValueError:
            check(f"error for {argv}", True)
    check("no mode -> no jobs", resolve_jobs(parse()) == [])

    # --- run.py stays a working wrapper over the same parser
    import run as run_wrapper
    check("run.py wraps timestamp.main", run_wrapper.main is timestamp.main)

    # --- ensure_text derives text/<stem>.txt from app_data, for any stem
    with tempfile.TemporaryDirectory() as wd:
        os.makedirs(os.path.join(wd, "app_data"))
        import json
        with open(os.path.join(wd, "app_data", "japji.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"lines": [{"line": 2, "text": "ਦੂਜੀ"},
                                 {"line": 1, "text": "ਪਹਿਲੀ"}]}, f,
                      ensure_ascii=False)
        timestamp.ensure_text("japji", wd)
        txt = open(os.path.join(wd, "text", "japji.txt"), encoding="utf-8").read()
        check("ensure_text sorted by line", txt == "ਪਹਿਲੀ\nਦੂਜੀ\n")

    print(f"{total - bad}/{total} CLI routing checks pass")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
