"""Command-line entry point for the H2-ICME chain."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .pipeline import compute_results, render_markdown


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="results", help="output directory for results.json/.md")
    parser.add_argument("--data", default="data/synthetic_hafc.csv")
    parser.add_argument("--manifest", default="data/MANIFEST.json")
    args = parser.parse_args(argv)

    results = compute_results(args.data, args.manifest)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(
        json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (out / "results.md").write_text(render_markdown(results), encoding="utf-8")
    s = results["life_scenario"]
    print(
        f"H2-ICME: pooled surrogate MAE {results['pooled']['surrogate_mae_log10_m_per_cycle']:.3f} dex "
        f"vs air baseline {results['pooled']['air_paris_baseline_mae_log10_m_per_cycle']:.3f} dex; "
        f"X100 life {s['cycles_air_baseline']:,.0f} -> {s['cycles_h2_surrogate']:,.0f} cycles "
        f"({s['life_reduction_percent']:.1f}% reduction). Wrote {out / 'results.json'} and {out / 'results.md'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
