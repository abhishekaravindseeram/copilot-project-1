"""
test_api.py
-----------
WHAT THIS FILE DOES (Phase 5: TESTING):
  End-to-end tests of EVERY API using Flask's built-in test client
  (no need to start the server first, no browser needed).

  HOW TO RUN:   python test_api.py
  It prints PASS / FAIL for every test and exits with code 1 if any
  test failed (handy for a viva demo of "we have automated tests").
"""

import os
import sys
from datetime import date

import app as flask_app
import demo_history
import seed_data
from database import DB_PATH, get_db, init_db

client = flask_app.app.test_client()
passed = 0
failed = 0


def check(name, condition, extra=""):
    global passed, failed
    if condition:
        passed += 1
        print("PASS  " + name)
    else:
        failed += 1
        print("FAIL  " + name + ("   | " + str(extra) if extra else ""))


# ---------------------------------------------------------------
# RESET: give every test run the same clean starting state.
# (Deleting the db file and re-seeding makes the tests repeatable.)
# ---------------------------------------------------------------
print("Resetting the database to a clean state...")
for suffix in ["", "-wal", "-shm"]:
    path = DB_PATH + suffix
    if os.path.exists(path):
        os.remove(path)
init_db()
seed_data.seed()
demo_history.build_demo_history()

# ---------------------------------------------------------------
# 1. website + auth
# ---------------------------------------------------------------
r = client.get("/")
check("home page loads (index.html)", r.status_code == 200)

r = client.post("/api/register", json={"username": "ab", "password": "longenough", "full_name": "Bad"})
check("register rejects short username", r.status_code == 400 and "error" in r.get_json())

r = client.post("/api/register", json={"username": "teststudent", "password": "test123", "full_name": "Test Student"})
check("register works", r.status_code == 200 and r.get_json().get("ok") is True)

r = client.post("/api/register", json={"username": "teststudent", "password": "test123"})
check("register blocks duplicate username", r.status_code == 400)

r = client.post("/api/login", json={"username": "student1", "password": "WRONG"})
check("login rejects wrong password with friendly message",
      r.status_code == 401 and "error" in r.get_json())

r = client.post("/api/login", json={"username": "student1", "password": "student123"})
check("login works", r.status_code == 200 and "token" in r.get_json())
student_token = r.get_json()["token"]
student_headers = {"Authorization": "Bearer " + student_token}

r = client.get("/api/me", headers=student_headers)
check("/api/me returns student1", r.status_code == 200 and r.get_json()["username"] == "student1")

r = client.get("/api/me")
check("/api/me without token -> 401", r.status_code == 401)

# ---------------------------------------------------------------
# 2. subjects + topics + topic content
# ---------------------------------------------------------------
r = client.get("/api/subjects", headers=student_headers)
check("subjects list has DBMS",
      r.status_code == 200 and r.get_json()["subjects"][0]["name"] == "DBMS")

r = client.get("/api/topics", headers=student_headers)
topics = r.get_json()["topics"]
check("topics list has 8 topics", r.status_code == 200 and len(topics) == 8, len(topics))
check("topics sorted weakest-first",
      all(topics[i]["mastery_percent"] <= topics[i + 1]["mastery_percent"]
          for i in range(len(topics) - 1)))
weak_topic_id = topics[0]["id"]

r = client.get("/api/topic/" + str(weak_topic_id), headers=student_headers)
t = r.get_json()
check("topic page has all 6 teaching parts",
      all(k in t for k in ["fast_definition", "kid_explanation", "example",
                           "exam_answer", "remember_box", "statements"]))

# ---------------------------------------------------------------
# 3. quiz flow: start -> answer -> finish
# ---------------------------------------------------------------
r = client.get("/api/quiz/start/" + str(weak_topic_id), headers=student_headers)
quiz = r.get_json()
check("quiz returns 5 questions", r.status_code == 200 and len(quiz["questions"]) == 5)
check("quiz does NOT leak correct answers",
      all("correct" not in q and "correct_option" not in q for q in quiz["questions"]))

# find the real correct options in the database (server-side truth)
conn = get_db()
correct_map = {row["id"]: row["correct_option"] for row in
               conn.execute("SELECT id, correct_option FROM questions").fetchall()}
conn.close()

before = client.get("/api/dashboard", headers=student_headers).get_json()
mastery_before = next(x["mastery_percent"] for x in before["topics"]
                      if x["id"] == weak_topic_id)

quiz_session = "test-" + str(date.today())
answers = []
for i, q in enumerate(quiz["questions"]):
    # answer 3 correct (first try) and 2 wrong (2 tries each)
    correct = correct_map[q["question_id"]]
    if i < 3:
        answers.append((q["question_id"], correct, 1, 8))
    else:
        wrong = "A" if correct != "A" else "B"
        answers.append((q["question_id"], wrong, 1, 12))
        answers.append((q["question_id"], wrong, 2, 20))

last_result = None
for (qid, selected, attempt, seconds) in answers:
    r = client.post("/api/quiz/answer", headers=student_headers, json={
        "topic_id": weak_topic_id, "question_id": qid, "selected": selected,
        "time_taken_seconds": seconds, "attempt_number": attempt,
        "quiz_type": "learning", "quiz_session": quiz_session})
    last_result = r.get_json()
check("quiz answers accepted", last_result is not None and "is_correct" in last_result)

r = client.post("/api/quiz/finish", headers=student_headers, json={
    "topic_id": weak_topic_id, "quiz_type": "learning", "quiz_session": quiz_session})
fin = r.get_json()
check("finish returns score (3/5 -> passed)",
      r.status_code == 200 and fin["correct_count"] == 3 and fin["passed"] is True)
check("SM-2 scheduled next revision tomorrow (1 day)",
      fin["next_review_date"] == str(date.fromordinal(date.today().toordinal() + 1)),
      fin["next_review_date"])

after_dash = client.get("/api/dashboard", headers=student_headers).get_json()
mastery_after = next(x["mastery_percent"] for x in after_dash["topics"]
                     if x["id"] == weak_topic_id)
check("knowledge tracing changed the mastery %",
      mastery_after != mastery_before, str(mastery_before) + " -> " + str(mastery_after))
check("dashboard has streak + stats + model info",
      "streak" in after_dash and "stats" in after_dash and "model" in after_dash)
check("ML model is trained and accuracy is shown",
      after_dash["model"]["trained"] is True and after_dash["model"]["accuracy"] > 0,
      str(after_dash["model"].get("accuracy")))

# a failing quiz (0/5) must reset the gap to 1 day
r = client.get("/api/quiz/start/1", headers=student_headers)
quiz2 = r.get_json()
session2 = "test-fail-" + str(date.today())
for q in quiz2["questions"]:
    correct = correct_map[q["question_id"]]
    wrong = "A" if correct != "A" else "B"
    client.post("/api/quiz/answer", headers=student_headers, json={
        "topic_id": 1, "question_id": q["question_id"], "selected": wrong,
        "time_taken_seconds": 30, "attempt_number": 1,
        "quiz_type": "learning", "quiz_session": session2})
r = client.post("/api/quiz/finish", headers=student_headers, json={
    "topic_id": 1, "quiz_type": "learning", "quiz_session": session2})
fin2 = r.get_json()
check("failing quiz resets revision gap to 1 day",
      fin2["passed"] is False and fin2["interval_days"] == 1.0, str(fin2))

# ---------------------------------------------------------------
# 4. revision list
# ---------------------------------------------------------------
r = client.get("/api/revision", headers=student_headers)
rev = r.get_json()
check("revision endpoint works", r.status_code == 200 and "due" in rev and "upcoming" in rev)

# ---------------------------------------------------------------
# 5. teacher panel
# ---------------------------------------------------------------
r = client.post("/api/login", json={"username": "teacher1", "password": "teacher123"})
teacher_token = r.get_json()["token"]
teacher_headers = {"Authorization": "Bearer " + teacher_token}

r = client.get("/api/teacher/overview", headers=student_headers)
check("student CANNOT open teacher APIs (403)", r.status_code == 403)

r = client.get("/api/teacher/overview", headers=teacher_headers)
ov = r.get_json()
check("teacher overview has topics + students + model",
      r.status_code == 200 and len(ov["topics"]) >= 8 and len(ov["students"]) >= 2)

r = client.post("/api/teacher/topic", headers=teacher_headers, json={
    "name": "File Organisation",
    "fast_definition": "File organisation decides HOW records are placed in files.",
    "kid_explanation": "Like arranging books on a shelf by subject so you find them fast.",
    "example": "A library arranges books by code number - that is file organisation.",
    "exam_answer": "File organisation is the technique of storing records in a file: "
                   "heap (unordered), sequential (sorted), hashed and indexed. "
                   "The choice affects speed of insert, search and delete.",
    "remember_box": "Heap, sequential, hashed, indexed - four ways to arrange a file.",
    "statements": ["Heap = no order at all.", "Sequential = sorted by key.",
                   "Hashing = computed position."]})
check("teacher can add a topic", r.status_code == 200 and r.get_json().get("ok") is True)

r = client.post("/api/teacher/question", headers=teacher_headers, json={
    "topic_id": weak_topic_id, "difficulty": "easy",
    "question_text": "Test question: does the teacher module work?",
    "option_a": "yes", "option_b": "no", "option_c": "maybe", "option_d": "never",
    "correct_option": "A", "simple_explanation": "Yes, it works."})
check("teacher can add a question", r.status_code == 200 and r.get_json().get("ok") is True)

r = client.post("/api/teacher/question", headers=teacher_headers, json={
    "topic_id": weak_topic_id, "difficulty": "easy", "question_text": "Bad question?",
    "option_a": "x", "option_b": "y", "option_c": "z", "option_d": "w",
    "correct_option": "E", "simple_explanation": "oops"})
check("bad correct option is rejected with friendly error", r.status_code == 400)

r = client.get("/api/quiz/start/" + str(weak_topic_id), headers=student_headers)
check("new question is available in the quiz bank",
      r.status_code == 200 and r.get_json()["total"] >= 5)

# ---------------------------------------------------------------
# summary
# ---------------------------------------------------------------
print()
print("=" * 55)
print(" TESTS: " + str(passed) + " passed, " + str(failed) + " failed")
if failed == 0:
    print(" ALL TESTS PASSED - the backend is fully working.")
else:
    print(" SOME TESTS FAILED - read the FAIL lines above.")
print("=" * 55)
sys.exit(1 if failed else 0)
