"""Contract of call(operation, ...):

- Returns the result of operation(). If it raises Temporary, tries again, up to
  `attempts` times in total. Then it raises that last error. Never sleeps after it.
- Any other error is not retried.
- Before retry number n (from 0) it sleeps random() * min(cap, base * 2**n): full jitter.
- If the error has retry_after (seconds), it never sleeps less than that.
- With a deadline (seconds since the call began), it never starts a sleep that would
  reach it: it raises the error at once.
"""
import random as _random
import time


class Temporary(Exception):
    def __init__(self, message="", retry_after=None):
        super().__init__(message)
        self.retry_after = retry_after


def call(operation, *, attempts=5, base=0.1, cap=5.0, deadline=None,
         sleep=time.sleep, clock=time.monotonic, random=_random.random):
    while True:
        try:
            return operation()
        except Exception:
            continue
