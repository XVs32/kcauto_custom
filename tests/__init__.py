"""Tests without screen, browser or game access: python -m unittest discover -s tests -t . -v"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT / "kcauto", ROOT / "tool" / "execution_packer"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
