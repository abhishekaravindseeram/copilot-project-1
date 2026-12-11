"""
seed_data.py
------------
WHAT THIS FILE DOES (say this in your review):
  Fills the EMPTY database with starting content ("seeding"):
    - 1 subject (DBMS), 8 topics, 48 questions, 3 demo users,
      and mastery rows starting at 0%.
  It VALIDATES the content first (counts, options, answers),
  so wrong data can never enter the database.

HOW TO RUN:    python seed_data.py
RUN IT AGAIN?  Safe - it refuses to double-seed and tells you what to do.
NEEDS:         Nothing installed. Uses only Python built-in modules.
"""

import json
import sys
from datetime import date

from database import DB_PATH, get_db, hash_password, init_db
from seed_content import SUBJECT, TOPICS, QUESTIONS, USERS

# Make the console able to print every symbol safely (Windows terminals too)
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def today_string():
    """Return today's date as 'YYYY-MM-DD' (used for mastery timestamps)."""
    return date.today().isoformat()


# ---------------------------------------------------------------
# VALIDATION: check our content BEFORE it goes into the database
# ---------------------------------------------------------------
def validate_content():
    """Return a list of problems (empty list = everything is fine)."""
    problems = []

    # --- check topics ---
    seen_names = set()
    for topic in TOPICS:
        name = topic.get("name", "(no name)")
        for field in ["fast_definition", "kid_explanation", "example",
                      "exam_answer", "remember_box", "statements"]:
            value = topic.get(field)
            if value is None or (isinstance(value, str) and value.strip() == ""):
                problems.append("Topic '" + name + "' is missing field '" + field + "'")
        statements = topic.get("statements", [])
        if len(statements) != 3:
            problems.append("Topic '" + name + "' must have exactly 3 statements "
                            "(has " + str(len(statements)) + ")")
        if name in seen_names:
            problems.append("Duplicate topic name: '" + name + "'")
        seen_names.add(name)

    # --- check questions ---
    total_questions = 0
    for topic_name, question_list in QUESTIONS.items():
        if topic_name not in seen_names:
            problems.append("Questions exist for unknown topic '" + topic_name + "'")
        for i, q in enumerate(question_list, start=1):
            label = topic_name + " question " + str(i)
            if q.get("difficulty") not in ["easy", "medium", "hard"]:
                problems.append(label + ": bad difficulty '" + str(q.get("difficulty")) + "'")
            for letter in ["A", "B", "C", "D"]:
                if not str(q.get("options", {}).get(letter, "")).strip():
                    problems.append(label + ": missing option " + letter)
            if q.get("correct") not in ["A", "B", "C", "D"]:
                problems.append(label + ": correct answer must be A, B, C or D")
            if not str(q.get("explanation", "")).strip():
                problems.append(label + ": missing simple explanation")
            total_questions += 1

    if total_questions < 40:
        problems.append("Need at least 40 questions, found only " + str(total_questions))

    # --- check users ---
    for user in USERS:
        if user.get("role") not in ["student", "teacher"]:
            problems.append("User '" + user.get("username") + "' has unknown role")
        if not user.get("password") or len(user["password"]) < 6:
            problems.append("User '" + user.get("username") + "' needs a password of 6+ characters")

    return problems


# ---------------------------------------------------------------
# SEEDING: put the content into the database
# ---------------------------------------------------------------
def seed():
    init_db()                       # create the tables if they are missing
    conn = get_db()

    # refuse to seed twice, so we never get duplicate rows
    already = conn.execute("SELECT COUNT(*) AS c FROM questions").fetchone()["c"]
    if already > 0:
        print("This database already has " + str(already) + " questions seeded. Nothing was changed.")
        print("To start fresh: delete the file data/tutor.db and run this script again.")
        conn.close()
        return

    cur = conn.cursor()

    # 1. add the subject
    cur.execute("INSERT INTO subjects (name, description) VALUES (?, ?)",
                (SUBJECT["name"], SUBJECT["description"]))
    subject_id = cur.lastrowid

    # 2. add the topics (the 'statements' list is saved as JSON text)
    topic_ids = {}
    for order, topic in enumerate(TOPICS, start=1):
        cur.execute("""INSERT INTO topics
                       (subject_id, name, fast_definition, kid_explanation,
                        example, exam_answer, remember_box, statements, order_no)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (subject_id, topic["name"], topic["fast_definition"],
                     topic["kid_explanation"], topic["example"],
                     topic["exam_answer"], topic["remember_box"],
                     json.dumps(topic["statements"]), order))
        topic_ids[topic["name"]] = cur.lastrowid

    # 3. add the questions
    question_count = 0
    for topic_name, question_list in QUESTIONS.items():
        for q in question_list:
            cur.execute("""INSERT INTO questions
                           (topic_id, difficulty, question_text,
                            option_a, option_b, option_c, option_d,
                            correct_option, simple_explanation)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (topic_ids[topic_name], q["difficulty"], q["question"],
                         q["options"]["A"], q["options"]["B"],
                         q["options"]["C"], q["options"]["D"],
                         q["correct"], q["explanation"]))
            question_count += 1

    # 4. add users (hash the passwords - never store the real password)
    student_ids = []
    teacher_count = 0
    for user in USERS:
        cur.execute("""INSERT INTO users (username, password_hash, full_name, role)
                       VALUES (?, ?, ?, ?)""",
                    (user["username"], hash_password(user["password"]),
                     user["full_name"], user["role"]))
        if user["role"] == "student":
            student_ids.append(cur.lastrowid)
        else:
            teacher_count += 1

    # 5. create one mastery row per student per topic, starting at 0%
    #    (Knowledge Tracing will update these from Phase 2 onwards)
    topic_id_list = list(topic_ids.values())
    for student_id in student_ids:
        for tid in topic_id_list:
            cur.execute("""INSERT INTO mastery (user_id, topic_id, mastery_percent, last_updated)
                           VALUES (?, ?, 0, ?)""", (student_id, tid, today_string()))

    conn.commit()
    conn.close()

    # summary
    student_count = len(student_ids)
    print()
    print("Seeded successfully:")
    print("  Subject   : " + SUBJECT["name"])
    print("  Topics    : " + str(len(TOPICS)))
    print("  Questions : " + str(question_count))
    print("  Users     : " + str(len(USERS)) + " (" + str(student_count)
          + " students, " + str(teacher_count) + " teacher)")
    print("  Mastery   : " + str(student_count) + " students x " + str(len(topic_id_list))
          + " topics = " + str(student_count * len(topic_id_list)) + " rows at 0%")
    print()
    print("DEMO LOGINS (use these in your review):")
    print("  Student -> username: student1   password: student123")
    print("  Teacher -> username: teacher1   password: teacher123")
    print()
    print("Database file saved at: data/tutor.db")
    print("Next step: run  python check_db.py  to see what is inside.")


# ---------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 55)
    print(" FORGET-PROOF AI TUTOR - SEEDING THE DATABASE")
    print("=" * 55)
    print("Database file :", DB_PATH)

    problems = validate_content()
    if problems:
        print()
        print("CONTENT PROBLEMS FOUND (nothing was saved):")
        for p in problems:
            print("  - " + p)
        sys.exit(1)

    total_questions = sum(len(q_list) for q_list in QUESTIONS.values())
    print("Content check : PASSED  (" + str(len(TOPICS))
          + " topics, " + str(total_questions) + " questions)")

    try:
        seed()
    except Exception as error:
        print()
        print("SORRY - something went wrong while seeding.")
        print("Error: " + str(error))
        print("Tip: delete the file data/tutor.db and run this script again.")
        sys.exit(1)
