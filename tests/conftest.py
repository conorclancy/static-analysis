"""Shared fixtures.

`pipeline` runs `run_all.sh` once per test session and returns its CompletedProcess.
Environment knobs:
  SA_UNTIL=<step>       pass `--until <step>` (used by slice check commands)
  SA_SKIP_PIPELINE=1    do not run the pipeline; test the outputs already on disk
"""

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SA = ROOT / "05-StaticAnalysis"
EV = ROOT / "07-Evidence"
SNAPSHOT = ROOT / "snapshot" / "geant4-v11.5.0"
B1 = SNAPSHOT / "examples" / "basic" / "B1"
B1_CLASSES = [
    "DetectorConstruction",
    "PrimaryGeneratorAction",
    "ActionInitialization",
    "SteppingAction",
    "EventAction",
    "RunAction",
]


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def pipeline():
    if os.environ.get("SA_SKIP_PIPELINE") == "1":
        return None
    cmd = ["bash", str(SA / "ToolConfigurations" / "run_all.sh")]
    if os.environ.get("SA_UNTIL"):
        cmd += ["--until", os.environ["SA_UNTIL"]]
    proc = subprocess.run(cmd, check=False, cwd=ROOT, capture_output=True, text=True, timeout=1500)
    assert proc.returncode == 0, (
        f"run_all.sh failed\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    )
    return proc
