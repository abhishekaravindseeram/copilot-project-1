"""
database.py
-----------
WHAT THIS FILE DOES (say this in your review):
  1. Chooses the database: Neon Postgres in production, SQLite locally
  2. Creates all 7 tables once (this is called the SCHEMA)
  3. Gives every other file a ready database connection (get_db)

Production (Render Free + Neon Free): set DATABASE_URL to the Neon
connection string in the Render dashboard ONLY. Data then lives in Neon
and survives Render restarts/sleep. Locally, with no DATABASE_URL, the
app falls back to one SQLite file (data/tutor.db) so the demo runs
offline on any laptop. The rest of the app writes SQLite-style SQL
("?" placeholders); the small adapter below translates it for Postgres.
"""

import hashlib
import os
import re
import sqlite3

# ---------------------------------------------------------------
# 1. WHERE THE DATABASE FILE LIVES
# ---------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))   # project folder
DATA_DIR = os.environ.get("DATA_DIR") or os.path.join(BASE_DIR, "data")
DB_PATH = os.environ.get("DATABASE_PATH") or os.path.join(DATA_DIR, "tutor.db")
DATABASE_URL = (os.environ.get("DATABASE_URL") or "").strip()


def using_postgres():
    return DATABASE_URL.startswith(("postgres://", "postgresql://"))


def _postgres_dsn():
    """Normalise the Neon URL. Never log or commit this value."""
    dsn = DATABASE_URL
    if dsn.startswith("postgres://"):
        dsn = "postgresql://" + dsn[len("postgres://"):]
    # Neon requires TLS. Local test servers (localhost) usually have none.
    if "sslmode=" not in dsn and "@localhost" not in dsn \
            and "@127.0.0.1" not in dsn:
        dsn += ("&" if "?" in dsn else "?") + "sslmode=require"
    return dsn


# Tables whose INSERTs need the new id back (SQLite: cursor.lastrowid).
_ID_TABLES = {"users", "subjects", "topics", "questions", "attempts",
              "sessions", "mastery", "revision_plan"}


def _translate_sql(sql):
    """SQLite-style SQL -> Postgres SQL. Returns (sql, want_returning_id)."""
    want_id = False
    stripped = sql.strip()
    m = re.match(r"(?is)INSERT\s+INTO\s+(\w+)", stripped)
    if m and m.group(1).lower() in _ID_TABLES \
            and "returning" not in stripped.lower():
        sql = stripped.rstrip(";") + " RETURNING id"
        want_id = True
    # SQLite date('now','localtime') -> ISO text date, same TEXT comparison.
    sql = re.sub(r"date\(\s*'now'\s*,\s*'localtime'\s*\)",
                 "to_char(CURRENT_DATE, 'YYYY-MM-DD')", sql, flags=re.I)
    sql = sql.replace("%", "%%").replace("?", "%s")
    return sql, want_id


class _PgCursor:
    """Makes a psycopg cursor look like a sqlite3 cursor to the app."""

    def __init__(self, raw):
        self._raw = raw
        self.lastrowid = None
        self._buffered = None

    def execute(self, sql, params=()):
        sql, want_id = _translate_sql(sql)
        self._buffered = None
        self._raw.execute(sql, tuple(params) if params else None)
        if want_id:
            row = self._raw.fetchone()
            self.lastrowid = row["id"] if row else None
        return self

    def executemany(self, sql, seq):
        sql, _ = _translate_sql(sql)
        self._raw.executemany(sql, [tuple(p) for p in seq])
        return self

    def fetchone(self):
        if self._buffered is not None:
            row, self._buffered = self._buffered, None
            return row
        return self._raw.fetchone()

    def fetchall(self):
        return self._raw.fetchall()

    @property
    def rowcount(self):
        return self._raw.rowcount

    def close(self):
        self._raw.close()


class _PgConnection:
    """Makes a psycopg connection look like a sqlite3 connection."""

    def __init__(self, raw):
        self._raw = raw

    def execute(self, sql, params=()):
        return self.cursor().execute(sql, params)

    def executemany(self, sql, seq):
        return self.cursor().executemany(sql, seq)

    def executescript(self, script):
        cur = self._raw.cursor()
        cur.execute(script)          # psycopg allows multi-statement, no params
        cur.close()
        return self

    def cursor(self):
        return _PgCursor(self._raw.cursor())

    def commit(self):
        self._raw.commit()

    def rollback(self):
        self._raw.rollback()

    def close(self):
        self._raw.close()


def get_db():
    """Return a ready connection: Neon Postgres if DATABASE_URL is set,
    otherwise the local SQLite file. Rows read like dicts either way,
    for example row["username"]."""
    if using_postgres():
        import psycopg
        from psycopg.rows import dict_row
        raw = psycopg.connect(_postgres_dsn(), row_factory=dict_row,
                              connect_timeout=15)
        return _PgConnection(raw)
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


# ---------------------------------------------------------------
# 2. PASSWORD SAFETY (small but important security point)
# ---------------------------------------------------------------
def hash_password(password):
    """We NEVER store the real password. SHA-256 converts it into a code.

    Real companies use bcrypt with a random salt; this simple version is
    enough to show the reviewer that we do not store plain-text passwords.
    """
    return hashlib.sha256(("tutor-salt-" + password).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------
# 3. THE SCHEMA - all 7 tables, one comment per table
# ---------------------------------------------------------------
SCHEMA = """

-- USERS: everyone who logs in (students AND teachers)
CREATE TABLE IF NOT EXISTS users (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    username         TEXT UNIQUE NOT NULL,
    password_hash    TEXT NOT NULL,                    -- sha256 code, never the real password
    full_name        TEXT,
    role             TEXT NOT NULL DEFAULT 'student',  -- 'student' or 'teacher'
    streak_count     INTEGER DEFAULT 0,                -- how many days revised in a row
    last_active_date TEXT,                             -- 'YYYY-MM-DD'
    created_at       TEXT DEFAULT (datetime('now'))
);

-- SUBJECTS: the course list (we start with ONE subject: DBMS)
CREATE TABLE IF NOT EXISTS subjects (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT UNIQUE NOT NULL,
    description TEXT
);

-- TOPICS: the content of every topic page (this powers the TUTOR module)
CREATE TABLE IF NOT EXISTS topics (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id      INTEGER NOT NULL REFERENCES subjects(id),
    name            TEXT NOT NULL,
    fast_definition TEXT NOT NULL,               -- one-line "fast-track" definition
    kid_explanation TEXT NOT NULL,               -- explained in kid-simple words
    example         TEXT NOT NULL,               -- one real-life example
    exam_answer     TEXT NOT NULL,               -- exam-style answer
    remember_box    TEXT NOT NULL,               -- the highlighted REMEMBER line
    statements      TEXT NOT NULL,               -- JSON list of 3 tiny statements
    order_no        INTEGER DEFAULT 0            -- display order
);

-- QUESTIONS: the quiz question bank (teacher/admin can add more later)
CREATE TABLE IF NOT EXISTS questions (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id           INTEGER NOT NULL REFERENCES topics(id),
    difficulty         TEXT NOT NULL,            -- 'easy' / 'medium' / 'hard'
    question_text      TEXT NOT NULL,
    option_a           TEXT NOT NULL,
    option_b           TEXT NOT NULL,
    option_c           TEXT NOT NULL,
    option_d           TEXT NOT NULL,
    correct_option     TEXT NOT NULL,            -- 'A' 'B' 'C' or 'D'
    simple_explanation TEXT NOT NULL             -- shown to student after answering
);

-- ATTEMPTS: every single answer the student gives (RAW DATA for our ML model)
CREATE TABLE IF NOT EXISTS attempts (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id            INTEGER NOT NULL REFERENCES users(id),
    question_id        INTEGER NOT NULL REFERENCES questions(id),
    topic_id           INTEGER NOT NULL REFERENCES topics(id),
    is_correct         INTEGER NOT NULL,         -- 1 = correct, 0 = wrong
    time_taken_seconds REAL NOT NULL,            -- how fast the question was answered
    attempt_number     INTEGER DEFAULT 1,        -- 1 = first try, 2 = second try...
    quiz_type          TEXT DEFAULT 'learning',  -- 'learning' (first quiz) or 'revision'
    quiz_session       TEXT,                     -- groups the 5 answers of one quiz together
    created_at         TEXT DEFAULT (datetime('now'))
);

-- SESSIONS: login tokens (which user is logged in on which device)
CREATE TABLE IF NOT EXISTS sessions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    token      TEXT UNIQUE NOT NULL,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    created_at TEXT DEFAULT (datetime('now'))
);

-- MASTERY: the Knowledge Tracing result (one row per student per topic)
CREATE TABLE IF NOT EXISTS mastery (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    topic_id        INTEGER NOT NULL REFERENCES topics(id),
    mastery_percent REAL DEFAULT 0,              -- 0 to 100
    last_updated    TEXT
);

-- REVISION_PLAN: the SM-2 Spaced Repetition state (one row per student per topic)
CREATE TABLE IF NOT EXISTS revision_plan (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER NOT NULL REFERENCES users(id),
    topic_id         INTEGER NOT NULL REFERENCES topics(id),
    ease_factor      REAL DEFAULT 2.5,          -- SM-2: how easy this topic is for the student
    interval_days    REAL DEFAULT 0,            -- current gap in days: 1, 3, 7, 14 ...
    repetitions      INTEGER DEFAULT 0,         -- correct revisions in a row
    next_review_date TEXT,                      -- when the student should revise next
    last_review_date TEXT
);
"""

# Small helper indexes so dashboard queries stay fast.
# Nice viva line: "we use indexing in our own database too!"
EXTRA_INDEXES = """
CREATE INDEX IF NOT EXISTS idx_attempts_user_topic ON attempts(user_id, topic_id);
CREATE INDEX IF NOT EXISTS idx_attempts_session    ON attempts(quiz_session);
CREATE INDEX IF NOT EXISTS idx_questions_topic     ON questions(topic_id);
CREATE INDEX IF NOT EXISTS idx_revision_next       ON revision_plan(next_review_date);
"""


# Same schema, Postgres dialect: identity ids, double-precision floats,
# and created_at kept as ISO TEXT so app code slicing [:10] still works.
PG_SCHEMA = (SCHEMA
             .replace("INTEGER PRIMARY KEY AUTOINCREMENT",
                      "INTEGER GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY")
             .replace(" REAL", " DOUBLE PRECISION")
             .replace("TEXT DEFAULT (datetime('now'))",
                      "TEXT DEFAULT (to_char(now() AT TIME ZONE 'utc',"
                      " 'YYYY-MM-DD HH24:MI:SS'))"))


def init_db():
    """Create all tables if they do not exist yet. Safe to run many times."""
    conn = get_db()
    if using_postgres():
        conn.executescript(PG_SCHEMA)
        conn.execute("ALTER TABLE attempts "
                     "ADD COLUMN IF NOT EXISTS quiz_session TEXT")
    else:
        conn.executescript(SCHEMA)
        # Upgrade older database files created before quiz_session existed.
        try:
            conn.execute("ALTER TABLE attempts ADD COLUMN quiz_session TEXT")
        except sqlite3.OperationalError:
            pass    # column already exists - that is fine
    conn.executescript(EXTRA_INDEXES)
    conn.commit()
    conn.close()


# Running this file directly just creates the empty tables.
if __name__ == "__main__":
    init_db()
    print("Empty tables created in:", "Neon Postgres" if using_postgres() else DB_PATH)
    print("Now run:  python seed_data.py  to fill them with content.")
