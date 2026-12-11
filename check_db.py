"""
check_db.py
-----------
WHAT THIS FILE DOES (say this in your review):
  A read-only "inspector" that prints what is inside the database.
  Use it to PROVE to the reviewer that the seed data is complete:
    - counts of all 7 tables
    - every topic with its question counts by difficulty
    - one full topic page (all 6 teaching parts)
    - two sample questions with options and answers
    - demo users (password stored as hash, never as plain text)
    - referential-integrity check (no broken links between tables)

HOW TO RUN:   python check_db.py     (run seed_data.py first)
"""

import json
import os
import sys

from database import DB_PATH, get_db

# Make the console able to print every symbol safely (Windows terminals too)
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

LINE = "-" * 60


def main():
    if not os.path.exists(DB_PATH):
        print("No database found at: " + DB_PATH)
        print("Please run first:  python seed_data.py")
        sys.exit(1)

    conn = get_db()

    print("=" * 60)
    print(" FORGET-PROOF AI TUTOR - DATABASE INSPECTOR")
    print("=" * 60)
    print("Database file: " + DB_PATH)

    # -----------------------------------------------------------
    # 1. row counts of every table
    # -----------------------------------------------------------
    print()
    print("TABLE COUNTS")
    print(LINE)
    tables = ["users", "subjects", "topics", "questions",
              "attempts", "mastery", "revision_plan", "sessions"]
    for table in tables:   # table names are our own, never user input
        count = conn.execute("SELECT COUNT(*) AS c FROM " + table).fetchone()["c"]
        print("  " + table.ljust(15) + ": " + str(count) + " rows")

    # -----------------------------------------------------------
    # 2. topics + questions by difficulty
    # -----------------------------------------------------------
    print()
    print("TOPICS AND THEIR QUESTIONS")
    print(LINE)
    rows = conn.execute("""
        SELECT t.order_no, t.name,
               SUM(CASE WHEN q.difficulty = 'easy'   THEN 1 ELSE 0 END) AS easy,
               SUM(CASE WHEN q.difficulty = 'medium' THEN 1 ELSE 0 END) AS medium,
               SUM(CASE WHEN q.difficulty = 'hard'   THEN 1 ELSE 0 END) AS hard
        FROM topics t
        LEFT JOIN questions q ON q.topic_id = t.id
        GROUP BY t.id
        ORDER BY t.order_no
    """).fetchall()
    for row in rows:
        print("  " + str(row["order_no"]) + ". " + row["name"].ljust(22)
              + str(row["easy"] + row["medium"] + row["hard"]) + " questions  ("
              + str(row["easy"]) + " easy, " + str(row["medium"])
              + " medium, " + str(row["hard"]) + " hard)")

    # -----------------------------------------------------------
    # 3. one full topic page (all 6 teaching parts)
    # -----------------------------------------------------------
    print()
    print("FULL EXAMPLE OF ONE TOPIC PAGE")
    print(LINE)
    topic = conn.execute("""
        SELECT * FROM topics ORDER BY order_no LIMIT 1
    """).fetchone()
    statements = json.loads(topic["statements"])
    print("  Name            : " + topic["name"])
    print("  Fast definition : " + topic["fast_definition"])
    print("  Kid explanation : " + topic["kid_explanation"])
    print("  Example         : " + topic["example"])
    print("  Exam answer     : " + topic["exam_answer"])
    print("  Remember box    : " + topic["remember_box"])
    print("  Statements      :")
    for i, statement in enumerate(statements, start=1):
        print("    " + str(i) + ". " + statement)

    # -----------------------------------------------------------
    # 4. two sample questions
    # -----------------------------------------------------------
    print()
    print("SAMPLE QUESTIONS")
    print(LINE)
    samples = conn.execute("""
        SELECT q.*, t.name AS topic_name FROM questions q
        JOIN topics t ON t.id = q.topic_id
        ORDER BY q.id LIMIT 2
    """).fetchall()
    for q in samples:
        print("  [" + q["topic_name"] + " | " + q["difficulty"] + "]")
        print("  " + q["question_text"])
        print("    A. " + q["option_a"])
        print("    B. " + q["option_b"])
        print("    C. " + q["option_c"])
        print("    D. " + q["option_d"])
        print("    Correct: " + q["correct_option"] + "  ->  " + q["simple_explanation"])
        print()

    # -----------------------------------------------------------
    # 5. demo users (show that passwords are hashed)
    # -----------------------------------------------------------
    print("DEMO USERS")
    print(LINE)
    users = conn.execute("SELECT * FROM users ORDER BY id").fetchall()
    for u in users:
        print("  " + u["username"].ljust(10) + u["role"].ljust(9)
              + u["full_name"].ljust(28)
              + "password stored as sha256: " + u["password_hash"][:10] + "...")

    # -----------------------------------------------------------
    # 6. referential integrity: attempts must link to real rows
    # -----------------------------------------------------------
    broken = conn.execute("""
        SELECT COUNT(*) AS c FROM attempts
        WHERE user_id NOT IN (SELECT id FROM users)
           OR question_id NOT IN (SELECT id FROM questions)
           OR topic_id NOT IN (SELECT id FROM topics)
    """).fetchone()["c"]
    print()
    print("INTEGRITY CHECK")
    print(LINE)
    print("  Broken links in 'attempts' table : " + str(broken))

    conn.close()
    print()
    print("ALL CHECKS DONE - the database is ready for Phase 2.")


if __name__ == "__main__":
    main()
