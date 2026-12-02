"""Circuit breaker for several threads. One per dependency, and per process."""
import threading
import time


class Open(Exception):
    """The dependency is failing, and it was not called."""


class ClientError(Exception):
    """The dependency answered that the request is wrong: it works."""


class Breaker:
    def __init__(self, failures=5, reset=30.0, clock=time.monotonic):
        self.failures, self.reset, self.clock = failures, reset, clock
        self.lock = threading.Lock()
        self.count, self.opened, self.probing = 0, None, False
        # Changes with the state: the result of a call of another generation is ignored.
        self.generation = 0

    def call(self, operation):
        with self.lock:
            if self.opened is not None:
                if self.probing or self.clock() - self.opened < self.reset:
                    raise Open
                self.probing = True
            generation = self.generation
        good = False
        try:
            result = operation()
            good = True
            return result
        except ClientError:
            good = True
            raise
        finally:
            self._finish(generation, good)

    def _finish(self, generation, good):
        with self.lock:
            if generation != self.generation:
                return
            if good:
                self.count, self.opened = 0, None
            else:
                self.count += 1
                if self.probing or self.count >= self.failures:
                    self.opened = self.clock()
                    self.generation += 1
            self.probing = False
