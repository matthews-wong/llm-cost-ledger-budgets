"""Rolling-window spend caps with the same interface as Budgets."""

import threading
import time
from collections.abc import Callable

from .budget import BudgetExceeded


class RollingBudgets:
    """Per-key caps on spend within the last `window_seconds`.

    Each reservation keeps its timestamp, so spend ages out one call at a
    time instead of resetting at a fixed boundary. The clock is injectable
    so tests do not sleep.
    """

    def __init__(
        self,
        limits: dict[str, int],
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if window_seconds <= 0:
            raise ValueError(f"window_seconds must be positive, got {window_seconds}")
        self._limits = dict(limits)
        self._window = window_seconds
        self._clock = clock
        self._events: dict[str, list[tuple[float, int]]] = {}
        self._lock = threading.Lock()

    def _live(self, key: str) -> list[tuple[float, int]]:
        cutoff = self._clock() - self._window
        events = [e for e in self._events.get(key, []) if e[0] > cutoff]
        self._events[key] = events
        return events

    def reserve(self, key: str, amount: int) -> None:
        limit = self._limits.get(key)
        if limit is None:
            raise BudgetExceeded(f"no budget configured for key {key!r}")
        with self._lock:
            events = self._live(key)
            used = sum(a for _, a in events)
            if used + amount > limit:
                raise BudgetExceeded(
                    f"key {key!r}: reserving {amount} on top of {used} in the last "
                    f"{self._window}s exceeds limit {limit}"
                )
            events.append((self._clock(), amount))

    def settle(self, key: str, reserved: int, actual: int) -> None:
        with self._lock:
            events = self._events.get(key, [])
            for i, (at, amount) in enumerate(events):
                if amount == reserved:
                    events[i] = (at, actual)
                    return
            # The reservation already aged out of the window: the call
            # finished late, and its cost no longer counts against it.

    def release(self, key: str, reserved: int) -> None:
        self.settle(key, reserved, 0)

    def remaining(self, key: str) -> int:
        with self._lock:
            return self._limits[key] - sum(a for _, a in self._live(key))
