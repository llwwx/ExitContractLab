import sys
import tempfile
import unittest
from pathlib import Path

from exitcontractlab import analyze, capture_case


class ActualCLI(unittest.TestCase):
    def test_real_exits(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            obs = capture_case(
                "a",
                [sys.executable, "-c", "import sys; print('oops',file=sys.stderr);sys.exit(2)"],
                p,
            )
            x = {
                "cases": [{"id": "a", "expected_code": 2, "stderr_contains": "oops"}],
                "observed": [obs],
            }
            self.assertTrue(analyze(x, p)["ok"])

    def test_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            out = capture_case(
                "a", [sys.executable, "-c", "import time;time.sleep(2)"], Path(d), timeout=0.1
            )
            self.assertTrue(out["timed_out"])
            self.assertIsNone(out["returncode"])
