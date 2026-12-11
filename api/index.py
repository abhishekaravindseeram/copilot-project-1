"""Vercel serverless entry point.

WARNING: Vercel's filesystem is ephemeral/read-only except /tmp, so the
SQLite database there does NOT persist between invocations/restarts.
Use Render Free + Neon Postgres via DATABASE_URL (see render.yaml +
DEPLOY.md) if user data must be stored. This file exists only so the app can run on Vercel
as a demo.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DATA_DIR", "/tmp/tutor-data")

from app import app  # noqa: E402,F401  (Vercel looks for `app`)
