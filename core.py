import json, os, re, sqlite3, threading
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests

TZ = ZoneInfo("Asia/Dhaka")
CARETAKER = os.getenv("CARETAKER_NAME", "your daughter")
IDK = f"I don't know. Please ask {CARETAKER}."
KINDS = {
    "meal": {"breakfast", "lunch", "dinner", "snack", "snacks", "eat", "ate", "eaten", "food", "kheyechi", "khaisi"},
    "medicine": {"medicine", "medicines", "med", "meds", "medication", "pill", "pills", "tablet", "oshudh"},
    "prayer": {"prayer", "pray", "prayed", "namaz", "fazr", "juhur", "asr", "maghrib", "isha"},
}
# Different spellings of the same word, so "fajr" finds a task called "Fazr Prayer".
ALIASES = {"fajr": "fazr", "fojor": "fazr", "zuhr": "juhur", "dhuhr": "juhur", "zohr": "juhur",
           "johor": "juhur", "magrib": "maghrib", "esha": "isha", "brakfast": "breakfast"}

# In Bangla you "eat" medicine too, so these words alone do not mean a meal.
EATING = {"eat", "ate", "eaten", "kheyechi", "khaisi"}

GENERIC = {"prayer", "time", "the", "a", "my"}  # words that don't tell tasks apart

def now():
    return datetime.now(TZ)

def minutes(hhmm):
    """'13:30' -> 810 (minutes since midnight)."""
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)

def nice(hhmm):
    """'14:50' -> '2:50 PM', so answers match the times on the screen."""
    return datetime.strptime(hhmm, "%H:%M").strftime("%I:%M %p").lstrip("0")

def now_minutes():
    n = now()
    return n.hour * 60 + n.minute

def normalize(text):
    """Lowercase, fix common spellings, return the list of words."""
    words = re.findall(r"[a-z']+", text.lower().replace("\u2019", "'"))
    return [ALIASES.get(w, w) for w in words]

def db():
    con = sqlite3.connect("buddy.db", timeout=10)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, name TEXT, kind TEXT, time TEXT, active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS done(task_id INTEGER, day TEXT, at TEXT, PRIMARY KEY(task_id, day));
    CREATE TABLE IF NOT EXISTS checked(task_id INTEGER, day TEXT, PRIMARY KEY(task_id, day));
    CREATE TABLE IF NOT EXISTS undone(id INTEGER PRIMARY KEY, task_id INTEGER, day TEXT, at TEXT);
    CREATE TABLE IF NOT EXISTS missed(task_id INTEGER, day TEXT, PRIMARY KEY(task_id, day));
    CREATE TABLE IF NOT EXISTS outbox(id INTEGER PRIMARY KEY, msg TEXT, sent INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS items(name TEXT PRIMARY KEY, place TEXT, at TEXT);
    CREATE TABLE IF NOT EXISTS asks(q TEXT, at TEXT);
    CREATE TABLE IF NOT EXISTS summaries(day TEXT PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS notified(key TEXT PRIMARY KEY);
      """)
    return con

def query(sql, args=()):
    con = db()
    with con:
        rows = con.execute(sql, args).fetchall()
    con.close()
    return rows

def today_tasks():
    day = now().date().isoformat()
    rows = query("""SELECT t.id, t.name, t.kind, t.time, d.at, d.at IS NOT NULL AND c.day IS NOT NULL,
                           (SELECT at FROM undone u WHERE u.task_id=t.id AND u.day=? AND d.at IS NULL
                            ORDER BY u.id DESC LIMIT 1)
                    FROM tasks t
                    LEFT JOIN done d ON d.task_id=t.id AND d.day=?
                    LEFT JOIN checked c ON c.task_id=t.id AND c.day=?
                    WHERE t.active=1 ORDER BY t.time""", (day, day, day))
    return [dict(zip(("id", "name", "kind", "time", "done_at", "checked", "undone_at"), r)) for r in rows]

def add_task(name, kind, time):
    query("INSERT INTO tasks(name, kind, time) VALUES(?,?,?)", (name, kind, time))

def remove_task(task_id):
    query("UPDATE tasks SET active=0 WHERE id=?", (task_id,))

# ---------- caretaker alerts ----------
def notify(msg):
    """Queue an alert and try to send it. Returns True only if it really went out."""
    con = db()
    with con:
        alert = con.execute("INSERT INTO outbox(msg) VALUES(?)", (f"{now():%d %b %H:%M} - {msg}",)).lastrowid
    con.close()
    flush()
    return bool(query("SELECT sent FROM outbox WHERE id=?", (alert,))[0][0])

def notify_once(key, msg):
    """Send an alert only the first time today for this key (stops alert spam)."""
    con = db()
    with con:
        new = con.execute("INSERT OR IGNORE INTO notified VALUES(?)", (f"{now().date()}|{key}",)).rowcount
    con.close()
    if new:
        notify(msg)

SENDING = threading.Lock()  # the app and its watcher share a process: never send the same alert twice

def flush():
    """Send waiting alerts, calls for help first. Failed ones stay queued and are retried."""
    topic = os.getenv("NTFY_TOPIC")
    if not topic:
        return
    while True:
        # Locked for one alert at a time, so a call for help never waits behind a long queue.
        with SENDING:
            waiting = query("""SELECT id, msg FROM outbox WHERE sent=0
                               ORDER BY msg LIKE '%- HELP:%' DESC, id LIMIT 1""")
            if not waiting:
                return
            i, msg = waiting[0]
            try:
                requests.post(f"https://ntfy.sh/{topic}", data=msg.encode(), timeout=5).raise_for_status()
            except requests.RequestException:
                return
            query("UPDATE outbox SET sent=1 WHERE id=?", (i,))

def mark_done(task):
    con = db()
    with con:
        added = con.execute("INSERT OR IGNORE INTO done VALUES(?,?,?)",
                            (task["id"], now().date().isoformat(), f"{now():%H:%M}")).rowcount
    con.close()
    if added:
        notify(f"Patient says they completed: {task['name']} (due {task['time']})")

# "Done" is only what the patient said. These let the caretaker confirm or correct it.
# `at` names the exact "yes" they were looking at, so a newer one is never changed by mistake.
def confirm(task_id, at):
    query("""INSERT OR IGNORE INTO checked
             SELECT task_id, day FROM done WHERE task_id=? AND day=? AND at=?""", (task_id, now().date().isoformat(), at))

def undo(task_id, at):
    """Back to "not recorded": the patient is told to ask again, and missed-task alerts work again."""
    day = now().date().isoformat()
    con = db()
    with con:
        if con.execute("DELETE FROM done WHERE task_id=? AND day=? AND at=?", (task_id, day, at)).rowcount:
            con.execute("DELETE FROM checked WHERE task_id=? AND day=?", (task_id, day))
            con.execute("INSERT INTO undone(task_id, day, at) VALUES(?,?,?)", (task_id, day, at))
    con.close()

def put_back(task_id, at):
    query("INSERT OR IGNORE INTO done VALUES(?,?,?)", (task_id, now().date().isoformat(), at))

def last_undo():
    """Changes whenever something is undone, so an old answer is not left on the patient's screen."""
    return query("SELECT MAX(id) FROM undone")[0][0]

def told(t, when=""):
    """What we know about a finished task. Only a checked one gets a "Yes"."""
    said = f"ou told me at {nice(t['done_at'])} that you finished {t['name']}{when}"
    return f"Yes. Y{said}, and {CARETAKER} checked it." if t["checked"] else f"Y{said}."

def check_missed(grace=30, window=180):
    """Alert for tasks that are `grace` to `window` minutes late. Older ones are ignored,
    so adding the schedule in the middle of the day doesn't flood the phone."""
    day, current = now().date().isoformat(), now_minutes()
    for t in today_tasks():
        late = current - minutes(t["time"])
        if not t["done_at"] and grace <= late <= window:
            con = db()
            with con:
                new = con.execute("INSERT OR IGNORE INTO missed VALUES(?,?)", (t["id"], day)).rowcount
            con.close()
            if new:
                notify(f"NOT recorded yet: {t['name']} (due {t['time']}). Please check.")

# ---------- understanding the patient ----------
def keyword_parse(text, tasks):
    words = set(normalize(text))
    lowered = " ".join(normalize(text))
    kinds = [k for k, v in KINDS.items() if words & v]
    if "medicine" in kinds and "meal" in kinds and not words & (KINDS["meal"] - EATING):
        kinds.remove("meal")  # "ami oshudh khaisi" is about medicine only
    # a task is named if its own words appear, e.g. "fajr" finds "Fazr Prayer"
    shared = {t["id"]: (set(normalize(t["name"])) - GENERIC) & words for t in tasks}
    # "afternoon medicine" must not also match "Morning medicine", which only shares "medicine"
    named = [t for t in tasks if shared[t["id"]]
             and not any(shared[t["id"]] < other for other in shared.values())]
    found = named or [t for t in tasks if t["kind"] in kinds]
    if not found:
        # "what is next" / "what should I do" only when no task was mentioned
        if "next" in words or {"what", "should"} <= words:
            return {"intent": "next"}
        return {"intent": "other"}
    negative = bool(words & {"not", "no", "haven't", "didn't", "don't", "never", "nai", "ni"})
    asking = ("?" in text or bool(words & {"should", "can", "may"})
              or lowered.startswith(("did", "have", "has", "do ", "when", "is ", "was ")))
    ids = [t["id"] for t in found]
    if asking:
        return {"intent": "ask", "ids": ids}
    return {"intent": "not_done" if negative else "done", "ids": ids}

def llm_parse(text, tasks):
    from google import genai
    listing = [{k: t[k] for k in ("id", "name", "kind", "time")} for t in tasks]
    prompt = f"""Classify a patient's message (English, Bangla or Banglish). Never answer it.
Tasks: {json.dumps(listing)}
Message: {json.dumps(text)}
Return JSON: {{"intent": "done"|"not_done"|"ask"|"next"|"other", "ids": [matching task ids]}}
"done" only if they clearly say they already did it.
"not_done" if they say they did NOT do it. Questions (including "should I...") are "ask".
"next" only for "what should I do next". If unsure, use "other"."""
    # keep the client in a variable: a temporary one can be closed before the request is sent
    client = genai.Client(http_options={"timeout": 15000})  # milliseconds, per try
    # GEMINI_MODEL can list backups: "first-model,second-model". If one is busy, try the next.
    models = [m.strip() for m in os.environ["GEMINI_MODEL"].split(",") if m.strip()]
    error = None
    for model in models:
        try:
            res = client.models.generate_content(
                model=model, contents=prompt,
                config={"response_mime_type": "application/json"})
            answer = json.loads(res.text)
            print("Understood by Gemini:", model)
            return answer
        except Exception as e:
            print(f"{model} did not answer:", e)
            error = e
    raise error or ValueError("GEMINI_MODEL is empty")

def clean(p, tasks):
    """Check the AI's answer has the right shape. Return None if it doesn't."""
    if not isinstance(p, dict) or p.get("intent") not in {"done", "not_done", "ask", "next", "other"}:
        return None
    valid = {t["id"] for t in tasks}
    ids = []
    for i in p.get("ids") or []:
        try:
            if int(i) in valid:
                ids.append(int(i))
        except (TypeError, ValueError):
            pass
    return {"intent": p["intent"], "ids": ids}

def understand(text, tasks):
    if os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL"):
        try:
            p = clean(llm_parse(text, tasks), tasks)
            if p:
                return p
            print("LLM answer had the wrong shape, using keywords")
        except Exception as e:
            print("LLM failed, using keywords:", e)
    return keyword_parse(text, tasks)
SMALL_TALK = {
    "hi": "Hello! It's nice to hear from you.",
    "hello": "Hello! It's nice to hear from you.",
    "good morning": "Good morning! I hope you slept well.",
    "good night": "Good night. Sleep well.",
    "how are you": "I'm doing well, thank you. How are you feeling?",
    "assalamualaikum": "Walaikum assalam!",
    "thank you": "You're very welcome.",
}
def small_talk(text):
    """Answer short greetings and thanks. Only for short messages, so real questions are never caught."""
    words = normalize(text)
    joined = " ".join(words)
    if not words or len(words) > 4 or "?" in text and "how are you" not in joined:
        return None
    if any(set(words) & v for v in KINDS.values()):
        return None  # "hi, I had lunch" is about lunch
    for phrase, answer in SMALL_TALK.items():
        if f" {phrase} " in f" {joined} ":  # whole words only: "this" and "kheyechi" contain "hi"
            return answer
    if set(words) & {"hi", "hii", "hiii", "hello", "hey"}:
        return SMALL_TALK["hello"]
    if set(words) & {"thanks", "thank"}:
        return SMALL_TALK["thank you"]
    return None

def item_memory(text):
    s = " ".join(re.findall(r"[a-z']+", text.lower().replace("’", "'")))
    ask = re.match(r"where(?:'s| is| are| did i (?:put|keep|leave))? my (.+)$", s)
    if ask:
        row = query("SELECT place, at FROM items WHERE name=?", (ask[1],))
        if row:
            return f"You told me on {row[0][1]}: {ask[1]}, {row[0][0]}."
        notify(f"Patient is looking for: {ask[1]}")
        return IDK
    put = re.match(r"(?:i (?:put|kept|left) )?my (.+?) (?:is |are )?((?:on|in|under|near|beside) .+)$", s)
    if put and "not" not in s.split() and "?" not in text:
        query("INSERT OR REPLACE INTO items VALUES(?,?,?)", (put[1], put[2], f"{now():%d %b %H:%M}"))
        return f"Okay, I've noted: {put[1]}, {put[2]}."

def track_repeat(q):
    query("INSERT INTO asks VALUES(?,?)", (q, now().isoformat()))
    since = (now() - timedelta(hours=1)).isoformat()
    if query("SELECT COUNT(*) FROM asks WHERE q=? AND at>=?", (q, since))[0][0] == 3:
        notify(f"Patient asked the same thing 3 times in an hour: {q}")

def daily_summary(at="21:00"):
    day = now().date().isoformat()
    if f"{now():%H:%M}" < at or query("SELECT 1 FROM summaries WHERE day=?", (day,)):
        return
    lines = [f"{t['name']}: {('done and checked ' if t['checked'] else 'said done ') + t['done_at'] if t['done_at'] else 'not recorded'}"
             for t in today_tasks()]
    query("INSERT INTO summaries VALUES(?)", (day,))
    notify("Daily summary\n" + "\n".join(lines))
def closest(tasks, current):
    """The task whose time is nearest to now."""
    return min(tasks, key=lambda t: abs(minutes(t["time"]) - current))

def reply(text):
    """Returns (answer, task_to_confirm). Answers are built only from saved records."""
    greeting = " ".join(normalize(text))
    chat = small_talk(text)
    if chat:
        return chat, None
    if "?" in text or greeting.startswith(("did ", "have ", "when ", "where", "what ")):
        track_repeat(greeting)
    answer = item_memory(text)
    if answer:
        return answer, None
    tasks, current = today_tasks(), now_minutes()
    p = understand(text, tasks)
    found = [t for t in tasks if t["id"] in p.get("ids", [])]
    intent = p.get("intent")
    if intent == "next":
        late = [t for t in tasks if not t["done_at"] and 0 <= current - minutes(t["time"]) <= 180]
        if late:
            t = late[0]
            notify_once(f"next-{t['id']}", f"Patient asked what's next. Not recorded: {t['name']}")
            return f"I have no record of {t['name']} ({nice(t['time'])}). Please ask {CARETAKER}.", None
        upcoming = [t for t in tasks if not t["done_at"] and minutes(t["time"]) > current]
        if upcoming:
            return f"Next is {upcoming[0]['name']} at {nice(upcoming[0]['time'])}.", None
        return "Nothing else is planned for today.", None
    if intent == "done" and found:
        already = [t for t in found if t["done_at"]]
        due = [t for t in found if not t["done_at"] and minutes(t["time"]) <= current + 60]
        if due:
            # offer the task nearest to now, never one that is hours away
            return "Let me check before I save it.", closest(due, current)
        if already:
            return told(already[-1]), None
        t = found[0]
        return f"It's not time for {t['name']} yet. It is at {nice(t['time'])}.", None
    if intent == "not_done" and found:
        t = closest(found, current)
        return f"Okay. I have not marked {t['name']} as done. Please do it when you can.", None
    if intent == "ask" and found:
        relevant = [t for t in found if t["done_at"] or minutes(t["time"]) <= current]
        if not relevant:
            return f"Not time yet. {found[0]['name']} is at {nice(found[0]['time'])}.", None
        lines = []
        # say what is NOT recorded first, so the answer never opens with "Yes" when something is unknown
        for t in sorted(relevant, key=lambda t: bool(t["done_at"])):
            if t["done_at"]:
                lines.append(told(t, f" ({nice(t['time'])})"))
            else:
                notify_once(f"ask-{t['id']}", f"Patient asked about {t['name']}; nothing recorded.")
                extra = " Don't take it until you've asked." if t["kind"] == "medicine" else ""
                lines.append(f"{t['name']} ({nice(t['time'])}): {IDK}{extra}")
        return "\n\n".join(lines), None
    if "?" in text:
        # a real question we cannot answer from records: say so and tell the caretaker
        notify_once(f"question-{greeting}", f"Patient asked something I can't answer: {text}")
        return IDK, None
    # not understood and not a question: be kind, do not alert the caretaker
    return "I'm not sure I understood. You can tell me about your meals, medicine or prayers, or ask what is next.", None
