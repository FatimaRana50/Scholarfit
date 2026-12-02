"""Build CriteriaGold with a human in the loop.

  python scripts/criteria_gold.py draft --model gemini-flash   # LLM draft -> data/labels/criteria_draft.csv
  (annotators correct EVERY row in the CSV, add missing criteria, delete wrong ones,
   and set checked_by to their name; corrections are logged by comparing with the draft)
  python scripts/criteria_gold.py draft --programmes chevening-eligibility tb-criteria   # add programmes later
  python scripts/criteria_gold.py build                       # CSV -> data/labels/criteria_gold.jsonl
  python scripts/criteria_gold.py corrections                 # how often the draft was wrong

Declare the drafting in the AI tool declaration: the draft only saves typing; every
field is checked by a person against the source text before it becomes gold.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from scholarfit.schemas import Criterion, Programme  # noqa: E402

COLS = ["programme_id", "type", "handling", "text", "source_quote", "grade_rule", "grade_min_value", "grade_scale",
        "uk_class_min", "thresholds", "applies_to_level", "min_years", "min_ects", "min_work_months",
        "required_level", "final_year_allowed", "fields", "max_age", "age_reference_date", "born_on_or_after",
        "nationalities_allowed", "nationalities_excluded", "english_min_scores", "english_min_band",
        "english_waiver_medium_of_instruction", "deadline", "checked_by"]
JSON_COLS = {"thresholds", "fields", "nationalities_allowed", "nationalities_excluded", "english_min_scores",
             "english_min_band"}
DRAFT = ROOT / "data/labels/criteria_draft.csv"
EDITED = ROOT / "data/labels/criteria_checked.csv"
GOLD = ROOT / "data/labels/criteria_gold.jsonl"


def load_programmes():
    return [Programme(**json.loads(l)) for l in (ROOT / "data/programmes/programmes.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]


def to_row(pid: str, c: Criterion) -> dict:
    d = c.model_dump(mode="json")
    row = {"programme_id": pid}
    for k in COLS[1:]:
        v = d.get(k)
        row[k] = json.dumps(v) if k in JSON_COLS else ("" if v is None else v)
    row["checked_by"] = ""
    return row


def draft(model: str, limit: int | None, only: list[str] | None = None):
    """With --programmes, drafts only those programmes and APPENDS their rows to both the
    draft and the checked CSV, so criteria already checked are never overwritten."""
    from scholarfit.pipelines.criteria import extract_criteria
    rows = []
    progs = load_programmes()
    if only:
        known = {p.programme_id for p in progs}
        missing = [x for x in only if x not in known]
        if missing:
            raise SystemExit(f"unknown programme ids: {missing}")
        done = {r["programme_id"] for r in csv.DictReader(EDITED.open(encoding="utf-8"))} if EDITED.exists() else set()
        if done & set(only):
            raise SystemExit(f"already in {EDITED.name}: {sorted(done & set(only))}")
        progs = [p for p in progs if p.programme_id in only]
    for prog in progs[:limit]:
        crits, _ = extract_criteria(prog, model)
        rows += [to_row(prog.programme_id, c) for c in crits]
        print(f"{prog.programme_id}: {len(crits)} criteria")
    if only:
        for path in (DRAFT, EDITED):
            with path.open("a", newline="", encoding="utf-8") as f:
                csv.DictWriter(f, fieldnames=COLS).writerows(rows)
        print(f"appended {len(rows)} draft rows to {DRAFT.name} and {EDITED.name}; check every new row in {EDITED.name}")
        return
    with DRAFT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    if not EDITED.exists():
        EDITED.write_text(DRAFT.read_text(encoding="utf-8"))
    print(f"draft written to {DRAFT}; annotators edit {EDITED}")


def build():
    n = 0
    with EDITED.open() as f, GOLD.open("w") as out:
        for i, row in enumerate(csv.DictReader(f), 1):
            if not row.get("checked_by"):
                raise SystemExit(f"row {i} ({row['programme_id']}) has no checked_by: every row must be checked")
            d = {}
            for k in COLS[1:-1]:
                v = row.get(k, "")
                if v in ("", "null", None):
                    continue
                d[k] = json.loads(v) if k in JSON_COLS else v
            for dk in ("born_on_or_after", "age_reference_date", "deadline"):
                if dk in d and re.match(r"^\d{1,2}/\d{1,2}/\d{4}$", str(d[dk])):   # Excel turns dates into DD/MM/YYYY
                    dd, mm, yy = str(d[dk]).split("/")
                    d[dk] = f"{yy}-{int(mm):02d}-{int(dd):02d}"
            if "final_year_allowed" in d:
                d["final_year_allowed"] = str(d["final_year_allowed"]).lower() == "true"
            if "english_waiver_medium_of_instruction" in d:
                d["english_waiver_medium_of_instruction"] = str(d["english_waiver_medium_of_instruction"]).lower() == "true"
            c = Criterion(**d)
            c.criterion_id = f"{row['programme_id']}-g{i}"
            out.write(json.dumps({"programme_id": row["programme_id"], **c.model_dump(mode="json", exclude_none=True)}) + "\n")
            n += 1
    print(f"{n} gold criteria written to {GOLD}")


def corrections():
    def key(r):
        return (r["programme_id"], r["type"], r["source_quote"][:60])
    d = {key(r): r for r in csv.DictReader(DRAFT.open())}
    e = {key(r): r for r in csv.DictReader(EDITED.open())}
    kept = [k for k in d if k in e]
    changed = sum(any(d[k][c] != e[k][c] for c in COLS[:-1]) for k in kept)
    print(f"draft criteria: {len(d)}; deleted: {len(d) - len(kept)}; added: {len(set(e) - set(d))}; "
          f"edited: {changed}; unchanged: {len(kept) - changed}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["draft", "build", "corrections"])
    ap.add_argument("--model", default="gemini-flash")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--programmes", nargs="+", help="draft only these programme ids and append them")
    a = ap.parse_args()
    {"draft": lambda: draft(a.model, a.limit, a.programmes), "build": build, "corrections": corrections}[a.cmd]()