# Memory Buddy (prototype)
A memory aid, not a medical device. Use made-up data.

A calm helper for people with early dementia that only says what it actually knows, and tells the family when
something needs them. Built for ForgeHacks 2026, track: AI for Social Good.

- **Live app:** https://memory-buddy-mmq34ccpbk7z3wvsmdggtv.streamlit.app/
- **Demo video:** VIDEO LINK HERE

## What it does
- The patient speaks or types in their own words. Gemini works out what they mean, and the answer comes only from saved
  records. If nothing was recorded, it says so and asks the family. It never guesses about medicine.
- Reminders, "I need help", "Help me get home" (a card a stranger can read, and location shared only when tapped).
- Memory Lens: family photos, on-device face recognition ("Who is it?"), family voice messages, and a gentle
  "Who is this?" practice that never says "wrong".
- For the caregiver, behind a PIN: phone alerts, questions to answer, confirm or undo, and Patterns over 7 or 30 days
  with a Gemini-written summary for a doctor's visit.

## Run
Windows (in Command Prompt, in this folder):

    py -m pip install -r requirements.txt
    set GEMINI_API_KEY=your-key
    set GEMINI_MODEL=gemini-3.8-flash,gemini-3.6-flash,gemini-3.5-flash-lite
    py -m streamlit run app.py

macOS or Linux:

    python3 -m venv venv && source venv/bin/activate
    pip install -r requirements.txt
    export GEMINI_API_KEY=your-key GEMINI_MODEL=gemini-3.8-flash,gemini-3.6-flash
    streamlit run app.py
Then tap "Set up the day". The caregiver chooses a PIN, adds tasks (or an example day), and turns on phone alerts.
These can also be set outside the app, and then they win over the page: `CARETAKER_PIN`, `NTFY_TOPIC`,
`CARETAKER_NAME`, `CARETAKER_PHONE` (adds a Call button to "I need help").

Missed-task alerts and the 9 PM summary run inside the app. If the app will be off but the computer on,
`python3 watcher.py` can send them instead (same folder and NTFY_TOPIC).

The caregiver page opens from the "Caregiver" button at the top right.
The bar at the bottom is the same on every patient screen. "People", "Who is it?" and "Practice" open
Memory Lens (`memory-lens/dist`) inside the app; nothing else needs to run. Its family photos and voices stay in that
browser, so add them on the phone or tablet the patient uses: caregiver page > Family > Open photos.

The caregiver page has four tabs: Today, Schedule, Family and Settings. Questions and calls for help stay above them.

## One private link per family
Everyone who opens the plain address shares one day. "Private space for your family" makes a separate one with its own
link, PIN, alerts and saved answers, stored in `families/`. The link is the only way back, and anyone who has it can see
the day, so share it only with the family. Five wrong PINs in a row mean waiting five minutes.
The settings above (`CARETAKER_PIN` and so on) apply only to the plain address.

## Keep a copy
Settings > Keep a copy downloads the schedule, answers, recordings, messages from them and details as one file, and can bring them back,
also into a new private space. The PIN and the Memory Lens photos are not in it.

## Put it online (demo only, made-up data)
On share.streamlit.io create an app from this repository, branch `main`, file `app.py`.
Under Advanced settings > Secrets, paste (at the top level, not under a [section]):

    CARETAKER_PIN = "a-long-pin"
    NTFY_TOPIC = "a-long-random-name"
    CARETAKER_NAME = "Sarah"
    GEMINI_API_KEY = "your-key"
    GEMINI_MODEL = "gemini-3.8-flash,gemini-3.6-flash,gemini-3.5-flash-lite"

Do set these online. Without CARETAKER_PIN the first visitor can choose the PIN, and a PIN chosen on the page is lost
if the host erases saved data. The host can erase saved data when it restarts the app
(download a copy now and then), and an app nobody visits goes to sleep, which stops alerts until someone opens it.

## What it understands
`phrases.py` holds fixed rules that are checked before anything else, also before the optional AI:
- **Calls for help**, such as "I fell down", "my chest hurts" or "call Sarah", do the same as the "I need help" button, and
  the family sees the words. Rules cannot catch every sentence, so the button stays on every screen. It does not call
  emergency services.
- **Any doubt about medicine** is answered with "ask first", never "take it" or "done".
- **Everyday questions**: the day, the time, today's plan, what was done, who the caregiver is, the patient's name, where things are.
  Names and the home address come from "Your details and alerts". The address can only be saved in a private space.

`python test_sentences.py` checks more than 250 sentences and situations. Add your own there.

## A message from me, to me
While they are well, the patient answers one gentle question a day in their own voice, such as "What makes you feel at home?".
When they later say "I want to go home" or "I am scared", they hear themselves. The family still gets the message.
- Five moments: worried, wanting to go home, alone, sad, confused. `phrases.py` decides which one it is.
- The question never shows while a task is due, and "Not today" puts it away until tomorrow. A recording is never written over.
- The caregiver page (Family) plays each message, turns it off or on, corrects the words, and shows whether they said it
  again within the hour. That is only a hint: they may also have stopped using the app.
- Medicine is never kept or played here. This relies on speech recognition reading the words, so listen to each message once.
  If the words could not be read, the message stays off until the family turns it on.
- Research has not shown that hearing their own voice calms people. Stop if it upsets them.
- Like the rest of the page, recording needs no PIN, so on the shared plain address any visitor could record one.

## When it doesn't know
The question appears on the caregiver page under "Waiting for your answer". The reply shows on the patient's screen
within about 10 seconds, only on the same day, and goes away if the task is undone.
"Answers in your voice" holds the family's own answers to questions that come up often. Matching is strict, and
medicine questions are never answered this way. Tick "Give this answer every time they ask" to save a reply there.
"Reminders in your voice" plays the caregiver's recording when a task is due. A reminder is spoken again every 10 minutes
until it is answered. Recordings are stored with the schedule, where the app runs.

## Alerts
Install the ntfy app on the caretaker's phone and subscribe to the name shown under "Your details and alerts" (or your NTFY_TOPIC).
"I need help" tells the patient a message was sent only when it really was. The call also shows at the top of the caregiver
page. Tapping "I'm on my way" or "I'm calling you" there shows it on the patient's screen within seconds.
Tapping an alert opens the caregiver page. That link, with the family's code, passes through ntfy.
Until alerts are turned on, no alerts go out, and the caregiver page says so.
Anyone who knows the topic name can read it, so keep it secret.

## How it uses AI
AI understands and summarises. It never decides what is true.
- **Gemini understands the patient** (`core.py`, `llm_parse`): their words and the day's tasks go in, and only a label comes
  back (done, not done, question, what's next, and which task). The app checks the label and builds the answer from the
  database, because a confident wrong "yes, you took your medicine" is dangerous. GEMINI_MODEL can list backup models,
  tried in order. If all fail, keyword matching is used, so the app keeps working.
- **Gemini writes the doctor summary** on Caregiver > Patterns, from the counts only, without diagnosis or medicine advice.
  If it fails, a plain summary is written from the same numbers.
- **Face recognition runs on the device** (face-api.js in Memory Lens). A name is shown only when the match is clearly the best.
- **Speech** uses Google speech-to-text and text-to-speech.

Calls for help and doubts about medicine are caught by fixed rules first (`phrases.py`), so they work without AI.
Set GEMINI_API_KEY and GEMINI_MODEL (a model ID from Google AI Studio) to turn Gemini on.

## Patterns
Caregiver > Patterns shows the last 7 or 30 days from what the app already records: tasks done and not recorded, medicine,
questions, hard feelings and calls for help. It names tasks missed again and again and days that stand out (never today,
which is not over). "Add example weeks" fills in made-up history for a demo, and the page says so.

## Help me get home
A big button on the patient screen opens a card a stranger can read (name, home address in a private space, who to call),
a Call button, and "Share where I am". Location is asked for only when tapped, used once, and shared through the phone's own
share menu. Nothing about location is stored or tracked.

## Limits
Alerts need the app (or watcher.py) running and an internet connection.
A website stops when the phone screen locks, so it cannot watch for wandering. There are no wandering alerts on purpose.
On the free host, data can be erased when the app restarts. Speech goes to Google. Use made-up data only.
"Done" means the patient said so. It shows a tick only after the caregiver confirms it on the caregiver page,
where a mistaken "yes" can also be undone.

## Look

`style.css` is the patient view and `caregiver.css` adds the caregiver page. `memory-lens/dist/style.css` uses the
same colours. The font is Nunito, for its soft, open letters. It is bundled, so nothing is loaded from the internet. One shape carries every state: a full ring
means written down (with a tick once the caregiver has checked it), an open ring means not written down, and two linked rings mean the caregiver has been told.
`design/DESIGN.md` explains the reasoning. The app keeps its full daily list and typing box, which that
document proposed moving, and has a bar at the bottom that the document does not show.

## Built before and during ForgeHacks
**Before the event (16-18 Dec 2026):** a small prototype with a reminder list, keyword understanding with an optional,
untested Gemini step, ntfy alerts, and Memory Lens face matching with four sample photos. It is the first commit,
"Pre-hackathon starting point". The organisers confirmed that building on it was allowed if the changes were substantial.

**During the event (20-27 Dec 2026):** Gemini understanding made reliable and a Gemini doctor summary; rules for calls for
help, medicine and hard feelings; confirm before saving and caregiver confirm or undo; Memory Lens inside the app, family
voice messages and practice; Help me get home; family replies, answers in the family's voice and "a message from me, to me";
Patterns; private family spaces, Keep a copy and PIN protection; the full redesign; 400+ automatic checks; and live hosting.

We are beginners and built this with AI coding assistants (Claude Code). The team decided what to build, made the safety
choices, and tested it, including live on a phone.

## Authors

- [coconacodes](https://github.com/coconacodes)
- [Jahin Ibnat Khan](https://github.com/Jahin789)
- [Rukayea Tahsin Lamia](https://github.com/rukayealamia24-spec)

