import os, io, re, html
from datetime import time as clock
from pathlib import Path
import streamlit as st
import core
from core import nice
from gtts import gTTS
import speech_recognition as sr

st.set_page_config(page_title="Memory Buddy", page_icon="💚", initial_sidebar_state="collapsed")
st.markdown(f"<style>{(Path(__file__).parent / 'style.css').read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True)

PHONE = re.sub(r"[^0-9+]", "", os.getenv("CARETAKER_PHONE", ""))
LENS_URL = os.getenv("MEMORY_LENS_URL", "http://127.0.0.1:8000")
LATE = 30  # minutes after its time when a task moves from "Now" to "Not recorded"
page = st.session_state.setdefault("page", "patient")

def show(markup):
    st.markdown(markup, unsafe_allow_html=True)

def go(name):
    st.session_state.page = name
    st.session_state.unlocked = False  # leaving the caregiver page always locks it again

def speak(text):
    try:
        audio = io.BytesIO()
        gTTS(text, lang="en").write_to_fp(audio)
        st.audio(audio.getvalue(), format="audio/mp3", autoplay=True)
    except Exception:
        st.caption("Voice isn't available right now.")

def state(t):
    """'done', 'due' (now), 'late' (its time passed, nothing recorded) or 'later'."""
    past = core.now_minutes() - core.minutes(t["time"])
    if t["done_at"]:
        return "done"
    return "later" if past < 0 else "due" if past <= LATE else "late"

def set_answer(text, task=None):
    st.session_state.answer, st.session_state.pending = text, task
    st.session_state.say = text

def yes_or_unsure(task, key):
    """The two big answers to "did you do it?". Used by the reminder and after speaking."""
    yes, unsure = st.columns(2)
    if yes.button("Yes, I did", key=f"yes_{key}", type="primary", width="stretch"):
        core.mark_done(task)
        set_answer("Thank you. I've noted it.")
        st.rerun()
    if unsure.button("Not sure", key=f"unsure_{key}", width="stretch"):
        core.notify_once(f"unsure-{task['id']}", f"Patient was unsure about {task['name']}")
        extra = " Don't take it until you've asked." if task["kind"] == "medicine" else ""
        set_answer(core.IDK + extra)
        st.rerun()

@st.fragment(run_every="60s")
def now_card():
    n = core.now()
    tasks = core.today_tasks()
    due = [t for t in tasks if state(t) == "due"]
    upcoming = [t for t in tasks if state(t) == "later"]
    show(f"<div class='date'>{n:%A}, {n.day} {n:%B} · {nice(f'{n:%H:%M}')}</div>")
    with st.container(key="now"):
        if due:
            t = due[0]
            warn = (f"<div class='warn'>Not sure if you took it? Please ask {html.escape(core.CARETAKER)} "
                    "before taking it again.</div>") if t["kind"] == "medicine" else ""
            show(f"<div class='now'><span class='ic {t['kind']}'></span><div><small>It's time for</small>"
                 f"<b>{html.escape(t['name'])}</b></div></div>{warn}")
            if not st.session_state.get("pending"):  # never ask two questions at once
                show("<div class='soft'>Have you done it?</div>")
                yes_or_unsure(t, f"now{t['id']}")
            key = f"spoken_{n.date()}_{t['id']}"
            if key not in st.session_state:
                st.session_state[key] = True
                speak(f"It's time for {t['name']}")
        elif upcoming:
            t = upcoming[0]
            show(f"<div class='now'><span class='ic {t['kind']}'></span><div><small>Next, at {nice(t['time'])}</small>"
                 f"<b>{html.escape(t['name'])}</b></div></div>")
        else:
            show("<div class='now'><span class='ic heart'></span><div><small>For today</small>"
                 "<b>Nothing else is planned</b></div></div>")

@st.fragment(run_every="60s")
def today_list():
    rows = {"Morning": "", "Afternoon": "", "Evening": ""}
    for t in core.today_tasks():
        s = state(t)
        label = {"done": f"Done {nice(t['done_at'])}" if t["done_at"] else "", "due": "Now",
                 "late": "Not recorded", "later": "Later"}[s]
        part = "Morning" if t["time"] < "12:00" else "Afternoon" if t["time"] < "17:00" else "Evening"
        rows[part] += (f"<div class='row {'now-row' if s == 'due' else ''}'>"
                       f"<span class='ic {'check' if s == 'done' else 'light ' + t['kind']}'></span>"
                       f"<div><b>{html.escape(t['name'])}</b><span class='soft'>{nice(t['time'])}</span></div>"
                       f"<span class='pill {s}'>{label}</span></div>")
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
    show(f"<div class='helpmsg'>{msg}</div>")
    if PHONE:
        show(f"<a class='call' href='tel:{PHONE}'>Call {who}</a>")
    if st.button("Close", width="stretch"):
        st.rerun()
    speak(html.unescape(msg))

def patient():
    with st.container(key="topbar", horizontal=True):
        show("<div class='brand'><i class='ic heart'></i>Memory Buddy</div>")
        st.button("Caregiver", on_click=go, args=("caregiver",))
    hour = core.now().hour
    st.title("Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening", anchor=False)
    now_card()

    with st.container(key="talk"):
        show("<div class='talk'>Tell me or ask me<span>Tap, speak, then tap again to stop</span></div>")
        clip = st.audio_input("Tap the microphone, speak, then tap stop", label_visibility="collapsed")
        box = st.container()
        if clip and st.session_state.get("last_clip") != hash(clip.getvalue()):
            st.session_state.last_clip = hash(clip.getvalue())
            try:
                r = sr.Recognizer()
                with sr.AudioFile(clip) as source:
                    heard = r.recognize_google(r.record(source), language="en-US")
                set_answer(*core.reply(heard))
            except Exception as e:
                print("Voice error:", e)
                set_answer("Sorry, I didn't catch that. Please try again.")
            st.rerun()  # redraw the reminder above, which may have the same question
        with st.expander("Prefer to type?"):
            with st.form("talk_form", clear_on_submit=True, border=False):
                text = st.text_input("Type here")
                if st.form_submit_button("Send", width="stretch") and text.strip():
                    set_answer(*core.reply(text.strip()))
                    st.rerun()
        with box:
            if st.session_state.get("answer"):
                safe = html.escape(st.session_state.answer).replace("\n", "<br>")
                show(f"<div class='answer' role='status'>{safe}</div>")
            task = st.session_state.get("pending")
            if task:
                st.subheader(f"Did you finish {task['name']} ({nice(task['time'])})?", anchor=False)
                yes_or_unsure(task, "pending")
            if st.session_state.get("say"):
                speak(st.session_state.pop("say"))

    today_list()
    if LENS_URL.startswith(("http://", "https://")):
        show(f"<a class='lens' href='{html.escape(LENS_URL, quote=True)}' target='_self'><span class='ic heart'></span>"
             "<span><b>My people</b><span class='soft'>See the faces of your family</span></span></a>")

    with st.container(key="helpbar"):
        if st.button("I need help", type="primary", width="stretch"):
            with st.spinner("Sending a message…"):
                sent = core.notify("HELP: the patient pressed the help button!")
            help_dialog(sent)

def row(icon, title, note, pill="", kind=""):
    return (f"<div class='row'>{icon}<div><b>{html.escape(title)}</b><span class='stamp'>{html.escape(note)}</span></div>"
            + (f"<span class='pill {kind}'>{pill}</span>" if pill else "") + "</div>")

def caregiver():
    with st.container(key="topbar", horizontal=True):
        show("<div class='brand'><i class='ic heart'></i>Memory Buddy</div>")
        st.button("Back to patient", on_click=go, args=("patient",))
    st.title("Caregiver", anchor=False)
    pin = os.getenv("CARETAKER_PIN")
    if not pin:
        st.error("Set CARETAKER_PIN before using this page.")
        return
    if not st.session_state.get("unlocked"):
        with st.form("pin"):
            typed = st.text_input("PIN", type="password")
            if st.form_submit_button("Open", type="primary", width="stretch"):
                if typed == pin:
                    st.session_state.unlocked = True
                    st.rerun()
                st.error("That PIN isn't right.")
        return

    with st.container(key="care"):
        if not os.getenv("NTFY_TOPIC"):
            st.error("Alerts are not reaching your phone, including calls for help. "
                     "Set NTFY_TOPIC and restart (see README).")
        with st.expander("Add a task", icon=":material/add:"):
            with st.form("add", clear_on_submit=True, border=False):
                name = st.text_input("Task name", placeholder="e.g. Lunch, Night medicine")
                left, right = st.columns(2)
                kind = left.selectbox("Type", list(core.KINDS), format_func=str.capitalize)
                time = right.time_input("Time", value=clock(9, 0))
                if st.form_submit_button("Add to daily schedule", type="primary", width="stretch") and name.strip():
                    core.add_task(name.strip(), kind, f"{time:%H:%M}")
        tasks = core.today_tasks()
        missed = [t for t in tasks if state(t) == "late"]
        show("<div class='stats'>"
             f"<div><b>{sum(state(t) == 'done' for t in tasks)}</b>done</div>"
             f"<div><b>{len(missed)}</b>not recorded</div>"
             f"<div><b>{sum(state(t) in ('due', 'later') for t in tasks)}</b>still to come</div></div>")
        if missed:
            st.header("Please check", anchor=False)
            show("".join(row(f"<span class='ic light {t['kind']}'></span>", t["name"], f"Due at {nice(t['time'])}",
                             "Not recorded", "late") for t in missed))

        st.header("Recent alerts", anchor=False)
        alerts = ""
        for msg, sent in core.query("SELECT msg, sent FROM outbox ORDER BY id DESC LIMIT 20"):
            stamp, _, body = msg.partition(" - ")
            urgent = body.startswith("HELP:")
            alerts += row("", body, stamp + ("" if sent else " · not sent to your phone"), "Help" if urgent else "", "bad")
        show(alerts or "<p class='soft'>No alerts yet.</p>")

        st.header("Daily schedule", anchor=False)
        if not tasks:
            show("<p class='soft'>No tasks yet. Add the first one above.</p>")
        for t in tasks:
            with st.container(key=f"task_{t['id']}", horizontal=True):
                show(row(f"<span class='ic light {t['kind']}'></span>", t["name"], nice(t["time"])))
                if st.button("Remove", key=f"remove_{t['id']}", help=f"Remove {t['name']}"):
                    core.remove_task(t["id"])
                    st.rerun()

if page == "caregiver":
    caregiver()
else:
    patient()
