"""Consistency check: every solver uses the one shared parameter source (register D7).

Run from the repository root:  python -m pytest common -q
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from common.params import load_shared_params  # noqa: E402


def test_params_file_values():
    p = load_shared_params()
    assert p == {"T_m_K": 1811.0, "C0_wt_pct": 0.5}


def test_solidification_reads_shared_values():
    sys.path.insert(0, str(ROOT / "solidification"))
    from scripts.run_case import load_config  # noqa: E402

    cfg = load_config()
    p = load_shared_params()
    assert cfg["stefan_benchmark"]["T_m_K"] == p["T_m_K"]
    assert cfg["alloy"]["T_m_K"] == p["T_m_K"]
    assert cfg["alloy"]["C0_wtPct"] == p["C0_wt_pct"]
    raw = json.loads((ROOT / "solidification" / "case.yml").read_text(encoding="utf-8"))
    assert "T_m_K" not in raw["stefan_benchmark"] and "C0_wtPct" not in raw["alloy"]


def test_segregation_case_file_matches_shared_c0():
    text = (ROOT / "segregation" / "cases" / "ingot_2d" / "case.yml").read_text(encoding="utf-8")
    m = re.search(r"initial_concentration_wt_pct:\s*([0-9.]+)", text)
    assert float(m.group(1)) == load_shared_params()["C0_wt_pct"]
