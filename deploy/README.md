# Deploying ScholarFit (free tiers)

| Part | Host | Live URL |
|---|---|---|
| Frontend (Next.js) | Vercel (Hobby) | https://scholarfit-teal.vercel.app |
| Backend (FastAPI, Docker) | Render web service (Free) | https://scholarfit-api-5ikz.onrender.com/api/health |

**Continuous deployment.** Both hosts are connected to the GitHub repository and rebuild on every push to `main`. Work reaches `main` only through pull requests, after the `ci` workflow (tests and the offline smoke test) passes.

Hugging Face Docker Spaces were planned first, but they are no longer free, so the backend moved to Render. The Docker image is the same: `deploy/hf-space/Dockerfile` builds the backend and its catalogue. The folder name is historical.

## How it was set up

1. **Export the catalogue** on the laptop with `data/scholarfit.db`:
   1. Approve pending criteria on the curator page.
   2. Run `python scripts/catalogue_io.py export`.
   3. Commit `data/catalogue/criteria.jsonl`.
   
   The image rebuilds the database from this file with `scripts/catalogue_io.py import`, so no model calls are needed at build time.
2. **Render:** New → Web Service → connect `FatimaRana50/Scholarfit` → runtime **Docker** → Dockerfile path _[as set in the Render service settings, e.g. `deploy/hf-space/Dockerfile`]_ → instance type **Free** → auto-deploy on `main`.
3. **Render environment variables** (Settings → Environment). None of these are in git:

| Name | Value |
|---|---|
| `GEMINI_API_KEY` | Gemini key (secret) |
| `CURATOR_KEY` | long random string (secret) |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google OAuth client (secret) |
| `GOOGLE_REDIRECT_URI` | `https://scholarfit-api-5ikz.onrender.com/api/calendar/callback` |
| `SCHOLARFIT_MODEL` | `gemini-flash-lite` |
| `CORS_ORIGINS`, `FRONTEND_URL` | `https://scholarfit-teal.vercel.app` |

4. **Vercel:** import the repository, root directory `frontend`, environment variable `NEXT_PUBLIC_API_URL=https://scholarfit-api-5ikz.onrender.com`.
5. **Google Calendar:** in Google Cloud Console, the OAuth client's authorised redirect URI must be exactly the `GOOGLE_REDIRECT_URI` above (spelled `calendar`). While the app is in testing mode, add evaluators' Google accounts as test users.

## Measured on the live system

`python scripts/measure_latency.py --api https://scholarfit-api-5ikz.onrender.com --n 3` (results in `runs/deployed_latency/summary.json`):

| Step | Median | 95th percentile |
|---|---|---|
| CV extraction | 6.9 s | 7.3 s |
| Full check against 42 programmes, new CV | 137 s | 165 s |
| Repeat check (cached) | 2.6 s mean | |

Failures: 0 of 3. Cost: USD 0. The full check is slow because the free Gemini tier allows about 10 requests a minute.

## Free-tier notes

- **The Render backend sleeps after about 15 minutes idle,** and the first request then takes about a minute. Open `/api/health` a few minutes before a demo.
- **Render's disk is reset on every deploy and restart.** Check history and saved programmes start empty; the catalogue is rebuilt from the export.
- **Logs:** every model call prints one `llm_call {...}` JSON line to Render's log viewer, with the model, prompt version, code version, latency, tokens, cost and errors.
