import json, os, re, sqlite3
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests

TZ = ZoneInfo("Asia/Dhaka")
CARETAKER = os.getenv("CARETAKER_NAME", "your daughter")
IDK = f"I don't know. Please ask {CARETAKER}."
KINDS = {
    "meal": {"breakfast", "lunch", "dinner", "eat", "ate", "eaten", "food", "kheyechi", "khaisi"},
    "medicine": {"medicine", "medicines", "meds", "pill", "pills", "tablet", "oshudh"},
    "prayer": {"prayer", "pray", "prayed", "namaz", "fajr", "zuhr", "asr", "maghrib", "isha"},
}

def now():
    return datetime.now(TZ)

def db():
    con = sqlite3.connect("buddy.db", timeout=10)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, name TEXT, kind TEXT, time TEXT, active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS done(task_id INTEGER, day TEXT, at TEXT, PRIMARY KEY(task_id, day));
    CREATE TABLE IF NOT EXISTS missed(task_id INTEGER, day TEXT, PRIMARY KEY(task_id, day));
    CREATE TABLE IF NOT EXISTS outbox(id INTEGER PRIMARY KEY, msg TEXT, sent INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS items(name TEXT PRIMARY KEY, place TEXT, at TEXT);
    CREATE TABLE IF NOT EXISTS asks(q TEXT, at TEXT);
    CREATE TABLE IF NOT EXISTS summaries(day TEXT PRIMARY KEY);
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
    rows = query("""SELECT t.id, t.name, t.kind, t.time, d.at FROM tasks t
                    LEFT JOIN done d ON d.task_id=t.id AND d.day=?
                    WHERE t.active=1 ORDER BY t.time""", (day,))
    return [dict(zip(("id", "name", "kind", "time", "done_at"), r)) for r in rows]

def add_task(name, kind, time):
    query("INSERT INTO tasks(name, kind, time) VALUES(?,?,?)", (name, kind, time))

def remove_task(task_id):
    query("UPDATE tasks SET active=0 WHERE id=?", (task_id,))

# ---------- caretaker alerts ----------
def notify(msg):
    query("INSERT INTO outbox(msg) VALUES(?)", (f"{now():%d %b %H:%M} - {msg}",))
    flush()

def flush():
    """Send waiting alerts. Failed ones stay queued and are retried."""
    topic = os.getenv("NTFY_TOPIC")
    if not topic:
        return
    for i, msg in query("SELECT id, msg FROM outbox WHERE sent=0 ORDER BY id"):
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

def check_missed(grace=30):
    day, cutoff = now().date().isoformat(), f"{now() - timedelta(minutes=grace):%H:%M}"
    if cutoff > f"{now():%H:%M}":
        return  # just after midnight
    for t in today_tasks():
        if not t["done_at"] and t["time"] <= cutoff:
            con = db()
            with con:
                new = con.execute("INSERT OR IGNORE INTO missed VALUES(?,?)", (t["id"], day)).rowcount
            con.close()
            if new:
                notify(f"NOT recorded yet: {t['name']} (due {t['time']}). Please check.")

# ---------- understanding the patient ----------
def keyword_parse(text, tasks):
    words = set(re.findall(r"[a-z']+", text.lower()))
    if "next" in words or "should" in words:
        return {"intent": "next"}
    kinds = [k for k, v in KINDS.items() if words & v]
    named = [t for t in tasks if t["name"].lower() in text.lower()]
    found = named or [t for t in tasks if t["kind"] in kinds]
    if not found:
        return {"intent": "other"}
    negative = words & {"not", "no", "haven't", "didn't", "nai", "ni"}
    asking = "?" in text or text.lower().startswith(("did", "have", "has", "do ", "when"))
    return {"intent": "ask" if asking or negative else "done", "ids": [t["id"] for t in found]}

def llm_parse(text, tasks):
    from google import genai
    listing = [{k: t[k] for k in ("id", "name", "kind", "time")} for t in tasks]
    prompt = f"""Classify a patient's message (English, Bangla or Banglish). Never answer it.
Tasks: {json.dumps(listing)}
Message: {json.dumps(text)}
Return JSON: {{"intent": "done"|"ask"|"next"|"other", "ids": [matching task ids]}}
"done" only if they clearly say they already did it. Negations and questions are "ask".
If unsure, use "other"."""
    res = genai.Client().models.generate_content(
        model=os.environ["GEMINI_MODEL"], contents=prompt,
        config={"response_mime_type": "application/json"})
    return json.loads(res.text)

def understand(text, tasks):
    if os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL"):
        try:
            return llm_parse(text, tasks)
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
    lines = [f"{t['name']}: {'done ' + t['done_at'] if t['done_at'] else 'not recorded'}" for t in today_tasks()]
    query("INSERT INTO summaries VALUES(?)", (day,))
    notify("Daily summary\n" + "\n".join(lines))
def reply(text):
    """Returns (answer, task_to_confirm). Answers are built only from saved records."""
    greeting = " ".join(re.findall(r"[a-z]+", text.lower()))
    if greeting in SMALL_TALK:
        return SMALL_TALK[greeting], None  
    if "?" in text or greeting.startswith(("did ", "have ", "when ", "where", "what ")):
        track_repeat(greeting)
    answer = item_memory(text)
    if answer:
        return answer, None  
    tasks, clock = today_tasks(), f"{now():%H:%M}"
    p = understand(text, tasks)
    found = [t for t in tasks if t["id"] in p.get("ids", [])]
    if p.get("intent") == "next":
        for t in tasks:
            if not t["done_at"] and t["time"] <= clock:
                notify(f"Patient asked what's next. Not recorded: {t['name']}")
                return f"I have no record of {t['name']} ({t['time']}). Please ask {CARETAKER}.", None
        upcoming = [t for t in tasks if not t["done_at"]]
        if upcoming:
            return f"Next is {upcoming[0]['name']} at {upcoming[0]['time']}.", None
    elif p.get("intent") == "done" and found:
        due = [t for t in found if not t["done_at"] and t["time"] <= f"{now() + timedelta(hours=1):%H:%M}"]
        if due:
            return "Let me check before I save it.", due[-1]
    elif p.get("intent") == "ask" and found:
        relevant = [t for t in found if t["done_at"] or t["time"] <= clock]
        if not relevant:
            return f"Not time yet. {found[0]['name']} is at {found[0]['time']}.", None
        lines = []
        for t in relevant:
            if t["done_at"]:
                lines.append(f"Yes, you told me at {t['done_at']} that you finished {t['name']}.")
            else:
                notify(f"Patient asked about {t['name']}; nothing recorded.")
                extra = " Don't take it until you've asked." if t["kind"] == "medicine" else ""
                lines.append(f"{t['name']}: {IDK}{extra}")
        return "\n\n".join(lines), None
    notify(f"Patient needs help. They said: {text}")
    return IDK, None
