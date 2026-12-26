# Memory Buddy (prototype)
A memory aid for people with dementia and the people who love them. Not a medical device. Use made-up data.

**What is different:** on a good day, the person records a few words for themselves. On a hard day they rarely say "I am worried".
They say "my stomach is all in knots". A small model we trained notices, asks one gentle question, and after a yes they hear
**their own voice**. The model can only ask. It can never answer about medicine or stop a call for help.

| On 80 hard sentences it was never trained on | Fixed rules alone | With our model |
| --- | --- | --- |
| Finds the right moment | 6% | **63%** |
| Notices a call for help | 5 of 20 | **17 of 20** |

We wrote those sentences ourselves, and nobody with dementia has tested it yet. All results, the price in extra questions, and what it gets wrong: [ai/MODEL_CARD.md](ai/MODEL_CARD.md).

## Run
    python3 -m venv venv && source venv/bin/activate
    pip install -r requirements.txt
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

The caregiver page has five tabs: Today, Patterns, Schedule, Family and Settings. Patterns shows what was recorded over 7 or 30 days and
writes a summary to share with the doctor. Questions and calls for help stay above them.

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

When the rules find nothing, `meaning.py` asks our trained model. If it sees a hard moment, the app asks one question, such as
"Are you feeling alone?" with Yes and No. If "Do you need someone right now?" gets no answer for 2 minutes, the family is told.

`python test_sentences.py` checks more than 400 sentences and situations. Add your own there.

## Message for me
While they are well, the patient answers one gentle question a day in their own voice, such as "What makes you feel at home?".
When they later say "I want to go home" or "I am scared", they hear themselves. The family still gets the message.
- Five moments: worried, wanting to go home, alone, sad, confused. `phrases.py` decides which one it is.
- The card is on My day, under what comes next. It never shows while a task is due, and "Not today" puts it away until tomorrow. A recording is never written over.
- The caregiver page (Family) plays each message, turns it off or on, corrects the words, and shows whether they said it
  again within the hour. That is only a hint: they may also have stopped using the app.
- Medicine is never kept or played here. This relies on speech recognition reading the words, so listen to each message once.
  If the words could not be read, the message stays off until the family turns it on.
- Research has not shown that hearing their own voice calms people. Stop if it upsets them.
- Like the rest of the page, recording needs no PIN, so on the shared plain address any visitor could record one.

## Their own words
Some things only the family understands: "I need to see the blue door" may mean "I want to go home". Teach it once under
Family > Their own words, and it is also known when said a little differently. When the person answers Yes to a question about
a feeling, their sentence is added there too, and can be removed. "Try a sentence" shows what the app would do with any sentence, and why. It saves and sends nothing.

## Help me get home
A card to show a stranger, with the home address the family saved, a call button, and a message to the family.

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

## AI
- **Ours:** the "what do they mean" model, trained by `ai/train.py`, measured by `ai/evaluate.py`. It runs inside the app and needs no key.
  Without its files or `onnxruntime`, the app runs on the rules alone.
- **Pre-trained, in the browser:** face matching in "Who is it?" (face-api.js). When it is not sure, it gives no name.
- **Optional:** Gemini, for reading sentences about the day's tasks and for wording the doctor summary.

Our own model answers first, so a hard moment never waits for Gemini. If Gemini takes longer than 6 seconds, the app goes on without it for 5 minutes.

For Gemini, set GEMINI_API_KEY and GEMINI_MODEL (a free-tier model ID from AI Studio).
Without them, simple keyword matching and a plain summary are used.

## Limits
Alerts need the app (or watcher.py) running and an internet connection.
"Done" means the patient said so. It shows a tick only after the caregiver confirms it on the caregiver page,
where a mistaken "yes" can also be undone.

## Look

`style.css` is the patient view and `caregiver.css` adds the caregiver page. `memory-lens/dist/style.css` uses the
same colours. The font is Nunito, for its soft, open letters. It is bundled, so nothing is loaded from the internet. One shape carries every state: a full ring
means written down (with a tick once the caregiver has checked it), an open ring means not written down, and two linked rings mean the caregiver has been told.
`design/DESIGN.md` explains the reasoning. The app keeps its full daily list and typing box, which that
document proposed moving, and has a bar at the bottom that the document does not show.

## Authors

- [coconacodes](https://github.com/coconacodes)
- [Jahin Ibnat Khan](https://github.com/Jahin789)
- [Rukayea Tahsin Lamia](https://github.com/rukayealamia24-spec)

