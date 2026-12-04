"""Measure latency and failure rate of the DEPLOYED system (rubric D7).

    python scripts/measure_latency.py --api https://<user>-scholarfit-api.hf.space --n 10

For each of N synthetic CVs (syn051 onwards, which were not used to write prompts) it times:
  1. POST /api/profile/extract  (CV upload -> profile, one LLM call)
  2. POST /api/check            (profile -> all 42 programmes; semantic-judge calls only)
and then repeats the check for the first CV to measure a cached check.
Writes runs/deployed_latency/summary.json and prints p50/p95 per step and the failure rate.
The free tier allows about 10 requests per minute, so the first checks are slower than a paid tier.
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * q / 100
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return round(xs[lo] + (xs[hi] - xs[lo]) * (k - lo), 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", required=True)
    ap.add_argument("--n", type=int, default=10)
    args = ap.parse_args()
    api = args.api.rstrip("/")
    health = requests.get(f"{api}/api/health", timeout=120).json()
    print("health:", health)
    cvs = sorted((ROOT / "data/profiles/synthetic").glob("syn*.pdf"))
    cvs = [c for c in cvs if int(c.stem[3:]) >= 51][: args.n]
    t_extract, t_check, fails, profiles = [], [], 0, []
    for cv in cvs:
        try:
            t0 = time.perf_counter()
            r = requests.post(f"{api}/api/profile/extract", files={"file": (cv.name, cv.read_bytes(), "application/pdf")},
                              timeout=300)
            r.raise_for_status()
            t_extract.append(time.perf_counter() - t0)
            prof = r.json()
            prof["profile_id"] = f"latency-{cv.stem}"
            profiles.append(prof)
            t0 = time.perf_counter()
            r = requests.post(f"{api}/api/check", json={"profile": prof}, timeout=600)
            r.raise_for_status()
            t_check.append(time.perf_counter() - t0)
            res = r.json()
            rows = res if isinstance(res, list) else res.get("results", [])
            print(f"{cv.stem}: extract {t_extract[-1]:.1f}s, check {t_check[-1]:.1f}s ({len(rows)} rows)")
        except Exception as e:  # noqa: BLE001 - count every failure, keep going
            fails += 1
            print(f"{cv.stem}: FAILED {e}")
    t_cached = []
    if profiles:
        for _ in range(3):
            t0 = time.perf_counter()
            requests.post(f"{api}/api/check", json={"profile": profiles[0]}, timeout=600).raise_for_status()
            t_cached.append(time.perf_counter() - t0)
    out = {"api": api, "model": health.get("model"), "programmes": health.get("programmes"), "cvs": len(cvs),
           "failures": fails, "failure_rate": round(fails / len(cvs), 3) if cvs else None,
           "extract_p50_s": pct(t_extract, 50), "extract_p95_s": pct(t_extract, 95),
           "check_p50_s": pct(t_check, 50), "check_p95_s": pct(t_check, 95),
           "check_cached_mean_s": round(statistics.mean(t_cached), 2) if t_cached else None,
           "cost_usd": 0.0, "note": "free tiers (Gemini API, Hugging Face Spaces CPU basic, Vercel hobby)"}
    d = ROOT / "runs" / "deployed_latency"
    d.mkdir(parents=True, exist_ok=True)
    (d / "summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
