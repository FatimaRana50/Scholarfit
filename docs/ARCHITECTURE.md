# ScholarFit architecture

ScholarFit checks a student's CV against official scholarship calls and gives a verdict per requirement, with the quoted source. The design rule is **the AI reads, code decides**. Language models turn documents into structured data, and deterministic code makes every comparison, date calculation and final verdict.

## 1. System diagram

```mermaid
flowchart LR
  subgraph Student["Student (browser)"]
    UI[Next.js portal<br/>upload, review, results, dashboard]
  end
  subgraph Curator["Curator (browser)"]
    CUI[Curator page<br/>approve criteria]
  end
  subgraph Backend["FastAPI backend"]
    API[REST API /api/*]
    CVX[[CV extractor - LLM]]
    ENG(Rule engine - code)
    JUD[[Semantic judge - LLM]]
    RANK(Ranking and still-needed list - code)
    CAL(Calendar / .ics - code)
  end
  subgraph Offline["Offline pipeline (per programme snapshot)"]
    CRAWL(Crawler + parser - code)
    RET(Section retrieval BM25 + RRF - code)
    CEX[[Criteria extractor - LLM]]
    QCHK(Quote check - code)
  end
  DB[(SQLite<br/>programmes, criteria,<br/>checks, saved, tokens)]
  LLM{{Gemini Flash-Lite API<br/>gpt-oss-20b via Groq}}
  LOG[(Call log, JSON)]
  GCAL{{Google Calendar}}

  UI -- CV file --> API --> CVX --> UI
  UI -- reviewed profile --> API --> ENG
  DB -- approved criteria --> ENG
  ENG -- fuzzy criteria only --> JUD
  ENG --> RANK --> API --> UI
  UI -- add deadline --> CAL --> GCAL
  CRAWL --> RET --> CEX --> QCHK --> DB
  CUI --> API --> DB
  CVX & JUD & CEX -.-> LLM
  CVX & JUD & CEX -.-> LOG
```

Double-bordered boxes `[[ ]]` use a language model. Round boxes `( )` are deterministic code.

## 2. Components and responsibilities

| Component | Location | AI or code | Responsibility |
|---|---|---|---|
| Student portal | `frontend/app/page.js`, `dashboard/` | code | Upload a CV, review and edit the extracted profile, run the check, see ranked results, the requirement breakdown with quotes and the "still needed" list, save programmes, add deadlines to the calendar |
| Curator page | `frontend/app/curator/` | code | List extracted criteria awaiting review (low confidence or unsupported quote); approve, edit or reject them |
| REST API | `backend/app/main.py` | code | Routes listed in section 5; validates every request and response with Pydantic |
| CV extractor | `backend/scholarfit/pipelines/cv.py`, `prompts/cv_extract.txt` | **AI** | CV text (PDF or DOCX) → `Profile` JSON: degrees, grades and scales, English tests, date of birth, nationality, work months |
| Crawler and parser | `ingest/` | code | Downloads official programme pages into a dated snapshot, respecting `robots.txt`; parses HTML/PDF into sections; hashes the text to detect changes (`check_changes.py`) |
| Section retrieval | `backend/scholarfit/retrieval.py` | code (embeddings optional) | Splits a call into sections, ranks them with BM25 (and dense embeddings if `EMBED_MODEL` is set), fuses with reciprocal rank fusion, keeps the top 6 |
| Criteria extractor | `backend/scholarfit/pipelines/criteria.py`, `prompts/criteria_extract.txt` | **AI** | Retrieved sections → typed criteria in the general schema, each with a verbatim source quote |
| Quote check | `retrieval.quote_in_text` | code | Confirms each quote exists in the source text; unsupported criteria get confidence 0.3 and go to the curator |
| Rule engine | `backend/scholarfit/rules/` | code | Grade conversion only by the funder's stated rule (modified Bavarian formula, WES or UK-class tables), years of education, ECTS (60 per year), age on the reference date, nationality lists, track filter, any-of groups, conditional verdicts, overall verdict |
| Semantic judge | `pipelines/systems.py` (`make_judge`), `prompts/semantic_judge.txt` | **AI** | Only for criteria the schema marks `semantic` (e.g. "a degree in a related field"): returns met, not met or insufficient information with a reason |
| Ranking and still-needed list | `backend/app/main.py`, `rules/engine.missing_requirements` | code | Orders results by 0.6 × relevance + 0.25 × funding + 0.15 × urgency; lists unmet items, missing information, conditions and documents |
| Calendar integration | `backend/scholarfit/integrations/gcal.py` | code | Google OAuth and event creation; `.ics` download as fallback |
| LLM client | `backend/scholarfit/llm/client.py` | AI plumbing | One OpenAI-compatible client for all models: JSON mode with fallback, Pydantic validation, retries with back-off, rate and token throttling, on-disk cache, call log (model, prompt version, latency, tokens, cost, errors) |
| Evaluation | `eval/`, `scripts/` | code | Experiment runner, metrics, statistics, robustness, human evaluation, reproducibility scripts |

## 3. Which parts use AI and which use code

**AI is used for three things only:**
1. **Reading the CV** into a structured profile.
2. **Reading a programme call** into structured criteria with quotes.
3. **Deciding fuzzy criteria** that no rule can check ("related field", "statement of purpose shows interest").

**Code does everything else:** every number, date, comparison and conversion, the overall verdict, ranking, quote verification, change detection and the calendar. This split is deliberate:
- **Accuracy.** Language models compute ages, ECTS totals and grade conversions unreliably.
- **Auditability.** Every verdict traces to a rule and a quote.
- **Safety.** The paper's experiments show that a one-paragraph prompt injection in a programme page made an end-to-end LLM accept 90–94% of ineligible students. The same injection had no effect on ScholarFit, because the verdict is computed from typed criteria.

**Human checkpoints:**
- The student reviews and edits the extracted profile before any check runs.
- A curator approves extracted criteria before students see them.

## 4. Data model

**Pydantic schemas** (`backend/scholarfit/schemas.py`):

| Object | Key fields |
|---|---|
| `Profile` | `date_of_birth`, `nationality`, `degrees[]`, `english_tests[]`, `english_medium_instruction`, `work_experience_months`, `target_level` |
| `Degree` | `level`, `title`, `field`, `country`, `duration_years`, `completed`, `expected_completion`, `grade_value`, `grade_scale`, `grade_scale_max`, `grade_scale_min_pass`, `uk_class`, `ects` |
| `EnglishTest` | `test`, `overall`, `min_band`, `test_date` |
| `Programme` | `programme_id`, `family`, `name`, `url`, `snapshot_date`, `text` |
| `Criterion` | `type` (min_grade, years_of_education, min_credits, degree_level, degree_field, age_limit, nationality, english_test, work_experience, deadline, document, admission, other), `handling` (auto, semantic, manual_check), typed thresholds, `grade_rule`, `track`, `any_of`, `condition`, `source_quote`, `confidence` |
| `CriterionVerdict` | `criterion_id`, `type`, `label` (eligible, not_eligible, insufficient_info, conditional, manual_check), `reason`, `citation`, `rule_used` |
| `EligibilityResult` | `programme_id`, `overall`, `criteria[]`, `error` |

**Database tables** (SQLite, `backend/scholarfit/store.py`):

| Table | Columns | Purpose |
|---|---|---|
| `programmes` | `programme_id` PK, `family`, `name`, `url`, `snapshot_date`, `text` | Dated snapshot of each call |
| `criteria` | `criterion_id` PK, `programme_id`, `body` (JSON `Criterion`), `status` (pending / approved / rejected), `model`, `reviewed_by`, `updated` | Extracted criteria and their review state; old criteria stay live until new ones are approved |
| `checks` | `id` PK, `ts`, `programme_id`, `overall`, `result` (JSON) | Audit log of every check |
| `saved` | (`profile_id`, `programme_id`) PK, `saved_at`, `last_overall`, `last_checked`, `prev_overall`, `changed_at`, `last_row` | Student dashboard and change badges |
| `tokens` | `k` PK, `v` | OAuth tokens for Google Calendar |

**Files:**
- `data/programmes/programmes.jsonl`: the snapshot.
- `data/labels/`: gold data.
- `runs/`: experiment results and the call log.

## 5. API

| Method and path | Purpose |
|---|---|
| `GET /api/health` | Status, active model, number of programmes |
| `POST /api/profile/extract` | Upload a CV; returns the extracted `Profile` for review |
| `GET /api/programmes`, `GET /api/programmes/{pid}` | Catalogue |
| `POST /api/check` | Reviewed profile → ranked results with the requirement breakdown, `outdated` and `missing` fields |
| `POST/GET/DELETE /api/saved` | Dashboard of saved programmes |
| `GET /api/history`, `GET /api/changes` | Past checks; programmes whose page text changed |
| `GET /api/programmes/{pid}/deadline.ics`, `/api/calendar/*` | Calendar export and Google Calendar integration |
| `GET /api/curator/pending`, `POST /api/curator/review/{cid}` | Curator review (requires the curator key) |

## 6. Main request flow

1. The student uploads a CV. The CV extractor returns a profile, which the student checks and edits.
2. `POST /api/check` loads the approved criteria for each programme from the database. The rule engine evaluates every automatic criterion, and the semantic judge handles fuzzy ones.
3. Results are ranked. Each comes with its reasons, quotes and the still-needed list. Expired or outdated programmes are flagged and never shown as eligible.
4. The student saves programmes and adds deadlines to Google Calendar. A later re-crawl that changes a page sets a change badge on the dashboard.

## 7. Deployment

| Part | Where | How it updates |
|---|---|---|
| Frontend (Next.js) | Vercel, https://scholarfit-teal.vercel.app | Vercel builds every push to `main` |
| Backend (FastAPI, Docker) | Render web service, https://scholarfit-api-5ikz.onrender.com | Render rebuilds the Docker image on every push to `main` |
| Catalogue | Built into the backend image from `data/catalogue/criteria.jsonl` (`scripts/catalogue_io.py import`) | Re-export after curator changes, then merge |
| Models | Gemini Flash-Lite API (free tier) | `SCHOLARFIT_MODEL` environment variable |

- **CI:** GitHub Actions (`.github/workflows/ci.yml`) runs the unit tests, the rule-engine tests and an offline 20-pair smoke test on every push and pull request. Only reviewed pull requests are merged into `main`, which is what both hosts deploy.
- **Secrets:** API keys, `CURATOR_KEY` and Google OAuth credentials are environment variables on Render, never in git (`.env` is ignored; `.env.example` lists the names).
- **Free-tier behaviour:**
  - Render puts the backend to sleep after about 15 minutes idle, so the first request then takes about a minute.
  - Render's disk is reset on each deploy, so check history and saved programmes start empty; the catalogue is rebuilt from the export.
- **Measured on the live system** (`scripts/measure_latency.py`, 3 new synthetic CVs):

| Step | Median | 95th percentile |
|---|---|---|
| CV extraction | 6.9 s | 7.3 s |
| Full check against 42 programmes, new CV | 137 s | 165 s |
| Repeat check, cached | 2.6 s (mean) | |

  Failures: 0. Cost: USD 0. The full check is slow because the free Gemini tier allows about 10 requests a minute for the semantic-judge calls; a paid tier would remove the wait.
- **Observability:** every model call is logged with model, prompt version, latency, tokens, cost and errors (`runs/llm_calls.jsonl` via `backend/scholarfit/llm/client.py`).
- **Local:** `docker compose up --build` runs both parts (see the README).
