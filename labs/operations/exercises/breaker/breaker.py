"""Contract of Breaker(failures, reset, clock).call(operation):

- Closed: calls. After `failures` consecutive errors it opens. A success resets the count.
- Open: raises Open without calling, for `reset` seconds.
- After that, lets a single call pass as a probe; the rest still get Open meanwhile.
  If the probe works it closes, with the count at 0. If it fails, it opens again for `reset`.
- ClientError means that the dependency answered: it is raised, but counts as a success.
- Whatever the probe raises, even BaseException, the breaker must not get stuck.
- A call that began before opening does not change the state when it ends.
- Several threads use it, and their operations run at the same time.
"""
import time


class Open(Exception):
    pass


class ClientError(Exception):
    pass


class Breaker:
    def __init__(self, failures=5, reset=30.0, clock=time.monotonic):
        self.failures, self.reset, self.clock = failures, reset, clock
        self.count = 0

    def call(self, operation):
        if self.count >= self.failures:
            raise Open
        try:
            result = operation()
        except Exception:
            self.count += 1
            raise
        self.count = 0
        return result
