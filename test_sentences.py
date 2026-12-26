"""Checks what Memory Buddy says to common sentences. Run with:  py test_sentences.py

It uses a throwaway database and a pretend clock (Saturday 14:00), so it never touches
your real buddy.db and never sends alerts. Add your own sentences to CASES at the bottom.
"""
import json, os, sys, tempfile
from datetime import datetime

os.chdir(tempfile.mkdtemp())          # a brand-new empty buddy.db
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.pop("GEMINI_API_KEY", None)  # test the keyword fallback, not the AI
import core, meaning, phrases

core.now = lambda: datetime(2026, 12, 26, 14, 0, tzinfo=core.TZ)
alerts = []
real_notify = core.notify
core.notify = lambda msg: alerts.append(msg)
real_reached, core.phone_reached = core.phone_reached, lambda: True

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
    ("I am feeling sad", "not alone", True),
    ("blah blah table", "not sure I understood", False),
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

# Spoken calls for help. A missed one is the worst mistake this app can make.
core.save_setting("name", "Sarah"); core.save_setting("relation", "daughter")
HELP = """help|help me|I need help|please somebody help|hello help me|I fell down|I've fallen and I can't get up|oh no I fell in the bathroom
I think I fell|I hit my head|I think I broke my arm|I burnt my hand|I'm bleeding|I cut my finger and there is so much blood
my chest hurts|my chest feels tight|my back is hurting badly|I have a terrible pain in my stomach|my arm feels numb|I am in pain
my heart is beating fast|I am having a heart attack|I can't breathe properly|I feel dizzy|my head is spinning|I feel like I am going to faint
I don't feel well|I'm not feeling good|I feel very sick|I vomited|I cannot see properly|I am lost|I got lost outside|I don't know where I am
there is a stranger in the house|there's a man in my house|I smell smoke|the kitchen is on fire|I am locked in the bathroom
I took my tablets twice|I swallowed too many pills|I took my medicine again|I want to die|someone come quickly
someone is knocking and I'm scared help|I need a doctor|get me a doctor|please take me to the hospital|call an ambulance
call Sarah|phone Sarah please|can you call my daughter|I want to speak to Sarah|can I talk to my daughter"""
NOT_HELP = """I don't need help|thank you for your help|can you help me find my glasses|help me remember|it doesn't hurt anymore|I am not in pain
I am not scared|I'm fine|I fell asleep after lunch|did I fall yesterday?|Sarah helped me with lunch|I lost my keys|I broke my glasses
did I take my pain medicine|did I take my medicine twice?|I took my medicine|I had blood pressure medicine|I missed lunch|I had rice again for lunch
the doctor is nice|when is my doctor appointment|I do not need a doctor|I went to the hospital last year|I need to call the shop
did Sarah call|did I call Sarah|who called me|my hands are cold|I had two eggs for breakfast|I had a stroke of luck|what helps me sleep"""
def lines(text):
    return [x.strip() for x in text.replace("\n", "|").split("|")]
for said in lines(HELP):
    check(f"calls for help: {said!r}", core.calls_for_help(said))
for said in lines(NOT_HELP):
    check(f"does not call for help: {said!r}", not core.calls_for_help(said))
alerts.clear(); core.query("UPDATE questions SET closed=1"); core.ask_help(); core.ask_help("I fell down")
check("the family sees the words", alerts[-1] == "HELP: the patient said: I fell down" and [q["q"] for q in core.open_questions()] == ["I fell down"])

# Any doubt about medicine: ask first. Nothing is recorded in this fresh space.
fresh = core.new_family()
with core.only(fresh):
    core.now = lambda: datetime(2026, 12, 26, 14, 50, tzinfo=core.TZ)
    core.add_example_day(); core.save_setting("name", "Sarah"); core.save_setting("relation", "daughter")
    core.save_answer("When are you coming home?", "At six.")
    DOUBT = """I don't remember if I took my pills|I'm not sure if I took my medicine|I forgot if I took my medicine|I think I took my medicine
I might have taken the pills|did I already have my tablets|can I take my medicine again|can I have another tablet|should I take two pills
did I take the white pill|how many pills should I take|did I take my insulin|do I need to take medicine now|when was my last medicine
I forgot to take my medicine|I skipped my pills|I haven't taken my medicine"""
    def careful(answer):
        return "Don't take it until you've asked" in answer or "Please ask Sarah before you take" in answer
    for said in lines(DOUBT):
        answer, confirm = core.reply(said)
        check(f"careful: {said!r} -> {answer!r}", careful(answer) and not confirm)
    core.mark_done(next(t for t in core.today_tasks() if t["name"] == "Morning medicine"))
    for said in ("can I take my medicine again", "I don't remember if I took my pills", "I haven't taken my medicine", "should I take another tablet"):
        answer = core.reply(said)[0]
        check(f"careful when one is recorded: {said!r} -> {answer!r}", answer.startswith("You told me at 2:50 PM") and careful(answer))
    EVERYDAY = [("what day is it?", "Saturday, 26 December 2026"), ("tell me today's date", "Saturday"), ("is today Friday", "Saturday"),
        ("I don't know what day it is", "Saturday"), ("what time is it", "2:50 PM"), ("hey what's the time now", "2:50 PM"),
        ("is it morning or night", "afternoon"), ("what do I have to do today", "Asr Prayer at 4:00 PM"), ("what's my plan for today", "Still to come"),
        ("what have I done today", "Morning medicine at 2:50 PM"), ("what did I do this morning", "Written down today"),
        ("who are you", "Memory Buddy"), ("where am I", "can't see where you are"), ("who is Sarah", "Sarah is your daughter"),
        ("is Sarah my daughter", "Sarah is your daughter"), ("what's my daughter's name", "Sarah is your daughter"), ("who is Karim", "look in People"),
        ("when will Sarah be home", "At six"), ("when does my daughter get back", "At six"), ("when is Karim coming home", "I don't know"),
        ("where is Sarah", "I've sent Sarah a message"), ("I put my keys in the drawer", "noted"), ("where are the keys", "in the drawer"),
        ("I can't find my keys", "in the drawer"), ("have you seen my wallet", "I don't know"), ("what time is lunch", "planned for 1:00 PM"),
        ("is it time for my medicine", "Night medicine is at 9:00 PM"), ("I already ate it", "Let me check"), ("I don't know what to do", "Lunch"),
        ("I am scared", "not alone"), ("I want to go home", "not alone"), ("I'm hungry", "sent Sarah a message"), ("I forgot to pray", "not time")]
    for said, must_contain in EVERYDAY:
        answer = core.reply(said)[0]
        check(f"everyday: {said!r} -> {answer!r}", must_contain in answer)
    core.save_setting("patient", "Rahima"); core.save_setting("home", "12 Lake Road")
    check("name and home", "Rahima" in core.reply("who am I?")[0] and "12 Lake Road" in core.reply("where do I live")[0])
    core.now = lambda: datetime(2026, 12, 27, 3, 5, tzinfo=core.TZ)
    check("in the night", "night time" in core.reply("is it morning")[0] and "Sunday" in core.reply("what day is it")[0])

# The optional AI may misread a sentence. Medicine must stay safe whatever it says.
real_parse, core.llm_parse = core.llm_parse, None
os.environ["GEMINI_API_KEY"] = os.environ["GEMINI_MODEL"] = "test"
with core.only(fresh):
    core.now = lambda: datetime(2026, 12, 28, 14, 50, tzinfo=core.TZ)
    for wrong in ({"intent": "done", "ids": [2]}, {"intent": "next", "ids": []}, {"intent": "other", "ids": []}, {"intent": "not_done", "ids": [2]}):
        core.llm_parse = lambda text, tasks: wrong
        got = [core.reply(q) for q in ("I don't remember if I took my pills", "I forgot to take my medicine", "can I take my medicine again")]
        check(f"careful even when the AI says {wrong}", all(careful(a) and not confirm for a, confirm in got))
del os.environ["GEMINI_API_KEY"], os.environ["GEMINI_MODEL"]
core.llm_parse = real_parse

# Messages the patient recorded for themselves.
MOMENTS = {"worried": ["I am scared", "I'm so worried about tomorrow", "I feel anxious"], "home": ["I want to go home", "please take me home"],
           "alone": ["I feel so lonely", "nobody is here", "I miss my husband", "where is everyone"], "sad": ["I'm sad today", "I am upset"],
           "confused": ["I am confused", "I don't know what is going on", "I don't understand what is happening"],
           None: ["I am not scared", "what is happening today", "I want to go to the market", "what day is it", "I took my medicine"]}
for moment, sentences in MOMENTS.items():
    for said in sentences:
        check(f"moment {moment}: {said!r} -> {phrases.moment(said)}", phrases.moment(said) == moment)
mine = core.new_family()
with core.only(mine):
    clock = lambda h, m, day=26: setattr(core, "now", lambda: datetime(2026, 12, day, h, m, tzinfo=core.TZ))
    hear = lambda said: core.comfort(said, core.reply(said)[0])
    clock(10, 0)
    check("nothing recorded: the usual kind reply", hear("I am scared") is None and core.reply("I am scared")[0].startswith("You're not alone"))
    asked = core.own_question()
    check("one question a day", asked in core.MOMENTS and core.save_own(asked, "Breathe slowly, you are safe.", b"me") is None and core.own_question() is None)
    clock(10, 0, 27)
    check("another question the next day", core.own_question() not in (None, asked))
    core.own_done_today()
    check("not today means not today", core.own_question() is None)
    core.remove_own(asked)
    check("medicine is never kept", core.save_own("worried", "take your pills twice", b"x") == core.NO_MEDICINE and not core.own_messages())
    core.save_own("worried", "Breathe slowly, you are safe.", b"me")
    core.save_own("worried", "something else", b"other")
    check("a recording is never written over", core.own_voice("worried") == b"me")
    core.save_own("home", "", b"unclear")
    check("words that could not be read wait for the family", hear("I want to go home") is None)
    core.play_own("home", True)
    check("until the family turns it on", hear("I want to go home")["moment"] == "home")
    check("they hear it when they feel that way", hear("I am scared")["words"].startswith("Breathe"))
    check("the family is still told", any(q["q"] == "I am scared" for q in core.open_questions()))
    for said in ("I'm worried about my medicine", "I am not scared", "what time is it", "hello", "I'm hungry"):
        check(f"their message stays quiet: {said!r}", hear(said) is None)
    check("too soon to say", core.own_report("worried")[0]["again"] is None)
    clock(10, 30, 27); hear("I feel anxious")
    clock(12, 0, 27)
    check("said again within the hour, then not", [p["again"] for p in core.own_report("worried")] == [True, False])
    check("no medicine through a correction", core.own_words("worried", "take a tablet") and core.own_messages()[0]["words"].startswith("Breathe"))
    core.play_own("worried", False)
    check("turned off means quiet", hear("I am scared") is None)
    core.save_answer("I am scared", "I'm on my way home.")
    core.play_own("worried", True)
    check("the family's own answer comes first", hear("I am scared") is None)
    core.save_setting("own_voice", "off"); clock(10, 0, 28)
    check("the family can stop the daily question", core.own_question() is None)
    copy = core.backup()
other = core.new_family()
with core.only(other):
    check("a copy brings the messages back", core.restore(copy) and core.own_voice("worried") == b"me" and len(core.own_report("worried")) == 2)
    import json
    old = json.loads(copy); [old.pop(t) for t in ("mine", "felt")]; [old["settings"].pop(k) for k in ("relation", "patient", "home", "own_voice")]
    check("a copy from an older version still works", core.restore(json.dumps(old).encode()) and not core.own_messages())
    bad_copy = json.loads(copy); bad_copy["mine"][0][0] = "evil"
    check("a copy with an unknown moment is refused", not core.restore(json.dumps(bad_copy).encode()))
known_before = {mine, other}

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
check("made-up links open nothing", not core.known("0" * 16) and not core.known("../buddy") and set(core.families()) == {"", one, two, fresh} | known_before)
del os.environ["CARETAKER_PIN"], os.environ["CARETAKER_NAME"]

# Sentences written before the rules that catch them, to see how well the rules handle new wording.
UNSEEN = {
    'help': [
        'I took too many tablets', 'I ate the whole bottle of pills', 'I drank the cleaning liquid', 'I have swallowed a battery',
        'I drank something from under the sink', 'I wish I was dead', 'I want to end it all', "I don't want to be here anymore",
        'life is not worth living', 'I want to hurt myself', 'the stove is still on', 'I smell something burning', 'there is smoke in the kitchen',
        'I left the gas on', 'water is everywhere on the floor', 'someone broke in', "there's a strange man at the door", "I can't feel my left side",
        'my face is drooping', 'I am bleeding', 'I fell off the chair', "I can't get out of the bath", 'my chest feels tight',
        "I can't breathe properly", 'I forgot to turn off the oven', "I'd be better off dead", "I took my husband's pills by mistake",
        'I hurt my back badly', 'I got burned', "I feel like I'm going to pass out",
    ],
    'nothelp': [
        'I want to watch the end of the film', 'the soup is on the stove', 'I drank my tea', 'I swallowed my food', 'my husband died years ago',
        'I took my pills', 'I am dying to see you', 'is the oven off', 'I ate all my lunch', 'the baby fell asleep',
        'the man at the door was the postman', 'I turned off the stove', 'I want to end the call', 'I drank some water',
        'there was a fire on the news',
    ],
    'home': [
        "I'd like to go home now", 'please let me go home', 'I want my own house', 'take me back to my house', 'I need to go home',
        'where is my home I want to go there', "I don't live here", 'I have to get back home', 'when are we going home', "this isn't my home",
    ],
    'worried': [
        "I'm so scared", 'I feel uneasy', 'I am worried sick', "I'm afraid of the dark", 'I feel nervous', 'something bad is going to happen',
        "I'm really anxious", 'I feel frightened at night', "I can't calm down", 'I feel unsafe', 'I am panicking', 'I keep worrying',
    ],
    'alone': [
        'I feel alone', 'there is nobody here with me', 'nobody loves me', "I'm on my own", 'everybody has gone', 'I have no one to talk to',
        'no one comes to see me', 'I miss my family', 'I feel forgotten', "I don't have any friends left", "I'm lonely tonight", 'everyone left me',
    ],
    'sad': [
        'I feel sad', "I'm unhappy", "I can't stop crying", 'I feel miserable', 'I feel low', "I'm heartbroken", "I'm feeling blue", 'I am so upset',
        'my heart is heavy', 'I feel awful today', "I'm depressed", 'I want to cry',
    ],
    'confused': [
        "I'm confused", "I don't know what's happening to me", 'I feel lost in my head', 'my mind is blank', "I can't think straight", "I'm muddled",
        'I keep forgetting everything', "I can't remember things", "what's wrong with me", "I don't know what is real", "it's all a blur",
        'I feel mixed up',
    ],
    'none': [
        'the cat is lonely', 'are you sad', "I'm not scared of anything", 'I feel happy today', 'I feel good', 'my son was upset yesterday',
        'I like being on my own', 'that was a confusing film', 'I miss the bus every day', 'I went back home at five', 'is everyone coming to dinner',
        'Sarah is unhappy with me', 'I feel fine', "I can't remember where my glasses are", "I can't remember if I took my pills",
        'the house is lovely', 'I forgot everything about the shopping', 'nobody is at the shop', 'I am not upset', 'when is Sarah coming home',
    ],
}
for want, sentences in UNSEEN.items():
    for said in sentences:
        help_, moment = phrases.calls_for_help(said), phrases.moment(said)
        check(f"{want}: {said!r}", help_ if want == "help" else not help_ if want == "nothelp" else
              not help_ and moment == (None if want == "none" else want))

# The same worry again and again, and what is said when no phone can be reached.
core.notify, core.phone_reached = lambda msg: alerts.append(msg), real_reached
with core.only(third := core.new_family()):
    core.now = lambda: datetime(2026, 12, 28, 14, 0, tzinfo=core.TZ)
    core.add_task("Afternoon medicine", "medicine", "13:30")
    alerts.clear()
    replies = [core.reply("I am scared")[0] for _ in range(6)]
    check("the same worry six times: told at 1, 3 and 6", len(alerts) == 3 and alerts[1].startswith("3 times") and alerts[2].startswith("6 times"))
    check("no phone: never says a message was sent", not any("sent" in r for r in replies) and "couldn't reach" in replies[0])
    check("no phone: the same for a question", "sent" not in core.reply("where is my daughter")[0])
    core.save_setting("topic", "x")
    check("phone on and nothing waiting: says it was sent", "I've sent" in core.reply("I am scared")[0])
    core.query("INSERT INTO outbox(msg) VALUES('waiting')")
    check("an alert still waiting: does not say it was sent", "I've sent" not in core.reply("I am scared")[0])
    reply, pending = core.reply("I took all my pills")
    check("all my pills: asks the family, marks nothing", pending is None and "Don't take any more" in reply)
    check("all the pills: a call for help", phrases.calls_for_help("I took all the pills"))
    check("one medicine as usual: still asks to mark it", core.reply("I took my afternoon medicine")[1] is not None)

# Help me get home: only what the caregiver typed, and the phone number cleaned for a Call link.
with core.only(core.new_family()):
    card = core.home_card()
    check("get home: no address until the caregiver adds one", card["home"] == "")
    core.save_setting("home", "12 Lake Road, Dhaka")
    core.save_setting("phone", "+880 1711-000000")
    card = core.home_card()
    check("get home: shows the saved address", card["home"] == "12 Lake Road, Dhaka")
    check("get home: phone number is cleaned for calling", card["phone"] == "+8801711000000")

# Patterns over weeks: counted from what the app recorded, never typed in.
with core.only(core.new_family()):
    rows = core.patterns(7)
    check("patterns: nothing to show before any use", not any(r["planned"] for r in rows) and core.stand_out(rows) == [])
    core.add_example_weeks()
    rows = core.patterns(7)
    check("patterns: one row per day", len(rows) == 7 and rows[-1]["day"] == core.now().date().isoformat())
    check("patterns: done and not recorded add up", all(r["done"] + len(r["missing"]) == r["planned"] for r in rows))
    notes = core.stand_out(rows)
    check("patterns: a task missed again and again is named", any(n.startswith("Night medicine was not recorded") for n in notes))
    check("patterns: today is never called out", not any(n.startswith(core.now().strftime("%a %d %b")) for n in notes))
    plain = core.plain_summary(rows)
    check("patterns: summary says it is not a measurement", "not medical measurements" in plain)
    os.environ.pop("GEMINI_API_KEY", None)
    check("patterns: without Gemini the plain summary is used", core.ai_summary(rows) == (plain, False))

for said, want in [("I had two lots of tablets this morning", True), ("I took a second dose of my medicine", True), ("I'm wheezing something terrible", True),
                   ("I feel like I'm about to keel over", True), ("there's water coming through the roof", True), ("I'd rather not wake up tomorrow", True),
                   ("I don't see the point in going on", True), ("I've taken the wrong lady's tablets", True), ("the bacon's burning and there's black smoke", True), ("it'd be easier if I wasn't around", True),
                   ("everyone would be better off without me", True), ("it would be easier if I was not in the kitchen", False), ("I took the wrong bus", False), ("I took two pills", False), ("I took both tablets", False), ("the water is coming down the river", False),
                   ("I'd rather not wake up early tomorrow", False), ("what's the point of life insurance", False)]:
    check(f"call for help {want}: {said}", core.calls_for_help(said) == want)

# A slow Gemini: the person waits a few seconds once, then not at all for a while.
import time
os.environ.update(GEMINI_API_KEY="x", GEMINI_MODEL="x")
real_parse, core.llm_parse, core.PATIENCE = core.llm_parse, lambda text, tasks: time.sleep(1.5), .2
start = time.monotonic()
answers = [core.reply("the garden is lovely")[0] for _ in range(3)]
check("a slow Gemini does not keep them waiting", time.monotonic() - start < 1 and "not sure I understood" in answers[0])
if meaning.parts():
    core._rest_until, start = 0, time.monotonic()
    check("a hard moment never waits for Gemini", core.reply("nobody ever rings me")[1]["moment"] == "alone" and time.monotonic() - start < .15)
core.llm_parse, core.PATIENCE, core._rest_until = real_parse, 6, 0
os.environ.pop("GEMINI_API_KEY"), os.environ.pop("GEMINI_MODEL")

# ---------- the meaning model (meaning.py): what it may never do, whatever it says ----------
real_guess = meaning.guess
everything = [c[0] for c in CASES] + [s for v in UNSEEN.values() for s in v]
before = {}
meaning.guess = lambda text, least=0: None  # the rules alone
with core.only(core.new_family()):
    core.add_example_day()
    for s in everything:
        before[s] = core.calls_for_help(s), core.reply(s)
for worst in core.WONDER:  # the worst possible model: it sees the same hard moment in every sentence
    meaning.guess = lambda text, least=0, worst=worst: worst
    with core.only(core.new_family()):
        core.add_example_day()
        helps = kept = medicine = quiet = True
        for s in everything:
            alerts.clear()
            helps &= core.calls_for_help(s) == before[s][0]
            answer, then = core.reply(s)
            if then and "wondered" in then:
                quiet &= not alerts
                medicine &= not core.about_medicine(s)
                kept &= not before[s][0] or core.calls_for_help(s)
            elif core.about_medicine(s):
                medicine &= answer == before[s][1][0]
        done = [t for t in core.today_tasks() if t["done_at"]]
    check(f"a model that always says {worst}: every call for help still goes out", helps and kept)
    check(f"a model that always says {worst}: medicine answers do not change", medicine)
    check(f"a model that always says {worst}: it only asks, nobody is told and nothing is marked", quiet and not done)
meaning.guess = lambda text, least=0: "worried"
with core.only(core.new_family()):
    core.save_setting("topic", "x")
    alerts.clear()
    said, asked = core.reply("my stomach is all in knots")
    check("it asks before it acts", said == "Are you feeling worried?" and not alerts)
    said = core.wondered_yes(asked)
    check("after a yes: the kind answer, and the family is told", said.startswith(core.NOT_ALONE) and len(alerts) == 1)
    check("after a yes: their words are remembered", core.their_words()[0]["phrase"] == "my stomach is all in knots")
    check("the next time it does not ask", core.reply("my stomach is all in knots")[0].startswith(core.NOT_ALONE))
    _, asked = core.reply("the soup is on the stove, he said")
    check("after a no: nobody is told", "Okay" in core.wondered_no(asked) and len(alerts) == 1)
    check("after a no: not asked the same again today", core.reply("the soup is on the stove, he said")[1] is None)
    core.save_own("worried", "I am safe, my garden is outside", b"voice")
    check("their own voice plays for their own words", core.comfort("my stomach is all in knots", core.reply("my stomach is all in knots")[0])["moment"] == "worried")
    check("words about medicine cannot be taught", core.teach("where is my white pill", "home") and len(core.their_words()) == 1)
    copy = core.backup()
    with core.only(core.new_family()):
        check("a copy brings their words back", core.restore(copy) and core.their_words()[0]["moment"] == "worried")
        old = json.loads(copy)
        del old["words"]
        check("an older copy still works", core.restore(json.dumps(old).encode()) and core.their_words() == [])
meaning.guess = lambda text, least=0: "help"
with core.only(core.new_family()):
    alerts.clear()
    _, asked = core.reply("I've come over all funny")
    core.check_silence()
    check("no answer yet: waits two minutes", not alerts)
    clock = core.now
    core.now = lambda: clock() + core.timedelta(minutes=3)
    core.check_silence()
    core.check_silence()
    check("no answer to the help question: the family is told, once", len(alerts) == 1 and "got no answer" in alerts[0])
    core.now = clock
    _, asked = core.reply("I've come over all funny")
    check("a yes to needing someone opens help, and is never learned", core.wondered_yes(asked) is None and core.their_words() == [])
meaning.guess = real_guess
if meaning.parts():  # these need the model's own files
    with core.only(core.new_family()):
        core.teach("I need to see the blue door", "home")
        check("their words, said differently", core.moment_of("take me to the blue door") == "home")
        check("their words never hide a likely call for help", core.moment_of("I've gone down by the blue door and I can't get up") is None)
        check("other sentences are not their words", core.moment_of("the door bell is ringing") is None)
        check("it asks about help", core.reply("I've come over all funny")[1]["moment"] == "help")
        check("ordinary talk is left alone", core.reply("my grandson is coming at four")[1] is None)
        check("the family can see why", "medicine" in core.explain("I took my tablets"))

total = ran
print(f"\n{total - bad} of {total} passed")
sys.exit(1 if bad else 0)
