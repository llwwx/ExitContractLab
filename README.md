<div align="center">

<img src="assets/banner.svg" alt="ExitContractLab · The captured command exits zero but its JSON field changes type" width="100%">

**Test captured CLI exit codes, JSON types and stderr rules offline without rerunning commands or exposing captured output in reports.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/ExitContractLab/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

A downstream consumer can reject a command that finished successfully. Check the process result and the payload as separate parts of the contract.

## One minute · Exit 0 but the JSON contract broke

The consumer expects `{"ok":true,"count":1}`. The captured process returned `{"count":1,"ok":1}` with exit 0. Add `stdout_json` to the case to detect the type change.

Run from the checkout with Python 3.11+. No install needed.

```bash
python exitcontractlab.py examples/json_contract.json --json
```

[Input](examples/json_contract.json) · [Full report](examples/json_contract.report.json) · Exit `1` · `details.violations`

```json
[{"id": "check", "reason": "stdout_json_mismatch"}]
```

Supply the expected JSON value directly. Object order and insignificant whitespace do not matter. Boolean, integer and floating representations are distinct. Extra logs, duplicate keys or non-finite numbers yield `invalid_stdout_json`. Set `stderr_empty:true` to reject even a newline on stderr. Timeouts take precedence. The audit reads supplied observations and never launches a command from the JSON.

<img src="assets/demo.svg" alt="json_contract.json · ExitContractLab terminal output and exit 1" width="100%">

## Why ExitContractLab?

- An expected rejection looks like a crash.
- A diagnostic disappears from stderr.
- A timeout is logged as a normal return.

<img src="assets/concept.svg" alt="The captured command exits zero but its JSON field changes type" width="100%">

The example's `count` stays at 1. The `ok` field changes from **Boolean** to **number**. The checker reports `stdout_json_mismatch` without copying the captured stream into the diagnostic.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python exitcontractlab.py examples/clean.json
python -m pip install .
exitcontractlab examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
exitcontractlab examples/flagged.json
```

## How it works

Match each case to its observation by ID. Check the exit code and any requested output substrings. Missing and unexpected IDs fail the audit. A timeout is a separate failure and takes precedence over exit-code and stream checks.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from exitcontractlab import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["cases"][0]["expected_code"] = 1
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "cases": 2,
  "observed": 2,
  "violations": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
exitcontractlab examples/clean.json --json > report.json
```

## Input and output

Use unique nonempty string `id` values in each list. The nonempty `cases` list specifies integer `expected_code` and optional strings `stdout_contains` and `stderr_contains`. Each `observed` record supplies strings `stdout` and `stderr`, boolean `timed_out` and an integer `returncode`, or `null` on timeout.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `cases` | array (2) | array (2) |
| `observed` | array (2) | array (2) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `cases` | `2` | `2` |
| `observed` | `2` | `2` |
| `violations` | `0` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
exitcontractlab [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Redact logs before sharing. The CLI checks exported observations. Only an explicit call to `capture_case` launches a process. Its default timeout is 10 seconds and its default reporting limit is 100,000 bytes per stream. Larger captures raise an error.

## Capture an explicit trusted command

```python
import sys
from pathlib import Path
from exitcontractlab import capture_case, analyze

obs = capture_case("usage", [sys.executable, "-c", "raise SystemExit(2)"], Path("."))
print(analyze({"cases": [{"id": "usage", "expected_code": 2}], "observed": [obs]}, Path(".")))
```
Only invoke commands you trust. The helper has no shell expansion, limits report output, and times out the direct process. It is **not** an isolation sandbox and does not bound disk usage while the child runs or terminate arbitrary descendants.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
