# Checks once a minute, so alerts fire even when nobody is touching the screen.
# app.py starts this by itself. Run it on its own only if the app is not running.
import threading
import time
import core, meaning

_lock, _started = threading.Lock(), False

def run():
    meaning.parts()  # open the model now, so the first sentence is not slow
    while True:
        for code in core.families():
            try:
                with core.only(code):
                    core.check_missed()
                    core.check_silence()
                    core.flush()
                    core.daily_summary()
            except Exception as e:
                # One bad minute (for example the database is busy) must not stop the watcher or other families.
                print("Watcher error, trying again in a minute:", e)
        time.sleep(60)

def start():
    """Run in the background of the app. Safe to call on every page load: only the first one counts."""
    global _started
    with _lock:
        if not _started:
            threading.Thread(target=run, name="watcher", daemon=True).start()
            _started = True

if __name__ == "__main__":
    run()
