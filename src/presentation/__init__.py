"""Backward-compatibility package for the old presentation layer.

The tkinter desktop UI has been replaced by the FastAPI application in
:mod:`src.web`.  This package now only keeps :mod:`src.presentation.backend`
so existing tests and scripts can keep importing the backend factory from its
historical location.
"""

from __future__ import annotations
