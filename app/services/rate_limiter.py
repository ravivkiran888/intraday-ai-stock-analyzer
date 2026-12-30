import time
from threading import Lock


class RateLimiter:
    """Simple shared request pacer for sequential Groww API calls."""

    def __init__(self, max_calls_per_second: int = 10):
        if max_calls_per_second <= 0:
            raise ValueError("max_calls_per_second must be greater than zero")

        self.interval = 1.0 / max_calls_per_second
        self._last_call = 0.0
        self._lock = Lock()

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            delay = self.interval - (now - self._last_call)

            if delay > 0:
                time.sleep(delay)

            self._last_call = time.monotonic()
