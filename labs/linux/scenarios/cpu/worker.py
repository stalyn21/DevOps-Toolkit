import json
import signal
import sys
import time

busy = sys.argv[2] == "yes"
count = 0


def stop(*_):
    if busy:
        with open("state.json", "w") as file:
            json.dump({"worker": sys.argv[1], "count": count}, file)
    sys.exit(0)


signal.signal(signal.SIGTERM, stop)
while True:
    count += 1
    if not busy:
        time.sleep(0.2)
