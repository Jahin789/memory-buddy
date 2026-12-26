import html, importlib, io, json, os, re
from datetime import datetime, time as clock
from pathlib import Path
import streamlit as st
from streamlit.components.v1 import declare_component
import core, meaning, phrases, watcher
from gtts import gTTS
import segno
import speech_recognition as sr

HERE = Path(__file__).parent
# After an update the host can run this new file while an older core.py is still in memory. Load what changed on disk.
with watcher._lock:
    if getattr(core, "LOADED", 0) < max((HERE / f).stat().st_mtime for f in ("core.py", "meaning.py", "phrases.py")):
        importlib.reload(phrases)
        importlib.reload(meaning)
        importlib.reload(core)
nice = core.nice

st.set_page_config(page_title="Memory Buddy", page_icon="💚", initial_sidebar_state="collapsed")
watcher.start()  # missed-task alerts and the daily summary

# Whose day is this? A private space has ?family=code in its link; the plain address is one shared day.
core.who = lambda: st.session_state.get("family", "")
code = st.query_params.get("family", "")
if st.session_state.get("family", "") != code and core.known(code) or not code:
    if st.session_state.get("family", "") != code:
        for key in list(st.session_state):  # nothing from one family may be shown to another
            del st.session_state[key]
    st.session_state.family = code
LOST = bool(code) and st.session_state.get("family") != code
PHONE = re.sub(r"[^0-9+]", "", core.setting("phone"))
MAX_CLIP = 2_000_000  # about a minute of speech
memory_lens = declare_component("memory_lens", path=HERE / "memory-lens" / "dist")
LATE = 30  # minutes after its time when a task moves from "Now" to "Not recorded"
page = st.session_state.setdefault("page", "caregiver" if st.query_params.get("page") == "caregiver" else "patient")
css = "".join((HERE / f).read_text(encoding="utf-8")
              for f in (["style.css", "caregiver.css"] if page == "caregiver" else ["style.css"]))
if ".streamlit.app" in (st.context.url or "") and not st.context.is_embedded:
    css += "@media(max-width:1000px){:root{--badge:46px}}"  # Streamlit's own badges would cover the help button
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

def show(markup):
    st.markdown(markup, unsafe_allow_html=True)

# One shape for every state: a full ring is written down (with a tick once the caregiver has checked it),
# an open ring is not,
# two linked rings mean the caregiver has been told. Words always say the same thing.
RING = {"done": "yes", "told": "told", "due": "now", "late": "open", "later": "later"}

def ring(kind):
    return f"<span class='ring {kind}' aria-hidden='true'></span>"

BACK, MY_DAY = ":material/arrow_back:", "Back to my day"  # the same words on every screen that can be left

def go(name, view="album", stay_open=False):
    st.session_state.page, st.session_state.lens_view = name, view
    st.session_state.lens_turn = st.session_state.get("lens_turn", 0) + 1  # tells Memory Lens to move, even if open
    if not stay_open:
        st.session_state.unlocked = st.session_state.show_details = False  # leaving the caregiver page locks it again

def speak(text, recording=None):
    """Say it aloud: in the family's own voice when there is a recording, else in the app's."""
    if recording:
        st.audio(recording, format="audio/wav", autoplay=True)
        return
    try:
        audio = io.BytesIO()
        gTTS(text, lang="en").write_to_fp(audio)
        st.audio(audio.getvalue(), format="audio/mp3", autoplay=True)
    except Exception:
        st.caption("Voice isn't available right now.")

def listen(clip):
    """Speech to text."""
    r = sr.Recognizer()
    with sr.AudioFile(clip) as source:
        return r.recognize_google(r.record(source), language="en-US")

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
    """`voice` is the id of a saved answer that was recorded by the family, or the moment of the patient's own message."""
    st.session_state.mine = None
    st.session_state.answer, st.session_state.pending, st.session_state.voice = text, task, voice
    st.session_state.say, st.session_state.heard = text, ""
    st.session_state.answered_at = core.last_change()

def recorded(voice):
    return core.own_voice(voice) if isinstance(voice, str) else core.voice_of(voice) if voice else None

def say_again():
    st.session_state.say = st.session_state.answer

def clear_answer():
    """Back to the plain My day. A question left without an answer stays unanswered, so nothing is written down."""
    for key in ("answer", "pending", "voice", "mine", "say"):
        st.session_state[key] = None
    st.session_state.heard, st.session_state.to_top = "", True

def respond(text):
    if core.calls_for_help(text):  # the same as pressing the button, which opens the help window
        st.session_state.answer = st.session_state.pending = None
        st.session_state.help_now = text
        return
    answer, task = core.reply(text)
    answer_with(text, answer, task=task)

def answer_with(text, answer, moment=None, task=None):
    saved = core.find_saved(text)
    set_answer(answer, task, saved["id"] if saved and saved["has_voice"] else None)
    mine = core.comfort(text, answer, moment)
    if mine:  # their own voice, instead of the app's
        st.session_state.mine, st.session_state.voice = mine["words"], mine["moment"]
    st.session_state.heard = text  # shown with the answer, so a misheard question is easy to notice

def yes_or_unsure(task, key):
    """The two big answers to "did you do it?". Used by the reminder and after speaking."""
    yes, unsure = st.columns(2)
    if yes.button("Yes, I did", key=f"yes_{key}", type="primary", width="stretch"):
        core.mark_done(task)
        set_answer("Thank you. I've noted it.")
        st.rerun()
    if unsure.button("Not sure", key=f"unsure_{key}", width="stretch"):
        core.notify_once(f"unsure-{task['id']}", "Patient was unsure about {task}".format(task=task["name"]))
        core.ask_family("Did I finish {task}?".format(task=task["name"]), task["id"])
        extra = " Don't take it until you've asked." if task["kind"] == "medicine" else ""
        set_answer(core.IDK + extra)
        st.rerun()

def yes_or_no(asked):
    """The two answers to "Are you feeling worried?". Yes to needing someone is the same as pressing the help button."""
    yes, no = st.columns(2)
    if yes.button("Yes", key="wonder_yes", type="primary", width="stretch"):
        answer = core.wondered_yes(asked)
        if answer:
            answer_with(asked["said"], answer, asked["moment"])
        else:
            st.session_state.answer = st.session_state.pending = None
            st.session_state.help_now = asked["said"]
        st.rerun()
    if no.button("No", key="wonder_no", width="stretch"):
        answer_with(asked["said"], core.wondered_no(asked))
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
    text = "{who} says: {answer}".format(who=core.FAMILY, answer=new["reply"])
    with st.container(key="family"):
        show(f"<div class='answer two' role='status'>{ring('two')}<small>{html.escape('You asked: {text}'.format(text=new['q']))}</small>"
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
        if first and page == "patient":
            bring_into_view("family")

@st.fragment(run_every="60s")
def today_line():
    n = core.now()
    show(f"<div class='date'>{n:%A}, {n.day} {n:%B} <span>· {nice(f'{n:%H:%M}')}</span></div>")

@st.fragment(run_every="60s")
def now_card():
    n = core.now()
    tasks = core.today_tasks()
    due = [t for t in tasks if state(t) == "due"]
    upcoming = [t for t in tasks if state(t) == "later"]
    with st.container(key="now"):
        if due:
            t = due[0]
            warn = "Not sure if you took it? Please ask {who} before taking it again.".format(who=core.CARETAKER)
            warn = f"<div class='warn'>{html.escape(warn)}</div>" if t["kind"] == "medicine" else ""
            show(f"<div class='now slim'>{ring('now')}<div><small>It's time for</small>"
                 f"<b>{html.escape(t['name'])}</b></div></div>")
            if not st.session_state.get("pending"):  # never ask two questions at once
                show("<div class='ask'>Have you done it?</div>")
                yes_or_unsure(t, f"now{t['id']}")
            show(warn)
            key = f"spoken_{n.date()}_{t['id']}_{(core.now_minutes() - core.minutes(t['time'])) // 10}"  # again every 10 minutes
            if key not in st.session_state:
                st.session_state[key] = True
                speak("It's time for {task}".format(task=t["name"]), core.reminder_voice(t["id"]))
        elif upcoming:
            t = upcoming[0]
            show(f"<div class='now slim'>{ring('later')}<div><small>{'Next, at {at}'.format(at=nice(t['time']))}</small>"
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

HOW = "Tap the microphone and say it to yourself. You'll hear it when you need it. Your family can hear it too."

@st.dialog("Message for me")
def record_own(moment):
    show(f"<div class='ownq'>{core.MOMENTS[moment][0]}</div>" + ("" if st.session_state.get(f"own_{moment}") else f"<p class='ownnote'>{HOW}</p>"))
    clip = st.audio_input("Tap the microphone, speak, then tap stop", label_visibility="collapsed", key=f"own_{moment}")
    voice = clip.getvalue() if clip else None
    if voice and len(voice) > MAX_CLIP:
        show(f"<p class='ownnote' role='status'>{TOO_LONG}</p>")
    elif voice:
        if st.session_state.get("own_clip") != hash(voice):
            try:
                words = listen(io.BytesIO(voice))
            except Exception:  # not understood, or no connection: the family listens first
                words = ""
            st.session_state.own_clip, st.session_state.own_said = hash(voice), words
        words = st.session_state.own_said
        if core.about_medicine(words):
            show(f"<p class='ownnote' role='status'>{core.NO_MEDICINE}</p>")
        else:
            show(f"<p class='ownnote' role='status'>{html.escape('I heard: ' + shorter(words)) if words else 'I have your message.'}</p>")
            if st.button("Keep it", type="primary", width="stretch"):
                core.save_own(moment, words, voice)
                set_answer("Thank you. I'll keep it safe for you.")
                st.rerun()
    if st.button("Not now", width="stretch"):
        st.rerun()

def shorter(words, most=140):
    """Long messages are heard in full, and shown only in part."""
    return words if len(words) <= most else words[:most].rsplit(" ", 1)[0] + "…"

def own_card():
    """One gentle question a day, and never while something else is being asked."""
    moment, tasks = core.own_question(), core.today_tasks()
    if not moment or st.session_state.get("pending") or any(state(t) == "due" for t in tasks):
        return
    with st.container(key="ownask"):
        show(f"<div class='own'><small>Message for me</small><b>{core.MOMENTS[moment][0]}</b>"
             "<p>Say it once. You'll hear your own voice when you need it.</p></div>")
        answer, later = st.columns(2)
        if answer.button("Record", key="own_answer", type="primary" if tasks else "secondary", width="stretch"):
            st.session_state.answer = None
            record_own(moment)
        later.button("Not today", key="own_later", width="stretch", on_click=core.own_done_today)

@st.fragment(run_every="60s")
def today_list():
    rows = {"Morning": "", "Afternoon": "", "Evening": ""}
    for t in core.today_tasks():
        s = state(t)
        label = {"done": "Done and checked" if t["checked"] else "You told me {at}".format(at=nice(t["done_at"])) if t["done_at"] else "",
                 "due": "Now", "late": "Not recorded", "later": "Later"}[s]
        part = "Morning" if t["time"] < "12:00" else "Afternoon" if t["time"] < "17:00" else "Evening"
        rows[part] += (f"<div class='row {s}'>{ring(RING['told' if s == 'done' and not t['checked'] else s])}"
                       f"<div><b>{html.escape(t['name'])}</b>"
                       f"<span class='soft'><i>{nice(t['time'])}</i><i>{label}</i></span></div></div>")
    st.header("Today", anchor=False)
    show("".join(f"<div class='part'>{part}</div><div class='daylist'>{r}</div>" for part, r in rows.items() if r)
         or "<p class='soft'>Nothing is planned yet.</p>")

@st.fragment(run_every="4s")
def help_status(sent, said=""):
    """First whether the message went out, then, as soon as the caregiver taps an answer, who is coming."""
    new = core.new_reply()
    if new and new["task_id"] == core.HELP:
        kind, msg, key = "two", "{who} says: {answer}".format(who=core.FAMILY, answer=new["reply"]), f"heard_{new['id']}"
    else:
        kind, key = "two" if sent else "open", "help_said"
        msg = ("I've sent a message to {who}. If it's urgent, please call someone now." if sent
                else "I couldn't send a message to {who}. Please call someone now.").format(who=core.CARETAKER)
    heard = f"<small>You said: {html.escape(said)}</small>" if said else ""
    show(f"<div class='helpmsg {kind}' role='status'>{ring(kind)}{heard}{html.escape(msg)}</div>")
    if not st.session_state.get(key):
        st.session_state[key] = True
        speak(msg)

@st.dialog("Getting help")
def help_dialog(sent, said=""):
    help_status(sent, said)
    if PHONE:
        show(f"<a class='call' href='tel:{PHONE}'>{html.escape('Call {who}'.format(who=core.CARETAKER))}</a>")
    if st.button("Close", width="stretch"):
        st.rerun()

def patient():
    with st.container(key="topbar", horizontal=True):
        show(f"<div class='brand'>{ring('two')}Memory Buddy</div>")
        st.button("Caregiver", on_click=go, args=("caregiver",))
    hour = core.now().hour
    show(f"<i class='sky {'sun' if 5 <= hour < 17 else 'moon'}'></i>")
    st.title(("Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"), anchor=False)
    if st.session_state.pop("to_top", False):
        bring_into_view("topbar")
    today_line()
    if outdated():
        st.session_state.answer = None
    # Asking is always first and "now" always follows, so both are in the same place every day.
    with st.container(key="talk"):
        with st.container(key="askcard"):
            clip = st.audio_input("Tap the microphone, speak, then tap stop", label_visibility="collapsed", key="mic")
            show("<div class='talk'>Ask me or tell me<span>Tap and speak</span></div>")
        box = st.container(key="answer")
        if clip and st.session_state.get("last_clip") != hash(clip.getvalue()):
            st.session_state.last_clip = hash(clip.getvalue())
            try:
                respond(listen(clip))
            except sr.UnknownValueError:
                set_answer("Sorry, I didn't catch that. Please try again.")
            except Exception as e:
                print("Voice error:", e)
                set_answer("I can't listen right now. You can tap a question below.")
            st.rerun()  # redraw the reminder below, which may have the same question
        with box:
            if st.session_state.get("answer"):
                kind = core.tone(st.session_state.answer)
                safe = html.escape(st.session_state.answer).replace("\n", "<br>")
                heard = st.session_state.get("heard")
                heard = f"<small>{html.escape('You said: {text}'.format(text=heard))}</small>" if heard else ""
                if st.session_state.get("mine") is not None:
                    words = st.session_state.mine
                    words = f"<i>“{html.escape(shorter(words))}”</i>" if words else ""
                    show(f"<div class='answer told mine' role='status'>{ring('told')}{heard}<small>Message for me</small>{words}<em>{safe}</em></div>")
                else:
                    show(f"<div class='answer {kind}' role='status'>{ring(kind) if kind else ''}{heard}{safe}</div>")
                if st.session_state.get("voice"):
                    st.button("Hear it again", key="again", width="stretch", on_click=say_again)
            task = st.session_state.get("pending")
            if task and "wondered" in task:
                yes_or_no(task)
            elif task:
                st.subheader("Did you finish {task} ({at})?".format(task=task["name"], at=nice(task["time"])), anchor=False)
                yes_or_unsure(task, "pending")
            if st.session_state.get("answer"):
                st.button(MY_DAY, key="answer_back", icon=BACK, type="tertiary", width="stretch", on_click=clear_answer)
            if st.session_state.get("say"):
                said, voice = st.session_state.pop("say"), st.session_state.get("voice")
                speak(said, recorded(voice))
                bring_into_view("answer")
    family_reply()
    now_card()
    with st.container():  # always there, so the typing box below stays open when the card comes and goes
        own_card()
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
    with st.container(key="gethome"):
        if st.button("Help me get home", key="home", width="stretch"):
            st.session_state.home_told = ""
            home_dialog()
    help_bar()

def json_for_script(value):
    """A value that is safe to put inside <script>, even if it contains "</script>"."""
    return json.dumps(value).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")

@st.dialog("Getting home")
def home_dialog():
    """A card a stranger can read, and a way to share where they are. Location is asked for only when they tap,
    used once, and never sent to this app: the phone's own share menu decides who sees it."""
    card = core.home_card()
    who, phone = card["who"], card["phone"]
    lines = []
    if card["patient"]:
        lines.append(f"<small>My name is</small><b>{html.escape(card['patient'])}</b>")
    if card["home"]:
        lines.append(f"<small>I live at</small><b>{html.escape(card['home'])}</b>")
    lines.append(f"<small>Please help me call</small><b>{html.escape(core.family_name())}</b>"
                 + (f"<span class='num'>{html.escape(phone)}</span>" if phone else ""))
    show("<div class='homecard' role='group' aria-label='For someone who can help'>"
         "<div class='tag'>Please show this to someone who can help</div>" + "".join(lines) + "</div>")
    if phone:
        show(f"<a class='call' href='tel:{phone}'>{html.escape('Call {who}'.format(who=who))}</a>")
    text = "I need help getting home." + (f" My home is {card['home']}." if card["home"] else "")
    st.html(f"""<button class="share" id="shareplace" type="button">Share where I am</button>
        <p class="soft sharenote" id="sharenote">Your phone will ask first. Your place is shared only with the person you choose.</p>
        <script>/* {os.urandom(8).hex()} */
        (() => {{
          const b = document.getElementById("shareplace"), note = document.getElementById("sharenote");
          if (!b || b.dataset.ready) return;
          b.dataset.ready = 1;
          const say = t => {{ note.textContent = t; }};
          b.addEventListener("click", () => {{
            if (!navigator.geolocation) {{ say("This phone can't find where you are. Please show the card above to someone nearby."); return; }}
            b.disabled = true; say("Finding where you are…");
            navigator.geolocation.getCurrentPosition(async p => {{
              const url = "https://maps.google.com/?q=" + p.coords.latitude.toFixed(5) + "," + p.coords.longitude.toFixed(5);
              const msg = {json_for_script(text)} + " I am here: " + url;
              b.disabled = false;
              try {{ if (navigator.share) {{ await navigator.share({{text: msg}}); say("Shared. Thank you."); return; }} }}
              catch (e) {{ if (e.name === "AbortError") {{ say("Not shared. You can try again."); return; }} }}
              try {{ await navigator.clipboard.writeText(msg); say("Copied. Paste it in a message to someone you trust."); }}
              catch (e) {{ note.innerHTML = ""; const a = document.createElement("a"); a.href = url; a.target = "_blank"; a.rel = "noopener";
                         a.textContent = "Open my place on a map"; note.append(a); }}
            }}, e => {{
              b.disabled = false;
              say(e.code === 1 ? "That's all right. The card above has what someone needs to help you."
                               : "I couldn't find where you are just now. The card above can still help.");
            }}, {{enableHighAccuracy: true, timeout: 15000, maximumAge: 60000}});
          }});
        }})();
        </script>""", unsafe_allow_javascript=True)
    if st.button("Tell {who} I need help getting home".format(who=who), key="home_tell", width="stretch"):
        sent = core.notify("The patient asked for help getting home.")
        st.session_state.home_told = "I've told {who}.".format(who=who) if sent else \
            "I couldn't send a message to {who}. Please ask someone nearby to call.".format(who=who)
    if st.session_state.get("home_told"):
        show(f"<div class='soft' role='status'>{html.escape(st.session_state.home_told)}</div>")
    if st.button("Close", key="home_close", width="stretch"):
        st.session_state.home_told = ""
        st.rerun()

PLACES = (("My day", "patient", "album"), ("People", "people", "album"), ("Who is it?", "people", "scan"),
          ("Practice", "people", "practice"))  # short enough for one line, so the bar stays calm

def help_bar():
    """The same bar on every patient screen: where to go, and help. It never moves."""
    here = (page, st.session_state.get("lens_view", "album") if page == "people" else "album")
    with st.container(key="helpbar"):
        with st.container(key="places", horizontal=True):
            for label, name, view in PLACES:
                active = here == (name, view)
                with st.container(key=f"place_{'day' if name == 'patient' else view}{'_here' if active else ''}"):
                    st.button(label, key=f"go_{name}_{view}", width="stretch", on_click=go, args=(name, view))
        pressed, said = st.button("I need help", key="help", type="primary", width="stretch"), st.session_state.pop("help_now", "")
        if pressed or said:
            with st.spinner("Sending a message…"):
                sent = core.ask_help(said)
            st.session_state.help_said = False
            help_dialog(sent, said)

def lens_moved():
    """Memory Lens can move by itself, for example "View my people" after a photo. Keep the bar in step with it."""
    view = st.session_state.memory_lens["view"]
    if view == "day":  # its "Back to my day" button
        go("patient")
    else:
        st.session_state.lens_view = view

def lens(key, **more):
    return memory_lens(view=st.session_state.get("lens_view", "album"), turn=st.session_state.get("lens_turn", 0),
                       key=key, default=None, **more)

def people():
    """Memory Lens fills the screen above the bar. It runs in the browser, so photos stay on this device."""
    if outdated():
        st.session_state.answer = None
    with st.container(key="people_page"):
        lens("memory_lens", care=False, on_change=lens_moved)
    with st.container(key="overlay"):
        family_reply()  # a reply finds them here too
    help_bar()

def photos():
    """The same Memory Lens, opened from the caregiver page to add or change people. Not reachable without the PIN."""
    with st.container(key="photos_page"):
        lens("memory_lens_care", care=True)
    with st.container(key="photosbar"):
        st.button("Back to caregiver", type="primary", width="stretch", on_click=go, args=("caregiver", "album", True))

def row(icon, title, note, pill="", needs=False):
    return (f"<div class='row{' needs' if needs else ''}'>{icon}<div><b>{html.escape(title)}</b><span class='stamp'>{html.escape(note)}</span></div>"
            + (f"<span class='pill'>{pill}</span>" if pill else "") + "</div>")

@st.fragment(run_every="10s")
def questions():
    """What the patient asked and the app could not answer. A reply appears on the patient's screen."""
    waiting = core.open_questions()
    if not waiting:
        return
    st.header("Waiting for your answer", anchor=False)
    for q in waiting:
        i, urgent = q["id"], q["task_id"] == core.HELP
        with st.container(key=f"question_{i}{'_help' if urgent else ''}"):
            show(row(ring("two" if urgent else "open"), "They need help" if urgent else q["q"],
                     f"{'Pressed' if q['q'] == 'I need help' else 'Said “' + q['q'] + '”' if urgent else 'Asked'} at {nice(q['asked'])}"))
            quick = ()  # (button, what the patient reads, whether it records the task)
            if urgent:
                quick = (("I'm on my way", "I'm on my way.", False), ("I'm calling you", "I'm calling you now.", False))
            elif q["task"]:
                quick = (("Yes, it's done", "Yes, {task} is done.".format(task=q["task"]), True),
                         ("Not yet", "Not yet. {task} is not done.".format(task=q["task"]), False))
            for n, (column, (label, text, done)) in enumerate(zip(st.columns(2) if quick else (), quick)):
                if column.button(label, key=f"quick{n}_{i}", type="secondary" if n else "primary", width="stretch"):
                    core.send_reply(q, text, done=done)
                    st.rerun()
            own = st.expander("Write your own reply") if quick else st.container()
            with own, st.form(f"qform_{i}", border=False):
                text = st.text_input("Your reply", key=f"qtext_{i}")
                keep = (not quick and not core.about_medicine(q["q"])
                        and st.checkbox("Give this answer every time they ask", key=f"qkeep_{i}"))
                if st.form_submit_button("Send reply", width="stretch") and text.strip():
                    core.send_reply(q, text)
                    if keep:
                        core.save_answer(q["q"], text)
                    st.rerun()

def app_address():
    """This app's own address, without anything after it."""
    return re.sub(r"[?#].*$|/~/\+/?|/+$", "", st.context.url or "http://localhost:8501")

def details():
    """Name, phone and alerts. Anything set on the server is shown as already done."""
    with st.expander("Your details and alerts", icon=":material/notifications:",
                     expanded=st.session_state.get("show_details", False)):
        with st.form("details", border=False):
            name = st.text_input("Your name, as they know you", value=core.setting("name"), placeholder="Sarah")
            phone = st.text_input("Your phone number, for the Call button", value=core.setting("phone"),
                                  placeholder="+8801XXXXXXXXX")
            relation = st.text_input("What you are to them", value=core.setting("relation"), placeholder="daughter")
            patient_name = st.text_input("Their name, for “Who am I?”", value=core.setting("patient"), placeholder="Rahima")
            # on the shared page anyone could ask for the address, so it is only for a private space
            home = st.text_input("Their home address, for “Where do I live?”", value=core.setting("home")) if st.session_state.family else ""
            if st.form_submit_button("Save details", width="stretch"):
                core.save_setting("name", name)
                core.save_setting("phone", phone)
                core.save_setting("relation", relation)
                core.save_setting("patient", patient_name)
                core.save_setting("home", home)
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
        show(f"<p>{NTFY_STEPS}</p>")
        st.code(topic, language=None)
        if st.button("Send a test alert", width="stretch", on_click=st.session_state.update, args=({"show_details": True},)):
            show("<p>Sent. It should be on your phone now.</p>" if core.notify("This is a test alert from Memory Buddy.")
                 else "<div class='flag' role='alert'>The alert could not be sent. Please try again in a minute.</div>")

NTFY_STEPS = ("1. Install the free <b>ntfy</b> app on your phone.<br>2. In it, subscribe to this name. "
              "Keep it private: anyone who has it can read the alerts.")

def start_private():
    code = core.new_family()
    if code:
        st.session_state.clear()
        st.session_state.family, st.session_state.page = code, "caregiver"
        st.query_params["family"] = code
    else:
        st.session_state.full = True

def private_space():
    """Each family can have its own link, day, PIN and alerts."""
    if not st.session_state.family:
        with st.expander("Private space for your family", icon=":material/lock:"):
            show(f"<p class='soft'>{SHARED}</p>")
            st.button("Start a private space", width="stretch", on_click=start_private)
            if st.session_state.get("full"):
                show("<p>There is no room for more families here right now.</p>")
        return
    with st.expander("Your family's link", icon=":material/lock:", expanded=not core.today_tasks()):
        show(f"<p class='soft'>{LINK}</p>")
        link = f"{app_address()}/?family={st.session_state.family}"
        st.code(link, language=None, wrap_lines=True)
        picture = io.BytesIO()
        segno.make(link).save(picture, kind="png", scale=6, dark="#2e1f2b", light="#fffcf8")
        st.image(picture.getvalue(), width=200)

SHARED = ("Everyone who opens this page shares one day. For your own family, start a private space with its own link.")
LINK = ("Open this link on their phone and on yours, or scan the square. Save it: it is the only way back. "
        "Anyone who has it can see the day.")

def bring_back():
    copy = st.file_uploader("Bring back a copy", type="json", key=f"copy{st.session_state.get('copies', 0)}")
    if copy:
        st.session_state.show_copies = True  # stay open between the steps
    if copy and st.button("Replace everything here with this copy", width="stretch"):
        st.session_state.copy_said = "Everything is back." if core.restore(copy.getvalue()) else "This file is not a Memory Buddy copy."
        st.session_state.copies = st.session_state.get("copies", 0) + 1
        st.rerun()
    if st.session_state.get("copy_said"):
        show(f"<p role='status'>{st.session_state.pop('copy_said')}</p>")

def copies():
    with st.expander("Keep a copy", icon=":material/download:", expanded=st.session_state.get("show_copies", False)):
        show("<p class='soft'>The place that runs this app can lose saved data. Keep a copy on your phone, so you can bring everything back.</p>")
        st.download_button("Download a copy", core.backup(), f"memory-buddy-{core.now():%Y-%m-%d}.json", "application/json",
                           width="stretch")
        bring_back()

def recording(label, key):
    """What was recorded, or None."""
    clip = st.audio_input(label, key=key)
    return clip.getvalue() if clip else None

def saved_answers():
    """Questions that come up again and again, answered in the family's own words and voice."""
    st.header("Answers in your voice", anchor=False)
    show(f"<p class='soft'>{ANSWERS}</p>")
    n = st.session_state.get("saves", 0)  # new keys after each save give an empty form
    with st.expander("Add an answer", icon=":material/add:"):
        with st.form("save_answer", border=False):
            q = st.text_area("The question. Put other ways of asking it on new lines", key=f"save_q{n}",
                             placeholder="When are you coming home?\nWhat time will you be home?")
            text = st.text_input("Your answer", key=f"save_text{n}", placeholder="I'll be home at six, after work.")
            voice = recording("Say your answer (optional)", f"save_clip{n}")
            if st.form_submit_button("Save answer", type="primary", width="stretch"):
                problem = TOO_LONG if voice and len(voice) > MAX_CLIP else core.save_answer(q, text, voice)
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

def ask_daily():
    core.save_setting("own_voice", "" if st.session_state.own_daily else "off")

def own_section():
    """What the patient recorded for themselves: listen, turn off, and see whether it helps."""
    st.header("Message for me, in their own voice", anchor=False)
    show(f"<p class='soft'>{OWN}</p>")
    st.toggle("Ask them one question a day", value=core.setting("own_voice") != "off", key="own_daily", on_change=ask_daily)
    kept = core.own_messages()
    for m in kept:
        moment, on = m["moment"], m["playing"]
        plays = core.own_report(moment)
        with st.container(key=f"own_{moment}"):
            show(row(ring("told" if on else "later"), core.MOMENTS[moment][1], "“" + m["words"] + "”" if m["words"] else
                     "I couldn't read the words. Please listen, then turn it on.", "" if on else "Off"))
            st.audio(core.own_voice(moment), format="audio/wav")
            if plays:
                last = plays[-1]
                again = {True: "They said it again within the hour.", False: "They didn't say it again within the hour.",
                         None: "It's too soon to see if it helped."}[last["again"]]
                quiet, known = sum(p["again"] is False for p in plays), sum(p["again"] is not None for p in plays)
                show(f"<p class='soft'>Last played {last['at'].day} {last['at']:%B}, {nice(f'{last['at']:%H:%M}')}. {again}"
                     + (f" In all, they didn't say it again after {quiet} of {known} times." if known > 1 else "") + "</p>")
            switch, drop = st.columns(2)
            switch.button("Turn off" if on else "Turn on", key=f"own_switch_{moment}", width="stretch",
                          type="secondary" if on else "primary", on_click=core.play_own, args=(moment, not on))
            if st.session_state.get("own_drop") == moment:
                drop.button("Remove for good", key=f"own_gone_{moment}", width="stretch", on_click=core.remove_own, args=(moment,))
            else:
                drop.button("Remove", key=f"own_drop_{moment}", width="stretch", on_click=st.session_state.update, args=({"own_drop": moment},))
            with st.expander("Correct the words"):
                with st.form(f"own_words_{moment}", border=False):
                    words = st.text_area("What they said", value=m["words"])
                    if st.form_submit_button("Save words", width="stretch"):
                        problem = core.own_words(moment, words)
                        if problem:
                            show(f"<div class='flag' role='alert'>{problem}</div>")
                        else:
                            st.rerun()
    if kept:
        show("<p class='soft'>These may be impossible to record again, so keep a copy in Settings.</p>")

def their_words():
    """What the family knows and nobody else does: "I need to see the blue door" means they want to go home."""
    st.header("Their own words", anchor=False)
    show(f"<p class='soft'>{WORDS}</p>")
    n = st.session_state.get("taught", 0)  # new keys after each save give an empty form
    with st.expander("Teach their words", icon=":material/add:"):
        with st.form("teach", border=False):
            phrase = st.text_input("What they say", key=f"teach_phrase{n}", placeholder="I need to see the blue door")
            moment = st.selectbox("What it usually means", ["home", "worried", "alone", "sad", "confused", "help"], key=f"teach_moment{n}",
                                  format_func=lambda m: core.WONDER[m][1])
            if st.form_submit_button("Save", type="primary", width="stretch"):
                problem = core.teach(phrase, moment)
                if problem:
                    show(f"<div class='flag' role='alert'>{problem}</div>")
                else:
                    st.session_state.taught = n + 1
                    st.rerun()
    for i, w in enumerate(core.their_words()):
        with st.container(key=f"word_{i}", horizontal=True):
            show(row(ring("told"), "“" + w["phrase"] + "”", core.WONDER[w["moment"]][1] + (" · they said yes to this" if w["told_by"] == "them" else "")))
            st.button("Remove", key=f"unteach_{i}", on_click=core.forget_words, args=(w["phrase"],))
    with st.expander("Try a sentence", icon=":material/chat:"):
        with st.form("try_words", border=False):
            text = st.text_input("Type something they might say")
            if st.form_submit_button("See what happens", width="stretch") and text.strip():
                show(f"<p>{html.escape(core.explain(text.strip()))}</p>")

WORDS = ("Some things only you understand. Teach them once, and Memory Buddy also knows them when they are said a little differently.")
OWN = ("While they're well, they answer a question in their own voice. When they later say they feel worried, alone, sad or "
       "confused, or want to go home, they hear themselves. Turn off any message that upsets them or is no longer true.")
PHOTOS = ("Add, change or remove the people they see under People. Photos stay on the device you add them on, "
          "so do this on the phone or tablet they use.")
ANSWERS = ("For questions that come up again and again. Memory Buddy answers with your words, "
           "in your own voice if you record it.")
REMINDERS = "They hear you at the right time, instead of the app's voice."
TOO_LONG = "That recording is too long. Please keep it under a minute."

def voice_reminders(tasks):
    """The reminder for a task, spoken by someone they love."""
    if not tasks:
        return
    st.header("Reminders in your voice", anchor=False)
    show(f"<p class='soft'>{REMINDERS}</p>")
    n = st.session_state.get("reminders", 0)
    with st.expander("Record a reminder", icon=":material/mic:"):
        with st.form("save_reminder", border=False):
            task = st.selectbox("For which task?", tasks, format_func=lambda t: f"{t['name']} · {nice(t['time'])}")
            voice = recording("Say it the way you would at home", f"reminder_clip{n}")
            if st.form_submit_button("Save reminder", type="primary", width="stretch") and voice:
                if len(voice) > MAX_CLIP:
                    show(f"<div class='flag' role='alert'>{TOO_LONG}</div>")
                else:
                    core.save_reminder(task["id"], voice)
                    st.session_state.reminders = n + 1
                    st.rerun()
    for t in tasks:
        if core.reminder_voice(t["id"]):
            with st.container(key=f"said_reminder_{t['id']}", horizontal=True):
                show(row(ring("two"), t["name"], "In your voice"))
                st.button("Remove", key=f"quiet_{t['id']}", on_click=core.remove_reminder, args=(t["id"],))

def lock():
    """Choose a PIN the first time, type it after that. Returns True once the page is open."""
    if st.session_state.get("unlocked"):
        return True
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
        return False
    with st.form("pin"):
        typed = st.text_input("PIN", type="password")
        if st.form_submit_button("Open", type="primary", width="stretch"):
            wait = core.try_pin(typed.strip())
            if not wait:
                st.session_state.unlocked = True
                st.rerun()
            st.error("That PIN isn't right." if wait < 0 else "Too many tries. Please wait {n} minutes.".format(n=wait))
    return False

def patterns_tab():
    """Weeks at a glance, counted from what Memory Buddy already records. Nothing has to be typed in."""
    days = st.segmented_control("Show", [7, 30], default=7, format_func=lambda d: f"Last {d} days", key="pattern_days") or 7
    rows = core.patterns(days)
    if core.setting("example_weeks"):
        show("<div class='flag'>Example weeks are included. They are made up, for trying the app.</div>")
    if not any(r["planned"] or r["questions"] or r["feelings"] for r in rows):
        show("<p class='soft'>Nothing to show yet. Patterns appear after a few days of use.</p>")
        if st.button("Add example weeks", key="example_weeks", width="stretch"):
            core.add_example_weeks()
            st.rerun()
        return
    t = core.totals(rows)
    show("<div class='stats'>"
         f"<div>{ring('yes')}<b>{round(100 * t['done'] / t['planned']) if t['planned'] else 0}%</b>tasks done</div>"
         f"<div>{ring('open')}<b>{t['medicine_not_recorded']}</b>medicine not recorded</div>"
         f"<div>{ring('told')}<b>{t['questions']}</b>questions asked</div></div>")
    st.subheader("Each day", anchor=False)
    bars = [{"Day": datetime.fromisoformat(r["day"]).strftime("%d %b"), "Tasks": n, "What": what}
            for r in rows for what, n in (("Done", r["done"]), ("Not recorded", len(r["missing"])))]
    st.vega_lite_chart(bars, {  # the same two colours as the signs on the rest of the page
        "mark": {"type": "bar", "cornerRadius": 3}, "height": 220, "background": "transparent",
        "padding": {"left": 12, "right": 16, "top": 16, "bottom": 12},
        "encoding": {"x": {"field": "Day", "type": "nominal", "sort": None, "title": None, "axis": {"labelOverlap": True, "labelAngle": 0 if days == 7 else -90}},
                     "y": {"field": "Tasks", "type": "quantitative", "title": None, "axis": {"tickMinStep": 1}},
                     "color": {"field": "What", "type": "nominal", "title": None, "legend": {"orient": "bottom"},
                               "scale": {"domain": ["Done", "Not recorded"], "range": ["#36551a", "#8c9bd0"]}}}}, width="stretch")
    st.subheader("Worth a look", anchor=False)
    notes = core.stand_out(rows)
    show("".join(row("", n, "") for n in notes) if notes else "<p class='soft'>No day stands out.</p>")
    if t["most_asked"]:
        show("<p class='soft'>" + html.escape('Asked most often: "{q}" ({n} times). You can save an answer for it under Family.'
                                               .format(q=t["most_asked"], n=t["most_asked_times"])) + "</p>")
    st.subheader("For the doctor", anchor=False)
    if st.button("Write a summary", key="doctor_summary", icon=":material/edit_note:", width="stretch"):
        with st.spinner("Writing…"):
            st.session_state.summary = core.ai_summary(rows) + (days,)
    summary = st.session_state.get("summary")
    if summary and summary[2] == days:
        text, by_gemini, _ = summary
        show(f"<div class='summary'>{html.escape(text)}</div>")
        st.caption("Written by Gemini from the numbers above. Check it before you share it." if by_gemini
                   else "Written from the numbers above.")
        st.download_button("Download", text, file_name=f"memory-buddy-summary-{core.now():%Y-%m-%d}.txt",
                           icon=":material/download:", width="stretch")

def caregiver():
    with st.container(key="topbar", horizontal=True):
        show(f"<div class='brand'>{ring('two')}Memory Buddy</div>")
        st.button("Back to patient", on_click=go, args=("patient",))
    st.title("Caregiver", anchor=False)
    if not lock():
        st.button(MY_DAY, key="lock_back", icon=BACK, width="stretch", on_click=go, args=("patient",))  # for someone who came here by accident
        if not st.session_state.family:
            private_space()
        return
    link = f"{app_address()}/?page=caregiver" + (f"&family={st.session_state.family}" if st.session_state.family else "")
    if core.setting("link") != link and "localhost" not in link:  # tapping an alert on a phone opens this page
        core.save_setting("link", link)

    with st.container(key="care"):
        questions()  # always on top, whichever tab is open
        now_tab, week_tab, day_tab, voice_tab, settings_tab = st.tabs(["Today", "Patterns", "Schedule", "Family", "Settings"])
        with week_tab:
            patterns_tab()
        with day_tab:
            with st.expander("Add a task", icon=":material/add:"):
                with st.form("add", clear_on_submit=True, border=False):
                    name = st.text_input("Task name", placeholder="e.g. Lunch, Night medicine")
                    left, right = st.columns(2)
                    kind = left.selectbox("Type", list(core.KINDS), format_func=lambda k: k.capitalize())
                    time = right.time_input("Time", value=clock(9, 0))
                    if st.form_submit_button("Add to daily schedule", type="primary", width="stretch") and name.strip():
                        core.add_task(name.strip(), kind, f"{time:%H:%M}")
        tasks = core.today_tasks()  # after the form, so a new task shows at once
        with now_tab:
            if not core.setting("topic"):
                show(f"<div class='flag' role='alert'>{NO_ALERTS}</div>")
            if not tasks:
                st.header("Start here", anchor=False)
                show(f"<p class='soft'>{START}</p>")
                st.button("Add an example day", type="primary", width="stretch", on_click=core.add_example_day)
            missed = [t for t in tasks if state(t) == "late"]
            show("<div class='stats'>"
                 f"<div>{ring('yes')}<b>{sum(state(t) == 'done' for t in tasks)}</b>done</div>"
                 f"<div>{ring('open')}<b>{len(missed)}</b>not recorded</div>"
                 f"<div>{ring('later')}<b>{sum(state(t) in ('due', 'later') for t in tasks)}</b>still to come</div></div>")
            if missed:
                st.header("Please check", anchor=False)
                show("".join(row(ring("open"), t["name"], "Due at {at}".format(at=nice(t["time"])), "Not recorded") for t in missed))

            said = [t for t in tasks if t["done_at"] or t["undone_at"]]
            if said:
                st.header("Said done today", anchor=False)
                show(f"<p class='soft'>{SAID}</p>")
            for t in said:
                with st.container(key=f"said_{t['id']}", horizontal=True):
                    if t["undone_at"]:
                        at = t["undone_at"]
                        show(row(ring("open"), t["name"], "You undid this. It said {at}".format(at=nice(at))))
                        st.button("Put it back", key=f"back_{t['id']}", on_click=core.put_back, args=(t["id"], at))
                        continue
                    at = t["done_at"]
                    show(row(ring("yes" if t["checked"] else "told"), t["name"],
                             "You told them at {at}".format(at=nice(at)) if t["by_family"]
                             else "They said {at}".format(at=nice(at)) + (" · you checked it" if t["checked"] else "")))
                    if not t["checked"]:
                        st.button("Confirm", key=f"confirm_{t['id']}", type="primary", on_click=core.confirm, args=(t["id"], at))
                    st.button("Undo", key=f"undo_{t['id']}", on_click=core.undo, args=(t["id"], at))

            st.header("Recent alerts", anchor=False)
            alerts = ""
            for msg, sent in core.query("SELECT msg, sent FROM outbox ORDER BY id DESC LIMIT 20"):
                stamp, _, body = msg.partition(" - ")
                urgent = body.startswith("HELP:")
                alerts += row(ring("two") if sent else "", body, stamp + ("" if sent else " · not sent to your phone"),
                              "Help" if urgent else "", urgent)
            show(alerts or "<p class='soft'>No alerts yet.</p>")

        with day_tab:
            st.header("Daily schedule", anchor=False)
            if not tasks:
                show("<p class='soft'>No tasks yet. Add the first one above.</p>")
            for t in tasks:
                with st.container(key=f"task_{t['id']}", horizontal=True):
                    show(row("", t["name"], f"{nice(t['time'])} · {t['kind'].capitalize()}"))
                    if st.button("Remove", key=f"remove_{t['id']}"):
                        core.remove_task(t["id"])
                        st.rerun()
            voice_reminders(tasks)
        with voice_tab:
            st.header("Family photos and voices", anchor=False)
            show(f"<p class='soft'>{PHOTOS}</p>")
            st.button("Open photos", key="photos", icon=":material/group:", width="stretch", on_click=go,
                      args=("photos", "settings", True))
            own_section()
            their_words()
            saved_answers()
        with settings_tab:
            details()
            private_space()
            copies()

NO_ALERTS = ("Alerts are not reaching your phone yet, including calls for help. "
             "Turn them on in Settings.")
START = ("Add your own tasks under Schedule, or try the app with an example day of meals, medicine and prayer. "
         "You can remove anything later.")
SAID = ("Confirm what you have checked. Undo sets it back to not recorded, so they are told to ask you.")

def start_again(code):
    if core.new_family(code):
        st.session_state.family, st.session_state.page = code, "caregiver"

def lost():
    """A private link whose saved day is gone, for example because the host restarted the app."""
    show(f"<div class='brand'>{ring('two')}Memory Buddy</div>")
    st.title("I can't find your day", anchor=False)
    show("<p>Please ask your family to open this page with you.</p>")
    if re.fullmatch(r"[0-9a-f]{16}", code):
        with st.expander("For the caregiver"):
            show("<p>The saved day behind this link is gone. Start again here, then bring back your copy if you kept one.</p>")
            st.button("Start again with this link", width="stretch", on_click=start_again, args=(code,))

if LOST:
    lost()
elif page == "caregiver":
    caregiver()
elif page == "photos" and st.session_state.get("unlocked"):
    photos()
elif page == "people":
    people()
else:
    patient()
