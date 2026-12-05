# ScholarFit

ScholarFit checks a student's CV against official scholarship calls and gives a verdict for every requirement (met, not met, conditional, insufficient information, manual check) with the quoted source text. It is built for Pakistani students applying for international scholarships. The rule is: **the AI reads, code decides**. Language models read the CV and the calls, and deterministic code makes every comparison, date calculation and final verdict.

AI-4009 Generative AI, R&D Product track. Fatima Farrukh (23I-0773), Fatima Shakir (23I-0503), Eshaal Malik (23I-0732).

- **Live app:** https://scholarfit-teal.vercel.app · **API:** https://scholarfit-api-5ikz.onrender.com/api/health (free tier: the API sleeps when idle, so the first request can take about a minute)
- **Docs:** [Architecture](docs/ARCHITECTURE.md) · [AI card](docs/AI_CARD.md) · [AI tool declaration](docs/AI_TOOL_DECLARATION.md) · [Labelling guideline](data/guidelines/labelling_guideline.md)
- **Paper:** `docs/paper/` (PDF and LaTeX source) · **Pitch:** [docs/pitch/ScholarFit_Investor_Pitch.pdf](docs/pitch/ScholarFit_Investor_Pitch.pdf) · **Testing report:** [docs/testing_results.pdf](docs/testing_results.pdf)

## Current status (6 December 2026)

| Area | Status |
|---|---|
| Student workflow | CV upload → profile review → check against 42 programmes from 12 families → ranked results with a cited breakdown and a "still needed" list → dashboard with saved programmes and change badges → Google Calendar or `.ics` deadline |
| Curator workflow | Review, approve or reject extracted criteria before students see them |
| AI components | CV extraction, criteria extraction with quote checking, and a semantic judge for fuzzy criteria (see the [AI card](docs/AI_CARD.md)) |
| Evaluation | 100 CVs, 126 gold criteria, 228 double-labelled eligibility pairs (κ 0.85 and 0.73), 3 runs per condition, robustness and safety tests, human evaluation |
| Deployment | Frontend on Vercel, backend on Render (Docker), both free tiers; each rebuilds automatically on every merge to `main`. Measured on the live system: CV extraction 6.9 s (median), full check of a new CV against 42 programmes 137 s, repeat check 2.6 s, 0 failures, USD 0 |
| Not done yet | Real (non-synthetic) CVs; scheduled re-crawling; gold criteria annotated with tracks and any-of groups |

## Run it with Docker

```bash
git clone https://github.com/FatimaRana50/Scholarfit && cd Scholarfit
cp .env.example .env        # add GEMINI_API_KEY (free key from Google AI Studio), CURATOR_KEY (any secret string), optionally GROQ_API_KEY
python scripts/catalogue_io.py import     # build data/scholarfit.db from data/catalogue/criteria.jsonl (no API calls)
docker compose up --build   # frontend http://localhost:3000, API http://localhost:8000/api/health
```

**The catalogue.** The app reads programmes and criteria from `data/scholarfit.db`, which is not in git: it also holds check history and calendar tokens. `catalogue_io.py import` builds it from the exported, curator-reviewed criteria in `data/catalogue/criteria.jsonl`. Without this step the app shows 0 programmes. To extract criteria again from the programme pages instead, run `python scripts/build_catalogue.py --model gemini-flash-lite`, approve the pending ones on the curator page, then `python scripts/catalogue_io.py export`.

**The curator page** (`/curator`) needs the `CURATOR_KEY` from `.env`. Criteria for interviews, documents and admission, and any with an unverified quote, stay hidden from students until a curator approves them.

For Google Calendar, also set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` and `GOOGLE_REDIRECT_URI` in `.env`. Without them the `.ics` download still works.

To try it with no keys at all, set `SCHOLARFIT_MOCK=1` in `.env`. The models are then replaced with fixed mock answers.

## Run it without Docker

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python scripts/catalogue_io.py import                                          # once, see above
cd backend && uvicorn app.main:app --reload --port 8000                       # terminal 1
cd frontend && cp .env.example .env.local && npm install && npm run dev       # terminal 2
```

## Run the tests

```bash
cd backend && python -m pytest -q        # unit and rule-engine tests, no API key needed
```

CI (`.github/workflows/ci.yml`) runs the same tests and an offline 20-pair evaluation smoke test on every push and pull request.

## Reproduce the results (no API calls needed)

All predictions are stored in `runs/`. These commands rebuild every number in the paper from them:

| Result | Command |
|---|---|
| Main eligibility tables (mean ± std over 3 runs, paired tests) | `python scripts/make_paper_tables.py --latex` |
| Full report per test set | `python eval/report.py --name v3_chal` · `--name v3_main` |
| Error analysis | `python scripts/error_groups_v2.py --name v2_chal` |
| Robustness and safety | `python eval/eval_robustness.py --part report` |
| Human evaluation | `python scripts/human_eval.py score` |
| CV extraction (100 CVs) | `python eval/eval_cv.py --models gemini-flash-lite gpt-oss-20b` (cached) |
| Criteria extraction (126 gold criteria) | `python eval/eval_criteria.py --models gemini-flash-lite gpt-oss-20b --context retrieved full` (cached) |
| Annotator agreement | `python eval/agreement.py data/labels/pairs_annotatorA.csv data/labels/pairs_annotatorB.csv` |

To rerun the models yourself, use `eval/run_experiment.py`. Use `--run-start` and `--runs` to choose seeds, then merge runs with `scripts/merge_runs.py`. Model names, rate limits and prices are in `config/models.yaml`.

## Data

| Dataset | Location | Size |
|---|---|---|
| Programme snapshot | `data/programmes/programmes.jsonl` | 42 calls, 12 families |
| Synthetic CVs with gold profiles | `data/profiles/synthetic/` | 100 |
| Challenge-set profiles | `data/profiles/challenge/` | 78 |
| CriteriaGold | `data/labels/criteria_gold.jsonl` | 127 criteria, 19 programmes |
| ScholarElig pairs | `data/labels/pairs.csv`, `challenge_pairs.csv` | 150 + 78, double-labelled |
| Human evaluation sheets | `data/human_eval/` | 50 items, 2 raters |

Real CVs are never committed (`data/profiles/real/` is git-ignored).

## Repository map

| Path | What it is | AI or code |
|---|---|---|
| `backend/scholarfit/schemas.py` | Profile, criteria schema, verdicts | code |
| `backend/scholarfit/rules/` | Rule engine and grade conversion | code |
| `backend/scholarfit/retrieval.py` | Section splitting, BM25, optional dense retrieval, RRF, quote check | code |
| `backend/scholarfit/llm/client.py` | One client for all models: JSON validation, retries, cache, call log | AI plumbing |
| `backend/scholarfit/prompts/` | Versioned prompts | AI |
| `backend/scholarfit/pipelines/` | CV extraction, criteria extraction, systems B1, S1, S2 | AI + code |
| `backend/scholarfit/integrations/gcal.py` | Google Calendar and `.ics` | code |
| `backend/app/main.py` | FastAPI app | code |
| `frontend/` | Next.js student portal, dashboard and curator page | code |
| `ingest/` | Crawler (robots.txt aware), parser, change detection | code |
| `eval/`, `scripts/` | Experiments, metrics, robustness, human evaluation, data tools | code |
