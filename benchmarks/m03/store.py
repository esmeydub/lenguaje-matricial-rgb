"""Atomic in-memory publication of a validated M03 snapshot."""
from threading import Lock

from .snapshot import initial_snapshot
from .transform import validate_incremental


class Store:
    def __init__(self, entries):
        self._head = initial_snapshot(entries)
        self._lock = Lock()

    def read(self):
        with self._lock:
            return self._head

    def commit(self, patch, editable):
        """The trusted host supplies exact IDs this editor may change."""
        with self._lock:
            result = validate_incremental(self._head, patch, editable)
            self._head = result.snapshot
            return result
