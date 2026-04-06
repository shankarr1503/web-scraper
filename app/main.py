"""
EdTech Author — Course & Book Writing Platform
==============================================
Windows desktop application entry point.

Run with:
    python app/main.py
    or from project root:
    python -m app.main

Requires:
    pip install -r app/requirements_app.txt
    pip install -r requirements.txt
"""
from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path

# ── Windows DPI awareness ─────────────────────────────────────────────────
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

# ── Path setup ────────────────────────────────────────────────────────────
# Ensure both the project root and the app/ dir are importable
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))


def main() -> None:
    # 1. Run database migrations (creates tables if new install)
    try:
        from app.storage.migrations import run_migrations
        run_migrations()
    except Exception as exc:
        print(f"[startup] Migration warning: {exc}")

    # 2. Ensure settings table exists
    try:
        from app.core.settings import settings as _s  # noqa: F401
    except Exception as exc:
        print(f"[startup] Settings warning: {exc}")

    # 3. Launch the window
    from app.ui.app_window import AppWindow
    window = AppWindow()
    window.mainloop()


if __name__ == "__main__":
    main()
