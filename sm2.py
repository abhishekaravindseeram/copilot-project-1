"""
sm2.py
------
WHAT THIS FILE DOES (say this in your review):
  This is our SPACED REPETITION scheduler, based on the SM-2 algorithm
  (the algorithm behind the famous Anki flash-card app).

  The idea: revise a topic right BEFORE you forget it.
  Gap between revisions after CORRECT answers: 1 day -> 3 days -> 7 days
  -> 14 days, and after that it keeps growing by the ease factor.
  A WRONG answer resets the gap back to 1 day (revise again tomorrow)
  and resets the success counter.

  Quality score q (SM-2 uses 0..5):
    5 = correct on first try and fast (<= 20s)
    4 = correct on first try
    3 = correct but needed a second try
    1 = wrong  (gap resets)
"""

from datetime import date, timedelta

# The revision gap ladder required by our project (in days)
INTERVAL_LADDER = [1, 3, 7, 14]


def update_sm2(ease_factor, interval_days, repetitions,
               is_correct, time_taken_seconds, attempt_number):
    """One SM-2 step.

    Input : current ease factor, current gap, success counter, and the
            result of the latest quiz on that topic.
    Output: (new_ease_factor, new_interval_days, new_repetitions,
             next_review_date as 'YYYY-MM-DD')
    """
    ef = float(ease_factor or 2.5)          # 2.5 is the SM-2 starting ease
    reps = int(repetitions or 0)

    # 1. map the quiz result to an SM-2 quality score q
    if is_correct and (not attempt_number or attempt_number <= 1) \
            and time_taken_seconds is not None and time_taken_seconds <= 20:
        q = 5
    elif is_correct and (not attempt_number or attempt_number <= 1):
        q = 4
    elif is_correct:
        q = 3
    else:
        q = 1

    # 2. update the state
    if q < 3:
        # Forgot it -> revise again tomorrow, success counter resets.
        # Original SM-2 rule: ease factor is NOT changed on failure.
        reps = 0
        interval = 1.0
    else:
        # SM-2 ease factor update formula
        ef = ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
        ef = max(1.3, round(ef, 2))          # SM-2 minimum ease is 1.3
        reps += 1
        if reps <= len(INTERVAL_LADDER):
            interval = float(INTERVAL_LADDER[reps - 1])   # 1, 3, 7, 14
        else:
            interval = round(float(interval_days or 1) * ef, 1)  # keeps growing

    next_review = date.today() + timedelta(days=int(round(interval)))
    return ef, interval, reps, next_review.isoformat()


def upsert_revision_plan(conn, user_id, topic_id, is_correct,
                         time_taken_seconds, attempt_number):
    """Create or update the revision_plan row for one student + topic.

    Returns (ease_factor, interval_days, repetitions, next_review_date).
    NOTE: does not commit - the caller commits once at the end.
    """
    row = conn.execute(
        "SELECT * FROM revision_plan WHERE user_id = ? AND topic_id = ?",
        (user_id, topic_id)).fetchone()

    if row is None:
        ef, interval, reps = 2.5, 0.0, 0
    else:
        ef = row["ease_factor"]
        interval = row["interval_days"]
        reps = row["repetitions"]

    ef, interval, reps, next_review = update_sm2(
        ef, interval, reps, is_correct, time_taken_seconds, attempt_number)

    today = date.today().isoformat()
    if row is None:
        conn.execute(
            """INSERT INTO revision_plan
               (user_id, topic_id, ease_factor, interval_days, repetitions,
                next_review_date, last_review_date)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, topic_id, ef, interval, reps, next_review, today))
    else:
        conn.execute(
            """UPDATE revision_plan
               SET ease_factor = ?, interval_days = ?, repetitions = ?,
                   next_review_date = ?, last_review_date = ?
               WHERE id = ?""",
            (ef, interval, reps, next_review, today, row["id"]))
    return ef, interval, reps, next_review
