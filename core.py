import base64, hashlib, json, os, re, secrets, sqlite3, threading, time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests
import meaning, phrases

LOADED = datetime.now().timestamp()  # app.py loads this file again when it is newer on disk
TZ = ZoneInfo("Asia/Dhaka")
KINDS = {
    "meal": {"breakfast", "lunch", "dinner", "snack", "snacks", "eat", "ate", "eaten", "food", "kheyechi", "khaisi"},
    "medicine": {"medicine", "medicines", "med", "meds", "medication", "pill", "pills", "tablet", "tablets", "capsule",
                 "capsules", "syrup", "insulin", "injection", "inhaler", "dose", "medicin", "medecine", "oshudh"},
    "prayer": {"prayer", "pray", "prayed", "namaz", "fazr", "juhur", "asr", "maghrib", "isha"},
}
# Different spellings of the same word, so "fajr" finds a task called "Fazr Prayer".
ALIASES = {"fajr": "fazr", "fojor": "fazr", "zuhr": "juhur", "dhuhr": "juhur", "zohr": "juhur",
           "johor": "juhur", "magrib": "maghrib", "esha": "isha", "brakfast": "breakfast"}

# In Bangla you "eat" medicine too, so these words alone do not mean a meal.
EATING = {"eat", "ate", "eaten", "kheyechi", "khaisi"}

GENERIC = {"prayer", "time", "the", "a", "my"}  # words that don't tell tasks apart
PARTS = {"morning", "afternoon", "evening", "night"}  # alone, "this morning" is not about "Morning medicine"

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
# app.py replaces `who` with "the family whose link is open". All three survive loading this file again, so a page that is
# open at that moment never falls back to the shared day.
who = globals().get("who") or (lambda: "")
_only = globals().get("_only") or threading.local()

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
    CREATE TABLE IF NOT EXISTS mine(moment TEXT PRIMARY KEY, words TEXT, voice BLOB, playing INTEGER);
    CREATE TABLE IF NOT EXISTS words(phrase TEXT PRIMARY KEY, moment TEXT, told_by TEXT);
    CREATE TABLE IF NOT EXISTS wondered(id INTEGER PRIMARY KEY, moment TEXT, said TEXT, at TEXT, answer TEXT DEFAULT '');
    CREATE TABLE IF NOT EXISTS felt(id INTEGER PRIMARY KEY, moment TEXT, said TEXT, at TEXT, played INTEGER);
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

def relation():
    """What the caretaker is to the patient, as one or two words: "daughter"."""
    typed = re.sub(r"^(?:their|your|my|the|his|her)\s+", "", setting("relation").strip().lower())
    return typed or ("" if setting("name") else "daughter")

def caretaker_words():
    """Every word that means the caretaker: "sarah", "daughter"."""
    words = re.findall(r"[a-z]+", f"{caretaker()} {relation()}".lower())
    return {w for w in words if w not in SAME and w not in SKIP and w not in ("i", "you", "of", "in")}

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
        "vouched": (int, str, str), "items": (str, str, str), "answers": (int, str, str, bytes), "reminders": (int, bytes),
        "mine": (str, str, bytes, int), "words": (str, str, str), "felt": (int, str, str, str, int)}
COPIED_SETTINGS = ("name", "phone", "topic", "relation", "patient", "home", "own_voice")  # never the PIN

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
            for row in data.get(table, []) if table in ("mine", "felt", "words") else data[table]:  # older copies have no such tables
                if len(row) != len(kinds):
                    return False
                clean_row = [base64.b64decode(v, validate=True) if kind is bytes and v is not None else v
                             for v, kind in zip(row, kinds)]
                if not all(type(v) is kind or (v is None and kind is bytes) for v, kind in zip(clean_row, kinds)):
                    return False
                tables[table].append(clean_row)
        if not all(t[2] in KINDS and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t[3]) for t in tables["tasks"]) \
                or not all(m[0] in MOMENTS for m in tables["mine"] + [f[1:] for f in tables["felt"]]) \
                or not all(w[1] in WONDER for w in tables["words"]):
            return False
        for f in tables["felt"]:
            datetime.fromisoformat(f[3])
        settings = {k: data["settings"].get(k, "") for k in COPIED_SETTINGS}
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

def home_card():
    """What a stranger needs to help them get home: only what the caregiver typed. Nothing about where they are now."""
    return {"home": setting("home"), "who": caretaker(), "phone": re.sub(r"[^0-9+]", "", setting("phone")),
            "patient": setting("patient")}

def notify_once(key, msg):
    """Send an alert only the first time today for this key (stops alert spam)."""
    con = db()
    with con:
        new = con.execute("INSERT OR IGNORE INTO notified VALUES(?)", (f"{now().date()}|{key}",)).rowcount
    con.close()
    if new:
        notify(msg)

def notify_repeats(key, msg):
    """Send an alert the first time in an hour, and again when it keeps coming back: a worry said six times is not one worry."""
    query("INSERT INTO asks VALUES(?,?)", (key, now().isoformat()))
    n = query("SELECT COUNT(*) FROM asks WHERE q=? AND at>=?", (key, (now() - timedelta(hours=1)).isoformat()))[0][0]
    if n == 1:
        notify(msg)
    elif n in (3, 6, 12):
        notify(f"{n} times in the last hour. {msg}")

def phone_reached():
    """True when alerts are on and nothing is still waiting to go out, so "I've sent a message" is never a guess."""
    return bool(setting("topic")) and not query("SELECT 1 FROM outbox WHERE sent=0 LIMIT 1")

SENDING = globals().get("SENDING") or threading.Lock()  # the app and its watcher share a process: never send the same alert twice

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
    if idk() in text or text.startswith(("I have no record of ", "I don't know yet. ")):
        return "open"
    if text.startswith(("Yes. ", "You told me", "Thank you. I've noted", "Okay, I've noted")):
        return "yes" if all(line.startswith("Yes. ") for line in text.split("\n\n")) else "told"
    return ""

# ---------- questions the family answers ----------
HELP = -1  # stands in for a task when the question is "I need help"

def ask_help(said=""):
    """The help button, or a spoken call for help. Unlike an alert, this waits for an answer, so the patient can see
    that someone is coming. Returns True only if the alert really went out."""
    ask_family(said or "I need help", HELP)
    if said:  # already waiting: show the newest words
        query("UPDATE questions SET q=? WHERE day=? AND task_id=? AND reply IS NULL AND closed=0", (said, now().date().isoformat(), HELP))
    return notify(f"HELP: the patient said: {said}" if said else "HELP: the patient pressed the help button!")

def calls_for_help(text):
    return phrases.calls_for_help(text, caretaker_words())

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
    """What the family already said today, if this same question was asked before. Never used for tasks or medicine."""
    if about_medicine(text):
        return None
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
    them = caretaker_words()  # "when is Sarah home?" and "when is my daughter home?" both mean "when are you home?"
    text = re.sub(r"\bmy (\w+)", lambda m: "you" if m[1].lower() in them else m[0], text, flags=re.I)
    words = {"you" if w in them else SAME.get(w, w) for part in normalize(text) for w in part.split("'")}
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

# ---------- messages from me, to me ----------
# While they are well, the patient answers these in their own voice. On a harder day they hear it back.
MOMENTS = {"worried": ("What calms you when you feel worried?", "When they feel worried"),
           "home": ("What makes you feel at home?", "When they want to go home"),
           "alone": ("Who cares about you? Say something about them.", "When they feel alone"),
           "sad": ("What always makes you smile?", "When they feel sad"),
           "confused": ("What would you like to hear on a confusing day?", "When they feel confused")}
NOT_ALONE = "You're not alone"

def own_messages():
    rows = query("SELECT moment, words, playing FROM mine")
    return sorted((dict(zip(("moment", "words", "playing"), r)) for r in rows), key=lambda m: list(MOMENTS).index(m["moment"]))

def own_voice(moment):
    row = query("SELECT voice FROM mine WHERE moment=?", (moment,))
    return row[0][0] if row else None

def own_question():
    """The moment to ask about today, or None: one a day at most, and never one that is already recorded."""
    today = now().date()
    if setting("own_voice") == "off" or setting("own_asked") == today.isoformat():
        return None
    missing = [m for m in MOMENTS if m not in {own["moment"] for own in own_messages()}]
    return missing[today.toordinal() % len(missing)] if missing else None

def own_done_today():
    save_setting("own_asked", now().date().isoformat())

NO_MEDICINE = "Your family looks after medicine, so please say it again without that."

def save_own(moment, words, voice):
    """Keep what they said. Returns a problem to show them, or None. When the words could not be read, nobody can tell
    whether they are about medicine, so it stays off until the family has listened. Never replaces an older one."""
    if about_medicine(words):
        return NO_MEDICINE
    query("INSERT OR IGNORE INTO mine VALUES(?,?,?,?)", (moment, words.strip(), voice, int(bool(words.strip()))))
    own_done_today()
    notify("The patient recorded a message for themselves. " + ("You can listen to it under Family." if words.strip()
           else "Please listen to it under Family, then turn it on."))

def play_own(moment, on):
    query("UPDATE mine SET playing=? WHERE moment=?", (int(on), moment))

def own_words(moment, words):
    """The family corrects what was heard. Returns a problem, or None."""
    if about_medicine(words):
        return "Messages about medicine are never played."
    query("UPDATE mine SET words=? WHERE moment=?", (words.strip(), moment))

def remove_own(moment):
    query("DELETE FROM mine WHERE moment=?", (moment,))

def comfort(text, answer, moment=None):
    """The patient's own message for this moment, when `answer` is the kind reply to a hard feeling. Also written down,
    so the family can see whether it helps."""
    moment = moment or moment_of(text)
    if not moment or not answer.startswith(NOT_ALONE) or about_medicine(text):
        return None
    own = next((m for m in own_messages() if m["moment"] == moment and m["playing"]), None)
    query("INSERT INTO felt(moment, said, at, played) VALUES(?,?,?,?)", (moment, text, now().isoformat(), int(bool(own))))
    return own

# ---------- what they mean ----------
# The rules in phrases.py come first. When they find nothing, a small trained model (meaning.py) may ask one of these.
# It never acts by itself: only a Yes, or words the family has taught, leads anywhere.
WONDER = {"help": ("Do you need someone right now?", "They need someone now"), "home": ("Do you want to go home?", "They want to go home"),
          "worried": ("Are you feeling worried?", "They feel worried"), "alone": ("Are you feeling alone?", "They feel alone"),
          "sad": ("Are you feeling sad?", "They feel sad"), "confused": ("Are you feeling mixed up?", "They feel confused")}
SILENCE = 2  # minutes without an answer to "Do you need someone right now?" before the family is told

def their_words():
    return [dict(zip(("phrase", "moment", "told_by"), r)) for r in query("SELECT phrase, moment, told_by FROM words ORDER BY rowid DESC")]

def teach(phrase, moment, told_by="family"):
    """Returns a problem to show, or None."""
    phrase = " ".join(phrase.split())
    if not phrase:
        return "Please write what they say."
    if about_medicine(phrase):
        return "Words about medicine always get the careful answer, so they can't be taught."
    query("INSERT OR REPLACE INTO words VALUES(?,?,?)", (phrase, moment, told_by))

def forget_words(phrase):
    query("DELETE FROM words WHERE phrase=?", (phrase,))

def taught(text):
    """What this sentence means in their own words: (moment, nearly the same words), or None."""
    known = their_words()
    if not known or about_medicine(text):
        return None
    exact = next((w for w in known if normalize(w["phrase"]) == normalize(text)), None)
    if exact:
        return exact["moment"], True
    near = meaning.nearest(text, [w["phrase"] for w in known])
    return (known[near[0]]["moment"], False) if near else None

def moment_of(text):
    """The hard moment in this sentence, from the rules or from words the family knows. Never when it may be a call for help."""
    found = phrases.moment(text)
    if found:
        return found
    known = taught(text)
    if not known or known[0] == "help" or not known[1] and meaning.urgent(text):
        return None
    return known[0]

def kind_reply(text, moment):
    """Someone is told, and they hear so."""
    ask_family(text)
    notify_repeats(f"feeling-{moment or 'need'}", f"Patient said: {text}")
    kind_words = NOT_ALONE if moment else "Okay"
    message = f"I've sent {caretaker()} a message." if phone_reached() else f"I couldn't reach {caretaker()}'s phone."
    warning = f" Please ask {caretaker()} before you take any medicine." if about_medicine(text) else ""
    return f"{kind_words}. {message}{warning} If you want someone now, tap \"I need help\"."

def would_ask(text, least=0):
    """The moment worth one gentle question, or None. Not again the same day after a No, unless it may be a call for help."""
    if about_medicine(text) or phrases.NOT_NOW.search(phrases.plain(text).replace("not know if i", "")):
        return None
    known = taught(text)
    moment = "help" if known and known[0] == "help" else meaning.guess(text, least)
    if moment and moment != "help":
        said_no = [q for q, in query("SELECT said FROM wondered WHERE answer='no' AND at>=?", (now().date().isoformat(),))]
        if normalize(text) in [normalize(q) for q in said_no]:
            return None
    return moment

def wonder(text, least=0):
    """(what to say, the question to show), or None when the model finds nothing hard in the sentence."""
    moment = would_ask(text, least)
    if not moment:
        return None
    query("INSERT INTO wondered(moment, said, at) VALUES(?,?,?)", (moment, text, now().isoformat()))
    asked = query("SELECT MAX(id) FROM wondered")[0][0]
    return WONDER[moment][0], {"wondered": asked, "moment": moment, "said": text}

def explain(text):
    """For the family: what would happen after this sentence, and why. Nothing is saved or sent."""
    if calls_for_help(text):
        return "A fixed rule sees a call for help, so the help window opens and you're told straight away."
    if about_medicine(text):
        return "It's about medicine, so it always gets the careful answer from the saved record."
    moment = moment_of(text)
    if moment:
        why = "A fixed rule knows these words." if phrases.moment(text) else "It's close to words you've taught."
        return f"{WONDER[moment][1]}. {why} They get a kind answer or their own message, and you're told."
    chances, moment = meaning.chances(text), would_ask(text)
    if not chances:
        return "No fixed rule knows these words, and the model isn't running here."
    if moment:
        return f"It would ask: “{WONDER[moment][0]}” The model is {min(.99, 1 - chances['none']):.0%} sure this is a hard moment. Nothing happens unless they say yes" + (
            f", or don't answer for {SILENCE} minutes." if moment == "help" else ".")
    return f"Nothing hard in it: the model is {min(.99, chances['none']):.0%} sure of that. It gets an everyday answer."

def wondered_yes(asked):
    """They said yes. A feeling is remembered as their own words, so next time they are not asked. A call for help never is."""
    query("UPDATE wondered SET answer='yes' WHERE id=?", (asked["wondered"],))
    if asked["moment"] == "help":
        return None
    if not taught(asked["said"]):
        teach(asked["said"], asked["moment"], "them")
    return kind_reply(asked["said"], asked["moment"])

def wondered_no(asked):
    query("UPDATE wondered SET answer='no' WHERE id=?", (asked["wondered"],))
    text = asked["said"]
    if "?" in text or " ".join(normalize(text)).startswith(ASKING):
        return earlier_reply(text) or ask_and_say(text)
    return "Okay. You can say it another way. If you want someone, tap \"I need help\"."

def check_silence():
    """No answer can mean they are not able to answer, so the family is told."""
    since = (now() - timedelta(minutes=SILENCE)).isoformat()
    for asked, said in query("SELECT id, said FROM wondered WHERE moment='help' AND answer='' AND at<=? ORDER BY id", (since,)):
        query("UPDATE wondered SET answer='silent' WHERE id=?", (asked,))
        notify(f"Please check on them. They said: {said}. I asked if they need someone, and got no answer.")

def own_report(moment):
    """Every time it was played: when, and whether they said it again within the hour (None while the hour is running)."""
    said = [(datetime.fromisoformat(at), played) for at, played in query("SELECT at, played FROM felt WHERE moment=? ORDER BY id", (moment,))]
    hour, report = timedelta(hours=1), []
    for i, (at, played) in enumerate(said):
        if played:
            again = any(at <= later <= at + hour for later, _ in said[i + 1:])
            report.append({"at": at, "again": True if again else None if now() < at + hour else False})
    return report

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
    named = [t for t in tasks if shared[t["id"]] and (shared[t["id"]] - PARTS or t["kind"] in kinds)
             and not any(shared[t["id"]] < other for other in shared.values())]
    found = named or [t for t in tasks if t["kind"] in kinds]
    if not found:
        # "what is next" / "what should I do" only when no task was mentioned
        if "next" in words or {"what", "should"} <= words or phrases.what_now(text):
            return {"intent": "next"}
        return {"intent": "other"}
    negative = phrases.not_done(text) or bool(words & {"not", "no", "haven't", "didn't", "don't", "never", "nai", "ni",
                              "will", "later"})  # "I will take it" is not done either
    asking = ("?" in text or bool(words & {"should", "can", "may"})
              or lowered.startswith(("did", "has", "have i", "have we", "do ", "does", "when", "is ", "was ", "what", "which", "how", "who", "where", "am ", "could", "will i")))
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

PATIENCE, REST = 6, 300  # seconds a person may wait for Gemini, and how long it is left alone after it was too slow
_gemini = ThreadPoolExecutor(4, "gemini")
_rest_until = 0

def understand(text, tasks):
    global _rest_until
    if os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL") and time.monotonic() >= _rest_until:
        try:
            p = clean(_gemini.submit(llm_parse, text, tasks).result(PATIENCE), tasks)
            if p:
                return p
            print("LLM answer had the wrong shape, using keywords")
        except Exception as e:
            _rest_until = time.monotonic() + REST
            print("Gemini failed or was too slow, using keywords for a while:", type(e).__name__, e)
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

def same_thing(a, b):
    """ "glasses" and "reading glasses" are the same thing. "car keys" and "house keys" are not."""
    a, b = ({w.rstrip("s") for w in name.split()} for name in (a, b))
    return a <= b or b <= a

PEOPLE = {"daughter", "son", "wife", "husband", "mother", "father", "mom", "mum", "dad", "sister", "brother", "family", "friend",
          "doctor", "nurse", "grandson", "granddaughter", "children", "parents"}

def item_memory(text):
    lost, put = phrases.lost_thing(text), phrases.put_thing(text)
    if lost and not set(lost[1].split()) & (PEOPLE | caretaker_words()):
        whose, thing = lost
        for name, place, at in query("SELECT name, place, at FROM items ORDER BY name=? DESC, rowid DESC", (thing,)):
            if same_thing(name, thing):
                day, _, clock = at.rpartition(" ")
                when = "today" if day == f"{now():%d %b}" else f"on {day}"
                return f"You told me {when} at {nice(clock)}: {name}, {place}."
        told_today = earlier_reply(text)
        if told_today:
            return told_today
        if whose == "my" or not text.lower().startswith("where"):
            notify(f"Patient is looking for: {thing}")
        ask_family(text)
        return idk()
    if put and not lost:
        query("INSERT OR REPLACE INTO items VALUES(?,?,?)", (*put, f"{now():%d %b %H:%M}"))
        return f"Okay, I've noted: {put[0]}, {put[1]}."

# ---------- everyday questions ----------
def listed(tasks, at):
    parts = ["{} at {}".format(t["name"], nice(t[at])) for t in tasks]
    return ", ".join(parts[:-1]) + (" and " if len(parts) > 1 else "") + parts[-1]

def ask_and_say(text, more=""):
    """Not known: say so, and leave the question for the family."""
    ask_family(text)
    notify_once("question-" + " ".join(normalize(text)), f"Patient asked something I can't answer: {text}")
    if set(re.findall(r"[a-z]+", text.lower())) & caretaker_words():  # never "ask Sarah" where Sarah is
        return (f"I don't know yet. I've sent {caretaker()} a message." if phone_reached() else
                f"I don't know yet. I couldn't reach {caretaker()}'s phone.") + more
    return idk() + more

def everyday(text):
    """The day, the time, today's plan, and who and where the patient is. None when it is something else."""
    kind, n, tasks = phrases.basic(text), now(), today_tasks()
    clock = nice(f"{n:%H:%M}")
    part = "night" if n.hour < 5 else "morning" if n.hour < 12 else "afternoon" if n.hour < 17 else "evening" if n.hour < 21 else "night"
    if kind == "time":
        return f"It's {clock}."
    if kind == "part":
        return f"It's {'night time' if part == 'night' else 'the ' + part}. The time is {clock}."
    if kind == "date":
        return f"Today is {n:%A}, {n.day} {n:%B %Y}."
    if kind == "plan":
        coming = [t for t in tasks if not t["done_at"] and minutes(t["time"]) > now_minutes()]
        open_ones = [t for t in tasks if not t["done_at"] and minutes(t["time"]) <= now_minutes()]
        lines = [f"Still to come today: {listed(coming, 'time')}."] if coming else []
        if open_ones:
            for t in open_ones:
                ask_family(f"Did I finish {t['name']}?", t["id"])
            lines.append(no_record(open_ones[-1]["name"], nice(open_ones[-1]["time"])))
        return "\n\n".join(lines) or "Nothing else is planned for today."
    if kind == "done":
        done = [t for t in tasks if t["done_at"]]
        return f"Written down today: {listed(done, 'done_at')}." if done else f"Nothing is written down yet today. Please ask {caretaker()}."
    if kind == "app":
        return "I'm Memory Buddy. I help you remember your day."
    if kind == "face":
        return "Tap \"Who is it?\" below, and I'll help you find out."
    if kind == "me":
        return f"Your name is {setting('patient')}." if setting("patient") else ask_and_say(text)
    if kind == "home":
        return f"Your home is {setting('home')}." if setting("home") else ask_and_say(text)
    if kind == "where":  # the app does not know this, so it never guesses "at home"
        home = f" Your home is {setting('home')}." if setting("home") else ""
        return f"I can't see where you are.{home} If you want someone to come, tap \"I need help\"."
    return who_is(text)

def who_is(text):
    s = phrases.plain(text)
    m = (re.match(r"(?:who is|do i know) (?:my )?(.+)$", s) or re.match(r"is ([a-z ]+?) my [a-z]+$", s)
         or re.match(r"what is (?:the name of )?my ([a-z]+)(?:'s)?(?: name| called)?$", s))
    if not m or (s.startswith("what") and "name" not in s and "called" not in s):
        return None
    person = m[1].removesuffix("'s")
    if set(person.split()) & caretaker_words():
        if setting("name") and relation():
            return f"{family_name()} is your {relation()}."
        return f"{family_name()} helps take care of you."
    if set(person.split()) & (PEOPLE - {"doctor", "nurse"}) or s.startswith(("who is", "do i know")) and len(person.split()) <= 2:
        return ask_and_say(text, " You can also look in People, below.")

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

ASKING = ("did ", "have ", "when", "where", "what", "who", "why ", "how", "is ", "are ", "am ", "can ", "could ", "should ", "will ",
          "do ", "does ", "has ", "was ", "which ")

def reply(text):
    """Returns (answer, task_to_confirm). Answers are built only from saved records."""
    greeting = " ".join(normalize(text))
    saved = find_saved(text)
    known = None if saved else everyday(text)
    chat = small_talk(text)
    if chat and not saved and not known:
        return chat, None
    if "?" in text or greeting.startswith(("did ", "have ", "when", "where", "what", "who")):
        track_repeat(greeting, text)
    if saved:
        return "{who} says: {answer}".format(who=family_name(), answer=saved["reply"]), None
    theirs = None if known else taught(text)
    if not known and not theirs and (phrases.lost_thing(text) or phrases.put_thing(text)):
        wondered = wonder(text, .75)  # "my legs have gone from under me" is not about where things are
        if wondered:
            return wondered
    answer = known or (None if theirs else item_memory(text))
    if answer:
        return answer, None
    moment, medicine = moment_of(text), about_medicine(text)
    asks_about_medicine = medicine and ("?" in text or phrases.unsure(text) or re.search(r"\b(?:did|have|should|can) i\b", greeting))
    if (moment or phrases.needs_something(text)) and not asks_about_medicine:
        return kind_reply(text, moment), None
    if phrases.ask_about_amount(text):
        return ask_and_say(text, " Don't take any more until you've asked."), None
    tasks, current = today_tasks(), now_minutes()
    if phrases.did_it(text):
        due = [t for t in tasks if not t["done_at"] and 0 <= current - minutes(t["time"]) <= 180]
        if due:
            return "Let me check before I save it.", closest(due, current)
    if keyword_parse(text, tasks)["intent"] == "other":
        wondered = wonder(text)  # our own model answers at once, so a hard moment never waits for Gemini
        if wondered:
            return wondered
    p = understand(text, tasks)
    if about_medicine(text) and p["intent"] in ("other", "next"):  # the AI did not see it: medicine always gets the careful answer
        p = keyword_parse(text, tasks)
    found = [t for t in tasks if t["id"] in p.get("ids", [])]
    intent = p.get("intent")
    if found and intent == "done" and phrases.not_done(text):
        intent = "not_done"
    medicine = about_medicine(text) or any(t["kind"] == "medicine" for t in found)
    before_taking = " Don't take it until you've asked."
    if medicine and (not found or phrases.LOOKS & set(normalize(text)) - {w for t in tasks for w in normalize(t["name"])}):
        # nothing like "the white pill" is on the schedule, so no record can be about it
        return ask_and_say(text, before_taking), None
    if phrases.unsure(text) and (medicine or intent != "done") or medicine and greeting.startswith(ASKING):
        intent = "ask" if found else intent  # a doubt is a question, whatever the rest of the sentence sounds like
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
        open_ones = [t for t in found if not t["done_at"]]
        past = [t for t in open_ones if minutes(t["time"]) <= current]
        recorded = [t for t in found if t["done_at"] and t["kind"] == "medicine"]  # comes before one that is hours away
        t = closest(past or recorded or open_ones or found, current)
        if not t["done_at"] and not past:
            return f"It's not time for {t['name']} yet. It is at {nice(t['time'])}.", None
        if t["kind"] != "medicine":
            return "Okay. I have not marked {task} as done. Please do it when you can.".format(task=t["name"]), None
        if t["done_at"]:  # it was written down before, and now they say they did not take it
            ask_family(text)
            notify_once(f"unsure-{t['id']}", f"Patient said: {text}")
            return f"{told(t)} Please ask {caretaker()} before you take any more.", None
        ask_family(f"Did I finish {t['name']}?", t["id"])
        notify_once(f"ask-{t['id']}", f"Patient said: {text}")
        return f"Okay. I have not marked {t['name']} as done. Please ask {caretaker()} before you take it.", None
    if intent == "ask" and found:
        relevant = [t for t in found if t["done_at"] or minutes(t["time"]) <= current]
        coming = [t for t in found if not t["done_at"] and minutes(t["time"]) > current]
        s = phrases.plain(text)
        if relevant and coming and all(t["done_at"] for t in relevant) and re.search(r"\bwhen (?:is|do|can|should|will)\b|\btime for\b|\bwhat time\b|\bnext\b", s):
            relevant = []
            found = coming
        if not relevant:
            return "Not time yet. {task} is at {at}.".format(task=found[0]["name"], at=nice(found[0]["time"])), None
        lines = []
        # say what is NOT recorded first, so the answer never opens with "Yes" when something is unknown
        for t in sorted(relevant, key=lambda t: bool(t["done_at"])):
            if t["done_at"]:
                more = f" Please ask {caretaker()} before you take any more." if t["kind"] == "medicine" and (
                    phrases.TAKING_MORE.search(s) or phrases.unsure(text)) else ""
                lines.append(told(t, f" ({nice(t['time'])})") + more)
            else:
                notify_once(f"ask-{t['id']}", "Patient asked about {task}; nothing recorded.".format(task=t["name"]))
                ask_family("Did I finish {task}?".format(task=t["name"]), t["id"])
                extra = before_taking if t["kind"] == "medicine" else ""
                about = f"{t['name']} ({nice(t['time'])}):"
                if re.search(r"\bwhat time\b|\bwhen (?:is|was)\b", s):  # the time is known, only "done or not" is unknown
                    about = f"{t['name']} is planned for {nice(t['time'])}. Is it done?"
                lines.append(f"{about} {idk()}{extra}")
        return "\n\n".join(lines), None
    wondered = wonder(text)
    if wondered:
        return wondered
    if "?" in text or greeting.startswith(ASKING):  # speech has no question marks
        told_today = earlier_reply(text)
        if told_today:
            return told_today, None
        # a real question we cannot answer from records: say so and tell the caretaker
        return ask_and_say(text), None
    # not understood and not a question: be kind, do not alert the caretaker
    return "I'm not sure I understood. You can say it another way. If you want someone, tap \"I need help\".", None

# ---------- patterns over weeks ----------
# Built only from what Memory Buddy already records, so nobody has to type numbers in. These are what the patient
# said and did with the app, not medical measurements.
def patterns(days=7):
    """One row per day, oldest first, for the last `days` days including today."""
    today = now().date()
    start = today - timedelta(days=days - 1)
    first = start.isoformat()
    tasks = [dict(zip(("id", "name", "kind", "time"), r)) for r in query("SELECT id, name, kind, time FROM tasks WHERE active=1")]
    done = set(query("SELECT task_id, day FROM done WHERE day>=?", (first,)))
    since = query("SELECT MIN(day) FROM done")[0][0] or today.isoformat()  # before the first record there is nothing to count
    asked, feelings, helps = {}, {}, {}
    for q, at in query("SELECT q, at FROM asks WHERE at>=?", (first,)):
        if not q.startswith("feeling-"):
            asked.setdefault(at[:10], []).append(q)
    for day, n in query("SELECT substr(at, 1, 10), COUNT(*) FROM felt WHERE at>=? GROUP BY 1", (first,)):
        feelings[day] = n
    for day, n in query("SELECT day, COUNT(*) FROM questions WHERE task_id=? AND day>=? GROUP BY day", (HELP, first)):
        helps[day] = n
    rows = []
    for i in range(days):
        day = start + timedelta(days=i)
        key = day.isoformat()
        # today only counts what was already due, so a morning never looks like a bad day
        due = [] if key < since else [t for t in tasks if day < today or minutes(t["time"]) + 30 <= now_minutes()]
        missing = [t for t in due if (t["id"], key) not in done]
        rows.append({"day": key, "planned": len(due), "done": len(due) - len(missing),
                     "missing": [t["name"] for t in missing],
                     "medicine_missing": sum(t["kind"] == "medicine" for t in missing),
                     "questions": len(asked.get(key, [])), "asked": asked.get(key, []),
                     "feelings": feelings.get(key, 0), "help": helps.get(key, 0)})
    return rows

def _median(values):
    values = sorted(values)
    n = len(values)
    return 0 if not n else values[n // 2] if n % 2 else (values[n // 2 - 1] + values[n // 2]) / 2

def stand_out(rows):
    """Days that look different from the others, in plain words. Needs a few days to compare with."""
    if len([r for r in rows if r["planned"] or r["questions"] or r["feelings"]]) < 4:
        return []
    usual = {k: _median([len(r["missing"]) if k == "missing" else r[k] for r in rows])
             for k in ("missing", "questions", "feelings")}
    notes, counted = [], [r for r in rows if r["planned"]]
    for name in sorted({n for r in rows for n in r["missing"]}):
        times = sum(name in r["missing"] for r in rows)
        if times >= 3 and times >= len(counted) / 5:
            notes.append(f"{name} was not recorded on {times} of {len(counted)} days.")
    for r in rows:
        if r["day"] == now().date().isoformat():
            continue  # today is not over yet
        label = datetime.fromisoformat(r["day"]).strftime("%a %d %b")
        said = []
        if len(r["missing"]) >= max(2, usual["missing"] + 2):
            said.append(f"{len(r['missing'])} tasks not recorded, more than usual")
        if r["medicine_missing"] >= 2:
            said.append("no medicine recorded")
        if r["feelings"] >= max(2, usual["feelings"] + 2):
            said.append(f"said they felt worried, sad or alone {r['feelings']} times")
        if r["questions"] >= max(5, usual["questions"] * 2):
            said.append(f"asked {r['questions']} questions, more than usual")
        if r["help"]:
            said.append("asked for help")
        if said:
            notes.append(f"{label}: " + "; ".join(said) + ".")
    return notes

def totals(rows):
    asked = [q for r in rows for q in r["asked"]]
    top = max(set(asked), key=asked.count) if asked else ""
    medicine = sum(r["medicine_missing"] for r in rows)
    return {"days": len(rows), "planned": sum(r["planned"] for r in rows), "done": sum(r["done"] for r in rows),
            "medicine_not_recorded": medicine, "questions": len(asked), "most_asked": top,
            "most_asked_times": asked.count(top) if top else 0, "help_days": sum(bool(r["help"]) for r in rows),
            "hard_feelings": sum(r["feelings"] for r in rows)}

def plain_summary(rows):
    """The summary written from the numbers alone. Also what is shown when Gemini can't answer."""
    t = totals(rows)
    lines = [f"Over the last {t['days']} days, {t['done']} of {t['planned']} planned tasks were recorded as done"
             + (f" ({round(100 * t['done'] / t['planned'])}%)." if t["planned"] else ".")]
    lines.append(f"Medicine was not recorded {t['medicine_not_recorded']} times." if t["medicine_not_recorded"]
                 else "Every medicine was recorded.")
    if t["questions"]:
        lines.append(f"They asked {t['questions']} questions. The most common was \"{t['most_asked']}\" "
                     f"({t['most_asked_times']} times).")
    if t["hard_feelings"]:
        lines.append(f"They said they felt worried, sad or alone {t['hard_feelings']} time{'s' if t['hard_feelings'] > 1 else ''}.")
    if t["help_days"]:
        lines.append(f"They asked for help on {t['help_days']} day{'s' if t['help_days'] > 1 else ''}.")
    lines.append("These are counts of what the patient told Memory Buddy, not medical measurements.")
    return " ".join(lines)

def ai_summary(rows):
    """A short note for a doctor's visit, written by Gemini from the numbers only. Returns (text, by_gemini)."""
    plain = plain_summary(rows)
    if not (os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL")):
        return plain, False
    facts = {"totals": totals(rows), "days_that_stand_out": stand_out(rows)}
    prompt = f"""You help a family caregiver prepare for a doctor's visit for someone with early dementia.
Facts from a memory-aid app, counted from what the patient told it: {json.dumps(facts)}
Write 4 to 6 short, plain sentences for the doctor. Use only these facts and numbers. Do not diagnose, do not explain
causes, do not advise about medicine. Mention any days that stand out. End by saying these are the patient's own
reports to the app, not measurements. Return JSON: {{"summary": "..."}}"""
    try:
        from google import genai
        client = genai.Client(http_options={"timeout": 20000})
        for model in [m.strip() for m in os.environ["GEMINI_MODEL"].split(",") if m.strip()]:
            try:
                res = client.models.generate_content(model=model, contents=prompt,
                                                     config={"response_mime_type": "application/json"})
                text = json.loads(res.text).get("summary", "")
                if isinstance(text, str) and 40 <= len(text.strip()) <= 1500:
                    print("Summary written by Gemini:", model)
                    return text.strip(), True
            except Exception as e:
                print(f"{model} did not write the summary:", e)
    except Exception as e:
        print("Gemini unavailable for the summary:", e)
    return plain, False

def add_example_weeks(days=28):
    """Made-up history for a demo, clearly marked as an example on the page. Never used for real families."""
    import random
    rnd = random.Random(7)
    if not query("SELECT 1 FROM tasks WHERE active=1 LIMIT 1"):
        add_example_day()
    tasks = query("SELECT id, kind, time, name FROM tasks WHERE active=1")
    today = now().date()
    questions = ["where are my glasses", "when is lunch", "where is my daughter", "what day is it"]
    con = db()
    with con:
        for back in range(1, days):
            day = today - timedelta(days=back)
            key, recent = day.isoformat(), back <= 7
            for task_id, kind, time, name in tasks:
                chance = 0.93 if kind != "medicine" else 0.9
                if recent and "night" in name.lower():
                    chance = 0.35  # a pattern for the demo: night medicine slipping this week
                if rnd.random() < chance:
                    h, m = map(int, time.split(":"))
                    con.execute("INSERT OR IGNORE INTO done VALUES(?,?,?)", (task_id, key, f"{h:02}:{min(m + 7, 59):02}"))
            for _ in range(rnd.randint(1, 5 if recent else 3)):
                con.execute("INSERT INTO asks VALUES(?,?)", (rnd.choice(questions), f"{key}T{rnd.randint(9, 20):02}:00:00+06:00"))
            for _ in range(rnd.choice([0, 0, 1, 1, 2, 3] if recent else [0, 0, 0, 1])):
                con.execute("INSERT INTO felt(moment, said, at, played) VALUES(?,?,?,?)",
                            ("worried", "I feel worried", f"{key}T18:30:00+06:00", 0))
        help_day = (today - timedelta(days=3)).isoformat()
        con.execute("INSERT INTO questions(q, task_id, day, asked, closed) VALUES(?,?,?,?,1)", ("I need help", HELP, help_day, "19:10"))
    con.close()
    save_setting("example_weeks", today.isoformat())
