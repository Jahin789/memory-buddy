import os
from datetime import timedelta
import streamlit as st
import core
import io
from gtts import gTTS
import speech_recognition as sr

st.set_page_config(page_title="Memory Buddy", page_icon="🌼")
st.markdown("<style>html{font-size:20px} .stButton button{width:100%;min-height:3em}</style>",
            unsafe_allow_html=True)
page = st.sidebar.radio("Page", ["Patient", "Caretaker"])

def speak(text):
    try:
        audio = io.BytesIO()
        gTTS(text, lang="en").write_to_fp(audio)
        st.audio(audio.getvalue(), format="audio/mp3", autoplay=True)
    except Exception:
        st.caption("Voice isn't available right now.")

@st.fragment(run_every="60s")
def schedule():
    current = f"{core.now():%H:%M}"
    start = f"{core.now() - timedelta(minutes=30):%H:%M}"
    for t in core.today_tasks():
        if not t["done_at"] and start <= t["time"] <= current:
            extra = " If you're not sure you took it, ask first." if t["kind"] == "medicine" else ""
            st.error(f"🔔 It's time for {t['name']}.{extra}")
            key = f"spoken_{core.now().date()}_{t['id']}"
            if key not in st.session_state:
                st.session_state[key] = True
                speak(f"It's time for {t['name']}")
    for t in core.today_tasks():
        if t["done_at"]:
            st.success(f"{t['time']}  {t['name']}: done at {t['done_at']}")
        elif t["time"] <= f"{core.now():%H:%M}":
            st.warning(f"{t['time']}  {t['name']}: not noted yet")
        else:
            st.info(f"{t['time']}  {t['name']}")

if page == "Patient":
    st.title("Hello! 🌼")
    if st.button("🆘 I need help", type="primary"):
        core.notify("HELP: the patient pressed the help button!")
        st.warning(f"I've tried to alert {core.CARETAKER}. If it's urgent, call someone now.")
    with st.form("talk", clear_on_submit=True):
        text = st.text_input("Tell me or ask me something")
        if st.form_submit_button("Send") and text.strip():
            st.session_state.answer, st.session_state.pending = core.reply(text.strip())
        clip = st.audio_input("🎤 Tap the mic and talk")
    if clip and st.session_state.get("last_clip") != hash(clip.getvalue()):
        st.session_state.last_clip = hash(clip.getvalue())
        try:
            r = sr.Recognizer()
            with sr.AudioFile(clip) as source:
                heard = r.recognize_google(r.record(source), language="en-US")
            st.caption(f"I heard: {heard}")
            st.session_state.answer, st.session_state.pending = core.reply(heard)
        except Exception as e:
            print("Voice error:", e)
            st.session_state.answer = "Sorry, I didn't catch that. Please try again."
            st.session_state.pending = None
    if "answer" in st.session_state:
        st.subheader(st.session_state.answer)
        speak(st.session_state.answer)
    task = st.session_state.get("pending")
    if task:
        st.write(f"Did you finish **{task['name']}** ({task['time']})?")
        yes, no = st.columns(2)
        if yes.button("Yes, I did"):
            core.mark_done(task)
            st.session_state.update(pending=None, answer="Thank you. I've noted it.")
            st.rerun()
        if no.button("No / not sure"):
            st.session_state.update(pending=None, answer=core.IDK)
            core.notify(f"Patient was unsure about {task['name']}")
            st.rerun()
    st.divider()
    schedule()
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
