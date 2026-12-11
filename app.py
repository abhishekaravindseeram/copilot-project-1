"""
app.py
------
WHAT THIS FILE DOES (say this in your review):
  This is the Flask SERVER. It does two jobs:
    1. Serves the website pages (HTML/CSS/JS from the frontend/ folder).
    2. Offers JSON APIs that the pages call with JavaScript fetch():
       - /api/register, /api/login, /api/logout, /api/me   -> student login module
       - /api/subjects, /api/topics, /api/topic/<id>       -> tutor module content
       - /api/quiz/start, /api/quiz/answer, /api/quiz/finish -> quiz + attempt recording
       - /api/dashboard, /api/revision                     -> weak-topic-first + revisions
       - /api/teacher/overview, /api/teacher/topic,
         /api/teacher/question                             -> teacher/admin module
  Every API returns JSON. Errors ALWAYS come back as a friendly message.

HOW TO RUN:  python app.py   ->   open http://127.0.0.1:5000
"""

import os
import random
import secrets
from datetime import date, datetime, timedelta

from flask import Flask, jsonify, request, send_from_directory

import ml_engine
from database import get_db, hash_password
from knowledge_tracing import apply_attempt_to_mastery, strength_label, today_string
from sm2 import upsert_revision_plan

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")


def ensure_seeded():
    """On first start (empty/missing DB) create tables + seed content so a
    fresh deploy works with no manual setup. seed() refuses to double-seed."""
    try:
        from database import init_db
        init_db()
        conn = get_db()
        count = conn.execute("SELECT COUNT(*) AS c FROM questions").fetchone()["c"]
        conn.close()
        if count == 0:
            import seed_data
            seed_data.seed()
        # Demo history is idempotent (skips if already present), so a
        # fresh Neon database gets the ready-made demo dashboard too.
        import demo_history
        demo_history.build_demo_history()
    except Exception as e:  # never block startup on seeding
        print("Auto-seed warning:", e)


ensure_seeded()


def ensure_model():
    """Train the ML model on first boot if model.pkl is absent
    (binary files are not in the GitHub repo). Never block startup."""
    try:
        if ml_engine.load_model() is None:
            ml_engine.train_model()
    except BaseException as e:
        print("Auto-train warning:", e)


ensure_model()


@app.route("/healthz")
def healthz():
    return jsonify({"ok": True, "app": "forget-proof-ai-tutor"})


# ---------------------------------------------------------------
# SMALL HELPERS: friendly errors + login check
# ---------------------------------------------------------------
class ApiError(Exception):
    """A mistake we expected (bad password, missing topic...)."""
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def safe_api(fn):
    """Decorator: if any API crashes, return a friendly JSON message
    instead of an ugly error page."""
    import functools
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ApiError as e:
            return jsonify({"error": e.message}), e.status
        except Exception as e:                       # unexpected problem
            return jsonify({"error": "Something went wrong on the server: "
                            + str(e)}), 500
    return wrapper


def get_body():
    """Read the JSON body the page sent. Never crashes on bad JSON."""
    data = request.get_json(silent=True)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ApiError("Please send the data in JSON format.")
    return data


def get_current_user():
    """Find the logged-in user from the token in the Authorization header."""
    auth = request.headers.get("Authorization", "")
    token = auth.replace("Bearer ", "").strip()
    if not token:
        raise ApiError("You are not logged in. Please log in first.", 401)
    conn = get_db()
    row = conn.execute(
        """SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id
           WHERE s.token = ?""", (token,)).fetchone()
    conn.close()
    if row is None:
        raise ApiError("Your session has expired. Please log in again.", 401)
    return row


def require_teacher():
    """Same as get_current_user but the user must be a teacher."""
    user = get_current_user()
    if user["role"] != "teacher":
        raise ApiError("Only the teacher/admin can open this page.", 403)
    return user


def now_string():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------
# WEBSITE PAGES (the HTML files in frontend/)
# ---------------------------------------------------------------
@app.route("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.errorhandler(404)
def page_not_found(e):
    if request.path.startswith("/api/"):
        return jsonify({"error": "API route not found."}), 404
    return e


# ---------------------------------------------------------------
# AUTH APIs
# ---------------------------------------------------------------
@app.route("/api/register", methods=["POST"])
@safe_api
def api_register():
    data = get_body()
    username = str(data.get("username", "")).strip().lower()
    password = str(data.get("password", ""))
    full_name = str(data.get("full_name", "")).strip() or username

    if len(username) < 3:
        raise ApiError("Username needs at least 3 letters.")
    if len(password) < 6:
        raise ApiError("Password needs at least 6 letters.")

    conn = get_db()
    exists = conn.execute("SELECT id FROM users WHERE username = ?",
                          (username,)).fetchone()
    if exists:
        conn.close()
        raise ApiError("That username is already taken. Please choose another.")

    cur = conn.cursor()
    cur.execute(
        """INSERT INTO users (username, password_hash, full_name, role)
           VALUES (?, ?, ?, 'student')""",
        (username, hash_password(password), full_name))
    student_id = cur.lastrowid

    # give the new student a mastery row (0%) for every topic
    for topic in conn.execute("SELECT id FROM topics").fetchall():
        cur.execute(
            """INSERT INTO mastery (user_id, topic_id, mastery_percent, last_updated)
               VALUES (?, ?, 0, ?)""", (student_id, topic["id"], today_string()))
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "message": "Account created. Please log in."})


@app.route("/api/login", methods=["POST"])
@safe_api
def api_login():
    data = get_body()
    username = str(data.get("username", "")).strip().lower()
    password = str(data.get("password", ""))

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username = ?",
                        (username,)).fetchone()
    if user is None or user["password_hash"] != hash_password(password):
        conn.close()
        raise ApiError("Wrong username or password. Please try again.", 401)

    token = secrets.token_hex(16)              # random 32-character key
    conn.execute("INSERT INTO sessions (token, user_id) VALUES (?, ?)",
                 (token, user["id"]))
    conn.commit()
    conn.close()
    return jsonify({"token": token, "role": user["role"],
                    "full_name": user["full_name"], "username": user["username"]})


@app.route("/api/logout", methods=["POST"])
@safe_api
def api_logout():
    auth = request.headers.get("Authorization", "")
    token = auth.replace("Bearer ", "").strip()
    if token:
        conn = get_db()
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        conn.commit()
        conn.close()
    return jsonify({"ok": True, "message": "Logged out."})


@app.route("/api/me")
@safe_api
def api_me():
    user = get_current_user()
    return jsonify({"username": user["username"], "full_name": user["full_name"],
                    "role": user["role"], "streak_count": user["streak_count"]})


# ---------------------------------------------------------------
# TUTOR APIs: subjects, topics, topic page content
# ---------------------------------------------------------------
@app.route("/api/subjects")
@safe_api
def api_subjects():
    conn = get_db()
    rows = conn.execute("""
        SELECT s.id, s.name, s.description,
               (SELECT COUNT(*) FROM topics t WHERE t.subject_id = s.id) AS topic_count
        FROM subjects s ORDER BY s.id""").fetchall()
    conn.close()
    return jsonify({"subjects": [dict(r) for r in rows]})


def get_topics_for_user(conn, user, subject_id):
    """Shared helper: all topics of a subject with mastery + revision info."""
    rows = conn.execute("""
        SELECT t.id, t.name, t.order_no, m.mastery_percent, r.next_review_date
        FROM topics t
        LEFT JOIN mastery m ON m.topic_id = t.id AND m.user_id = ?
        LEFT JOIN revision_plan r ON r.topic_id = t.id AND r.user_id = ?
        WHERE t.subject_id = ?
        ORDER BY t.order_no""", (user["id"], user["id"], subject_id)).fetchall()

    today = date.today().isoformat()
    topics = []
    for r in rows:
        mastery = round(float(r["mastery_percent"] or 0), 1)
        topics.append({
            "id": r["id"],
            "name": r["name"],
            "order_no": r["order_no"],
            "mastery_percent": mastery,
            "strength": strength_label(mastery),
            "next_review_date": r["next_review_date"],
            "due_today": bool(r["next_review_date"] and r["next_review_date"] <= today),
            "forget_risk": forget_risk_for(conn, user["id"], r["id"], mastery),
        })
    return topics


def build_topic_features(conn, user_id, topic_id, mastery):
    """Build the 6 ML input features for a topic (see ml_engine.py)."""
    row = conn.execute("""
        SELECT MAX(created_at) AS last_time,
               AVG(CASE WHEN is_correct = 1 THEN 1.0 ELSE 0.0 END) AS acc,
               AVG(time_taken_seconds) AS avg_time
        FROM attempts WHERE user_id = ? AND topic_id = ?
        """, (user_id, topic_id)).fetchone()

    if row["last_time"] is None:
        days, acc, avg_time = 30.0, 0.0, 20.0    # never attempted: assume worst case
    else:
        last_date = datetime.strptime(row["last_time"][:10], "%Y-%m-%d").date()
        days = float(max(0, min((date.today() - last_date).days, 30)))
        acc = round(float(row["acc"] or 0), 3)
        avg_time = round(float(row["avg_time"] or 20), 1)

    return {"mastery_before": float(mastery),
            "days_since_last_attempt": days,
            "past_topic_accuracy": acc,
            "time_taken_seconds": avg_time,
            "attempt_number": 1,
            "difficulty": 2}


def forget_risk_for(conn, user_id, topic_id, mastery):
    """Chance (0-100%) that the student will answer WRONG next time.
    Uses the trained ML model; if the model is missing we fall back to
    a simple rule (100 - mastery)."""
    features = build_topic_features(conn, user_id, topic_id, mastery)
    p = ml_engine.predict_correct_probability(features)
    if p is None:
        risk = max(0.0, 100.0 - float(mastery))
    else:
        risk = (1.0 - p) * 100.0
    return round(max(0.0, min(100.0, risk)), 1)


@app.route("/api/topics")
@safe_api
def api_topics():
    user = get_current_user()
    subject_id = request.args.get("subject_id") or 1     # DBMS is subject 1
    conn = get_db()
    topics = get_topics_for_user(conn, user, subject_id)
    conn.close()
    # WEAK-TOPIC FIRST: weakest topic comes first in the list
    topics.sort(key=lambda t: (t["mastery_percent"], t["order_no"]))
    return jsonify({"topics": topics, "model": ml_engine.model_status()})


@app.route("/api/topic/<int:topic_id>")
@safe_api
def api_topic_detail(topic_id):
    user = get_current_user()
    conn = get_db()
    t = conn.execute("SELECT * FROM topics WHERE id = ?", (topic_id,)).fetchone()
    if t is None:
        conn.close()
        raise ApiError("Topic not found.", 404)
    m = conn.execute("SELECT mastery_percent FROM mastery WHERE user_id = ? AND topic_id = ?",
                     (user["id"], topic_id)).fetchone()
    q_count = conn.execute("SELECT COUNT(*) AS c FROM questions WHERE topic_id = ?",
                           (topic_id,)).fetchone()["c"]
    conn.close()
    import json as json_lib
    mastery = round(float(m["mastery_percent"] if m else 0), 1)
    return jsonify({
        "id": t["id"], "name": t["name"],
        "fast_definition": t["fast_definition"],
        "kid_explanation": t["kid_explanation"],
        "example": t["example"],
        "exam_answer": t["exam_answer"],
        "remember_box": t["remember_box"],
        "statements": json_lib.loads(t["statements"]),
        "question_count": q_count,
        "mastery_percent": mastery,
        "strength": strength_label(mastery),
    })


# ---------------------------------------------------------------
# QUIZ APIs
# ---------------------------------------------------------------
@app.route("/api/quiz/start/<int:topic_id>")
@safe_api
def api_quiz_start(topic_id):
    user = get_current_user()
    conn = get_db()
    topic = conn.execute("SELECT * FROM topics WHERE id = ?",
                         (topic_id,)).fetchone()
    if topic is None:
        conn.close()
        raise ApiError("Topic not found.", 404)

    rows = conn.execute(
        "SELECT * FROM questions WHERE topic_id = ? ORDER BY RANDOM()",
        (topic_id,)).fetchall()
    conn.close()

    if len(rows) == 0:
        raise ApiError("This topic has no questions yet. "
                       "Ask the teacher to add some.")

    # pick 5 questions: 2 easy + 2 medium + 1 hard (fill up if some are missing)
    by_diff = {"easy": [], "medium": [], "hard": []}
    for r in rows:
        by_diff[r["difficulty"]].append(r)
    picked = by_diff["easy"][:2] + by_diff["medium"][:2] + by_diff["hard"][:1]
    if len(picked) < 5:
        chosen_ids = {p["id"] for p in picked}
        for r in rows:
            if r["id"] not in chosen_ids and len(picked) < 5:
                picked.append(r)
                chosen_ids.add(r["id"])

    questions = []
    for q in picked:
        options = [("A", q["option_a"]), ("B", q["option_b"]),
                   ("C", q["option_c"]), ("D", q["option_d"])]
        random.shuffle(options)   # shuffle so the answer position changes
        questions.append({
            "question_id": q["id"],
            "difficulty": q["difficulty"],
            "question_text": q["question_text"],
            "options": [{"letter": letter, "text": text} for letter, text in options],
        })

    m = get_db()
    mastery_row = m.execute(
        "SELECT mastery_percent FROM mastery WHERE user_id = ? AND topic_id = ?",
        (user["id"], topic_id)).fetchone()
    m.close()
    mastery = round(float(mastery_row["mastery_percent"] if mastery_row else 0), 1)

    return jsonify({"topic_id": topic_id, "topic_name": topic["name"],
                    "total": len(questions), "questions": questions,
                    "mastery_percent": mastery, "strength": strength_label(mastery)})


@app.route("/api/quiz/answer", methods=["POST"])
@safe_api
def api_quiz_answer():
    """Record ONE answer attempt and update mastery (knowledge tracing).
    The correct answer is always checked on the SERVER - never trusted from the page."""
    user = get_current_user()
    data = get_body()
    topic_id = data.get("topic_id")
    question_id = data.get("question_id")
    selected = str(data.get("selected", "")).strip().upper()
    time_taken = float(data.get("time_taken_seconds") or 0)
    attempt_number = int(data.get("attempt_number") or 1)
    quiz_session = str(data.get("quiz_session") or "")
    quiz_type = data.get("quiz_type") if data.get("quiz_type") in ("learning", "revision") else "learning"

    if not topic_id or not question_id:
        raise ApiError("Missing topic or question.")
    if not quiz_session:
        raise ApiError("Missing quiz session.")
    attempt_number = max(1, min(2, attempt_number))       # we allow 2 tries
    time_taken = max(0.0, min(600.0, time_taken))

    conn = get_db()
    q = conn.execute("SELECT * FROM questions WHERE id = ? AND topic_id = ?",
                     (question_id, topic_id)).fetchone()
    if q is None:
        conn.close()
        raise ApiError("That question does not belong to this topic.", 400)

    is_correct = 1 if selected == q["correct_option"] else 0
    old_m, new_m = apply_attempt_to_mastery(conn, user["id"], topic_id,
                                            is_correct, time_taken, attempt_number)
    conn.execute(
        """INSERT INTO attempts (user_id, question_id, topic_id, is_correct,
                                 time_taken_seconds, attempt_number, quiz_type,
                                 quiz_session, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user["id"], question_id, topic_id, is_correct, round(time_taken, 1),
         attempt_number, quiz_type, quiz_session, now_string()))
    conn.commit()
    conn.close()

    result = {"is_correct": bool(is_correct),
              "correct_option": q["correct_option"],
              "simple_explanation": q["simple_explanation"],
              "mastery_percent": new_m}
    if not is_correct and attempt_number >= 2:
        # second try also failed: show the correct answer text as well
        correct_text = {"A": q["option_a"], "B": q["option_b"],
                        "C": q["option_c"], "D": q["option_d"]}[q["correct_option"]]
        result["correct_text"] = correct_text
    return jsonify(result)


@app.route("/api/quiz/finish", methods=["POST"])
@safe_api
def api_quiz_finish():
    """Called after the last question. Does the SM-2 update (one per topic),
    updates the streak, and returns the summary."""
    user = get_current_user()
    data = get_body()
    topic_id = data.get("topic_id")
    quiz_session = str(data.get("quiz_session") or "")
    quiz_type = data.get("quiz_type") if data.get("quiz_type") in ("learning", "revision") else "learning"
    if not topic_id or not quiz_session:
        raise ApiError("Missing quiz session.")

    conn = get_db()
    rows = conn.execute(
        """SELECT * FROM attempts WHERE quiz_session = ? AND user_id = ?
           ORDER BY id""", (quiz_session, user["id"])).fetchall()
    if not rows:
        conn.close()
        raise ApiError("No answers found for this quiz. Please answer at least one question.")

    # latest attempt per question decides if the question counts as correct
    latest = {}
    first_time = {}
    for r in rows:
        latest[r["question_id"]] = r
        if r["question_id"] not in first_time:
            first_time[r["question_id"]] = r["time_taken_seconds"]

    total = len(latest)
    correct_q = sum(1 for r in latest.values() if r["is_correct"] == 1)
    avg_first_time = sum(first_time.values()) / len(first_time)
    passed = (correct_q / total) >= 0.6          # 3 of 5 or better

    # ONE SM-2 update per topic per quiz
    ef, interval, reps, next_review = upsert_revision_plan(
        conn, user["id"], topic_id, passed, avg_first_time,
        1 if passed else 2)

    # streak: +1 if yesterday was active, reset to 1 after a gap
    u = conn.execute("SELECT streak_count, last_active_date FROM users WHERE id = ?",
                     (user["id"],)).fetchone()
    streak = u["streak_count"] or 0
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    if u["last_active_date"] == today_string():
        pass                                      # already counted today
    elif u["last_active_date"] == yesterday:
        streak += 1
    else:
        streak = 1
    conn.execute("UPDATE users SET streak_count = ?, last_active_date = ? WHERE id = ?",
                 (streak, today_string(), user["id"]))

    m = conn.execute("SELECT mastery_percent FROM mastery WHERE user_id = ? AND topic_id = ?",
                     (user["id"], topic_id)).fetchone()
    conn.commit()
    conn.close()

    mastery_after = round(float(m["mastery_percent"] if m else 0), 1)
    if correct_q == total:
        message = "Perfect score! The next revision is scheduled further away."
    elif passed:
        message = "Good job! You remembered most of it. Next revision is set."
    else:
        message = "You forgot some of it. We will revise this topic again TOMORROW."

    return jsonify({"correct_count": correct_q, "total": total,
                    "passed": passed,
                    "mastery_percent": mastery_after,
                    "strength": strength_label(mastery_after),
                    "next_review_date": next_review,
                    "interval_days": interval,
                    "ease_factor": ef,
                    "streak_count": streak,
                    "message": message})


# ---------------------------------------------------------------
# DASHBOARD + REVISION APIs (weak-topic first)
# ---------------------------------------------------------------
@app.route("/api/dashboard")
@safe_api
def api_dashboard():
    user = get_current_user()
    conn = get_db()
    topics = get_topics_for_user(conn, user, 1)

    stats_row = conn.execute(
        """SELECT COUNT(*) AS total,
                  SUM(is_correct) AS correct
           FROM attempts WHERE user_id = ?""", (user["id"],)).fetchone()
    total_attempts = stats_row["total"] or 0
    overall_accuracy = round(100.0 * (stats_row["correct"] or 0) / total_attempts, 1) \
        if total_attempts else 0.0

    counts = {"strong": 0, "medium": 0, "weak": 0}
    for t in topics:
        counts[t["strength"]] += 1

    due = [t for t in topics if t["due_today"]]
    # next lesson = the weakest topic (if tie, the first in chapter order)
    ordered = sorted(topics, key=lambda t: (t["mastery_percent"], t["order_no"]))
    next_lesson = ordered[0] if ordered else None

    u = conn.execute("SELECT streak_count FROM users WHERE id = ?",
                     (user["id"],)).fetchone()

    # WEAK-TOPIC FIRST: the topic grid also starts with the weakest topic
    topics.sort(key=lambda t: (t["mastery_percent"], t["order_no"]))
    conn.close()

    return jsonify({
        "user": {"username": user["username"], "full_name": user["full_name"]},
        "streak": u["streak_count"] or 0,
        "topics": topics,
        "due_today": due,
        "revisions_due": len(due),
        "next_lesson": next_lesson,
        "stats": {"total_attempts": total_attempts,
                  "overall_accuracy": overall_accuracy,
                  "strong": counts["strong"], "medium": counts["medium"],
                  "weak": counts["weak"]},
        "model": ml_engine.model_status(),
    })


@app.route("/api/revision")
@safe_api
def api_revision():
    user = get_current_user()
    conn = get_db()
    topics = get_topics_for_user(conn, user, 1)
    conn.close()

    today = date.today().isoformat()
    due = [t for t in topics if t["due_today"]]
    # most urgent first: highest ML forget risk
    due.sort(key=lambda t: -t["forget_risk"])
    upcoming = sorted([t for t in topics if not t["due_today"] and t["next_review_date"]],
                      key=lambda t: t["next_review_date"])[:3]
    return jsonify({"due": due, "upcoming": upcoming, "today": today})


# ---------------------------------------------------------------
# TEACHER / ADMIN APIs
# ---------------------------------------------------------------
@app.route("/api/teacher/overview")
@safe_api
def api_teacher_overview():
    user = require_teacher()
    conn = get_db()

    students = conn.execute(
        "SELECT id, username, full_name FROM users WHERE role = 'student' ORDER BY id").fetchall()
    topics = conn.execute("SELECT id, name FROM topics ORDER BY order_no").fetchall()

    # attempts per (student, topic)
    attempt_rows = conn.execute(
        """SELECT DISTINCT user_id, topic_id FROM attempts""").fetchall()
    attempted = {(r["user_id"], r["topic_id"]) for r in attempt_rows}

    mastery_rows = conn.execute("SELECT user_id, topic_id, mastery_percent FROM mastery").fetchall()
    mastery_map = {(r["user_id"], r["topic_id"]): float(r["mastery_percent"] or 0)
                   for r in mastery_rows}

    # per-topic class summary
    topic_summary = []
    for t in topics:
        values = [mastery_map[(s["id"], t["id"])] for s in students
                  if (s["id"], t["id"]) in attempted]
        weak = sum(1 for v in values if v < 40)
        medium = sum(1 for v in values if 40 <= v < 70)
        strong = sum(1 for v in values if v >= 70)
        avg = round(sum(values) / len(values), 1) if values else None
        topic_summary.append({"id": t["id"], "name": t["name"],
                              "attempted": len(values),
                              "avg_mastery": avg,
                              "weak": weak, "medium": medium, "strong": strong})

    # per-student summary
    student_summary = []
    for s in students:
        values = [mastery_map[(s["id"], t["id"])] for t in topics
                  if (s["id"], t["id"]) in attempted]
        weak = sum(1 for v in values if v < 40)
        strong = sum(1 for v in values if v >= 70)
        avg = round(sum(values) / len(values), 1) if values else None
        total_attempts = conn.execute("SELECT COUNT(*) AS c FROM attempts WHERE user_id = ?",
                                      (s["id"],)).fetchone()["c"]
        student_summary.append({"username": s["username"], "full_name": s["full_name"],
                                "attempted": len(values), "avg_mastery": avg,
                                "weak": weak, "strong": strong,
                                "total_attempts": total_attempts})

    conn.close()
    return jsonify({"teacher": user["full_name"],
                    "topics": topic_summary,
                    "students": student_summary,
                    "model": ml_engine.model_status()})


@app.route("/api/teacher/topic", methods=["POST"])
@safe_api
def api_teacher_add_topic():
    require_teacher()
    data = get_body()
    name = str(data.get("name", "")).strip()
    fields = ["fast_definition", "kid_explanation", "example",
              "exam_answer", "remember_box"]
    if len(name) < 2:
        raise ApiError("Topic name is too short.")
    for f in fields:
        if not str(data.get(f, "")).strip():
            raise ApiError("Missing field: " + f)
    statements = data.get("statements", [])
    if not isinstance(statements, list) or len(statements) != 3 \
            or any(not str(s).strip() for s in statements):
        raise ApiError("Please give exactly 3 statements to remember.")

    conn = get_db()
    exists = conn.execute("SELECT id FROM topics WHERE name = ?", (name,)).fetchone()
    if exists:
        conn.close()
        raise ApiError("A topic with that name already exists.")
    next_order = conn.execute(
        "SELECT COALESCE(MAX(order_no), 0) + 1 AS n FROM topics").fetchone()["n"]
    import json as json_lib
    conn.execute(
        """INSERT INTO topics (subject_id, name, fast_definition, kid_explanation,
                               example, exam_answer, remember_box, statements, order_no)
           VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (name, data["fast_definition"], data["kid_explanation"], data["example"],
         data["exam_answer"], data["remember_box"],
         json_lib.dumps([str(s).strip() for s in statements]), next_order))

    # every existing student gets a mastery row (0%) for the new topic
    new_topic_id = conn.execute("SELECT id FROM topics WHERE name = ?", (name,)).fetchone()["id"]
    for s in conn.execute("SELECT id FROM users WHERE role = 'student'").fetchall():
        conn.execute("""INSERT INTO mastery (user_id, topic_id, mastery_percent, last_updated)
                        VALUES (?, ?, 0, ?)""", (s["id"], new_topic_id, today_string()))
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "message": "Topic '" + name + "' added."})


@app.route("/api/teacher/question", methods=["POST"])
@safe_api
def api_teacher_add_question():
    require_teacher()
    data = get_body()
    topic_id = data.get("topic_id")
    difficulty = data.get("difficulty")
    question_text = str(data.get("question_text", "")).strip()
    options = {k: str(data.get("option_" + k.lower(), "")).strip() for k in "ABCD"}
    correct = str(data.get("correct_option", "")).strip().upper()
    explanation = str(data.get("simple_explanation", "")).strip()

    if not topic_id:
        raise ApiError("Please choose a topic.")
    if difficulty not in ("easy", "medium", "hard"):
        raise ApiError("Difficulty must be easy, medium or hard.")
    if len(question_text) < 5:
        raise ApiError("The question text is too short.")
    for k in "ABCD":
        if not options[k]:
            raise ApiError("Missing option " + k + ".")
    if correct not in ("A", "B", "C", "D"):
        raise ApiError("Correct answer must be A, B, C or D.")
    if not explanation:
        raise ApiError("Please write a simple explanation.")

    conn = get_db()
    topic = conn.execute("SELECT id FROM topics WHERE id = ?", (topic_id,)).fetchone()
    if topic is None:
        conn.close()
        raise ApiError("That topic does not exist.")
    conn.execute(
        """INSERT INTO questions (topic_id, difficulty, question_text,
                                  option_a, option_b, option_c, option_d,
                                  correct_option, simple_explanation)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (topic_id, difficulty, question_text,
         options["A"], options["B"], options["C"], options["D"],
         correct, explanation))
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "message": "Question added."})


# ---------------------------------------------------------------
# START THE SERVER
# ---------------------------------------------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG") == "1"
    print("=" * 55)
    print(" Forget-Proof AI Tutor is running!")
    print(" Open:  http://127.0.0.1:" + str(port))
    print(" Demo login: student1 / student123   (teacher: teacher1 / teacher123)")
    print(" Press CTRL+C to stop.")
    print("=" * 55)
    app.run(host="0.0.0.0", port=port, debug=debug)
