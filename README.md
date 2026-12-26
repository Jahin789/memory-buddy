# Memory Buddy (prototype)
A memory aid, not a medical device. Use made-up data.

## Run
    python3 -m venv venv && source venv/bin/activate
    pip install -r requirements.txt
    export CARETAKER_PIN=choose-a-pin
    export NTFY_TOPIC=choose-a-long-random-name
    export CARETAKER_NAME="Sarah"          # optional, shown to the patient
    export CARETAKER_PHONE=+8801XXXXXXXXX  # optional, adds a Call button to "I need help"
    streamlit run app.py
Missed-task alerts and the 9 PM summary run inside the app. If the app will be off but the computer on,
`python3 watcher.py` can send them instead (same folder and NTFY_TOPIC).

The caregiver page opens from the "Caregiver" button at the top right.
"My people" opens Memory Lens at http://127.0.0.1:8000 (run it from `memory-lens`).
If it is hosted elsewhere, set MEMORY_LENS_URL, and set the `memory-buddy-url` meta tag in
`memory-lens/dist/index.html` for the link back. Colours and layout are in `style.css`.

## Put it online (demo only, made-up data)
1. Memory Lens: on vercel.com import this repository, set Root Directory to `memory-lens/dist`, framework "Other".
2. Memory Buddy: on share.streamlit.io create an app from this repository, branch `main`, file `app.py`.
   Under Advanced settings > Secrets, paste (at the top level, not under a [section]):

       CARETAKER_PIN = "a-long-pin"
       NTFY_TOPIC = "a-long-random-name"
       CARETAKER_NAME = "Sarah"
       MEMORY_LENS_URL = "https://your-memory-lens.vercel.app"

3. For the "My day" link back, put Memory Buddy's address in the `memory-buddy-url` tag in
   `memory-lens/dist/index.html`.

Everyone with the link shares one schedule. The host can erase saved data when it restarts the app, and an app
nobody visits goes to sleep, which stops alerts until someone opens it.

## Alerts
Install the ntfy app on the caretaker's phone and subscribe to the same topic.
"I need help" tells the patient a message was sent only when it really was.
Without NTFY_TOPIC no alerts go out, and the caregiver page says so.
Anyone who knows the topic name can read it, so keep it secret.

## AI (optional)
Set GEMINI_API_KEY and GEMINI_MODEL (a free-tier model ID from AI Studio).
Without them, simple keyword matching is used.

## Limits
Alerts need the app (or watcher.py) running and an internet connection.
"Done" means the patient said so, not that it was verified.

## Look

`style.css` is the patient view and `caregiver.css` adds the caregiver page. `memory-lens/dist/style.css` uses the
same colours. Fonts are bundled, so nothing is loaded from the internet. One shape carries every state: a full ring
means written down, an open ring means not written down, and two linked rings mean the caregiver has been told.
`design/DESIGN.md` explains the reasoning. The app keeps its full daily list, typing box and tabs, which that
document proposed moving.

## Authors

- [coconacodes](https://github.com/coconacodes)
- [Jahin Ibnat Khan](https://github.com/Jahin789)
- [Rukayea Tahsin Lamia](https://github.com/rukayealamia24-spec)

Built with help from Claude Code.
