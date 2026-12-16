"""Loader for parameters shared by several solvers (see params.json)."""

from __future__ import annotations

import json
from pathlib import Path

PARAMS_FILE = Path(__file__).resolve().parent / "params.json"


def load_shared_params() -> dict:
    """Return the shared parameters (T_m_K, C0_wt_pct) as a dict."""
    data = json.loads(PARAMS_FILE.read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if not k.startswith("_")}
