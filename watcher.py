# Runs separately, so alerts fire even when no browser is open.
import time
import core

while True:
    core.check_missed()
    core.flush()
    time.sleep(60)
    core.daily_summary()
