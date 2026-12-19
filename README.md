# Memory Buddy (prototype)
A memory aid, not a medical device. Use made-up data.

## Run
    python3 -m venv venv && source venv/bin/activate
    pip install -r requirements.txt
    export CARETAKER_PIN=choose-a-pin
    export NTFY_TOPIC=choose-a-long-random-name
    streamlit run app.py
In a second terminal (same folder, activate venv, export NTFY_TOPIC): `python3 watcher.py`

## Alerts
Install the ntfy app on the caretaker's phone and subscribe to the same topic.
Anyone who knows the topic name can read it, so keep it secret.

## AI (optional)
Set GEMINI_API_KEY and GEMINI_MODEL (a free-tier model ID from AI Studio).
Without them, simple keyword matching is used.

## Limits
Alerts need the computer running watcher.py and an internet connection.
"Done" means the patient said so, not that it was verified.
