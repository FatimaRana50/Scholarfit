# Deploying ScholarFit (free tiers)

- **Backend (FastAPI):** a Hugging Face Docker Space, public URL `https://<hf-user>-scholarfit-api.hf.space`.
- **Frontend (Next.js):** Vercel, public URL `https://<project>.vercel.app`.
- **Continuous deployment:**
  - after the `ci` workflow passes on `main`, `.github/workflows/deploy.yml` pushes the backend to the Space
  - Vercel rebuilds the frontend on every push to `main`.

Total time: about an hour, most of it waiting for builds. Nothing here costs money.

## Step 1. Export the catalogue (on the laptop that has `data/scholarfit.db`)

The server needs the programmes and their extracted criteria. The database file is not in git, because it also holds checks and OAuth tokens. So export only the public catalogue:

```powershell
# only if data\scholarfit.db does not exist yet (uses the cache, few or no calls):
python scripts/build_catalogue.py --model gemini-flash-lite
python scripts/catalogue_io.py export        # -> data/catalogue/criteria.jsonl
git add data/catalogue/criteria.jsonl
```
Commit it together with the files in Step 4.

## Step 2. Create the Hugging Face Space (backend)

1. Sign up at https://huggingface.co.
2. Create a Space: **New → Space**.
   - Name: `scholarfit-api`
   - SDK: **Docker → Blank**
   - Hardware: **CPU basic (free)**
   - Visibility: **Public**
3. In the Space, open **Settings → Variables and secrets** and add the following. You'll fill the Vercel URL in Step 5; for now use `http://localhost:3000`.

| Kind | Name | Value |
|---|---|---|
| Secret | `GEMINI_API_KEY` | your Gemini key |
| Secret | `CURATOR_KEY` | any long random string (curators type it to open the curator page) |
| Secret | `GOOGLE_CLIENT_SECRET` | from Google Cloud (Step 6; optional) |
| Variable | `GOOGLE_CLIENT_ID` | from Google Cloud (Step 6; optional) |
| Variable | `SCHOLARFIT_MODEL` | `gemini-flash-lite` |
| Variable | `CORS_ORIGINS` | the Vercel URL, e.g. `https://scholarfit.vercel.app` |
| Variable | `FRONTEND_URL` | the same Vercel URL |
| Variable | `GOOGLE_REDIRECT_URI` | `https://<hf-user>-scholarfit-api.hf.space/api/calendar/callback` |

4. Create a token for GitHub: your profile → **Settings → Access Tokens → Create new token**, type **Write**. Copy it.

## Step 3. Connect GitHub to the Space

In the GitHub repository, open **Settings → Secrets and variables → Actions**:
- **Secrets** tab → New repository secret: `HF_TOKEN` = the token from Step 2.4
- **Variables** tab → New repository variable: `HF_SPACE` = `<hf-user>/scholarfit-api`

## Step 4. Commit the deployment files and deploy

On a branch, commit:
- `deploy/`
- `.github/workflows/deploy.yml`
- `scripts/catalogue_io.py`
- `scripts/measure_latency.py`
- `data/catalogue/criteria.jsonl`

Then open a pull request and merge it. When `ci` passes on `main`, the `deploy` workflow runs. You can also start it by hand: **Actions → deploy → Run workflow**.

The Space then builds, which takes about 5 minutes; watch **Logs** in the Space. Check that it's live:
```
https://<hf-user>-scholarfit-api.hf.space/api/health
```
It should return `{"ok": true, "model": "gemini-flash-lite", "programmes": 42, ...}`.

## Step 5. Deploy the frontend on Vercel

1. Sign in at https://vercel.com with GitHub. The repository owner, or someone with access to the repository, must authorise Vercel for `FatimaRana50/Scholarfit`.
2. **Add New → Project →** import the repository.
   - **Root Directory:** `frontend`
   - **Framework:** Next.js, detected automatically
   - **Environment variable:** `NEXT_PUBLIC_API_URL` = `https://<hf-user>-scholarfit-api.hf.space`
3. **Deploy.** Copy the URL it gives you, e.g. `https://scholarfit.vercel.app`.
4. Go back to the Space. Set `CORS_ORIGINS` and `FRONTEND_URL` to that URL, then **Settings → Restart this Space**.
5. Open the Vercel URL, upload a synthetic CV and run a check.

## Step 6. Google Calendar (optional, about 10 minutes)

1. In Google Cloud Console, open the existing OAuth client (Web application). Under **Authorised redirect URIs**, add `https://<hf-user>-scholarfit-api.hf.space/api/calendar/callback`.
2. While the app is in testing mode, add the instructor's and teammates' Google accounts under **OAuth consent screen → Test users**.
3. Without this, the `.ics` download still works.

## Step 7. Measure the deployed system (for the paper and rubric D7)

```powershell
python scripts/measure_latency.py --api https://<hf-user>-scholarfit-api.hf.space --n 10
```
This writes `runs/deployed_latency/summary.json`, with p50 and p95 for CV extraction and the full check, the time for a cached check, and the failure rate.

## Notes

- **The free Space sleeps** after about 48 hours without visits. Open `/api/health` a few minutes before the demo to wake it.
- **The Space's SQLite database resets** whenever the Space restarts. The catalogue is rebuilt from `data/catalogue/criteria.jsonl` each time; saved programmes and check history start empty.
- **Changing approved criteria:** after curator changes on a laptop, run `catalogue_io.py export` again and push.
- **Local Docker is unchanged:** `docker compose up --build`.
