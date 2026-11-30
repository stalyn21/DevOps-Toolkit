import sys
import time

leaks = sys.argv[2] == "yes"
data = []
while True:
    # Limited, so the lab never reaches its own memory limit.
    if leaks and len(data) < 80:
        data.append(bytearray(1024 * 1024))
    time.sleep(0.02)
