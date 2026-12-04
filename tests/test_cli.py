"""CLI 子进程测试。"""

import os
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def _run(*args):
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-m", "dnpr", *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def test_cli_renders_synthetic_markdown_table():
    completed = _run("examples/synthetic_pool.json")
    assert completed.returncode == 0
    assert completed.stderr == ""
    assert "synthetic" in completed.stdout
    assert "⚠ 示例为合成数据（synthetic），非真实标的" in completed.stdout
    assert "—" in completed.stdout
    assert "SYN001" in completed.stdout
    assert "42.8571" in completed.stdout
    assert "ROE_DISTORTION" in completed.stdout
    assert "正常" in completed.stdout
    assert "| 代码 | 名称 | 市场 | 周期 | PR1 | PR2 | 治理PR | 定档依据 | 折数区间 | 高估线判定 | 4折买点 | 1倍PR目标价 | 距4折还需跌％ | 旗标 |" in completed.stdout


def test_cli_missing_file_is_nonzero_and_reports_to_stderr(tmp_path):
    missing = tmp_path / "does_not_exist.json"
    completed = _run(str(missing))
    assert completed.returncode != 0
    assert completed.stdout == ""
    assert completed.stderr.strip() != ""


def test_cli_invalid_json_is_nonzero_and_reports_to_stderr(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not valid json", encoding="utf-8")
    completed = _run(str(bad))
    assert completed.returncode != 0
    assert completed.stdout == ""
    assert "JSON" in completed.stderr

