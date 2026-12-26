import base64, hashlib, json, os, re, secrets, sqlite3, threading
from contextlib import contextmanager
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests

TZ = ZoneInfo("Asia/Dhaka")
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

# ---------- one space per family ----------
# The plain address uses buddy.db. A private space has its own link (?family=code) and its own file.
MAX_FAMILIES = 500
who = lambda: ""  # app.py replaces this with "the family whose link is open"
_only = threading.local()

def space():
    code = getattr(_only, "code", None)
    return who() if code is None else code

@contextmanager
def only(code):
    """Work for one family, whoever is on the screen. The watcher uses it."""
    _only.code = code
    try:
        yield
    finally:
        _only.code = None

def path_of(code):
    if not re.fullmatch(r"[0-9a-f]{16}", code):
        raise ValueError("not a family code")
    return os.path.join("families", f"{code}.db")

def known(code):
    return bool(re.fullmatch(r"[0-9a-f]{16}", code)) and os.path.exists(path_of(code))

def families():
    found = sorted(f[:-3] for f in os.listdir("families")) if os.path.isdir("families") else []
    return [""] + [code for code in found if known(code)]

def new_family(code=None):
    """Make an empty private space. Returns its code, or None when there is no room."""
    if len(families()) > MAX_FAMILIES:
        return None
    code = code or secrets.token_hex(8)
    os.makedirs("families", exist_ok=True)
    sqlite3.connect(path_of(code)).close()
    with only(code):
        db().close()
    return code

def db():
    code = space()
    con = sqlite3.connect(path_of(code) if code else "buddy.db", timeout=10)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
    CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, name TEXT, kind TEXT, time TEXT, active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS done(task_id INTEGER, day TEXT, at TEXT, PRIMARY KEY(task_id, day));
    CREATE TABLE IF NOT EXISTS checked(task_id INTEGER, day TEXT, PRIMARY KEY(task_id, day));
    CREATE TABLE IF NOT EXISTS undone(id INTEGER PRIMARY KEY, task_id INTEGER, day TEXT, at TEXT);
    CREATE TABLE IF NOT EXISTS vouched(task_id INTEGER, day TEXT, at TEXT, PRIMARY KEY(task_id, day, at));
    CREATE TABLE IF NOT EXISTS questions(id INTEGER PRIMARY KEY, q TEXT, task_id INTEGER, day TEXT, asked TEXT,
                                         reply TEXT, replied TEXT, closed INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS answers(id INTEGER PRIMARY KEY, q TEXT, reply TEXT, voice BLOB);
    CREATE TABLE IF NOT EXISTS reminders(task_id INTEGER PRIMARY KEY, voice BLOB);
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

# ---------- setup ----------
# The caretaker can set these on their page. An environment variable, when there is one, always wins.
ENV = {"name": "CARETAKER_NAME", "phone": "CARETAKER_PHONE", "topic": "NTFY_TOPIC", "pin": "CARETAKER_PIN"}

def setting(key):
    fixed = os.getenv(ENV[key], "") if key in ENV and not space() else ""  # never opens another family's space
    row = [] if fixed else query("SELECT value FROM settings WHERE key=?", (key,))
    return fixed or (row[0][0] if row else "")

def save_setting(key, value):
    query("INSERT OR REPLACE INTO settings VALUES(?,?)", (key, value.strip()))

def caretaker():
    return setting("name") or "your daughter"

def family_name():
    """The caretaker's name for the start of a sentence."""
    name = caretaker()
    return name[0].upper() + name[1:]

def idk():
    return "I don't know. Please ask {who}.".format(who=caretaker())

def __getattr__(name):  # core.CARETAKER, core.FAMILY and core.IDK, always for the family on the screen
    names = {"CARETAKER": caretaker, "FAMILY": family_name, "IDK": idk}
    if name in names:
        return names[name]()
    raise AttributeError(name)

def new_topic():
    """A private alert name nobody can guess."""
    return f"memory-buddy-{secrets.token_hex(8)}"

def hashed(pin, salt):
    return salt + ":" + hashlib.pbkdf2_hmac("sha256", pin.encode(), salt.encode(), 200_000).hex()

def choose_pin(pin):
    """Only the first PIN can be chosen this way."""
    query("INSERT OR IGNORE INTO settings VALUES('pin', ?)", (hashed(pin, secrets.token_hex(8)),))

def pin_ok(typed):
    pin = setting("pin")
    if os.getenv(ENV["pin"]):
        return secrets.compare_digest(typed.encode(), pin.encode())
    return bool(pin) and secrets.compare_digest(hashed(typed, pin.split(":")[0]), pin)

def try_pin(typed):
    """Returns 0 when the PIN is right, -1 when it is wrong, or the minutes to wait after 5 wrong tries."""
    row = query("SELECT value FROM settings WHERE key='tries'")
    count, until = json.loads(row[0][0]) if row else (0, "")
    left = (datetime.fromisoformat(until) - now()).total_seconds() if until else 0
    if left > 0:
        return int(left // 60) + 1
    if pin_ok(typed):
        save_setting("tries", "[0, \"\"]")
        return 0
    count += 1
    save_setting("tries", json.dumps([0, (now() + timedelta(minutes=5)).isoformat()] if count >= 5 else [count, ""]))
    return 5 if count >= 5 else -1

# ---------- a copy the family can keep ----------
COPY = {"tasks": (int, str, str, str, int), "done": (int, str, str), "checked": (int, str), "undone": (int, int, str, str),
        "vouched": (int, str, str), "items": (str, str, str), "answers": (int, str, str, bytes), "reminders": (int, bytes)}
COPIED_SETTINGS = ("name", "phone", "topic")  # never the PIN

def backup():
    data = {"memory_buddy": 1, "settings": {k: setting(k) for k in COPIED_SETTINGS}}
    for table in COPY:
        data[table] = [[base64.b64encode(v).decode() if isinstance(v, bytes) else v for v in row]
                       for row in query(f"SELECT * FROM {table}")]
    return json.dumps(data, ensure_ascii=False).encode()

def restore(raw):
    """Replace this space with a copy. Everything is checked first, so a bad file changes nothing."""
    try:
        data = json.loads(raw)
        if data["memory_buddy"] != 1:
            return False
        tables = {}
        for table, kinds in COPY.items():
            tables[table] = []
            for row in data[table]:
                if len(row) != len(kinds):
                    return False
                clean_row = [base64.b64decode(v, validate=True) if kind is bytes and v is not None else v
                             for v, kind in zip(row, kinds)]
                if not all(type(v) is kind or (v is None and kind is bytes) for v, kind in zip(clean_row, kinds)):
                    return False
                tables[table].append(clean_row)
        if not all(t[2] in KINDS and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t[3]) for t in tables["tasks"]):
            return False
        settings = {k: data["settings"][k] for k in COPIED_SETTINGS}
        if not all(isinstance(v, str) for v in settings.values()) or not re.fullmatch(r"[\w-]*", settings["topic"]):
            return False
    except (ValueError, KeyError, TypeError, IndexError):
        return False
    con = db()
    try:
        with con:
            for table, rows in tables.items():
                con.execute(f"DELETE FROM {table}")
                con.executemany(f"INSERT INTO {table} VALUES({','.join('?' * len(COPY[table]))})", rows)
            con.execute("DELETE FROM questions")
            con.executemany("INSERT OR REPLACE INTO settings VALUES(?,?)", settings.items())
    except sqlite3.Error:
        return False
    finally:
        con.close()
    return True

EXAMPLE_DAY = [("Breakfast", "meal", "08:00"), ("Morning medicine", "medicine", "08:30"), ("Lunch", "meal", "13:00"),
               ("Asr Prayer", "prayer", "16:00"), ("Dinner", "meal", "20:00"), ("Night medicine", "medicine", "21:00")]

def add_example_day():
    for name, kind, time in EXAMPLE_DAY:
        add_task(name, kind, time)

def today_tasks():
    day = now().date().isoformat()
    rows = query("""SELECT t.id, t.name, t.kind, t.time, d.at, d.at IS NOT NULL AND c.day IS NOT NULL,
                           (SELECT at FROM undone u WHERE u.task_id=t.id AND u.day=? AND d.at IS NULL
                            ORDER BY u.id DESC LIMIT 1),
                           EXISTS(SELECT 1 FROM vouched v WHERE v.task_id=t.id AND v.day=d.day AND v.at=d.at)
                    FROM tasks t
                    LEFT JOIN done d ON d.task_id=t.id AND d.day=?
                    LEFT JOIN checked c ON c.task_id=t.id AND c.day=?
                    WHERE t.active=1 ORDER BY t.time""", (day, day, day))
    return [dict(zip(("id", "name", "kind", "time", "done_at", "checked", "undone_at", "by_family"), r)) for r in rows]

def add_task(name, kind, time):
    query("INSERT INTO tasks(name, kind, time) VALUES(?,?,?)", (name, kind, time))

def remove_task(task_id):
    query("UPDATE tasks SET active=0 WHERE id=?", (task_id,))
    query("DELETE FROM reminders WHERE task_id=?", (task_id,))

def save_reminder(task_id, voice):
    query("INSERT OR REPLACE INTO reminders VALUES(?,?)", (task_id, voice))

def remove_reminder(task_id):
    query("DELETE FROM reminders WHERE task_id=?", (task_id,))

def reminder_voice(task_id):
    row = query("SELECT voice FROM reminders WHERE task_id=?", (task_id,))
    return row[0][0] if row else None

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
    topic = setting("topic")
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
                headers = {"Title": "Memory Buddy", "Priority": "5" if "- HELP:" in msg else "3"}
                if setting("link"):
                    headers["Click"] = setting("link")  # tapping the alert opens the caregiver page
                requests.post(f"https://ntfy.sh/{topic}", data=msg.encode(), timeout=5, headers=headers).raise_for_status()
            except requests.RequestException:
                return
            query("UPDATE outbox SET sent=1 WHERE id=?", (i,))

def mark_done(task):
    con = db()
    with con:
        added = con.execute("INSERT OR IGNORE INTO done VALUES(?,?,?)",
                            (task["id"], now().date().isoformat(), f"{now():%H:%M}")).rowcount
    con.close()
    close_questions(task["id"])  # answered by the patient, so nobody needs to reply
    if added:
        notify("Patient says they completed: {task} (due {at})".format(task=task["name"], at=task["time"]))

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
    close_questions(task_id)  # a reply that said "it's done" is no longer true

def put_back(task_id, at):
    query("INSERT OR IGNORE INTO done VALUES(?,?,?)", (task_id, now().date().isoformat(), at))

def last_change():
    """Changes whenever the caretaker undoes or replies, so an old answer is not left on the patient's screen."""
    return query("SELECT (SELECT MAX(id) FROM undone), (SELECT COUNT(*) FROM questions WHERE reply IS NOT NULL)")[0]

def told(t, when=""):
    """What we know about a finished task. Only a checked one gets a "Yes"."""
    at, task = nice(t["done_at"]), t["name"] + when
    if t["by_family"]:
        return "Yes. {who} told me at {at} that {task} is done.".format(who=family_name(), at=at, task=task)
    if t["checked"]:
        return "Yes. You told me at {at} that you finished {task}, and {who} checked it.".format(at=at, task=task, who=caretaker())
    return "You told me at {at} that you finished {task}.".format(at=at, task=task)

def no_record(task, at):
    return "I have no record of {task} ({at}). Please ask {who}.".format(task=task, at=at, who=caretaker())

def tone(text):
    """What kind of answer this is, so the screen can show it: "two" (from the family), "open" (not known),
    "yes" (checked), "told" (only said) or "" (anything else)."""
    if text.startswith((f"{family_name()} says: ", f"{family_name()} told me at ")):
        return "two"
    if idk() in text or text.startswith("I have no record of "):
        return "open"
    if text.startswith(("Yes. ", "You told me", "Thank you. I've noted", "Okay, I've noted")):
        return "yes" if all(line.startswith("Yes. ") for line in text.split("\n\n")) else "told"
    return ""

# ---------- questions the family answers ----------
HELP = -1  # stands in for a task when the question is "I need help"

def ask_help():
    """The help button. Unlike an alert, this waits for an answer, so the patient can see that someone is coming."""
    ask_family("I need help", HELP)

def ask_family(q, task_id=None):
    """Put a question on the caretaker page, unless the same one is already waiting there."""
    day, q = now().date().isoformat(), q.strip()[:1].upper() + q.strip()[1:]
    same = [i for i, old, t in query("SELECT id, q, task_id FROM questions WHERE day=? AND reply IS NULL AND closed=0", (day,))
            if t == task_id and (t is not None or normalize(old) == normalize(q))]
    if not same:
        query("INSERT INTO questions(q, task_id, day, asked) VALUES(?,?,?,?)", (q, task_id, day, f"{now():%H:%M}"))

def open_questions():
    """Only today's: an answer about medicine must never turn up on another day."""
    rows = query("""SELECT q.id, q.q, q.task_id, q.asked, t.name FROM questions q LEFT JOIN tasks t ON t.id=q.task_id
                    WHERE q.day=? AND q.reply IS NULL AND q.closed=0 ORDER BY q.task_id IS NOT -1, q.id""", (now().date().isoformat(),))
    return [dict(zip(("id", "q", "task_id", "asked", "task"), r)) for r in rows]

def close_questions(task_id):
    query("UPDATE questions SET closed=1 WHERE task_id=?", (task_id,))

def close_question(question_id):
    query("UPDATE questions SET closed=1 WHERE id=?", (question_id,))

def send_reply(question, text, done=False):
    """The caretaker's answer. With done=True it also records the task, as told by the caretaker."""
    day, at = now().date().isoformat(), f"{now():%H:%M}"
    con = db()
    with con:
        sent = con.execute("UPDATE questions SET reply=?, replied=? WHERE id=? AND reply IS NULL AND closed=0",
                           (text.strip(), at, question["id"])).rowcount
        if sent and done and question["task_id"] != HELP:
            if con.execute("INSERT OR IGNORE INTO done VALUES(?,?,?)", (question["task_id"], day, at)).rowcount:
                con.execute("INSERT OR IGNORE INTO vouched VALUES(?,?,?)", (question["task_id"], day, at))
            con.execute("INSERT OR IGNORE INTO checked VALUES(?,?)", (question["task_id"], day))
    con.close()
    return bool(sent)

def new_reply():
    """The newest reply the patient has not put away yet. An answer to a call for help always comes first."""
    row = query("""SELECT id, q, reply, task_id FROM questions WHERE day=? AND reply IS NOT NULL AND closed=0
                   ORDER BY task_id IS -1 DESC, replied DESC, id DESC LIMIT 1""", (now().date().isoformat(),))
    return dict(zip(("id", "q", "reply", "task_id"), row[0])) if row else None

def earlier_reply(text):
    """What the family already said today, if this same question was asked before. Never used for tasks."""
    for q, answer, at in query("""SELECT q, reply, replied FROM questions WHERE day=? AND reply IS NOT NULL
                                  AND task_id IS NULL ORDER BY id DESC""", (now().date().isoformat(),)):
        if normalize(q) == normalize(text):
            return "{who} told me at {at}: {answer}".format(who=family_name(), at=nice(at), answer=answer)

SKIP = {"the", "a", "an", "is", "are", "am", "will", "be", "do", "does", "did", "to", "please", "s", "re", "ll", "so", "now",
        "just", "tell", "know", "ok", "okay", "hey", "hello", "hi"}
SAME = {"my": "i", "me": "i", "im": "i", "your": "you", "coming": "come", "comes": "come", "going": "go", "goes": "go",
        "return": "come", "returning": "come", "arrive": "come", "arriving": "come", "get": "come", "getting": "come",
        "back": "home", "house": "home"}
# Only these may be extra or missing. Any other extra word could be a name, which changes who the question is about.
HARMLESS = {"you", "home", "come", "today", "tonight", "from", "work", "here", "again", "then"}

def key_words(text):
    words = {SAME.get(w, w) for part in normalize(text) for w in part.split("'")}
    if {"what", "time"} <= words:
        words = words - {"what", "time"} | {"when"}
    return words - SKIP

def about_medicine(text):
    return bool(set(normalize(text)) & KINDS["medicine"])

def saved_answers():
    rows = query("SELECT id, q, reply, voice IS NOT NULL FROM answers ORDER BY id")
    return [dict(zip(("id", "q", "reply", "has_voice"), r)) for r in rows]

def save_answer(q, answer, voice=None):
    """Returns a problem to show the caretaker, or None when saved."""
    if any(about_medicine(line) for line in q.splitlines()):
        return "Medicine questions are always answered from today's record, never from a saved answer."
    if not answer.strip() or not all(key_words(line) for line in q.splitlines() if line.strip()) or not q.strip():
        return "Please write the question and the answer."
    query("INSERT INTO answers(q, reply, voice) VALUES(?,?,?)", (q.strip(), answer.strip(), voice))

def remove_answer(answer_id):
    query("DELETE FROM answers WHERE id=?", (answer_id,))

def find_saved(text):
    """The saved answer for this question. Strict on purpose: "when is Karim coming home?" must not get
    the answer to "when is Sarah coming home?". One extra or missing harmless word is fine in a longer question."""
    said = key_words(text)
    if not said or about_medicine(text):
        return None
    for a in saved_answers():
        for line in a["q"].splitlines():
            known = key_words(line)
            if known and (said <= known or known <= said) and len(said & known) / len(said | known) >= 0.75 \
                    and (said ^ known) <= HARMLESS:
                return a

def voice_of(answer_id):
    row = query("SELECT voice FROM answers WHERE id=?", (answer_id,))
    return row[0][0] if row else None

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
                notify("NOT recorded yet: {task} (due {at}). Please check.".format(task=t["name"], at=t["time"]))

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
    negative = bool(words & {"not", "no", "haven't", "didn't", "don't", "never", "nai", "ni",
                              "will", "later"})  # "I will take it" is not done either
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
        return (SMALL_TALK["hello"])
    if set(words) & {"thanks", "thank"}:
        return (SMALL_TALK["thank you"])
    return None

def item_memory(text):
    s = " ".join(re.findall(r"[a-z']+", text.lower().replace("’", "'")))
    ask = re.match(r"where(?:'s| is| are| did i (?:put|keep|leave))? my (.+)$", s)
    if ask:
        row = query("SELECT place, at FROM items WHERE name=?", (ask[1],))
        if row:
            return f"You told me on {row[0][1]}: {ask[1]}, {row[0][0]}."
        told_today = earlier_reply(text)
        if told_today:
            return told_today
        notify(f"Patient is looking for: {ask[1]}")
        ask_family(text)
        return idk()
    put = re.match(r"(?:i (?:put|kept|left) )?my (.+?) (?:is |are )?((?:on|in|under|near|beside) .+)$", s)
    if put and "not" not in s.split() and "?" not in text:
        query("INSERT OR REPLACE INTO items VALUES(?,?,?)", (put[1], put[2], f"{now():%d %b %H:%M}"))
        return f"Okay, I've noted: {put[1]}, {put[2]}."

def track_repeat(q, said):
    query("INSERT INTO asks VALUES(?,?)", (q, now().isoformat()))
    since = (now() - timedelta(hours=1)).isoformat()
    if query("SELECT COUNT(*) FROM asks WHERE q=? AND at>=?", (q, since))[0][0] == 3:
        notify("Patient asked the same thing 3 times in an hour: {q}".format(q=said))

def daily_summary(at="21:00"):
    day = now().date().isoformat()
    if f"{now():%H:%M}" < at or query("SELECT 1 FROM summaries WHERE day=?", (day,)):
        return
    lines = [t["name"] + ": " + (("done and checked {at}" if t["checked"] else "said done {at}").format(at=t["done_at"])
                                 if t["done_at"] else "not recorded") for t in today_tasks()]
    query("INSERT INTO summaries VALUES(?)", (day,))
    notify("\n".join(["Daily summary", *lines]))

def closest(tasks, current):
    """The task whose time is nearest to now."""
    return min(tasks, key=lambda t: abs(minutes(t["time"]) - current))

ASKING = ("did ", "have ", "when ", "where", "what ", "who ", "why ", "how ", "is ", "are ", "can ", "will ", "do ", "does ")

def reply(text):
    """Returns (answer, task_to_confirm). Answers are built only from saved records."""
    greeting = " ".join(normalize(text))
    saved = find_saved(text)
    chat = small_talk(text)
    if chat and not saved:
        return chat, None
    if "?" in text or greeting.startswith(("did ", "have ", "when ", "where", "what ")):
        track_repeat(greeting, text)
    if saved:
        return "{who} says: {answer}".format(who=family_name(), answer=saved["reply"]), None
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
            notify_once(f"next-{t['id']}", "Patient asked what's next. Not recorded: {task}".format(task=t["name"]))
            ask_family("Did I finish {task}?".format(task=t["name"]), t["id"])
            return no_record(t["name"], nice(t["time"])), None
        upcoming = [t for t in tasks if not t["done_at"] and minutes(t["time"]) > current]
        if upcoming:
            return "Next is {task} at {at}.".format(task=upcoming[0]["name"], at=nice(upcoming[0]["time"])), None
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
        return "It's not time for {task} yet. It is at {at}.".format(task=t["name"], at=nice(t["time"])), None
    if intent == "not_done" and found:
        t = closest(found, current)
        return "Okay. I have not marked {task} as done. Please do it when you can.".format(task=t["name"]), None
    if intent == "ask" and found:
        relevant = [t for t in found if t["done_at"] or minutes(t["time"]) <= current]
        if not relevant:
            return "Not time yet. {task} is at {at}.".format(task=found[0]["name"], at=nice(found[0]["time"])), None
        lines = []
        # say what is NOT recorded first, so the answer never opens with "Yes" when something is unknown
        for t in sorted(relevant, key=lambda t: bool(t["done_at"])):
            if t["done_at"]:
                lines.append(told(t, f" ({nice(t['time'])})"))
            else:
                notify_once(f"ask-{t['id']}", "Patient asked about {task}; nothing recorded.".format(task=t["name"]))
                ask_family("Did I finish {task}?".format(task=t["name"]), t["id"])
                extra = " Don't take it until you've asked." if t["kind"] == "medicine" else ""
                lines.append(f"{t['name']} ({nice(t['time'])}): {idk()}{extra}")
        return "\n\n".join(lines), None
    if "?" in text or greeting.startswith(ASKING):  # speech has no question marks
        told_today = earlier_reply(text)
        if told_today:
            return told_today, None
        ask_family(text)
        # a real question we cannot answer from records: say so and tell the caretaker
        notify_once(f"question-{greeting}", "Patient asked something I can't answer: {q}".format(q=text))
        return idk(), None
    # not understood and not a question: be kind, do not alert the caretaker
    return "I'm not sure I understood. You can tell me about your meals, medicine or prayers, or ask what is next.", None
