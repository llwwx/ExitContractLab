<div align="center">

<img src="assets/banner.zh-CN.svg" alt="ExitContractLab · 被测命令正常退出，但一个 JSON 字段的类型发生变化" width="100%">

**离线核对已捕获的 CLI 退出码、JSON 类型和标准错误流规则，报告不回显捕获内容，也无需重跑命令。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/ExitContractLab/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

进程正常结束后，下游仍可能拒绝返回的数据。可以分别核对进程退出状态与数据结构的约定。

## 一分钟上手 · 退出码为 0，JSON 契约仍可能失效

调用方期望 `{"ok":true,"count":1}`，捕获到的进程却以 0 退出并返回 `{"count":1,"ok":1}`。在用例中设置 `stdout_json` 即可发现类型变化。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python exitcontractlab.py examples/json_contract.json --json
```

[完整输入](examples/json_contract.json) · [完整报告](examples/json_contract.report.json) · 退出码 `1` · `details.violations`

```json
[{"id": "check", "reason": "stdout_json_mismatch"}]
```

直接填写期望的 JSON 值。对象键序和无意义空白不影响比较，布尔值、整数和浮点数分别处理。额外日志、重复键或非有限数会产生 `invalid_stdout_json`。设置 `stderr_empty:true` 时，错误流仅有一个换行也会触发复核。超时优先处理。审计仅读取已记录的结果，不会执行 JSON 中的命令。

<img src="assets/demo.zh-CN.svg" alt="json_contract.json 的终端结果及退出码 1" width="100%">

## 为什么用 ExitContractLab

- 预期拒绝被当成崩溃。
- 标准错误流缺少诊断。
- 超时被记录成正常返回。

<img src="assets/concept.zh-CN.svg" alt="被测命令正常退出，但一个 JSON 字段的类型发生变化" width="100%">

示例中的 `count` 仍为 1，但 `ok` 从**布尔值**变成了**数字**。检查器报告 `stdout_json_mismatch`，诊断中不包含捕获流的内容。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python exitcontractlab.py examples/clean.json
python -m pip install .
exitcontractlab examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
exitcontractlab examples/flagged.json
```

## 工作原理

按 ID 配对用例和观测记录，检查退出码和指定的输出片段。缺少或多出 ID 都会失败。超时是单独的失败原因，优先于退出码和输出流检查。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "cases": 2,
  "observed": 2,
  "violations": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
exitcontractlab examples/clean.json --json > report.json
```

## 输入与输出

两个列表各自使用唯一的非空字符串 `id`。非空的 `cases` 列表给出整数 `expected_code` 及可选的字符串 `stdout_contains`、`stderr_contains`。`observed` 各项提供字符串 `stdout`、`stderr`，布尔值 `timed_out` 和整数 `returncode`。发生超时时，`returncode` 必须为 `null`。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `cases` | 数组 (2) | 数组 (2) |
| `observed` | 数组 (2) | 数组 (2) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `cases` | `2` | `2` |
| `observed` | `2` | `2` |
| `violations` | `0` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
exitcontractlab [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

共享前请先将日志脱敏。命令行只检查导出的观测记录，显式调用 `capture_case` 才会启动进程。默认超时为 10 秒，每个输出流默认最多可报告 100,000 字节，超过限制会报错。

## 显式采集可信命令

只运行你信任的命令。助手不经过 shell 展开参数，报告有输出大小限制。它不提供隔离沙箱，无法限制运行期间占用的磁盘空间。超时会终止直接子进程，不能保证终止其所有后代进程。

```python
import sys
from pathlib import Path
from exitcontractlab import capture_case, analyze

obs = capture_case("usage", [sys.executable, "-c", "raise SystemExit(2)"], Path("."))
print(analyze({"cases": [{"id": "usage", "expected_code": 2}], "observed": [obs]}, Path(".")))
```

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
