# 🌼 Memory Buddy
**On a hard day, the voice that helps you can be your own.**
**A gentle daily-routine companion for people in the early stages of dementia, with a caregiver who stays in the loop.**

> **Memory Buddy is a memory aid, not a medical device.** Made-up data have been used for demos.

| | |
|---|---|
| **Hackathon** | ForgeHacks December 2026 |
| **Track** | AI for Social Good |
| **Demo video (3 min)** | [YOUTUBE/VIMEO LINK] |
| **Devpost submission** | [DEVPOST PROJECT LINK] |
| **Source code** | [ADD GITHUB REPO LINK] |


---

## The problem
People with early dementia often forget whether they ate, prayed or took their medicine, and ask the same questions again and again. Caregivers worry, but can't always be in the room. Most reminder apps only ring an alarm. They can't answer "did I already take it?", and they can't tell the family when something is wrong.

## Who it's for
- **Patients** in the early stages of dementia who live at home.
- **Family caregivers** who need peace of mind when they're at work, asleep or away.

## Our solution
The patient talks or types to Memory Buddy about their day. It answers only from what has been written down. When it doesn't know, it says so and asks the family, instead of guessing. The caregiver sets up the day, gets phone alerts, and confirms what was done.

**Why this fits the AI for Social Good track:** the track asks for tools for patients and caregivers. Memory Buddy supports a vulnerable group, and the family, in everyday health routines.

## How we use AI
1. **Understanding the patient:** an AI model (Google Gemini) works out what the patient means in English, Bangla or Banglish, for example "I ate", "did I take my pills?" or "what next?".
2. **Speech recognition** turns the patient's voice into text, and reads recorded messages so the family can check them.
3. **Safety rules come first:** fixed rules in `phrases.py` run before the AI. They catch calls for help ("I fell down", "my chest hurts") and any doubt about medicine, which is always answered with "ask first". The AI is never trusted with those.
4. **No guessing:** answers come from what the family has recorded. Unknown questions go to the caregiver, whose reply reaches the patient's screen.

> **To see the AI features when you run it,** set `GEMINI_API_KEY` and `GEMINI_MODEL` (see below). Without them, the app falls back to simple keyword matching. Gemini receives the patient's text, so use made-up data only.

## Real-world impact
- Patients get a calm, consistent answer instead of anxiety about what they forgot.
- Caregivers see what's done, what's missing and what the patient asked, without being there.
- Medicine and emergency situations are never left to an AI's judgement.

## What we built during ForgeHacks
- The whole project has been built between 16 December to 26 December. Before the 20th December, only the daily schedule reminder parts were built and later integrated into the whole system.

## Screenshots
![Patient's View](Screenshots/patientview1.png)
![Caregiver's View](Screenshots/caregiver.png)

---

## Quick start

Requires Python 3.10+.

For MacBook:
```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

For Windows:
```bash
python -m venv venv
source venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Open the link Streamlit prints (usually http://localhost:8501), then tap **Set up the day**.

## First-time setup (caregiver)

1. Choose a **PIN**.
2. Add tasks (meals, medicine, prayers), or load an **example day**.
3. Turn on **phone alerts**: install the free **ntfy** app on your phone and subscribe to the topic name shown under *Your details and alerts*.

You can also set these outside the app. Values set this way win over the page:

| Variable | What it does |
|---|---|
| `CARETAKER_PIN` | PIN for the caregiver page |
| `NTFY_TOPIC` | Secret name for phone alerts |
| `CARETAKER_NAME` | Name used in replies, e.g. "Sarah" |
| `CARETAKER_PHONE` | Adds a **Call** button to "I need help" |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Turns on the AI understanding described above (free key and model ID from Google AI Studio) |

Missed-task alerts and the 9 PM summary run inside the app. If the app will be closed but the computer left on, run `python3 watcher.py` in the same folder (with the same `NTFY_TOPIC`) to send them instead.

---

## Using it

### The patient
- A bar at the bottom appears on every patient screen.
- **My day** shows what's next, the full daily list and a typing box.
- **People**, **Who is it?** and **Practice** open *Memory Lens* inside the app. Nothing else needs to run.
- **I need help** is always on screen.

### The caregiver
Open the caregiver page with the **Caregiver** button at the top right. Questions and calls for help sit above four tabs:

| Tab | For |
|---|---|
| **Today** | What was done, and confirming it |
| **Schedule** | Adding and changing tasks |
| **Family** | Voice messages, answers and family photos |
| **Settings** | PIN, alerts, details, backups |

"Done" means the patient *said* they did it. It shows a tick only after the caregiver confirms it on the Today tab, where a mistaken "yes" can also be undone.

---

## What it understands

- **Calls for help** do the same as the *I need help* button, and the family sees the words. Rules can't catch every sentence, so the button stays on every screen. **It does not call emergency services.**
- **Any doubt about medicine** is answered with "ask first", never "take it" or "done".
- **Everyday questions:** the day, the time, today's plan, what was done, who the caregiver is, the patient's name, where things are. Names and the home address come from *Your details and alerts*. The address can only be saved in a private space.

Run `python3 test_sentences.py` to check 400+ sentences and situations. Add your own there.

### When it doesn't know
1. The question appears on the caregiver page under **Waiting for your answer**.
2. The reply shows on the patient's screen within about 10 seconds, only on the same day, and goes away if the task is undone.
3. **Answers in your voice** stores the family's replies to common questions. Matching is strict, and medicine questions are never answered this way. Tick *Give this answer every time they ask* to save a reply there.
4. **Reminders in your voice** plays the caregiver's recording when a task is due, and repeats every 10 minutes until answered.

Recordings are stored with the schedule, where the app runs.

### Message for me
While they are well, the patient answers one gentle question a day in their own voice, such as "What makes you feel at home?". Later, when they say "I want to go home" or "I am scared", they hear themselves. The family still gets the message.

- **Five moments:** worried, wanting to go home, alone, sad, confused. `phrases.py` decides which.
- The card sits on My day under what comes next. It never shows while a task is due, "Not today" hides it until tomorrow, and a recording is never overwritten.
- On the caregiver page (Family) you can play each message, turn it off or on, correct the words, and see whether they said it again within the hour. That's only a hint, since they may also have stopped using the app.
- **Medicine is never kept or played here.** This relies on speech recognition reading the words, so listen to each message once. If the words couldn't be read, the message stays off until the family turns it on.
- Research has not shown that hearing their own voice calms people. **Stop if it upsets them.**
- Like the rest of the page, recording needs no PIN, so on the shared plain address any visitor could record one.

---

## Alerts
- Install **ntfy** on the caretaker's phone and subscribe to the name under *Your details and alerts* (or your `NTFY_TOPIC`).
- Until alerts are turned on, none go out, and the caregiver page says so.
- "I need help" tells the patient a message was sent **only when it really was**. The call also shows at the top of the caregiver page.
- Tapping **I'm on my way** or **I'm calling you** there shows it on the patient's screen within seconds.
- Tapping an alert opens the caregiver page. That link, with the family's code, passes through ntfy.
- **Anyone who knows the topic name can read it, so keep it secret.**

## One private link per family
Everyone who opens the plain address shares one day. **Private space for your family** creates a separate one with its own link, PIN, alerts and saved answers, stored in `families/`.

- The link is the only way back, and anyone who has it can see the day. Share it only with the family.
- Five wrong PINs in a row mean waiting five minutes.
- The settings above (`CARETAKER_PIN` and so on) apply only to the plain address.

## Keep a copy
**Settings > Keep a copy** downloads the schedule, answers, recordings, messages from the patient and details as one file, and can restore them, including into a new private space. The PIN and the Memory Lens photos are not included.

Memory Lens family photos and voices stay in the browser, so add them on the phone or tablet the patient uses: *caregiver page > Family > Open photos*.

## Put it online (demo only, made-up data)
1. On **share.streamlit.io**, create an app from this repository, branch `main`, file `app.py`.
2. Under **Advanced settings > Secrets**, paste (at the top level, not under a `[section]`) values like these, **replacing them with your own**:

```toml
CARETAKER_PIN = "pick-your-own-long-pin"
NTFY_TOPIC = "pick-a-long-random-name"
CARETAKER_NAME = "Sarah"
```

The values above are only examples of the format. Never reuse them, since anyone can read this page. To generate a random topic name, run:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(12))"
```

Do set these online. Without `CARETAKER_PIN`, the first visitor can choose the PIN, and a PIN chosen on the page is lost if the host erases saved data. The host can erase saved data when it restarts the app (download a copy now and then), and an app nobody visits goes to sleep, which stops alerts until someone opens it.

---

## Design for older users
- **Readable:** large text, warm colours and the **Nunito** font, chosen for its soft, open letters. The font is bundled, so nothing loads from the internet.
- **One symbol system for status:**
  - **Full ring:** written down (with a tick once the caregiver has checked it)
  - **Open ring:** not written down
  - **Two linked rings:** the caregiver has been told
- **Simple screens:** one main action at a time, and *I need help* always visible.

Files: `style.css` styles the patient view, `caregiver.css` adds the caregiver page, and `memory-lens/dist/style.css` uses the same colours. `design/DESIGN.md` explains the design reasoning.

## Limits
- Alerts need the app (or `watcher.py`) running and an internet connection.
- "Done" is the patient's word until the caregiver confirms it.
- Voice and AI features send text or audio to Google, so use made-up data only.
- This is a prototype. It needs clinical input, a privacy review and testing with real families before real use.

## Authors
- [coconacodes](https://github.com/coconacodes)
- [Jahin Ibnat Khan](https://github.com/Jahin789)
- [Rukayea Tahsin Lamia](https://github.com/rukayealamia24-spec)
