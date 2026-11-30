"""Merge experiment folders that hold different runs (seeds) into one folder for reporting.

Teammates run different seeds in parallel with their own API keys, e.g.
    python eval/run_experiment.py --name v3_chal_r1 --run-start 1 --runs 1 ...
    python eval/run_experiment.py --name v3_chal_r2 --run-start 2 --runs 1 ...
then one person merges them with the existing run 0:
    python scripts/merge_runs.py --out v3_chal v2_chal v3_chal_r1 v3_chal_r2
    python eval/report.py --name v3_chal

Records are keyed by (run, model, system, pair_id); for duplicates the last
error-free record wins. Records that still carry an error are reported so the
owning run can be resumed before the paper numbers are frozen.
"""
import argparse
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="name of the merged folder under runs/")
    ap.add_argument("sources", nargs="+", help="folders under runs/ to merge, in order")
    args = ap.parse_args()

    merged: dict[tuple, dict] = {}
    configs = {}
    for name in args.sources:
        src = ROOT / "runs" / name / "predictions.jsonl"
        if not src.exists():
            sys.exit(f"missing {src}")
        for line in src.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            key = (r["run"], r["model"], r["system"], r["pair_id"])
            old = merged.get(key)
            if old is None or not r.get("error") or old.get("error"):
                merged[key] = r
        cfg = ROOT / "runs" / name / "config.json"
        if cfg.exists():
            configs[name] = json.loads(cfg.read_text(encoding="utf-8"))

    out = ROOT / "runs" / args.out
    out.mkdir(parents=True, exist_ok=True)
    with (out / "predictions.jsonl").open("w", encoding="utf-8") as f:
        for key in sorted(merged, key=lambda k: (k[0], k[1], k[2], k[3])):
            f.write(json.dumps(merged[key]) + "\n")
    (out / "config.json").write_text(json.dumps({"merged_from": args.sources, "configs": configs}, indent=1))

    counts = collections.Counter((k[0], k[1], k[2]) for k in merged)
    errors = collections.Counter((k[0], k[1], k[2]) for k, r in merged.items() if r.get("error"))
    print(f"{'run':>3}  {'model':<20} {'system':<10} {'pairs':>5} {'errors':>6}")
    for (run, model, system), n in sorted(counts.items()):
        print(f"{run:>3}  {model:<20} {system:<10} {n:>5} {errors[(run, model, system)]:>6}")
    print(f"\nwrote {out / 'predictions.jsonl'} ({len(merged)} records)")
    if errors:
        print("WARNING: some records still have errors; resume the run that produced them, then merge again.")


if __name__ == "__main__":
    main()