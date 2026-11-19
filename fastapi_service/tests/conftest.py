from __future__ import annotations

import os
import sys
from pathlib import Path

# Pengujian tidak boleh bergantung pada portal BPJPH/BPOM yang hidup.
os.environ.setdefault("OFFICIAL_PORTALS", "false")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
