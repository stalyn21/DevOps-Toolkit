import os
import time

MAX_CHILDREN = 30
children = 0

while True:
    if children >= MAX_CHILDREN:
        time.sleep(1)
        continue
    pid = os.fork()
    if pid == 0:
        with open("jobs.log", "a") as log:
            log.write("job done\n")
        os._exit(0)
    children += 1
    time.sleep(0.2)
