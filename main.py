"""Entry point for the DRAIE web application.

Run it with::

    python main.py

The application then listens on http://127.0.0.1:8000 (configurable with
``DRAIE_HOST`` and ``DRAIE_PORT``).  During development you can also use::

    uvicorn src.web.app:app --reload

or import the factory directly::

    from src.web import create_app
"""

from __future__ import annotations

from src.softwarre import main

if __name__ == "__main__":
    main()
