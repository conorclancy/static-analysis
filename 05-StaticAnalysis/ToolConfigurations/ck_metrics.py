"""Entry point for the CK script (REQ-009): RFC/LCOM via libclang, merged CK table.

Run with the venv python: `05-StaticAnalysis/.venv/bin/python
05-StaticAnalysis/ToolConfigurations/ck_metrics.py --help`. The implementation and the full
metric definitions live in sa/ck_metrics.py.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sa.ck_metrics import main

if __name__ == "__main__":
    sys.exit(main())
