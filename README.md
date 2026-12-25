# ExitContractLab

**Distinguish success, expected policy failure and usage errors in CLI regression tests.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Compare measured command-test outcomes by ID against declared expected return code and optional stderr/stdout substring expectations. Missing and unexpected cases fail; timeout is separate from a real exit code.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
exitcontractlab examples/clean.json
exitcontractlab examples/flagged.json --json
```

Or run without installing: `python exitcontractlab.py examples/clean.json`.

## Input contract

cases [{id,expected_code integer, optional stdout_contains/stderr_contains strings}]; observed [{id,returncode integer or null,stdout,stderr,timed_out bool}]. A separate explicit capture helper can execute a user-selected argv. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from exitcontractlab import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
cases: 2
observed: 2
violations: 0
exit: 0
```
### Flagged fixture

```text
cases: 2
observed: 2
violations: 2
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Logs may include secrets; export redacted output. No shell interpretation; capture helper runs only explicitly chosen trusted executable. Timeout kills the direct child, not a process-tree sandbox.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

## Capture an explicit trusted command
```python
import sys
from pathlib import Path
from exitcontractlab import capture_case, analyze

obs = capture_case("usage", [sys.executable, "-c", "raise SystemExit(2)"], Path("."))
print(analyze({"cases": [{"id": "usage", "expected_code": 2}], "observed": [obs]}, Path(".")))
```
Only invoke commands you trust. The helper has no shell expansion, limits report output, and times out the direct process. It is **not** an isolation sandbox and does not bound disk usage while the child runs or terminate arbitrary descendants.
