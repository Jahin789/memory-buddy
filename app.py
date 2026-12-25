import os, io, html
from datetime import datetime, timedelta
import streamlit as st
import core
from gtts import gTTS
import speech_recognition as sr

st.set_page_config(page_title="Memory Buddy", page_icon="🌼", initial_sidebar_state="collapsed")
st.markdown("""
<style>
html{font-size:22px}
.block-container{max-width:760px;padding-top:2rem}
.stButton button{width:100%;min-height:3.2em;border-radius:18px;font-size:1.05rem}
button[kind="primary"],button[data-testid="stBaseButton-primary"]{background:#C0392B;color:#fff;border:none}
.card{background:#fff;border-radius:22px;padding:1.2rem 1.4rem;margin:.8rem 0;box-shadow:0 2px 10px rgba(0,0,0,.08)}
.big{font-size:1.5rem;font-weight:600;line-height:1.4}
.soft{color:#7a6a58;font-size:.95rem}
</style>""", unsafe_allow_html=True)
page = st.sidebar.radio("Page", ["Patient", "Caretaker"])

def speak(text):
    try:
        audio = io.BytesIO()
        gTTS(text, lang="en").write_to_fp(audio)
        st.audio(audio.getvalue(), format="audio/mp3", autoplay=True)
    except Exception:
        st.caption("Voice isn't available right now.")

def nice(t):
    return datetime.strptime(t, "%H:%M").strftime("%I:%M %p").lstrip("0")

@st.fragment(run_every="60s")
def now_card():
    n = core.now()
    current = f"{n:%H:%M}"
    start = f"{n - timedelta(minutes=30):%H:%M}"
    tasks = core.today_tasks()
    due = [t for t in tasks if not t["done_at"] and start <= t["time"] <= current]
    upcoming = [t for t in tasks if not t["done_at"] and t["time"] > current]
    if due:
        t = due[0]
        extra = (f"<br><span class='soft'>Not sure if you took it? Please ask {html.escape(core.CARETAKER)} "
                 "before taking it again.</span>") if t["kind"] == "medicine" else ""
        msg = f"🔔 It's time for <b>{html.escape(t['name'])}</b>{extra}"
        key = f"spoken_{n.date()}_{t['id']}"
        if key not in st.session_state:
            st.session_state[key] = True
            speak(f"It's time for {t['name']}")
    elif upcoming:
        msg = f"Next: <b>{html.escape(upcoming[0]['name'])}</b> at {nice(upcoming[0]['time'])}"
    else:
        msg = "You're all caught up. 🌼"
    st.markdown(f"<div class='card'><div class='soft'>{n:%A, %d %B} · {nice(current)}</div>"
                f"<div class='big'>{msg}</div></div>", unsafe_allow_html=True)

@st.fragment(run_every="60s")
def today_list():
    rows = ""
    for t in core.today_tasks():
        if t["done_at"]:
            icon, extra = "✅", f" — done at {nice(t['done_at'])}"
        elif t["time"] <= f"{core.now():%H:%M}":
            icon, extra = "🕑", ""
        else:
            icon, extra = "⏳", ""
        rows += (f"<div style='font-size:1.1rem;padding:.35rem 0'>{icon} <b>{nice(t['time'])}</b>"
                 f" &nbsp; {html.escape(t['name'])}{extra}</div>")
    st.markdown(f"<div class='card'><div class='big'>Today</div>{rows}</div>", unsafe_allow_html=True)

def set_answer(text, task=None):
    st.session_state.answer, st.session_state.pending = text, task
    st.session_state.say = text

if page == "Patient":
    hour = core.now().hour
    st.markdown(f"# {'Good morning' if hour < 12 else 'Good afternoon' if hour < 17 else 'Good evening'} 🌼")
    now_card()
    st.markdown("### 🎤 Tell me or ask me")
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
    with st.expander("⌨️ Prefer to type?"):
        with st.form("talk", clear_on_submit=True):
            text = st.text_input("Type here")
            if st.form_submit_button("Send") and text.strip():
                set_answer(*core.reply(text.strip()))
    with box:
        if st.session_state.get("answer"):
            safe = html.escape(st.session_state.answer).replace("\n", "<br>")
            st.markdown(f"<div class='card big'>{safe}</div>", unsafe_allow_html=True)
            if st.session_state.get("say"):
                speak(st.session_state.pop("say"))
        task = st.session_state.get("pending")
        if task:
            st.markdown(f"#### Did you finish {task['name']} ({nice(task['time'])})?")
            yes, no = st.columns(2)
            if yes.button("✅ Yes, I did"):
                core.mark_done(task)
                set_answer("Thank you. I've noted it.")
                st.rerun()
            if no.button("Not sure"):
                core.notify(f"Patient was unsure about {task['name']}")
                set_answer(core.IDK)
                st.rerun()
    today_list()
    st.divider()
    if st.button("🆘 I need help", type="primary"):
        core.notify("HELP: the patient pressed the help button!")
        st.info(f"I've sent a message to {core.CARETAKER}. If it's urgent, please call someone now.")
else:
    st.title("Caretaker")
    pin = os.getenv("CARETAKER_PIN")
    if not pin:
        st.error("Set CARETAKER_PIN before using this page.")
        st.stop()
    if st.text_input("PIN", type="password") != pin:
        st.stop()
    with st.form("add", clear_on_submit=True):
        name = st.text_input("Task name (e.g. Lunch, Night medicine)")
        kind = st.selectbox("Type", list(core.KINDS))
        time = st.time_input("Time")
        if st.form_submit_button("Add to daily schedule") and name.strip():
            core.add_task(name.strip(), kind, f"{time:%H:%M}")
    for t in core.today_tasks():
        left, right = st.columns([4, 1])
        left.write(f"{t['time']}  {t['name']} ({t['kind']}) {'✅' if t['done_at'] else ''}")
        if right.button("Remove", key=t["id"]):
            core.remove_task(t["id"])
            st.rerun()
    st.subheader("Recent alerts")
    for msg, sent in core.query("SELECT msg, sent FROM outbox ORDER BY id DESC LIMIT 20"):
        st.write(f"{'📨' if sent else '⏳ not sent'} {msg}")
