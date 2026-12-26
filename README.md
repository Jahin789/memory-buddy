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
In a second terminal (same folder, activate venv, export NTFY_TOPIC): `python3 watcher.py`

The caregiver page opens from the "Caregiver" button at the top right.
"My people" opens Memory Lens at http://127.0.0.1:8000 (run it from `memory-lens`).
If it is hosted elsewhere, set MEMORY_LENS_URL, and set the `memory-buddy-url` meta tag in
`memory-lens/dist/index.html` for the link back. Colours and layout are in `style.css`.

## Alerts
Install the ntfy app on the caretaker's phone and subscribe to the same topic.
"I need help" tells the patient a message was sent only when it really was.
Without NTFY_TOPIC no alerts go out, and the caregiver page says so.
Anyone who knows the topic name can read it, so keep it secret.

## AI (optional)
Set GEMINI_API_KEY and GEMINI_MODEL (a free-tier model ID from AI Studio).
Without them, simple keyword matching is used.

## Limits
Alerts need the computer running watcher.py and an internet connection.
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
