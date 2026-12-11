"""
demo_history.py
---------------
WHAT THIS FILE DOES (say this in your review):
  Creates PAST quiz attempts for the demo students (over the last ~12
  days) so that when you log in for the FIRST time the dashboard already
  shows: green/yellow/red topics, a streak, and revisions DUE TODAY.
  It also sets the SM-2 revision dates (weak topics are due today,
  strong topics are due next week).

  This is DEMO data only - it uses the SAME mastery + SM-2 logic as the
  real app so all numbers stay consistent.

HOW TO RUN:  python demo_history.py      (run seed_data.py first)
RUN AGAIN?   Safe - it skips if the demo data already exists.
"""

import json
from datetime import datetime, timedelta

from database import get_db, init_db
from knowledge_tracing import apply_attempt_to_mastery
from seed_content import TOPICS

# topic name -> list of attempts: (is_correct, time_taken_seconds,
#                                  attempt_number, days_ago)
DEMO_SCRIPT = {
    # STRONG topics (green)
    "ER Model":            [(1, 18, 1, 12), (1, 15, 1, 9), (1, 12, 1, 7), (1, 10, 1, 4), (1, 9, 1, 2)],
    "Keys":                [(1, 22, 1, 10), (1, 16, 1, 7), (1, 19, 1, 4), (1, 15, 1, 1)],
    # MEDIUM topics (yellow)
    "SQL Joins":           [(1, 25, 1, 11), (1, 28, 1, 8), (0, 35, 2, 5), (1, 17, 1, 2)],
    "Transactions":        [(1, 24, 1, 10), (0, 33, 2, 7), (1, 26, 1, 3)],
    # WEAK topics (red) - these will be DUE TODAY for revision
    "Normalization":       [(1, 29, 1, 9), (1, 31, 1, 6), (0, 36, 2, 3)],
    "Indexing":            [(1, 35, 1, 9), (0, 42, 2, 5), (0, 55, 2, 2)],
    "Relational Algebra":  [(1, 40, 1, 8), (0, 50, 2, 4), (0, 48, 2, 1)],
    "Concurrency Control": [(1, 36, 1, 6), (0, 44, 2, 2)],
}

# topic name -> (days until next review, ease, interval, repetitions)
# negative = already overdue (perfect for the demo)
REVISION_DATES = {
    "ER Model":            (6, 2.6, 7, 3),
    "Keys":                (5, 2.5, 7, 3),
    "SQL Joins":           (2, 2.36, 3, 2),
    "Transactions":        (1, 2.30, 3, 2),
    "Normalization":       (0, 2.20, 3, 2),
    "Indexing":            (-1, 2.00, 1, 0),
    "Relational Algebra":  (-2, 1.90, 1, 0),
    "Concurrency Control": (-1, 2.05, 1, 0),
}

# small history for the second demo student (for the teacher's class view)
DEMO_SCRIPT_STUDENT2 = {
    "ER Model":      [(1, 20, 1, 5), (1, 16, 1, 2)],
    "Normalization": [(1, 25, 1, 4)],
}
REVISION_DATES_STUDENT2 = {"ER Model": (4, 2.5, 7, 2), "Normalization": (0, 2.3, 3, 1)}


def insert_attempts_for(conn, username, script, revision_dates):
    user = conn.execute("SELECT id FROM users WHERE username = ?",
                        (username,)).fetchone()
    if user is None:
        print("User " + username + " not found - skipped.")
        return
    user_id = user["id"]

    for topic_name, attempts in script.items():
        topic = conn.execute("SELECT id FROM topics WHERE name = ?",
                             (topic_name,)).fetchone()
        if topic is None:
            continue
        topic_id = topic["id"]
        # use a REAL question of this topic (foreign keys must be respected)
        question = conn.execute("SELECT id FROM questions WHERE topic_id = ? LIMIT 1",
                                (topic_id,)).fetchone()
        if question is None:
            continue
        question_id = question["id"]
        for (is_correct, seconds, try_number, days_ago) in attempts:
            created = (datetime.now() - timedelta(days=days_ago)) \
                .strftime("%Y-%m-%d %H:%M:%S")
            apply_attempt_to_mastery(conn, user_id, topic_id, is_correct,
                                     seconds, try_number)
            conn.execute(
                """INSERT INTO attempts (user_id, question_id, topic_id,
                                         is_correct, time_taken_seconds,
                                         attempt_number, quiz_type,
                                         quiz_session, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, 'learning', ?, ?)""",
                (user_id, question_id, topic_id, is_correct, seconds, try_number,
                 "demo-" + username, created))

        # set the SM-2 state directly so the demo shows due-today items
        gap, ease, interval, reps = revision_dates[topic_name]
        next_review = (datetime.now() + timedelta(days=gap)).strftime("%Y-%m-%d")
        last_review = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        conn.execute(
            """INSERT INTO revision_plan (user_id, topic_id, ease_factor,
                                          interval_days, repetitions,
                                          next_review_date, last_review_date)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, topic_id, ease, interval, reps, next_review, last_review))


def build_demo_history():
    init_db()          # make sure the tables (and new columns) exist
    conn = get_db()

    already = conn.execute(
        "SELECT COUNT(*) AS c FROM attempts WHERE quiz_session = 'demo-student1'"
    ).fetchone()["c"]
    if already > 0:
        print("Demo history already exists - skipping (nothing changed).")
        conn.close()
        return

    insert_attempts_for(conn, "student1", DEMO_SCRIPT, REVISION_DATES)
    insert_attempts_for(conn, "student2", DEMO_SCRIPT_STUDENT2, REVISION_DATES_STUDENT2)

    # streak for the demo student: active yesterday (so today makes it 4)
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    conn.execute("UPDATE users SET streak_count = 3, last_active_date = ? "
                 "WHERE username = 'student1'", (yesterday,))

    conn.commit()

    # print the resulting mastery so you can verify before the demo
    print("Demo history created. Current mastery of student1:")
    rows = conn.execute("""
        SELECT t.name, m.mastery_percent
        FROM mastery m JOIN topics t ON t.id = m.topic_id
        WHERE m.user_id = (SELECT id FROM users WHERE username = 'student1')
        ORDER BY m.mastery_percent""").fetchall()
    for r in rows:
        bar = "#" * int(r["mastery_percent"] / 5)
        print("  " + r["name"].ljust(22) + str(r["mastery_percent"]).rjust(6)
              + "%  " + bar)
    due = conn.execute(
        """SELECT COUNT(*) AS c FROM revision_plan
           WHERE user_id = (SELECT id FROM users WHERE username = 'student1')
           AND next_review_date <= date('now', 'localtime')""").fetchone()["c"]
    print()
    print("Revisions due today for student1: " + str(due))
    print("Login as student1 / student123 and the dashboard is ready for the demo.")
    conn.close()


if __name__ == "__main__":
    build_demo_history()
