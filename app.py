import os, io, re, html
from datetime import time as clock
from pathlib import Path
import streamlit as st
from streamlit.components.v1 import declare_component
import core, watcher
from core import nice
from gtts import gTTS
import speech_recognition as sr

st.set_page_config(page_title="Memory Buddy", page_icon="💚", initial_sidebar_state="collapsed")
HERE = Path(__file__).parent
watcher.start()  # missed-task alerts and the daily summary

core.load_settings()
PHONE = re.sub(r"[^0-9+]", "", core.setting("phone"))
memory_lens = declare_component("memory_lens", path=HERE / "memory-lens" / "dist")
LATE = 30  # minutes after its time when a task moves from "Now" to "Not recorded"
page = st.session_state.setdefault("page", "patient")
css = "".join((HERE / f).read_text(encoding="utf-8")
              for f in (["style.css", "caregiver.css"] if page == "caregiver" else ["style.css"]))
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

def show(markup):
    st.markdown(markup, unsafe_allow_html=True)

# One shape for every state: a full ring is written down (with a tick once the caregiver has checked it),
# an open ring is not,
# two linked rings mean the caregiver has been told. Words always say the same thing.
RING = {"done": "yes", "told": "told", "due": "now", "late": "open", "later": "later"}

def ring(kind):
    return f"<span class='ring {kind}' aria-hidden='true'></span>"

def answer_ring(text):
    """Pick the ring for an answer. If any part is unknown, the ring stays open."""
    if text.startswith((f"{core.FAMILY} says: ", f"{core.FAMILY} told me at ")):
        return "two"
    if core.IDK in text or "no record" in text:
        return "open"
    if re.match(r"Yes\. |You told me|Thank you\. I've noted|Okay, I've noted", text):
        return "yes" if all(line.startswith("Yes. ") for line in text.split("\n\n")) else "told"
    return ""

def go(name, view="album"):
    st.session_state.page, st.session_state.lens_view = name, view
    st.session_state.lens_turn = st.session_state.get("lens_turn", 0) + 1  # tells Memory Lens to move, even if open
    st.session_state.unlocked = st.session_state.show_details = False  # leaving the caregiver page always locks it again

def speak(text):
    try:
        audio = io.BytesIO()
        gTTS(text, lang="en").write_to_fp(audio)
        st.audio(audio.getvalue(), format="audio/mp3", autoplay=True)
    except Exception:
        st.caption("Voice isn't available right now.")

def bring_into_view(key):
    """Scroll to something new, however far down the page the person is."""
    st.html(f"""<script>/* {os.urandom(8).hex()} makes it run every time */
        setTimeout(() => document.querySelector(".st-key-{key}")?.scrollIntoView({{block: "start",
            behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"}}), 250)
        </script>""", unsafe_allow_javascript=True)

def state(t):
    """'done', 'due' (now), 'late' (its time passed, nothing recorded) or 'later'."""
    past = core.now_minutes() - core.minutes(t["time"])
    if t["done_at"]:
        return "done"
    return "later" if past < 0 else "due" if past <= LATE else "late"

def set_answer(text, task=None, voice=None):
    """`voice` is the id of a saved answer that was recorded by the family."""
    st.session_state.answer, st.session_state.pending, st.session_state.voice = text, task, voice
    st.session_state.say = text
    st.session_state.answered_at = core.last_change()

def say_again():
    st.session_state.say = st.session_state.answer

def respond(text):
    answer, task = core.reply(text)
    saved = core.find_saved(text)
    set_answer(answer, task, saved["id"] if saved and saved["has_voice"] else None)

def yes_or_unsure(task, key):
    """The two big answers to "did you do it?". Used by the reminder and after speaking."""
    yes, unsure = st.columns(2)
    if yes.button("Yes, I did", key=f"yes_{key}", type="primary", width="stretch"):
        core.mark_done(task)
        set_answer("Thank you. I've noted it.")
        st.rerun()
    if unsure.button("Not sure", key=f"unsure_{key}", width="stretch"):
        core.notify_once(f"unsure-{task['id']}", f"Patient was unsure about {task['name']}")
        core.ask_family(f"Did I finish {task['name']}?", task["id"])
        extra = " Don't take it until you've asked." if task["kind"] == "medicine" else ""
        set_answer(core.IDK + extra)
        st.rerun()

def outdated():
    """True when the caregiver has undone or answered something since the answer on the screen was given."""
    return (st.session_state.get("answer") and not st.session_state.get("pending")
            and st.session_state.get("answered_at") != core.last_change())

@st.fragment(run_every="10s")
def family_reply():
    """When the caregiver answers a question, it appears here by itself and stays until it is put away."""
    if outdated():
        st.rerun()  # clears the old "I don't know"; both buttons below use callbacks, so no tap is lost
    new = core.new_reply()
    if not new:
        return
    text = f"{core.FAMILY} says: {new['reply']}"
    with st.container(key="family"):
        show(f"<div class='answer two' role='status'>{ring('two')}<small>You asked: {html.escape(new['q'])}</small>"
             f"{html.escape(text)}</div>")
        heard = f"heard_{new['id']}"
        first = heard not in st.session_state
        st.button("Hear it again", key=f"hear_{new['id']}", width="stretch",
                  on_click=st.session_state.update, args=({heard: False},))
        st.button("Thank you", key=f"thanks_{new['id']}", type="primary", width="stretch",
                  on_click=core.close_question, args=(new["id"],))
        if not st.session_state.get(heard):
            st.session_state[heard] = True
            speak(text)
        if first:
            bring_into_view("family")

@st.fragment(run_every="60s")
def today_line():
    n = core.now()
    show(f"<div class='date'>{n:%A}, {n.day} {n:%B} · {nice(f'{n:%H:%M}')}</div>")

@st.fragment(run_every="60s")
def now_card():
    n = core.now()
    tasks = core.today_tasks()
    due = [t for t in tasks if state(t) == "due"]
    upcoming = [t for t in tasks if state(t) == "later"]
    with st.container(key="now"):
        if due:
            t = due[0]
            warn = (f"<div class='warn'>Not sure if you took it? Please ask {html.escape(core.CARETAKER)} "
                    "before taking it again.</div>") if t["kind"] == "medicine" else ""
            show(f"<div class='now slim'>{ring('now')}<div><small>It's time for</small>"
                 f"<b>{html.escape(t['name'])}</b></div></div>")
            if not st.session_state.get("pending"):  # never ask two questions at once
                show("<div class='ask'>Have you done it?</div>")
                yes_or_unsure(t, f"now{t['id']}")
            show(warn)
            key = f"spoken_{n.date()}_{t['id']}"
            if key not in st.session_state:
                st.session_state[key] = True
                speak(f"It's time for {t['name']}")
        elif upcoming:
            t = upcoming[0]
            show(f"<div class='now slim'>{ring('later')}<div><small>Next, at {nice(t['time'])}</small>"
                 f"<b>{html.escape(t['name'])}</b></div></div>")
        elif not tasks:
            show(f"<div class='now slim'>{ring('later')}<div><b>Nothing is planned yet</b>"
                 "<small>A caregiver can help.</small></div></div>")
            if st.button("Set up the day", key="setup", type="primary", width="stretch"):
                go("caregiver")
                st.rerun()
        else:
            show(f"<div class='now slim'>{ring('yes')}<div><small>For today</small>"
                 "<b>Nothing else is planned</b></div></div>")
    if outdated():  # checked last, so a tap on the buttons above is never lost
        st.rerun()

@st.fragment(run_every="60s")
def today_list():
    rows = {"Morning": "", "Afternoon": "", "Evening": ""}
    for t in core.today_tasks():
        s = state(t)
        label = {"done": "Done and checked" if t["checked"] else f"You told me {nice(t['done_at'])}" if t["done_at"] else "", "due": "Now",
                 "late": "Not recorded", "later": "Later"}[s]
        part = "Morning" if t["time"] < "12:00" else "Afternoon" if t["time"] < "17:00" else "Evening"
        rows[part] += (f"<div class='row {s}'>{ring(RING['told' if s == 'done' and not t['checked'] else s])}"
                       f"<div><b>{html.escape(t['name'])}</b>"
                       f"<span class='soft'><i>{nice(t['time'])} ·</i> <i>{label}</i></span></div></div>")
    st.header("Today", anchor=False)
    show("".join(f"<div class='part'>{part}</div>{r}" for part, r in rows.items() if r)
         or "<p class='soft'>Nothing is planned yet.</p>")

@st.dialog("Getting help")
def help_dialog(sent):
    who = html.escape(core.CARETAKER)
    if sent:
        msg = f"I've sent a message to {who}. If it's urgent, please call someone now."
    else:
        msg = f"I couldn't send a message to {who}. Please call someone now."
    kind = "two" if sent else "open"
    show(f"<div class='helpmsg {kind}'>{ring(kind)}{msg}</div>")
    if PHONE:
        show(f"<a class='call' href='tel:{PHONE}'>Call {who}</a>")
    if st.button("Close", width="stretch"):
        st.rerun()
    speak(html.unescape(msg))

def patient():
    with st.container(key="topbar", horizontal=True):
        show(f"<div class='brand'>{ring('two')}Memory Buddy</div>")
        st.button("Caregiver", on_click=go, args=("caregiver",))
    hour = core.now().hour
    st.title("Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening", anchor=False)
    today_line()
    if outdated():
        st.session_state.answer = None
    # Asking is always first and "now" always follows, so both are in the same place every day.
    with st.container(key="talk"):
        with st.container(key="askcard"):
            clip = st.audio_input("Tap the microphone, speak, then tap stop", label_visibility="collapsed")
            show("<div class='talk'>Ask me or tell me<span>Tap and speak</span></div>")
        box = st.container(key="answer")
        if clip and st.session_state.get("last_clip") != hash(clip.getvalue()):
            st.session_state.last_clip = hash(clip.getvalue())
            try:
                r = sr.Recognizer()
                with sr.AudioFile(clip) as source:
                    heard = r.recognize_google(r.record(source), language="en-US")
                respond(heard)
            except Exception as e:
                print("Voice error:", e)
                set_answer("Sorry, I didn't catch that. Please try again.")
            st.rerun()  # redraw the reminder above, which may have the same question
        with box:
            if st.session_state.get("answer"):
                kind = answer_ring(st.session_state.answer)
                safe = html.escape(st.session_state.answer).replace("\n", "<br>")
                show(f"<div class='answer {kind}' role='status'>{ring(kind) if kind else ''}{safe}</div>")
                if st.session_state.get("voice"):
                    st.button("Hear it again", key="again", width="stretch", on_click=say_again)
            task = st.session_state.get("pending")
            if task:
                st.subheader(f"Did you finish {task['name']} ({nice(task['time'])})?", anchor=False)
                yes_or_unsure(task, "pending")
            if st.session_state.get("say"):
                said, voice = st.session_state.pop("say"), st.session_state.get("voice")
                recording = core.voice_of(voice) if voice else None
                if recording:
                    st.audio(recording, format="audio/wav", autoplay=True)  # the family's own voice
                else:
                    speak(said)
                bring_into_view("answer")
    family_reply()
    now_card()
    with st.container(key="more"):
        show("<div class='soft'>Or tap a question</div>")
        with st.container(key="ideas", horizontal=True):
            for idea in ("What is next?", "Did I take my medicine?", "Where are my glasses?"):
                st.button(idea, key=f"idea_{idea}", on_click=respond, args=(idea,))
        with st.expander("Prefer to type?"):
            with st.form("talk_form", clear_on_submit=True, border=False):
                text = st.text_input("Type here")
                if st.form_submit_button("Send", width="stretch") and text.strip():
                    respond(text.strip())
                    st.rerun()
    today_list()
    help_bar()

PLACES = (("My day", "patient", "album"), ("My people", "people", "album"),
          ("Who is with me?", "people", "scan"), ("Practice names", "people", "practice"))

def help_bar():
    """The same bar on every patient screen: where to go, and help. It never moves."""
    here = (page, st.session_state.get("lens_view", "album") if page == "people" else "album")
    with st.container(key="helpbar"):
        with st.container(key="places", horizontal=True):
            for label, name, view in PLACES:
                active = here == (name, view)
                with st.container(key=f"place_{'day' if name == 'patient' else view}{'_here' if active else ''}"):
                    st.button(label, key=f"go_{name}_{view}", width="stretch", on_click=go, args=(name, view))
        if st.button("I need help", key="help", type="primary", width="stretch"):
            with st.spinner("Sending a message…"):
                sent = core.notify("HELP: the patient pressed the help button!")
            help_dialog(sent)

def lens_moved():
    """Memory Lens can move by itself, for example "View my people" after a photo. Keep the bar in step with it."""
    st.session_state.lens_view = st.session_state.memory_lens["view"]

def people():
    """Memory Lens fills the screen above the help button. It runs in the browser, so photos stay on this device."""
    with st.container(key="people_page"):
        memory_lens(view=st.session_state.get("lens_view", "album"), turn=st.session_state.get("lens_turn", 0),
                    key="memory_lens", default=None, on_change=lens_moved)
    help_bar()

def row(icon, title, note, pill="", needs=False):
    return (f"<div class='row{' needs' if needs else ''}'>{icon}<div><b>{html.escape(title)}</b><span class='stamp'>{html.escape(note)}</span></div>"
            + (f"<span class='pill'>{pill}</span>" if pill else "") + "</div>")

@st.fragment(run_every="15s")
def questions():
    """What the patient asked and the app could not answer. A reply appears on the patient's screen."""
    waiting = core.open_questions()
    if not waiting:
        return
    st.header("Waiting for your answer", anchor=False)
    for q in waiting:
        i = q["id"]
        with st.container(key=f"question_{i}"):
            show(row(ring("open"), q["q"], f"Asked at {nice(q['asked'])}"))
            if q["task"]:
                yes, no = st.columns(2)
                if yes.button("Yes, it's done", key=f"qyes_{i}", type="primary", width="stretch"):
                    core.send_reply(q, f"Yes, {q['task']} is done.", done=True)
                    st.rerun()
                if no.button("Not yet", key=f"qno_{i}", width="stretch"):
                    core.send_reply(q, f"Not yet. {q['task']} is not done.")
                    st.rerun()
            with st.form(f"qform_{i}", border=False):
                text = st.text_input("Or write your own reply" if q["task"] else "Your reply", key=f"qtext_{i}")
                if st.form_submit_button("Send reply", width="stretch") and text.strip():
                    core.send_reply(q, text)
                    st.rerun()

def details():
    """Name, phone and alerts. Anything set on the server is shown as already done."""
    with st.expander("Your details and alerts", icon=":material/notifications:",
                     expanded=st.session_state.get("show_details", False)):
        with st.form("details", border=False):
            name = st.text_input("Your name, as they know you", value=core.setting("name"), placeholder="Sarah")
            phone = st.text_input("Your phone number, for the Call button", value=core.setting("phone"),
                                  placeholder="+8801XXXXXXXXX")
            if st.form_submit_button("Save details", width="stretch"):
                core.save_setting("name", name)
                core.save_setting("phone", phone)
                st.session_state.show_details = True
                st.rerun()
        topic = core.setting("topic")
        if not topic:
            show("<p class='soft'>Get a message on your phone when they need help, miss a task or ask you something.</p>")
            if st.button("Turn on alerts", type="primary", width="stretch"):
                core.save_setting("topic", core.new_topic())
                st.session_state.show_details = True
                st.rerun()
            return
        show("<p>1. Install the free <b>ntfy</b> app on your phone.<br>2. In it, subscribe to this name. "
             "Keep it private: anyone who has it can read the alerts.</p>")
        st.code(topic, language=None)
        if st.button("Send a test alert", width="stretch", on_click=st.session_state.update, args=({"show_details": True},)):
            show("<p>Sent. It should be on your phone now.</p>" if core.notify("This is a test alert from Memory Buddy.")
                 else "<div class='flag' role='alert'>The alert could not be sent. Please try again in a minute.</div>")

def saved_answers():
    """Questions that come up again and again, answered in the family's own words and voice."""
    st.header("Answers in your voice", anchor=False)
    show("<p class='soft'>For questions that come up again and again. Memory Buddy answers with your words, "
         "in your own voice if you record it.</p>")
    n = st.session_state.get("saves", 0)  # new keys after each save give an empty form
    with st.expander("Add an answer", icon=":material/add:"):
        with st.form("save_answer", border=False):
            q = st.text_area("The question. Put other ways of asking it on new lines", key=f"save_q{n}",
                             placeholder="When are you coming home?\nWhat time will you be home?")
            text = st.text_input("Your answer", key=f"save_text{n}", placeholder="I'll be home at six, after work.")
            clip = st.audio_input("Say your answer (optional)", key=f"save_clip{n}")
            if st.form_submit_button("Save answer", type="primary", width="stretch"):
                problem = core.save_answer(q, text, clip.getvalue() if clip else None)
                if problem:
                    show(f"<div class='flag' role='alert'>{problem}</div>")
                else:
                    st.session_state.saves = n + 1
                    st.rerun()
        show("<p class='soft'>Recordings are kept with the schedule, where this app runs.</p>")
    for a in core.saved_answers():
        with st.container(key=f"said_answer_{a['id']}", horizontal=True):
            show(row(ring("two"), a["q"].splitlines()[0], a["reply"] + (" · your voice" if a["has_voice"] else "")))
            st.button("Remove", key=f"drop_{a['id']}", on_click=core.remove_answer, args=(a["id"],))

def caregiver():
    with st.container(key="topbar", horizontal=True):
        show(f"<div class='brand'>{ring('two')}Memory Buddy</div>")
        st.button("Back to patient", on_click=go, args=("patient",))
    st.title("Caregiver", anchor=False)
    if not core.setting("pin"):
        show("<p class='soft'>Choose a PIN, so only you can change the day. You will need it each time.</p>")
        with st.form("choose_pin"):
            new = st.text_input("Choose a PIN (at least 4 characters)", type="password")
            if st.form_submit_button("Save PIN", type="primary", width="stretch"):
                if len(new.strip()) >= 4:
                    core.choose_pin(new.strip())
                    st.session_state.unlocked = core.pin_ok(new.strip())
                    st.rerun()
                st.error("Please use at least 4 characters.")
        return
    if not st.session_state.get("unlocked"):
        with st.form("pin"):
            typed = st.text_input("PIN", type="password")
            if st.form_submit_button("Open", type="primary", width="stretch"):
                if core.pin_ok(typed.strip()):
                    st.session_state.unlocked = True
                    st.rerun()
                st.error("That PIN isn't right.")
        return

    with st.container(key="care"):
        if not core.setting("topic"):
            show("<div class='flag' role='alert'>Alerts are not reaching your phone yet, including calls for help. "
                 "Turn them on below, under Your details and alerts.</div>")
        questions()
        with st.expander("Add a task", icon=":material/add:"):
            with st.form("add", clear_on_submit=True, border=False):
                name = st.text_input("Task name", placeholder="e.g. Lunch, Night medicine")
                left, right = st.columns(2)
                kind = left.selectbox("Type", list(core.KINDS), format_func=str.capitalize)
                time = right.time_input("Time", value=clock(9, 0))
                if st.form_submit_button("Add to daily schedule", type="primary", width="stretch") and name.strip():
                    core.add_task(name.strip(), kind, f"{time:%H:%M}")
        details()
        tasks = core.today_tasks()
        if not tasks:
            st.header("Start here", anchor=False)
            show("<p class='soft'>Add your own tasks above, or try the app with an example day of meals, medicine and "
                 "prayer. You can remove anything later.</p>")
            st.button("Add an example day", type="primary", width="stretch", on_click=core.add_example_day)
        missed = [t for t in tasks if state(t) == "late"]
        show("<div class='stats'>"
             f"<div>{ring('yes')}<b>{sum(state(t) == 'done' for t in tasks)}</b>done</div>"
             f"<div>{ring('open')}<b>{len(missed)}</b>not recorded</div>"
             f"<div>{ring('later')}<b>{sum(state(t) in ('due', 'later') for t in tasks)}</b>still to come</div></div>")
        if missed:
            st.header("Please check", anchor=False)
            show("".join(row(ring("open"), t["name"], f"Due at {nice(t['time'])}", "Not recorded") for t in missed))

        said = [t for t in tasks if t["done_at"] or t["undone_at"]]
        if said:
            st.header("Said done today", anchor=False)
            show("<p class='soft'>Confirm what you have checked. Undo sets it back to not recorded, "
                 "so they are told to ask you.</p>")
        for t in said:
            with st.container(key=f"said_{t['id']}", horizontal=True):
                if t["undone_at"]:
                    at = t["undone_at"]
                    show(row(ring("open"), t["name"], f"You undid this. It said {nice(at)}"))
                    st.button("Put it back", key=f"back_{t['id']}", on_click=core.put_back, args=(t["id"], at))
                    continue
                at = t["done_at"]
                show(row(ring("yes" if t["checked"] else "told"), t["name"],
                         f"You told them at {nice(at)}" if t["by_family"]
                         else f"They said {nice(at)}" + (" · you checked it" if t["checked"] else "")))
                if not t["checked"]:
                    st.button("Confirm", key=f"confirm_{t['id']}", type="primary", on_click=core.confirm,
                              args=(t["id"], at), help=f"Confirm {t['name']}")
                st.button("Undo", key=f"undo_{t['id']}", on_click=core.undo, args=(t["id"], at), help=f"Undo {t['name']}")

        st.header("Recent alerts", anchor=False)
        alerts = ""
        for msg, sent in core.query("SELECT msg, sent FROM outbox ORDER BY id DESC LIMIT 20"):
            stamp, _, body = msg.partition(" - ")
            urgent = body.startswith("HELP:")
            alerts += row(ring("two") if sent else "", body, stamp + ("" if sent else " · not sent to your phone"), "Help" if urgent else "", urgent)
        show(alerts or "<p class='soft'>No alerts yet.</p>")

        st.header("Daily schedule", anchor=False)
        if not tasks:
            show("<p class='soft'>No tasks yet. Add the first one above.</p>")
        for t in tasks:
            with st.container(key=f"task_{t['id']}", horizontal=True):
                show(row("", t["name"], f"{nice(t['time'])} · {t['kind'].capitalize()}"))
                if st.button("Remove", key=f"remove_{t['id']}", help=f"Remove {t['name']}"):
                    core.remove_task(t["id"])
                    st.rerun()
        saved_answers()

if page == "caregiver":
    caregiver()
elif page == "people":
    people()
else:
    patient()
