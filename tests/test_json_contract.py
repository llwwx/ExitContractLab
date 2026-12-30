"""Regressions for json contract."""

import json
import unittest
from pathlib import Path

from exitcontractlab import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="json_contract"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class JsonContractTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("json_contract.report"))
        self.assertEqual(data, example())

    def test_order_and_whitespace_are_ignored_but_types_are_strict(self):
        data = example()
        observed = data["observed"][0]
        observed["stdout"] = ' { "count":1, "ok": true } '
        self.assertTrue(analyze(data, ROOT)["ok"])
        for raw in ['{"ok":true,"count":1.0}', '{"count":1,"ok":1}']:
            observed["stdout"] = raw
            self.assertEqual(
                analyze(data, ROOT)["details"]["violations"][0]["reason"], "stdout_json_mismatch"
            )

    def test_malformed_observation_does_not_leak_output(self):
        data = example()
        for raw in ["private log\\n{}", '{"a":1,"a":2}', "[1e999]", "NaN"]:
            data["observed"][0]["stdout"] = raw
            reasons = analyze(data, ROOT)["details"]["violations"]
            self.assertEqual(reasons, [{"id": "check", "reason": "invalid_stdout_json"}])

    def test_explicit_null_and_empty_stderr(self):
        data = example()
        data["cases"][0]["stdout_json"] = None
        data["observed"][0].update(stdout="null", stderr="\n")
        result = analyze(data, ROOT)
        self.assertEqual(
            result["details"]["violations"], [{"id": "check", "reason": "nonempty_stderr"}]
        )

    def test_timeout_precedes_stream_contract(self):
        data = example()
        data["observed"][0].update(timed_out=True, returncode=None, stdout="", stderr="partial")
        self.assertEqual(
            analyze(data, ROOT)["details"]["violations"], [{"id": "check", "reason": "timeout"}]
        )
        data["cases"][0]["stderr_empty"] = 1
        with self.assertRaises(ValueError):
            analyze(data, ROOT)
