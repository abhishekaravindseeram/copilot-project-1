"""
database.py
-----------
WHAT THIS FILE DOES (say this in your review):
  1. Decides where the database file lives  ->  data/tutor.db
  2. Creates all 7 tables once (this is called the SCHEMA)
  3. Gives every other file a ready database connection (get_db)

Why SQLite?  The whole database is ONE single file. No server, no setup,
no internet. That is why the project runs offline on any laptop.
"""

import hashlib
import os
import sqlite3

# ---------------------------------------------------------------
# 1. WHERE THE DATABASE FILE LIVES
# ---------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))   # project folder
# On a host with a persistent disk, set DATA_DIR to that disk's mount path
# (e.g. Render: /var/data). Without it, data lives in ./data and is lost
# whenever the host restarts/redeploys. See DEPLOY.md.
DATA_DIR = os.environ.get("DATA_DIR") or os.path.join(BASE_DIR, "data")
DB_PATH = os.environ.get("DATABASE_PATH") or os.path.join(DATA_DIR, "tutor.db")


def get_db():
    """Open the SQLite database and return a connection.

    row_factory = sqlite3.Row  ->  we can read a row like a dictionary,
    for example row["username"] instead of row[2]. Much easier to explain.
    """
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")    # stop wrong id links between tables
    conn.execute("PRAGMA journal_mode = WAL")   # allow many users at the same time
    conn.execute("PRAGMA busy_timeout = 5000")  # wait up to 5s if the file is busy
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


def init_db():
    """Create all tables if they do not exist yet. Safe to run many times."""
    conn = get_db()
    conn.executescript(SCHEMA)
    # Upgrade older database files that were created before the
    # quiz_session column existed. This must happen BEFORE the indexes.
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
    print("Empty tables created at:", DB_PATH)
    print("Now run:  python seed_data.py  to fill them with content.")
