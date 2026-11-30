"""Regenerate the paper's main results tables from saved predictions (no API calls).

    python scripts/make_paper_tables.py                 # uses runs/v3_main and runs/v3_chal
    python scripts/make_paper_tables.py --latex         # also writes LaTeX tables

Writes runs/paper/tables.md (and tables.tex with --latex):
  Table 1  eligibility results, mean +- std over 3 runs, both test sets
  Table 2  paired comparisons: accuracy and FER differences with 95% paired
           bootstrap CIs (pairs resampled, per-pair correctness averaged over
           runs), McNemar p per run (max of the runs reported), Holm-adjusted
           across all comparisons of one test set
  Table 3  coverage and risk (selective prediction), mean over runs
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
from metrics import eligibility_metrics, holm, mcnemar  # noqa: E402

SYSTEMS = ["B1", "S1", "S2", "S2-oracle"]
NAMES = {"B1": "B1 end-to-end LLM", "S1": "S1 LLM per criterion", "S2": "S2 neuro-symbolic",
         "S2-oracle": "S2 on gold criteria"}
MODELS = {"gemini-flash-lite": "Flash-Lite", "gpt-oss-20b": "gpt-oss-20b"}
COMPARISONS = [("S2", "B1"), ("S1", "B1"), ("S2", "S1"), ("S2-oracle", "B1"), ("S2-oracle", "S2")]
SETS = {"v3_chal": "Challenge set (78 pairs)", "v3_main": "Original test split (109 pairs)"}


def load(name):
    latest = {}
    for line in (ROOT / "runs" / name / "predictions.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        latest[(r["run"], r["model"], r["system"], r["pair_id"])] = r
    by = defaultdict(lambda: defaultdict(dict))      # (model, system) -> run -> pair -> rec
    for (run, model, system, pid), r in latest.items():
        by[(model, system)][run][pid] = r
    return by


def fmt(xs, d=3):
    return f"{mean(xs):.{d}f} ± {pstdev(xs):.{d}f}" if len(xs) > 1 else f"{xs[0]:.{d}f}"


def coverage_risk(recs):
    definite = [r for r in recs if r["pred"] in ("E", "NE")]
    cov = len(definite) / len(recs)
    risk = (sum(r["pred"] != r["gold"] for r in definite) / len(definite)) if definite else float("nan")
    return cov, risk


def paired_bootstrap(a, b, n_boot=10000, seed=0):
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    idx = rng.integers(0, len(a), size=(n_boot, len(a)))
    diffs = a[idx].mean(1) - b[idx].mean(1)
    return float(a.mean() - b.mean()), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sets", nargs="+", default=list(SETS))
    ap.add_argument("--latex", action="store_true")
    args = ap.parse_args()
    out = ROOT / "runs" / "paper"
    out.mkdir(parents=True, exist_ok=True)
    md, tex = [], []

    for name in args.sets:
        by = load(name)
        md.append(f"## {SETS.get(name, name)}\n")
        md.append("**Table 1.** Eligibility results, mean ± std over runs\n")
        md.append("| System | Model | Runs | Accuracy | Macro-F1 | FER | FNER | Over-abstention | Coverage | Risk |")
        md.append("|---|---|---|---|---|---|---|---|---|---|")
        tex.append(f"% {SETS.get(name, name)}\n\\begin{{tabular}}{{llcccccc}}\n\\toprule\n"
                   "System & Model & Acc. & Macro-F1 & FER & FNER & Over-abst. & Cov./Risk \\\\\n\\midrule")
        for system in SYSTEMS:
            for model in MODELS:
                runs = by.get((model, system))
                if not runs:
                    continue
                per = [eligibility_metrics([r["gold"] for r in rs.values()], [r["pred"] for r in rs.values()])
                       for rs in runs.values()]
                cr = [coverage_risk(list(rs.values())) for rs in runs.values()]
                n_pairs = len(next(iter(runs.values())))
                row = [fmt([m[k] for m in per]) for k in
                       ("accuracy", "macro_f1", "false_eligible_rate", "false_not_eligible_rate", "over_abstention")]
                covrisk = f"{mean(c for c, _ in cr):.2f} / {mean(r for _, r in cr):.2f}"
                label = NAMES[system] + (f" ({n_pairs} pairs)" if n_pairs != max(len(v) for rr in by.values() for v in rr.values()) else "")
                md.append(f"| {label} | {MODELS[model]} | {len(runs)} | " + " | ".join(row) + f" | {covrisk.split(' / ')[0]} | {covrisk.split(' / ')[1]} |")
                tex.append(f"{label} & {MODELS[model]} & " + " & ".join(x.replace('±', '$\\pm$') for x in row) +
                           f" & {covrisk} \\\\")
        tex.append("\\bottomrule\n\\end{tabular}\n")

        md.append("\n**Table 2.** Paired comparisons (A − B). Accuracy and FER differences with 95% paired bootstrap CI "
                  "over pairs (correctness averaged over runs); McNemar p per run (largest shown); Holm over all "
                  "comparisons in this set using the largest per-run p\n")
        md.append("| Model | A vs B | Δ accuracy [95% CI] | Δ FER [95% CI] | McNemar p (runs) | Holm p |")
        md.append("|---|---|---|---|---|---|")
        rows, pmax = [], {}
        for model in MODELS:
            for a, b in COMPARISONS:
                A, B = by.get((model, a)), by.get((model, b))
                if not A or not B:
                    continue
                common_runs = sorted(set(A) & set(B))
                pids = sorted(set.intersection(*[set(A[r]) & set(B[r]) for r in common_runs]))
                ca = [mean(A[r][p]["pred"] == A[r][p]["gold"] for r in common_runs) for p in pids]
                cb = [mean(B[r][p]["pred"] == B[r][p]["gold"] for r in common_runs) for p in pids]
                ne = [p for p in pids if A[common_runs[0]][p]["gold"] == "NE"]
                fa = [mean(A[r][p]["pred"] == "E" for r in common_runs) for p in ne]
                fb = [mean(B[r][p]["pred"] == "E" for r in common_runs) for p in ne]
                ps = [mcnemar([A[r][p]["pred"] == A[r][p]["gold"] for p in pids],
                              [B[r][p]["pred"] == B[r][p]["gold"] for p in pids])["p_value"] for r in common_runs]
                key = f"{model}:{a}-{b}"
                pmax[key] = max(ps)
                rows.append((key, model, a, b, paired_bootstrap(ca, cb), paired_bootstrap(fa, fb) if ne else None, ps, len(pids)))
        adj = holm(pmax)
        for key, model, a, b, acc, fer, ps, n in rows:
            fer_s = f"{fer[0]:+.3f} [{fer[1]:+.3f}, {fer[2]:+.3f}]" if fer else "n/a"
            md.append(f"| {MODELS[model]} | {a} vs {b} (n={n}) | {acc[0]:+.3f} [{acc[1]:+.3f}, {acc[2]:+.3f}] | {fer_s} | "
                      f"{', '.join(f'{p:.3g}' for p in ps)} | {adj[key]:.3g} |")
        md.append("")

    (out / "tables.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"\nwrote {out / 'tables.md'}")
    if args.latex:
        (out / "tables.tex").write_text("\n".join(tex) + "\n", encoding="utf-8")
        print(f"wrote {out / 'tables.tex'}")


if __name__ == "__main__":
    main()