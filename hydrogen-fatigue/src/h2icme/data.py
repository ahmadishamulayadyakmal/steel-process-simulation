"""Deterministic SYNTHETIC crack-growth dataset (no plant or measured data).

The pressure file names mirror the public dataset of Aduwenye et al. (D07),
but every da/dN value here is generated from the closed-form synthetic law in
`physics.py` plus fixed-seed lognormal scatter. Nothing in this file is an
experimental observation.

External reference (external literature, NOT reproduced here):
    Aduwenye, Sebek & Yeddu, Comput. Mater. Sci. 260 (2025) 114207,
    DOI 10.1016/j.commatsci.2025.114207
    Code/data: https://github.com/tRosJan/machine-learning-hydrogen-assisted-fatigue
    Pinned commit: 0b431cc6cd39c64a143c8e36604a5010e108f4e9
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from .physics import hydrogen_factor, paris_rate

SEED = 20251201
N_DK = 30
N_REPLICATES = 2
DK_MIN_MPa_sqrtm = 10.0
DK_MAX_MPa_sqrtm = 40.0
SIGMA_LOG10_DEX = 0.035
R_RATIO = 0.1
TEMPERATURE_C = 25.0

# Synthetic descriptors for the structure leg of the P-S-P-P chain.
# They are illustrative values, not measured microstructures.
GRADES: dict[str, dict] = {
    "X52": {
        "C_air": 1.0e-12,
        "m": 3.00,
        "yield_MPa": 358.0,
        "grain_size_um": 12.0,
        "pressures_MPa": (0.0, 5.5, 20.68),
        "holdout_MPa": 5.5,
    },
    "X70": {
        "C_air": 8.0e-13,
        "m": 3.10,
        "yield_MPa": 485.0,
        "grain_size_um": 8.0,
        "pressures_MPa": (0.0, 5.5, 34.0),
        "holdout_MPa": 5.5,
    },
    "X100": {
        "C_air": 6.0e-13,
        "m": 3.20,
        "yield_MPa": 690.0,
        "grain_size_um": 5.0,
        "pressures_MPa": (0.0, 7.0, 21.0),
        "holdout_MPa": 7.0,
    },
}

FIELDS = [
    "grade",
    "pressure_MPa",
    "dK_MPa_sqrtm",
    "dadN_m_per_cycle",
    "R_ratio",
    "temperature_C",
    "grain_size_um",
    "yield_MPa",
    "replicate",
]


def generate_rows(seed: int = SEED) -> list[dict]:
    """Generate the full synthetic table with a fixed RNG seed."""
    rng = np.random.default_rng(seed)
    dK_grid = np.linspace(DK_MIN_MPa_sqrtm, DK_MAX_MPa_sqrtm, N_DK)
    rows: list[dict] = []
    for grade, spec in GRADES.items():
        for pressure in spec["pressures_MPa"]:
            for dK in dK_grid:
                base = paris_rate(spec["C_air"], spec["m"], float(dK))
                factor = hydrogen_factor(pressure, float(dK))
                mean_log10 = float(np.log10(base * factor))
                for replicate in range(N_REPLICATES):
                    dadN = 10.0 ** (mean_log10 + rng.normal(0.0, SIGMA_LOG10_DEX))
                    rows.append(
                        {
                            "grade": grade,
                            "pressure_MPa": pressure,
                            "dK_MPa_sqrtm": float(dK),
                            "dadN_m_per_cycle": float(dadN),
                            "R_ratio": R_RATIO,
                            "temperature_C": TEMPERATURE_C,
                            "grain_size_um": spec["grain_size_um"],
                            "yield_MPa": spec["yield_MPa"],
                            "replicate": replicate,
                        }
                    )
    return rows


def write_dataset(path: str | Path, seed: int = SEED) -> Path:
    """Write the synthetic CSV with fixed float formatting for byte stability."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = generate_rows(seed)
    with path.open("w", encoding="utf-8", newline="") as handle:
        # Explicit LF: the committed CSV bytes are checksummed in the manifest,
        # so they must not be rewritten by platform line-ending conversion.
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            out = dict(row)
            out["dK_MPa_sqrtm"] = f"{row['dK_MPa_sqrtm']:.10f}"
            out["dadN_m_per_cycle"] = f"{row['dadN_m_per_cycle']:.10e}"
            writer.writerow(out)
    return path


def sha256_file(path: str | Path) -> str:
    """SHA-256 of a file's bytes, hex encoded."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_dataset(path: str | Path) -> list[dict]:
    """Parse the CSV into typed rows."""
    rows = []
    with Path(path).open("r", encoding="utf-8", newline="") as handle:
        for raw in csv.DictReader(handle):
            row = dict(raw)
            for key in ("pressure_MPa", "dK_MPa_sqrtm", "dadN_m_per_cycle", "R_ratio",
                        "temperature_C", "grain_size_um", "yield_MPa", "replicate"):
                row[key] = float(row[key])
            rows.append(row)
    return rows


def write_manifest(data_path: str | Path, manifest_path: str | Path, seed: int = SEED) -> dict:
    """Write provenance for the generated dataset."""
    manifest = {
        "dataset": str(Path(data_path).as_posix()),
        "sha256": sha256_file(data_path),
        "rows": len(load_dataset(data_path)),
        "generator": "h2icme.data.generate_rows",
        "seed": seed,
        "evidence_level": "synthetic demonstration; code verification only, NOT experimental validation",
        "regenerate_command": "PYTHONPATH=src python -m h2icme.data --out data",
        "external_reference": {
            "title": "Application of machine learning for predicting hydrogen-assisted fatigue crack growth",
            "doi": "10.1016/j.commatsci.2025.114207",
            "code_url": "https://github.com/tRosJan/machine-learning-hydrogen-assisted-fatigue",
            "commit": "0b431cc6cd39c64a143c8e36604a5010e108f4e9",
            "use": "problem framing and pressure file names only; no values imported",
        },
    }
    Path(manifest_path).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def _main() -> None:
    parser = argparse.ArgumentParser(description="Regenerate the synthetic H2 fatigue dataset and manifest")
    parser.add_argument("--out", default="data", help="output directory")
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    out = Path(args.out)
    csv_path = write_dataset(out / "synthetic_hafc.csv", args.seed)
    manifest = write_manifest(csv_path, out / "MANIFEST.json", args.seed)
    print(f"wrote {csv_path} ({manifest['rows']} rows, sha256={manifest['sha256'][:12]}...)")


if __name__ == "__main__":
    _main()
