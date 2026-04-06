"""Threading helpers for tkinter UI safety."""
from __future__ import annotations

import threading
from typing import Callable, Any, Optional

_root_ref: Any = None   # set once AppWindow is created


def set_root(root) -> None:
    global _root_ref
    _root_ref = root


def run_on_main(fn: Callable, *args) -> None:
    """Schedule fn(*args) to run on the tkinter main thread."""
    if _root_ref and _root_ref.winfo_exists():
        _root_ref.after(0, fn, *args)


def run_in_thread(fn: Callable, callback: Optional[Callable] = None, *args) -> threading.Thread:
    """Run fn(*args) in a daemon thread; call callback(result) on main thread when done."""
    def _wrapper():
        try:
            result = fn(*args)
            if callback:
                run_on_main(callback, result)
        except Exception as exc:
            if callback:
                run_on_main(callback, None)
            print(f"[Thread] Error: {exc}")

    t = threading.Thread(target=_wrapper, daemon=True)
    t.start()
    return t


class Debouncer:
    """
    Delays execution of a callback until no new calls arrive within `delay_ms`.
    Safe to use from the tkinter main thread.
    """

    def __init__(self, fn: Callable, delay_ms: int = 500) -> None:
        self._fn       = fn
        self._delay    = delay_ms
        self._after_id: Any = None
        self._app_root: Any = None

    def bind_app_root(self, root) -> None:
        self._app_root = root

    def call(self, *args) -> None:
        if self._app_root is None:
            return
        if self._after_id is not None:
            self._app_root.after_cancel(self._after_id)
        self._after_id = self._app_root.after(self._delay, lambda: self._fn(*args))
