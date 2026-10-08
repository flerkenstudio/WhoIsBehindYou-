"""Runtime helpers: UTF-8 console + working directory."""

import os
import sys

from core.config import BASE_DIR


def setup_runtime():
    """Make printing safe on Windows consoles and run relative to project root."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    os.chdir(BASE_DIR)
