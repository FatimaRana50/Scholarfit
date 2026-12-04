"""Move the app catalogue (programmes + extracted criteria with their review status) in and out
of the SQLite database, so a server can be built without committing the database file.

    python scripts/catalogue_io.py export     # data/scholarfit.db -> data/catalogue/criteria.jsonl
    python scripts/catalogue_io.py import     # data/catalogue/criteria.jsonl -> database (used in the Docker build)

The export holds public data only: programme ids and the criteria extracted from public calls.
Checks, saved programmes and OAuth tokens are never exported.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from scholarfit import store  # noqa: E402
from scholarfit.schemas import Programme  # noqa: E402

EXPORT = ROOT / "data" / "catalogue" / "criteria.jsonl"
COLS = ["criterion_id", "programme_id", "body", "status", "model", "reviewed_by", "updated"]


def export():
    with store.db() as c:
        rows = c.execute(f"SELECT {', '.join(COLS)} FROM criteria ORDER BY programme_id, criterion_id").fetchall()
    if not rows:
        sys.exit(f"no criteria in {store.DB_PATH}; run scripts/build_catalogue.py first")
    EXPORT.parent.mkdir(parents=True, exist_ok=True)
    with EXPORT.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(dict(zip(COLS, r)), ensure_ascii=False) + "\n")
    print(f"exported {len(rows)} criteria from {len({r[1] for r in rows})} programmes to {EXPORT}")


def import_():
    progs = [Programme(**json.loads(l)) for l in
             (ROOT / "data/programmes/programmes.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    for p in progs:
        store.upsert_programme(p)
    rows = [json.loads(l) for l in EXPORT.read_text(encoding="utf-8").splitlines() if l.strip()]
    with store.db() as c:
        c.execute("DELETE FROM criteria")
        c.executemany(f"INSERT INTO criteria ({', '.join(COLS)}) VALUES ({', '.join('?' * len(COLS))})",
                      [tuple(r[k] for k in COLS) for r in rows])
    print(f"imported {len(progs)} programmes and {len(rows)} criteria into {store.DB_PATH}")


if __name__ == "__main__":
    {"export": export, "import": import_}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit(__doc__))()
