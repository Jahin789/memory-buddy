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

bad = ran = 0
for said, must_contain, want_alert in CASES:
    alerts.clear()
    answer, confirm = core.reply(said)
    text = answer + (f" [asks to confirm: {confirm['name']}]" if confirm else "")
    ok = must_contain.lower() in text.lower() and bool(alerts) == want_alert
    ran += 1
    bad += not ok
    print(("PASS " if ok else "FAIL ") + f"{said!r} -> {text!r} (alerts sent: {len(alerts)})")

def check(name, ok):
    global bad, ran
    ran += 1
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
core.requests.post = lambda url, data, timeout, headers: posted.append(data.decode()) or Sent()
check("notify says True when it was sent", real_notify("Dinner") is True)
check("calls for help are sent before older alerts", "HELP" in posted[0] and len(posted) == 3)
core.requests.post = real_post

# The caretaker can confirm or undo what the patient said.
def morning():
    return next(t for t in core.today_tasks() if t["name"] == "Morning medicine")
def ask():
    return core.reply("did I take my morning medicine?")[0]
check("an unchecked record never says Yes", ask().startswith("You told me at 2:00 PM"))
core.confirm(morning()["id"], "13:59")
check("confirming an older yes changes nothing", not morning()["checked"])
core.confirm(morning()["id"], "14:00")
check("a checked record says Yes and who checked", ask().startswith("Yes. You told me") and "checked it" in ask())
before = core.last_change()
core.undo(morning()["id"], "14:00")
check("after undo the answer is I don't know", "I don't know" in ask() and "Don't take it" in ask())
check("an undo is noticed by the patient's screen", core.last_change() != before)
core.put_back(morning()["id"], "14:00")
check("putting it back needs checking again", morning()["done_at"] == "14:00" and not morning()["checked"])
core.undo(morning()["id"], "14:00")
core.now = lambda: datetime(2026, 12, 26, 14, 5, tzinfo=core.TZ)
core.mark_done(morning())
check("a new yes after undo is saved and unchecked", morning()["done_at"] == "14:05" and not morning()["checked"])
core.undo(morning()["id"], "14:05")
core.now = lambda: datetime(2026, 12, 26, 9, 0, tzinfo=core.TZ)
alerts.clear(); core.check_missed(); core.check_missed()
check("an undone task can alert as not recorded, once", sum("Morning medicine" in a for a in alerts) == 1)

# Questions go to the family, and their replies come back.
core.now = lambda: datetime(2026, 12, 26, 14, 0, tzinfo=core.TZ)
core.query("UPDATE questions SET closed=1")
def waiting():
    return [q["q"] for q in core.open_questions()]
core.reply("did I take my afternoon medicine?"); core.reply("did I take my afternoon medicine?")
check("an unknown task waits for the family once", waiting() == ["Did I finish Afternoon medicine?"])
q = core.open_questions()[0]
core.send_reply(q, "Yes, Afternoon medicine is done.", done=True)
check("the reply reaches the patient", core.new_reply()["reply"].startswith("Yes") and not waiting())
check("the family's yes is not put in the patient's mouth",
      core.reply("did I take my afternoon medicine?")[0].startswith(f"Yes. {core.FAMILY} told me"))
afternoon = next(t for t in core.today_tasks() if t["name"] == "Afternoon medicine")
core.undo(afternoon["id"], "14:00")
check("undoing it takes the reply away", core.new_reply() is None)
core.reply("did I take my afternoon medicine?")
core.send_reply(core.open_questions()[0], "Not yet.")
check("not yet is never remembered as an answer", "I don't know" in core.reply("did I take my afternoon medicine?")[0])
core.query("UPDATE questions SET closed=1")
alerts.clear(); core.reply("when is Karim coming")
check("a spoken question without a question mark reaches the family", waiting() == ["When is Karim coming"] and len(alerts) == 1)
core.send_reply(core.open_questions()[0], "At five.")
check("the same question later today gets the family's reply", core.reply("When is Karim coming?")[0].endswith("At five.") and not waiting())
today = core.now
core.now = lambda: datetime(2026, 12, 27, 9, 0, tzinfo=core.TZ)
check("yesterday's reply is gone the next day", core.new_reply() is None and "I don't know" in core.reply("When is Karim coming?")[0])
core.now = today

# Saved answers: exact enough to be safe.
check("a medicine answer cannot be saved", core.save_answer("Did I take my medicine?", "Yes") is not None)
check("a saved answer needs both parts", core.save_answer("", "Yes") is not None and core.save_answer("Where are you?", " ") is not None)
core.save_answer("When are you coming home?\nWhat time will you be home?", "At six, after work.", b"voice")
core.save_answer("Where are you?", "At work, close by.")
hits = {"when are you coming home": "At six", "When will you come home today?": "At six", "what time will you be home": "At six",
        "where are you": "At work"}
check("different ways of asking find it", all(h in core.reply(q)[0] for q, h in hits.items()))
misses = ["when is Karim coming home?", "when am I going home?", "where am I?", "where is my wallet?", "when are you leaving home?",
          "did I take my medicine when you came home?", "when is lunch?", "when are you not coming home?", "who are you?"]
check("similar but different questions do not", not any("At six" in core.reply(q)[0] or "At work" in core.reply(q)[0] for q in misses))
check("the recording comes back unchanged", core.voice_of(core.find_saved("when are you coming home")["id"]) == b"voice")

# Setup on the caregiver page. A setting on the server always wins.
for name in core.ENV.values():
    os.environ.pop(name, None)
check("nothing opens before a PIN is chosen", not core.pin_ok("") and not core.pin_ok("1234"))
core.choose_pin("4826"); core.choose_pin("9999")
check("only the first PIN counts, and it is not stored as typed",
      core.pin_ok("4826") and not core.pin_ok("9999") and "4826" not in core.setting("pin"))
os.environ["CARETAKER_PIN"] = "server"
check("the server's PIN wins", core.pin_ok("server") and not core.pin_ok("4826"))
del os.environ["CARETAKER_PIN"]
core.save_setting("name", "Sarah")
check("the caregiver's name is used at once", "Please ask Sarah" in core.reply("when is Nadia coming?")[0])
core.save_setting("name", "")
check("an empty name goes back to the usual words", core.CARETAKER == "your daughter")
check("alert names cannot be guessed", core.new_topic() != core.new_topic() and len(core.new_topic()) > 25)

# Flexible wording for saved answers, without mixing people up.
core.query("DELETE FROM answers")
core.save_answer("When are you coming home?", "At six.")
check("other words for the same question", all("At six" in core.reply(q)[0] for q in
      ["when will you be back home", "what time are you getting home?", "when will you be back?", "when are you coming"]))
check("never for another person or meaning", not any("At six" in core.reply(q)[0] for q in
      ["when is Karim coming home?", "when is she coming home", "when am I going home", "why are you coming home?"]))
check("saying you will do it is not doing it", "not marked" in core.reply("I will take my morning medicine")[0])

# "I need help" waits for an answer too.
core.query("UPDATE questions SET closed=1")
core.reply("when is Nadia leaving?"); core.ask_help(); core.ask_help()
check("a call for help is first in line, once", [q["task_id"] for q in core.open_questions()] == [core.HELP, None])
later, first = core.open_questions()[1], core.open_questions()[0]
core.send_reply(first, "I'm on my way."); core.send_reply(later, "At nine.")
check("who is coming is shown before other replies", core.new_reply()["reply"] == "I'm on my way.")

# Wrong PINs.
check("the right PIN opens", core.try_pin("4826") == 0)
check("five wrong tries mean waiting, even with the right PIN", [core.try_pin("0000") for _ in range(5)] == [-1] * 4 + [5]
      and core.try_pin("4826") > 0)
core.now = lambda: datetime(2026, 12, 26, 14, 6, tzinfo=core.TZ)
check("after the wait it opens again", core.try_pin("4826") == 0)

# Private spaces.
os.environ["CARETAKER_PIN"], os.environ["CARETAKER_NAME"] = "server", "Demo"
one, two = core.new_family(), core.new_family()
with core.only(one):
    core.add_task("Tea", "meal", "10:00"); core.choose_pin("1111"); core.save_setting("name", "Rina")
    core.save_reminder(core.today_tasks()[0]["id"], b"sound"); core.save_answer("Where are you?", "At work.", b"voice")
    copy = core.backup()
with core.only(two):
    check("one family never sees another", not core.today_tasks() and core.CARETAKER == "your daughter" and not core.setting("pin"))
    check("the server's PIN does not open a private space", not core.pin_ok("server"))
    check("a copy brings everything back, except the PIN", core.restore(copy) and core.today_tasks()[0]["name"] == "Tea"
          and core.CARETAKER == "Rina" and core.reminder_voice(1) == b"sound" and core.voice_of(1) == b"voice" and not core.setting("pin"))
    broken = [b"", b"{}", b"[]", b"null", copy.replace(b"meal", b"evil"), copy.replace(b"10:00", b"25:99"), copy[:-9]]
    check("a broken copy changes nothing", not any(core.restore(b) for b in broken) and len(core.today_tasks()) == 1)
check("made-up links open nothing", not core.known("0" * 16) and not core.known("../buddy") and set(core.families()) == {"", one, two})
del os.environ["CARETAKER_PIN"], os.environ["CARETAKER_NAME"]

total = ran
print(f"\n{total - bad} of {total} passed")
sys.exit(1 if bad else 0)
