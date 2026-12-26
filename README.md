# 🌼 Memory Buddy
**On a hard day, the voice that helps you can be your own.**

A gentle daily-routine companion for people in the early stages of dementia, with a caregiver who stays in the loop.

> **Memory Buddy is a memory aid, not a medical device.** The family, photos, voices and day in our demo are made up, and the photos and voices were made by a computer.

| | |
|---|---|
| **Hackathon** | ForgeHacks December 2026 |
| **Track** | AI for Social Good |
| **Demo video** | [YOUTUBE/VIMEO LINK] |
| **Devpost submission** | [DEVPOST PROJECT LINK] |
| **Live app** | [Open Memory Buddy](https://memory-buddy-mmq34ccpbk7z3wvsmdggtv.streamlit.app/) (made-up data only) |
| **Source code** | [github.com/Jahin789/memory-buddy](https://github.com/Jahin789/memory-buddy) |

---

## The problem
Someone with dementia may not be able to say "I feel lonely". They might say *"Nobody ever rings me."* And the people who love them can't always be there to hear it.

People with early dementia also forget whether they ate, prayed or took their medicine, and ask the same questions again and again. Most reminder apps only ring an alarm. They can't answer "did I already take it?", they can't notice a hard moment behind someone's words, and they can't tell the family when something is wrong.

## Who it's for
- **The person with dementia** (in our demo, *Rahima*): one calm page, a voice, and help.
- **Their family caregiver** (in our demo, her daughter *Sarah*): the day, the alerts and the family's voices.

## Our solution
Memory Buddy has two sides.

**For the person:** they talk or type about their day. Memory Buddy answers only from what has been written down, is careful with medicine, and never guesses. When they say something that sounds like a hard moment, it gently asks, and can play back a message they recorded themselves on a good day.

**For the family:** the caregiver plans the day, gets phone alerts, answers questions the app couldn't, and checks what was really done.

**Why this fits the AI for Social Good track:** the track asks for tools for patients and caregivers. Memory Buddy supports a vulnerable group, and the family, in everyday health and emotional care.

## How we use AI

```
She speaks  →  Rules first  →  Our model  →  It asks
"Nobody ever    Clear words      Looks for a      "Are you feeling
 rings me."     get an answer    hard moment      alone?" Only a yes
                at once.         behind the       leads further.
                                 words.
```

1. **Rules first.** Fixed rules in `phrases.py` run before any model. They catch calls for help ("I fell down", "my chest hurts"), any doubt about medicine (always answered with "ask first"), and everyday questions.
2. **Our trained model.** When the rules find nothing, a model we trained looks for a hard moment behind the words: needing help, worried, wanting to go home, alone, sad or confused. Many such sentences contain no obvious keyword, like "Nobody ever rings me".
3. **It can only ask.** The model asks something like "Are you feeling alone?", and only a *yes* leads further: the person hears their own recorded message, and the family is told. One exception, for safety: if it asks "Do you need someone right now?" and gets no answer for 2 minutes, the family is told.
4. **Speech recognition** turns the person's voice into text, and reads recorded messages so the family can check the words.

**What the model cannot do:** it can't cancel a call for help, it can't change an answer about medicine, and it can't act by itself. It can only ask.

### How well does it work?
We tested on sentences the model had never seen:

| Test | Rules alone | With our model |
|---|---|---|
| Finding the right hard moment (80 hard sentences, written before this version was trained and scored once) | 5 of 80 | **50 of 80** |
| Noticing a call for help (20 of those 80) | 5 of 20 | **17 of 20** |
| Leaving tricky ordinary sentences alone (40 more sentences) | 39 of 40 | 38 of 40 |

It missed 3 of 20 calls for help, so the **I need help** button never leaves the screen. These are small tests on sentences we wrote ourselves, not a clinical study. All results, and what it gets wrong: [ai/MODEL_CARD.md](ai/MODEL_CARD.md).

**Try it yourself:** on the caregiver page, **Try a sentence** lets anyone type something and see what the model would do and how sure it is. In our demo, "Nobody ever rings me" is a hard moment (99% sure), and "the garden is lovely today" stays an everyday answer (98% sure).

> **Optional:** if you set `GEMINI_API_KEY` and `GEMINI_MODEL` (see below), a Gemini model also helps interpret everyday sentences. Without them, simple keyword matching is used. Gemini receives the person's text, so use made-up data only.

## Real-world impact
- A person gets a calm, consistent answer instead of anxiety about what they forgot, and on a hard day hears a familiar voice: their own.
- Caregivers see what's done, what's missing, what was asked and what's changing over the week, without being there, with a summary they can share with the doctor.
- Medicine and emergency situations are never left to an AI's judgement.

## What we built during ForgeHacks
**Before the event (December 16 to 18):** a first version with a daily schedule, a help button, phone alerts and simple questions, and a separate *Memory Lens* prototype that matched faces. The organisers confirmed that building on it was allowed if the changes were substantial.

**During ForgeHacks:** everything else, including the trained model, *Message for me*, the family's own words, private family links, replies and voice recordings, *Help me get home*, Patterns, name practice, the new design, and joining Memory Lens and Memory Buddy into one app.

**How we wrote the code:** we built this with an AI coding assistant (Claude Code). The team decided what to build, made the safety choices and tested the app. Who did what is logged in [TASKS.md](TASKS.md).

## Screenshots
![Patient's View](Screenshots/patientview1.png)
![Message for me](Screenshots/patientview2.png)
![Memory Lens](Screenshots/memorylens.png)
![Caregiver's View](Screenshots/caregiver.png)

---

## Quick start

Requires Python 3.10+.

**Mac / Linux**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m streamlit run app.py
```

**Windows (PowerShell)**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m streamlit run app.py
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
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Optional: adds Gemini to the understanding described above (free key and model ID from Google AI Studio) |

Missed-task alerts and the 9 PM summary run inside the app. If the app will be closed but the computer left on, run `python3 watcher.py` in the same folder (with the same `NTFY_TOPIC`) to send them instead.

---

## Using it

### The person
- A bar at the bottom appears on every screen: **My day**, **People**, **Who is it?**, **Practice**.
- **My day** has a big **Ask me or tell me** button, what's next, a few quick questions to tap ("What is next?", "Did I take my medicine?", "Where are my glasses?") and a typing box.
- Reminders have two answers: **Yes, I did** and **Not sure**.
- **People**, **Who is it?** and **Practice** open *Memory Lens* inside the app. If a face is familiar but the name is gone, the camera can help. Nothing else needs to run.
- **I need help** is on every screen. It messages the caregiver, and shows a **Call** button if a phone number is saved.
- **Help me get home** opens a card to show a stranger, with the home address the family saved.

### The caregiver
Open the caregiver page with the **Caregiver** button at the top right. Questions and calls for help sit above the tabs:

| Tab | For |
|---|---|
| **Today** | What was done, and confirming it |
| **Patterns** | What's changing over the week (tasks done, medicine not recorded, questions asked), with a summary for the doctor |
| **Schedule** | Adding and changing tasks |
| **Family** | Voice messages, answers in your voice, their own words, **Try a sentence**, photos |
| **Settings** | PIN, alerts, details, backups |

"Done" means the person *said* they did it. It shows a tick only after the caregiver confirms it on the Today tab, where a mistaken "yes" can also be undone.

---

## What it understands

- **Calls for help** do the same as the *I need help* button, and the family sees the words. Models and rules can't catch every sentence, so the button stays on every screen. **It does not call emergency services.**
- **Any doubt about medicine** is answered with "ask first", never "take it" or "done". For example, asked "Can I take my morning medicine again?", it answers that they told it at 8:40 AM they finished it, and to ask Sarah before taking any more.
- **Everyday questions:** the day, the time, today's plan, what was done, who the caregiver is, the person's name, where things are. Names and the home address come from *Your details and alerts*. The address can only be saved in a private space.

Run `python3 test_sentences.py` to check 400+ sentences and situations. Add your own there.

### Message for me
**On a good day**, Memory Buddy asks one gentle question, such as "Who cares about you? Say something about them." The person answers once, in their own voice.

**On a hard day**, when they say something like "Nobody ever rings me", Memory Buddy asks "Are you feeling alone?". If they tap **Yes**, they hear their own recording, for example "Sarah cares about me. She rings me every Sunday, and she loves me." The family is told too. When the words are already clear, such as "I want to go home", it doesn't need to ask first.

- **Five moments:** worried, wanting to go home, alone, sad, confused. Rules and the trained model work out which.
- The card sits on My day under what comes next. It never shows while a task is due, "Not today" hides it until tomorrow, and a recording is never overwritten.
- On the caregiver page (Family) you can play each message, turn it off or on, correct the words, and see whether they said it again within the hour. That's only a hint, since they may also have stopped using the app.
- **Medicine is never kept or played here.** This relies on speech recognition reading the words, so listen to each message once. If the words couldn't be read, the message stays off until the family turns it on.
- Research has not shown that hearing their own voice calms people. **Stop if it upsets them.**
- Like the rest of the page, recording needs no PIN, so on the shared plain address any visitor could record one.

### Words only the family knows
Some things only the family understands, like "take me to the blue door" meaning *I want to go home*. The caregiver teaches these once (Family > **Their own words**), and Memory Buddy also recognises them when said a little differently.

### When it doesn't know
1. The question appears on the caregiver page under **Waiting for your answer**.
2. The reply shows on the person's screen within about 10 seconds, only on the same day, and goes away if the task is undone.
3. **Answers in your voice** stores the family's replies to common questions. Matching is strict, and medicine questions are never answered this way. Tick *Give this answer every time they ask* to save a reply there.
4. **Reminders in your voice** plays the caregiver's recording when a task is due, and repeats every 10 minutes until answered.

Recordings are stored with the schedule, where the app runs.

---

## Alerts
- Install **ntfy** on the caregiver's phone and subscribe to the name under *Your details and alerts* (or your `NTFY_TOPIC`).
- Until alerts are turned on, none go out, and the caregiver page says so.
- "I need help" tells the person a message was sent **only when it really was**. The call also shows at the top of the caregiver page.
- Tapping **I'm on my way** or **I'm calling you** there shows it on the person's screen within seconds.
- Tapping an alert opens the caregiver page. That link, with the family's code, passes through ntfy.
- **Anyone who knows the topic name can read it, so keep it secret.**

## One private link per family
Everyone who opens the plain address shares one day. **Private space for your family** creates a separate one with its own link (also shown as a QR code), PIN, alerts and saved answers, stored in `families/`. There are no accounts.

- The link is the only way back, and anyone who has it can see the day. Share it only with the family.
- Five wrong PINs in a row mean waiting five minutes.
- The settings above (`CARETAKER_PIN` and so on) apply only to the plain address.

## Keep a copy
**Settings > Keep a copy** downloads the schedule, answers, recordings, messages from the person and details as one file, and can restore them, including into a new private space. The PIN and the Memory Lens photos are not included.

Memory Lens family photos and voices stay in the browser, so add them on the phone or tablet the person uses: *caregiver page > Family > Open photos*.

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

Files: `style.css` styles the person's view, `caregiver.css` adds the caregiver page, and `memory-lens/dist/style.css` uses the same colours. `design/DESIGN.md` explains the design reasoning.

## Limits
- Nobody with dementia has tested Memory Buddy yet.
- The trained model was tested on small sets of sentences we wrote ourselves, and it missed 3 of 20 calls for help. That is why the help button is always on screen.
- Alerts need the app (or `watcher.py`) running and an internet connection.
- "Done" is the person's word until the caregiver confirms it.
- Voice recognition, spoken answers and Gemini (if you turn it on) send audio or text to Google, so use made-up data only.
- This is a prototype. It needs clinical input, a privacy review and testing with real families before real use.

## Authors
- [coconacodes](https://github.com/coconacodes)
- [Jahin Ibnat Khan](https://github.com/Jahin789)
- [Rukayea Tahsin Lamia](https://github.com/rukayealamia24-spec)
- [Unaysha Munjarin](https://github.com/Munjarin35)
