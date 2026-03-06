"""planning agent capability probe regression"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.agents.planning_agent import PlanningAgent


class DummyCompletedProcess:
    def __init__(self, returncode: int, stdout: str = "", stderr: str = ""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def test_detect_slither_capability_success():
    agent = PlanningAgent()

    import src.agents.planning_agent as planning_mod

    orig_which = planning_mod.shutil.which
    orig_run = planning_mod.subprocess.run
    try:
        planning_mod.shutil.which = lambda name: "/usr/local/bin/slither" if name == "slither" else None
        planning_mod.subprocess.run = lambda *args, **kwargs: DummyCompletedProcess(
            0,
            stdout="0.10.4\n",
        )
        probe = agent._detect_slither_capability()
        assert probe["available"] is True
        assert probe["path"] == "/usr/local/bin/slither"
        assert probe["version"] == "0.10.4"
    finally:
        planning_mod.shutil.which = orig_which
        planning_mod.subprocess.run = orig_run


def test_detect_slither_capability_missing_binary():
    agent = PlanningAgent()

    import src.agents.planning_agent as planning_mod

    orig_which = planning_mod.shutil.which
    try:
        planning_mod.shutil.which = lambda name: None
        probe = agent._detect_slither_capability()
        assert probe["available"] is False
        assert probe["path"] == ""
        assert probe["version"] == ""
    finally:
        planning_mod.shutil.which = orig_which


if __name__ == "__main__":
    test_detect_slither_capability_success()
    test_detect_slither_capability_missing_binary()
    print("OK planning capability regression")
