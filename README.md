# Intelligent Tutoring System

Forget-Proof AI Tutor — an Intelligent Tutoring System using knowledge tracing + SM-2 spaced repetition.
It predicts which concept a student will forget next and schedules revision
**before** forgetting. Classical ML only (Logistic Regression / Random Forest),
trained on clearly-labelled **synthetic** data.

## Run locally
```bash
pip install -r requirements.txt
python run_setup.py
python app.py   # http://127.0.0.1:5000
```
Demo logins: `student1 / student123`, `teacher1 / teacher123`

## Deploy (public link + stored data)
See `DEPLOY.md`. Recommended: Render Blueprint from `render.yaml`
(Starter plan + 1 GB persistent disk at `/var/data`, `DATA_DIR=/var/data`).
On first boot the app auto-seeds the database and auto-trains the ML model.

## Note on binary files
`Review_Pack.pdf`, `model/model.pkl`, and `model/confusion_matrix.png`
are not in this repo (text-only push). The model retrains automatically
on first start from `data/synthetic_attempts.csv`.
