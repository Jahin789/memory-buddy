# Runs separately, so alerts fire even when no browser is open.
import time
import core

while True:
    try:
        core.check_missed()
        core.flush()
        core.daily_summary()
    except Exception as e:
        # One bad minute (for example the database is busy) must not stop the watcher.
        print("Watcher error, trying again in a minute:", e)
    time.sleep(60)
