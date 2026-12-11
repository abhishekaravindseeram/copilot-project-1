# Deploying Forget-Proof AI Tutor publicly

Goal: a public link where **everyone can open the site, create an account,
log in, and have their data stored** (quiz answers, mastery, revision dates).

## ⚠️ The one thing you must understand first: data persistence

This app stores data in **SQLite — one file** (`data/tutor.db`).

- **Vercel (serverless): data will NOT persist.** The filesystem is
  ephemeral; accounts and progress disappear on restart/redeploy.
  `vercel.json` + `api/index.py` are included only for a throwaway demo.
- **Render free tier without a disk: data will NOT persist** either.
- **Render with a persistent disk: data DOES persist.** `render.yaml`
  in this project already asks for a 1 GB disk mounted at `/var/data`
  and sets `DATA_DIR=/var/data`. Persistent disks need a paid Render
  instance (Starter plan) — check current pricing on render.com.
- **Long-term / many users:** move to a hosted Postgres (e.g. Neon,
  Supabase, Render Postgres). That needs code changes (SQLite SQL →
  Postgres, e.g. via SQLAlchemy + psycopg) — it is **not** done in this
  zip, and nobody should claim otherwise. For a class demo, Render +
  disk is enough.

## Recommended: Render (public link + stored data)

1. Push this folder to a GitHub repo (do not commit `.venv/` or `data/*.db`
   — `.gitignore` already excludes them).
2. On render.com → **New → Blueprint** → pick the repo. Render reads
   `render.yaml`: build `pip install -r requirements.txt`, start
   `gunicorn app:app --bind 0.0.0.0:$PORT`, health check `/healthz`,
   disk at `/var/data`, `DATA_DIR=/var/data`.
3. Deploy. On first start the app auto-seeds (subjects, 8 topics,
   questions, demo users) because the database is empty.
4. Open the `https://…onrender.com` link. Anyone can register
   (New student tab) and log in; their data is stored on the disk.
5. Demo logins: `student1 / student123`, `teacher1 / teacher123`.
   **Change/remove demo accounts before sharing widely.**

## Alternative: Railway / Fly.io / any VPS

- Start command: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 4`
  (see `Procfile`). Keep **1 worker** — SQLite + multiple workers can lock.
- Attach a persistent volume and set `DATA_DIR` to its mount path.
- The app reads `PORT` from the environment automatically.

## Run locally

```bash
pip install -r requirements.txt
python run_setup.py     # seed DB + demo history + train ML model (once)
python app.py           # http://127.0.0.1:5000
```

Auto-seeding also runs on first start if the DB is empty, so
`python app.py` alone works for content + demo logins (ML model file
the ML model auto-trains on first start (binary model files are not in the GitHub repo)).

## Notes / honest limits

- ML accuracy (95.75%) is on **synthetic** data — say so in the review.
- Passwords are hashed (see `database.py: hash_password`); sessions are
  random tokens. Fine for a college project, not bank-grade auth.
- Free hosts sleep when idle; first open after sleep is slow.
