"""
run_setup.py
------------
WHAT THIS FILE DOES:
  Runs ALL the one-time preparation steps in order, so starting the
  project is just 3 commands total:
      1. pip install -r requirements.txt
      2. python run_setup.py
      3. python app.py

  It:  seeds the database -> adds demo history -> makes the synthetic
  dataset -> trains the ML model. Every step is safe to run again.
"""

import make_dataset
import ml_engine
import seed_data
import demo_history


def main():
    print("STEP 1/4: creating and seeding the database")
    seed_data.seed()

    print()
    print("STEP 2/4: adding demo history for the demo students")
    demo_history.build_demo_history()

    print()
    print("STEP 3/4: generating the SYNTHETIC training dataset")
    make_dataset.generate_dataset()

    print()
    print("STEP 4/4: training the ML model (real training, real metrics)")
    ml_engine.train_model()

    print()
    print("=" * 55)
    print(" SETUP COMPLETE!")
    print(" Now start the website with:   python app.py")
    print(" Then open:  http://127.0.0.1:5000")
    print(" Login: student1 / student123  (teacher: teacher1 / teacher123)")
    print("=" * 55)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print()
        print("SETUP FAILED: " + str(error))
        print("Tip: delete data/tutor.db and run this script again.")
