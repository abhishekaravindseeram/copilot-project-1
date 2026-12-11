# Deploying Intelligent Tutoring System — FREE public link

Goal: a public link where **everyone can open the site, create an
account, log in, and have their data stored** — at **₹0 / $0**.

Stack: **Render Free** (website) + **Neon Free Postgres** (database).
The database is NOT inside the project and NOT on Render's disk:
Render Free has no persistent disk, so a SQLite file there would be
wiped on restart. Neon stores the data permanently (1 GB free).

## Step 1 — Create the free Neon database (2 minutes)

1. Go to **neon.tech** → sign up (GitHub/Google login is fine).
2. Create a project (any name, e.g. `intelligent-tutoring-system`).
3. Copy the **connection string** Neon shows. It looks like
   `postgresql://user:password@host/dbname?sslmode=require`.
4. ⚠️ **Never share this string publicly** — not in GitHub, not in
   code, not in chat. It is a password to your database. You will
   paste it only into Render in Step 2.

## Step 2 — Deploy on Render Free

1. Go to **render.com** → sign in with GitHub.
2. **New → Blueprint** → select this repo (`copilot-project-1`).
   Render reads `render.yaml`: Free instance, build
   `pip install -r requirements.txt`, start gunicorn (1 worker),
   health check `/healthz`.
3. When Render asks for environment variables, set:
   - `DATABASE_URL` = the Neon connection string from Step 1.
4. Deploy. First boot automatically creates the tables in Neon,
   seeds subjects/topics/questions/demo users + demo history, and
   trains the ML model (into ephemeral `/tmp` — that is fine, user
   data lives in Neon, not in the model file).

## Step 3 — Open your link

Open the `https://intelligent-tutoring-system….onrender.com` link
Render gives you. Anyone can register (New student tab) and log in;
accounts, quiz answers, mastery and revision dates are stored in
Neon and survive restarts.

Demo logins: `student1 / student123`, `teacher1 / teacher123`.
**Change/remove demo accounts before sharing widely.**

## Honest free-tier limits

- **Sleep:** Render Free sleeps after ~15 minutes idle; the first
  open after sleep takes about **1 minute** to wake. Normal for free.
- **Neon Free:** 1 GB database storage, compute scales to zero when
  idle and wakes on the next query. Enough for a class project.
- If you later want always-on (no sleep), upgrade the Render
  instance — the Neon database and code stay exactly the same.

## Run locally (no Neon needed)

```bash
pip install -r requirements.txt
python run_setup.py     # seed SQLite DB + demo history + train ML model
python app.py           # http://127.0.0.1:5000
```

With no `DATABASE_URL` set, the app uses local SQLite
(`data/tutor.db`). Set `DATABASE_URL` to a Postgres URL to use
Postgres anywhere else.

## Notes / honest limits

- ML accuracy (95.75%) is on **synthetic** data — say so in the review.
- Passwords are hashed (see `database.py: hash_password`); sessions
  are random tokens. Fine for a college project, not bank-grade auth.
- Vercel (`vercel.json` + `api/index.py`) is a throwaway demo only:
  without `DATABASE_URL` its data does not persist.
