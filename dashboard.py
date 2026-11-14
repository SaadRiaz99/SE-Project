"""Backwards-compatible entry point for the DRAIE web application.

Earlier releases launched a desktop window from this module.  The application
is now a FastAPI web server, but the file is kept so existing shortcuts and
documentation keep working::

    python dashboard.py
"""

from __future__ import annotations

from src.softwarre import main

if __name__ == "__main__":
    main()
