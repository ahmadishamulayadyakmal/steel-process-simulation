"""README and CITATION.cff hygiene check for one solver folder.

Usage (repository root):  python common/check_readme.py <folder>
"""

import sys
from pathlib import Path

REQUIRED = [
    "## Industrial problem",
    "## Data (no plant data)",
    "## Tool chain",
    "## Journal references",
    "## Validation & claims",
    "## Limitations",
]


def main(folder: str) -> int:
    base = Path(folder)
    readme = (base / "README.md").read_text(encoding="utf-8")
    citation = (base / "CITATION.cff").read_text(encoding="utf-8")
    errors = []
    missing = [s for s in REQUIRED if s not in readme]
    if missing:
        errors.append(f"{folder}/README.md missing: " + ", ".join(missing))
    if "cff-version:" not in citation:
        errors.append(f"{folder}/CITATION.cff has no cff-version field")
    if errors:
        print("\n".join(errors))
        return 1
    print(f"{folder}: README sections and CITATION.cff OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
