"""Distinguish success, expected policy failure and usage errors in CLI regression tests."""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "ExitContractLab"
TAGLINE = "Distinguish success, expected policy failure and usage errors in CLI regression tests."


def capture_case(case_id, argv, cwd, timeout=10, max_capture_bytes=100000):
    """Run an explicitly selected, trusted executable; never interpret a shell."""
    if (
        not isinstance(case_id, str)
        or not case_id
        or not isinstance(argv, list)
        or not argv
        or any(not isinstance(x, str) or not x or "\0" in x for x in argv)
    ):
        raise ValueError("invalid explicit argv")
    limit = integer(max_capture_bytes, 1, 1_000_000)
    timeout = num(timeout)
    if not 0 < timeout <= 120:
        raise ValueError("invalid timeout")
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        try:
            completed = subprocess.run(
                argv,
                cwd=cwd,
                stdout=stdout,
                stderr=stderr,
                timeout=timeout,
                shell=False,
                check=False,
            )
            code = completed.returncode
            timed = False
        except subprocess.TimeoutExpired:
            code = None
            timed = True

        def read(f):
            f.seek(0)
            v = f.read(limit + 1)
            if len(v) > limit:
                raise ValueError("capture exceeds report limit")
            return v.decode("utf8", errors="replace")

        return {
            "id": case_id,
            "returncode": code,
            "stdout": read(stdout),
            "stderr": read(stderr),
            "timed_out": timed,
        }


def _canonical_json(value):
    """Compare JSON structurally, retaining boolean, integer and floating representations."""
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def _stream_violations(case, observed):
    if "stdout_json" in case:
        try:
            decoded = json.loads(
                observed["stdout"], object_pairs_hook=_object, parse_constant=_constant
            )
            actual = _canonical_json(decoded)
        except (ValueError, RecursionError):
            yield "invalid_stdout_json"
        else:
            if actual != _canonical_json(case["stdout_json"]):
                yield "stdout_json_mismatch"
    if case.get("stderr_empty") and observed["stderr"]:
        yield "nonempty_stderr"


def analyze(data, base_dir):
    def unique(key):
        out = {}
        for r in rows(data, key):
            k = r["id"]
            if not isinstance(k, str) or not k or k in out:
                raise ValueError("invalid case ID")
            out[k] = r
        return out

    c = unique("cases")
    obs = unique("observed")
    errors = []
    if not c:
        raise ValueError("need cases")
    for k, r in sorted(c.items()):
        e = integer(r["expected_code"], -(2**31), 2**32 - 1)
        for field in ("stdout_contains", "stderr_contains"):
            if field in r and not isinstance(r[field], str):
                raise ValueError("invalid substring")
        if "stdout_json" in r:
            _canonical_json(r["stdout_json"])
        if not isinstance(r.get("stderr_empty", False), bool):
            raise ValueError("stderr_empty must be boolean")
        if k not in obs:
            errors.append({"id": k, "reason": "missing"})
            continue
        o = obs[k]
        timed = o["timed_out"]
        code = o["returncode"]
        if (
            not isinstance(timed, bool)
            or any(not isinstance(o[x], str) for x in ("stdout", "stderr"))
            or (timed and code is not None)
        ):
            raise ValueError("invalid observation")
        if timed:
            errors.append({"id": k, "reason": "timeout"})
            continue
        integer(code, -(2**31), 2**32 - 1)
        if code != e:
            errors.append({"id": k, "reason": "wrong_exit", "expected": e, "actual": code})
        for stream in ("stdout", "stderr"):
            if r.get(stream + "_contains", "") not in o[stream]:
                errors.append({"id": k, "reason": "missing_" + stream + "_substring"})
        errors.extend({"id": k, "reason": reason} for reason in _stream_violations(r, o))
    for k in sorted(obs.keys() - c.keys()):
        errors.append({"id": k, "reason": "unexpected"})
    return report(
        not errors,
        {"cases": len(c), "observed": len(obs), "violations": len(errors)},
        {"violations": errors},
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
