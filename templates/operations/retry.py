"""Retries with full jitter, Retry-After and a total deadline. Only for operations safe to repeat."""
import random as _random
import time


class Temporary(Exception):
    """An error that may not happen again: 429, 502, 503, 504, a timeout, a closed connection."""

    def __init__(self, message="", retry_after=None):
        super().__init__(message)
        self.retry_after = retry_after


def call(operation, *, attempts=5, base=0.1, cap=5.0, deadline=None,
         sleep=time.sleep, clock=time.monotonic, random=_random.random):
    begin = clock()
    for attempt in range(attempts):
        try:
            return operation()
        except Temporary as error:
            if attempt == attempts - 1:
                raise
            # From 2**60 on, cap always wins: a larger exponent would overflow.
            delay = random() * min(cap, base * 2 ** min(attempt, 60))
            if error.retry_after is not None:
                delay = max(delay, error.retry_after)
            if deadline is not None and clock() + delay >= begin + deadline:
                raise
            sleep(delay)
