"""Human evaluation of generated verdict explanations (rubric D6), and a check of the
LLM semantic judge (an LLM-as-judge component) against the human ratings.

    python scripts/human_eval.py make            # writes the two blind rating sheets
    python scripts/human_eval.py score           # after both raters have filled them in

make: samples 50 criterion-level verdicts from run 0 of the challenge set (Gemini
Flash-Lite): 25 decisions of the S2 semantic judge (degree field, other) and 25
criterion verdicts with explanations from B1. The system name is hidden from the raters.
Writes data/human_eval/rating_sheet_raterA.xlsx, rating_sheet_raterB.xlsx (identical,
filled in independently) and key.csv (item -> system; do not open while rating).

Each rater answers per item:
  Q1 verdict_correct    yes / no / unsure   (is the verdict right for this applicant and requirement?)
  Q2 explanation_faithful  yes / partly / no (uses only facts in the profile and the requirement, nothing invented)
  Q3 explanation_clear  1 / 2 / 3           (1 unclear, 3 clear to a student)

score: Cohen's kappa per question (Q3 also with linear weights), the share of items
rated correct and faithful per system (only items both raters agree on, plus the
mean of both raters), and the agreement of the LLM semantic judge with the human
consensus. Writes runs/human_eval/summary.md.
"""
from __future__ import annotations

import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
sys.path.insert(0, str(ROOT / "backend"))
from metrics import cohen_kappa  # noqa: E402

DIR = ROOT / "data" / "human_eval"
OUT = ROOT / "runs" / "human_eval"
QUESTIONS = {"Q1_verdict_correct": ["yes", "no", "unsure"],
             "Q2_explanation_faithful": ["yes", "partly", "no"],
             "Q3_explanation_clear": ["1", "2", "3"]}
LABELS = {"eligible": "met", "not_eligible": "not met", "insufficient_info": "insufficient information",
          "conditional": "conditional", "manual_check": "manual check"}


def profile_summary(p: dict) -> str:
    parts = []
    if p.get("date_of_birth"):
        parts.append(f"Born {p['date_of_birth']}")
    if p.get("nationality"):
        parts.append(f"Nationality: {p['nationality']}")
    for d in p.get("degrees", []):
        s = f"{d['level'].title()}: {d.get('title') or ''}".strip()
        if d.get("field"):
            s += f" (field: {d['field']})"
        if d.get("country"):
            s += f", {d['country']}"
        if d.get("duration_years"):
            s += f", {d['duration_years']:g} years"
        if d.get("grade_value") is not None:
            s += f", grade {d['grade_value']:g}" + (f"/{d['grade_scale_max']:g}" if d.get("grade_scale_max") else "")
        if d.get("completed") is False:
            s += f", in progress (expected {d.get('expected_completion') or 'unknown'})"
        parts.append(s)
    for t in p.get("english_tests", []):
        parts.append(f"{t['test']} {t['overall']:g}" + (f" (lowest band {t['min_band']:g})" if t.get("min_band") else ""))
    if not p.get("english_tests"):
        parts.append("No English test")
    if p.get("english_medium_instruction"):
        parts.append("Bachelor taught in English (certificate)")
    if p.get("work_experience_months") is not None:
        parts.append(f"Work experience: {p['work_experience_months']} months")
    return "\n".join(parts)


def make(n_judge=25, n_b1=25, seed=13):
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    progs = {}
    for line in (ROOT / "data/programmes/programmes.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            d = json.loads(line)
            progs[d["programme_id"]] = d["name"]
    gold = defaultdict(list)
    for line in (ROOT / "data/labels/criteria_gold.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            d = json.loads(line)
            gold[(d["programme_id"], d["type"])].append(d.get("source_quote") or d.get("text"))
    recs = [json.loads(l) for l in (ROOT / "runs/v3_chal/predictions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    recs = [r for r in recs if r["run"] == 0 and r["model"] == "gemini-flash-lite"]
    profiles = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "data/profiles/challenge").glob("*.json")}

    judge, b1 = [], []
    for r in recs:
        for v in r["criteria"]:
            if r["system"] == "S2" and v.get("rule_used") == "semantic judge":
                judge.append((r, v, v.get("citation") or ""))
            elif r["system"] == "B1" and v["type"] not in ("document", "admission"):
                q = gold.get((r["programme_id"], v["type"]))
                if q:
                    b1.append((r, v, " / ".join(q)))
    rng = random.Random(seed)

    def stratified(items, n):
        by = defaultdict(list)
        for it in items:
            by[it[1]["label"]].append(it)
        for v in by.values():
            rng.shuffle(v)
        out, i = [], 0
        while len(out) < n and any(by.values()):
            lab = sorted(by)[i % len(by)]
            if by[lab]:
                out.append(by[lab].pop())
            i += 1
        return out

    items = [("S2-judge", *x) for x in stratified(judge, n_judge)] + [("B1", *x) for x in stratified(b1, n_b1)]
    rng.shuffle(items)
    DIR.mkdir(parents=True, exist_ok=True)
    with (DIR / "key.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item", "system", "pair_id", "programme_id", "type", "label"])
        for i, (system, r, v, _) in enumerate(items, 1):
            w.writerow([f"H{i:02d}", system, r["pair_id"], r["programme_id"], v["type"], v["label"]])

    headers = ["item", "programme", "requirement (from the official call)", "applicant (from the CV)",
               "system verdict", "system explanation", *QUESTIONS, "comment"]
    for rater in ("A", "B"):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "ratings"
        ws.append(headers)
        for i, (system, r, v, req) in enumerate(items, 1):
            ws.append([f"H{i:02d}", progs.get(r["programme_id"], r["programme_id"]), req,
                       profile_summary(profiles[r["profile_id"]]), LABELS.get(v["label"], v["label"]),
                       v["reason"], "", "", "", ""])
        widths = [7, 28, 55, 40, 14, 55, 14, 14, 12, 25]
        for col, wdt in zip("ABCDEFGHIJ", widths):
            ws.column_dimensions[col].width = wdt
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        for c in ws[1]:
            c.font = Font(bold=True)
            c.fill = PatternFill("solid", fgColor="E7F1FB")
            c.alignment = Alignment(wrap_text=True, vertical="top")
        for col, (q, opts) in zip("GHI", QUESTIONS.items()):
            dv = DataValidation(type="list", formula1='"' + ",".join(opts) + '"', allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{col}2:{col}{len(items) + 1}")
        ws.freeze_panes = "B2"
        guide = wb.create_sheet("instructions")
        for line in [
            f"Rater {rater}: rate alone. Do not discuss items with the other rater until both sheets are finished.",
            "Q1 verdict_correct: is the verdict right for THIS applicant and THIS requirement? yes / no / unsure.",
            "   'insufficient information' is right when the CV does not contain the fact the requirement needs.",
            "Q2 explanation_faithful: yes = every fact in the explanation is in the applicant box or the requirement;",
            "   partly = mostly, with a small unsupported claim; no = it invents or misstates a fact.",
            "Q3 explanation_clear: 1 = a student could not follow it, 2 = understandable with effort, 3 = clear.",
            "Use only the two boxes on the row, as the system did. Fill every cell in G, H and I.",
        ]:
            guide.append([line])
        guide.column_dimensions["A"].width = 120
        wb.save(DIR / f"rating_sheet_rater{rater}.xlsx")
    print(f"wrote {len(items)} items: {DIR}/rating_sheet_raterA.xlsx, rating_sheet_raterB.xlsx and key.csv")


def read_sheet(path: Path) -> dict[str, dict]:
    import openpyxl
    ws = openpyxl.load_workbook(path, data_only=True)["ratings"]
    rows = list(ws.iter_rows(values_only=True))
    head = list(rows[0])
    out = {}
    for row in rows[1:]:
        d = dict(zip(head, row))
        if d.get("item"):
            out[d["item"]] = {q: str(d.get(q) or "").strip().lower() for q in QUESTIONS}
    return out


def weighted_kappa(a: list[int], b: list[int], k=3) -> float:
    n = len(a)
    obs = sum(abs(x - y) for x, y in zip(a, b)) / (n * (k - 1))
    pa = [sum(x == i for x in a) / n for i in range(1, k + 1)]
    pb = [sum(y == i for y in b) / n for i in range(1, k + 1)]
    exp = sum(pa[i] * pb[j] * abs(i - j) for i in range(k) for j in range(k)) / (k - 1)
    return 1 - obs / exp if exp else float("nan")


def score():
    A, B = read_sheet(DIR / "rating_sheet_raterA.xlsx"), read_sheet(DIR / "rating_sheet_raterB.xlsx")
    key = {r["item"]: r for r in csv.DictReader((DIR / "key.csv").open(encoding="utf-8"))}
    items = [i for i in key if A.get(i) and B.get(i) and all(A[i][q] and B[i][q] for q in QUESTIONS)]
    missing = [i for i in key if i not in items]
    lines = ["# Human evaluation of generated explanations\n",
             f"Items rated by both raters: {len(items)} of {len(key)}" + (f" (missing: {', '.join(missing)})" if missing else ""), "",
             "| Question | Agreement | Cohen's kappa |", "|---|---|---|"]
    for q in QUESTIONS:
        a, b = [A[i][q] for i in items], [B[i][q] for i in items]
        lines.append(f"| {q} | {mean(x == y for x, y in zip(a, b)):.1%} | {cohen_kappa(a, b):.2f} |")
    a3 = [int(float(A[i]["Q3_explanation_clear"])) for i in items]
    b3 = [int(float(B[i]["Q3_explanation_clear"])) for i in items]
    lines.append(f"| Q3 (linear weighted) | | {weighted_kappa(a3, b3):.2f} |")

    lines += ["", "| System | Items | Verdict correct (both raters) | Verdict correct (mean of raters) | "
              "Explanation faithful (both) | Faithful or partly (mean) | Clarity (mean, 1-3) |", "|---|---|---|---|---|---|---|"]
    for system in ("S2-judge", "B1"):
        ids = [i for i in items if key[i]["system"] == system]
        if not ids:
            continue
        both_ok = mean(A[i]["Q1_verdict_correct"] == B[i]["Q1_verdict_correct"] == "yes" for i in ids)
        mean_ok = mean((A[i]["Q1_verdict_correct"] == "yes") + (B[i]["Q1_verdict_correct"] == "yes") for i in ids) / 2
        both_f = mean(A[i]["Q2_explanation_faithful"] == B[i]["Q2_explanation_faithful"] == "yes" for i in ids)
        mean_fp = mean((A[i]["Q2_explanation_faithful"] in ("yes", "partly")) + (B[i]["Q2_explanation_faithful"] in ("yes", "partly"))
                       for i in ids) / 2
        clar = mean((float(A[i]["Q3_explanation_clear"]) + float(B[i]["Q3_explanation_clear"])) / 2 for i in ids)
        lines.append(f"| {system} | {len(ids)} | {both_ok:.1%} | {mean_ok:.1%} | {both_f:.1%} | {mean_fp:.1%} | {clar:.2f} |")

    judge = [i for i in items if key[i]["system"] == "S2-judge"]
    agreed = [i for i in judge if A[i]["Q1_verdict_correct"] == B[i]["Q1_verdict_correct"] and A[i]["Q1_verdict_correct"] != "unsure"]
    if agreed:
        acc = mean(A[i]["Q1_verdict_correct"] == "yes" for i in agreed)
        lines += ["", f"LLM-as-judge check: on the {len(agreed)} semantic-judge items where both raters gave the same "
                  f"definite answer, the judge's verdict was rated correct on {acc:.1%}.",
                  "Wrong judge verdicts by type: " + ", ".join(
                      f"{t} {sum(1 for i in agreed if key[i]['type'] == t and A[i]['Q1_verdict_correct'] == 'no')}"
                      for t in sorted({key[i]['type'] for i in agreed}))]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    {"make": make, "score": score}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit(__doc__))()
