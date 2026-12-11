"""
knowledge_tracing.py
--------------------
WHAT THIS FILE DOES (say this in your review):
  This is our KNOWLEDGE TRACING module. After every single answer it
  updates the mastery % of that topic for that student.

  The update rule (simple, explainable, no black box):
    - correct answer -> mastery moves towards 100:
        mastery = mastery + (100 - mastery) * gain
        gain = 0.30 normally, +0.05 extra if answered fast (<= 20s,
        student is confident), -0.15 if the student needed a second try.
    - wrong answer   -> mastery drops to 60% of its value (forgetting).

  This is an "exponential moving average" update - the same idea used
  inside Bayesian Knowledge Tracing, kept simple for this project.
"""

from datetime import date


def today_string():
    """Today's date as 'YYYY-MM-DD'."""
    return date.today().isoformat()


def update_mastery(old_mastery, is_correct, time_taken_seconds, attempt_number):
    """Return the new mastery % after one answer. Stays inside 0..100."""
    old = float(old_mastery or 0)

    if is_correct:
        gain = 0.30
        if time_taken_seconds is not None and time_taken_seconds <= 20:
            gain += 0.05                       # fast + confident answer
        if attempt_number and attempt_number > 1:
            gain -= 0.15                       # needed a second try
        gain = max(0.05, gain)                 # never zero gain
        new = old + (100 - old) * gain
    else:
        new = old * 0.60                       # forgot it: drop 40%

    return round(max(0.0, min(100.0, new)), 2)


def apply_attempt_to_mastery(conn, user_id, topic_id, is_correct,
                             time_taken_seconds, attempt_number):
    """Update the mastery row in the database for one answer.

    Returns (old_mastery, new_mastery) so the API can show the change.
    NOTE: does not commit - the caller commits once at the end.
    """
    row = conn.execute(
        "SELECT mastery_percent FROM mastery WHERE user_id = ? AND topic_id = ?",
        (user_id, topic_id)).fetchone()
    old = row["mastery_percent"] if row else 0.0
    new = update_mastery(old, is_correct, time_taken_seconds, attempt_number)

    if row is None:
        conn.execute(
            """INSERT INTO mastery (user_id, topic_id, mastery_percent, last_updated)
               VALUES (?, ?, ?, ?)""",
            (user_id, topic_id, new, today_string()))
    else:
        conn.execute(
            """UPDATE mastery SET mastery_percent = ?, last_updated = ?
               WHERE user_id = ? AND topic_id = ?""",
            (new, today_string(), user_id, topic_id))
    return old, new


def strength_label(mastery_percent):
    """Turn a mastery % into a colour label used everywhere in the UI."""
    m = float(mastery_percent or 0)
    if m >= 70:
        return "strong"      # green
    if m >= 40:
        return "medium"      # yellow
    return "weak"            # red
