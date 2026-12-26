"""Checks what Memory Buddy says to common sentences. Run with:  py test_sentences.py

It uses a throwaway database and a pretend clock (Saturday 14:00), so it never touches
your real buddy.db and never sends alerts. Add your own sentences to CASES at the bottom.
"""
import os, sys, tempfile
from datetime import datetime

os.chdir(tempfile.mkdtemp())          # a brand-new empty buddy.db
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.pop("GEMINI_API_KEY", None)  # test the keyword fallback, not the AI
import core

core.now = lambda: datetime(2026, 12, 26, 14, 0, tzinfo=core.TZ)
alerts = []
core.notify = lambda msg: alerts.append(msg)

for name, kind, time in [("Fazr Prayer", "prayer", "05:00"), ("Morning medicine", "medicine", "07:00"),
                         ("Breakfast", "meal", "08:00"), ("Lunch", "meal", "13:00"),
                         ("Asr Prayer", "prayer", "16:00"), ("Night medicine", "medicine", "21:00")]:
    core.add_task(name, kind, time)

# (what the patient says, words that must be in the answer, should the caretaker get an alert?)
CASES = [
    ("hi", "Hello", False),
    ("hi there", "Hello", False),
    ("thanks", "welcome", False),
    ("good morning", "Good morning", False),
    ("did I take my medicine?", "Morning medicine", True),
    ("should I take my medicine now?", "Don't take it until you've asked", False),
    ("what should I do next", "Lunch", True),
    ("I had lunch", "Let me check", False),
    ("I prayed fajr", "Let me check", False),
    ("did I pray fajr?", "Fazr Prayer", True),
    ("I didn't eat lunch", "not marked", False),
    ("I am feeling sad", "not sure I understood", False),
    ("when is my doctor appointment?", "I don't know", True),
    ("my glasses are on the table", "noted", False),
    ("where are my glasses?", "on the table", False),
]

bad = 0
for said, must_contain, want_alert in CASES:
    alerts.clear()
    answer, confirm = core.reply(said)
    text = answer + (f" [asks to confirm: {confirm['name']}]" if confirm else "")
    ok = must_contain.lower() in text.lower() and bool(alerts) == want_alert
    bad += not ok
    print(("PASS " if ok else "FAIL ") + f"{said!r} -> {text!r} (alerts sent: {len(alerts)})")
print(f"\n{len(CASES) - bad} of {len(CASES)} passed")
sys.exit(1 if bad else 0)
