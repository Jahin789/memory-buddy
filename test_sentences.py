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
real_notify = core.notify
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
    ("I took this medicine", "confirm: Morning medicine", False),
    ("ami lunch kheyechi", "confirm: Lunch", False),
    ("ami oshudh khaisi", "confirm: Morning medicine", False),
    ("oshudh kheyechi", "confirm: Morning medicine", False),
    ("namaz porechi", "confirm: Fazr Prayer", False),
    ("I ate something", "confirm: Lunch", False),
    ("hi I had lunch", "confirm: Lunch", False),
    ("how are you", "doing well", False),
    ("assalamualaikum", "Walaikum", False),
]

bad = 0
for said, must_contain, want_alert in CASES:
    alerts.clear()
    answer, confirm = core.reply(said)
    text = answer + (f" [asks to confirm: {confirm['name']}]" if confirm else "")
    ok = must_contain.lower() in text.lower() and bool(alerts) == want_alert
    bad += not ok
    print(("PASS " if ok else "FAIL ") + f"{said!r} -> {text!r} (alerts sent: {len(alerts)})")

def check(name, ok):
    global bad
    bad += not ok
    print(("PASS " if ok else "FAIL ") + name)

# Mixed records: morning medicine is recorded, afternoon medicine is not.
core.add_task("Afternoon medicine", "medicine", "13:45")
tasks = {t["name"]: t for t in core.today_tasks()}
core.mark_done(tasks["Morning medicine"])
answer, _ = core.reply("did I take my afternoon medicine?")
check("asking about one medicine never answers about another", "Morning" not in answer and "I don't know" in answer)
answer, _ = core.reply("did I take my medicine?")
check("what is not recorded is said first", answer.startswith("Afternoon medicine") and "Morning medicine" in answer)
ids = core.keyword_parse("did I have breakfast and morning medicine?", list(tasks.values()))["ids"]
check("two named tasks are both found", set(ids) == {tasks["Breakfast"]["id"], tasks["Morning medicine"]["id"]})

# An alert only counts as sent when it really went out.
os.environ.pop("NTFY_TOPIC", None)
check("notify says False when no alert topic is set", real_notify("HELP: test") is False)
os.environ["NTFY_TOPIC"] = "test-topic"
real_post, posted = core.requests.post, []
def failing(*a, **k):
    raise core.requests.ConnectionError("offline")
core.requests.post = failing
check("notify says False when sending fails", real_notify("Lunch") is False)
class Sent:
    def raise_for_status(self): pass
core.requests.post = lambda url, data, timeout: posted.append(data.decode()) or Sent()
check("notify says True when it was sent", real_notify("Dinner") is True)
check("calls for help are sent before older alerts", "HELP" in posted[0] and len(posted) == 3)
core.requests.post = real_post

total = len(CASES) + 7
print(f"\n{total - bad} of {total} passed")
sys.exit(1 if bad else 0)
