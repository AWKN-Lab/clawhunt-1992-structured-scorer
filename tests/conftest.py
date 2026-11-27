"""pytest 路径：让 tests 能 import src.field_scorer。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
