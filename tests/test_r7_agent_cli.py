"""第 7 轮回归测试：CLI/JSON Agent 接口。"""

import dataclasses
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from dnpr.cli import main
from dnpr.core import (
    PRResult,
    StockInput,
    buy_price_4zhe,
    evaluate,
    target_price_pr1,
)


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


def _write_pool(tmp_path, payload, name="pool.json"):
    path = tmp_path / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


# --------------------------------------------------------------------------- #
# 池 --json
# --------------------------------------------------------------------------- #

def test_pool_json_is_machine_readable_and_warning_is_stderr():
    completed = _run("examples/synthetic_pool.json", "--json")
    assert completed.returncode == 0
    payload = json.loads(completed.stdout)
    assert set(payload) == {"meta", "results"}
    assert payload["meta"]["synthetic"] is True
    assert len(payload["results"]) == 10
    assert "⚠" not in completed.stdout
    assert "| 代码 |" not in completed.stdout
    assert "⚠ 示例为合成数据（synthetic），非真实标的" in completed.stderr


def test_pool_json_result_fields_complete_and_inputs_echoed():
    completed = _run("examples/synthetic_pool.json", "--json")
    payload = json.loads(completed.stdout)
    result = payload["results"][0]

    expected_keys = {field.name for field in dataclasses.fields(PRResult)}
    expected_keys.update({
        "code",
        "name",
        "market",
        "cyclical",
        "price",
        "buy_price_4zhe",
        "target_price_pr1",
    })
    assert set(result) == expected_keys

    assert result["code"] == "SYN001"
    assert result["name"] == "合成消费A"
    assert result["market"] == "A"
    assert result["cyclical"] is False
    assert result["pr1"] == pytest.approx(0.7)
    assert result["pr2"] == pytest.approx(0.7)
    assert result["governing_pr"] == pytest.approx(0.7)
    assert result["price"] == pytest.approx(28.0)
    assert result["buy_price_4zhe"] == pytest.approx(16.0)
    assert result["target_price_pr1"] == pytest.approx(40.0)
    assert result["flags"] == []
    assert result["missing_inputs"] == []
    assert result["computable"] is True


def test_pool_json_null_propagation(tmp_path):
    path = _write_pool(tmp_path, {
        "stocks": [{
            "code": "NUL001",
            "name": "空值",
            "market": "A",
            "pe": None,
            "pb": None,
            "roe": None,
            "roe_years": None,
            "cyclical": False,
            "price": None,
        }]
    })
    completed = _run(str(path), "--json")
    assert completed.returncode == 0
    payload = json.loads(completed.stdout)
    result = payload["results"][0]

    for key in ("pr1", "pr2", "governing_pr", "zone", "verdict",
                "need_fall_pct", "fair_pb", "diff_pct",
                "price", "buy_price_4zhe", "target_price_pr1"):
        assert result[key] is None
    assert result["missing_inputs"] == ["pe", "pb", "roe"]
    assert result["flags"] == ["MISSING_INPUT"]
    assert result["computable"] is False
    assert result["code"] == "NUL001"
    assert payload["meta"] == {}


def test_pool_json_passthrough_meta(tmp_path):
    meta = {"synthetic": False, "provider": "test-agent", "count": 1}
    path = _write_pool(tmp_path, {
        "_meta": meta,
        "stocks": [{"code": "S", "market": "A", "pe": 10, "pb": 2, "roe": 20}],
    })
    completed = _run(str(path), "--json")
    assert completed.returncode == 0
    payload = json.loads(completed.stdout)
    assert payload["meta"] == meta
    assert completed.stderr == ""


# --------------------------------------------------------------------------- #
# eval 子命令
# --------------------------------------------------------------------------- #

def test_eval_json_full_parameters():
    completed = _run(
        "eval", "--pe", "12", "--pb", "1.5", "--roe", "15",
        "--market", "HK", "--cyclical", "--price", "10",
        "--roe-years", "5", "--name", "X", "--code", "9", "--json",
    )
    assert completed.returncode == 0
    assert completed.stderr == ""
    result = json.loads(completed.stdout)

    assert result["pr1"] == pytest.approx(0.8)
    assert result["pr2"] == pytest.approx(100 * 1.5 / 225)
    assert result["governing_pr"] == pytest.approx(100 * 1.5 / 225)
    assert result["high_line"] == pytest.approx(0.72)
    assert result["verdict"] == "低于高估线"
    assert result["zone"] == "合理区"
    assert result["need_fall_pct"] == pytest.approx(50.0)
    assert result["fair_pb"] == pytest.approx(2.25)
    assert result["flags"] == []
    assert result["missing_inputs"] == []
    assert result["computable"] is True
    assert result["code"] == "9"
    assert result["name"] == "X"
    assert result["market"] == "HK"
    assert result["cyclical"] is True
    governing_pr = 100 * 1.5 / 225
    assert result["price"] == pytest.approx(10.0)
    assert result["buy_price_4zhe"] == pytest.approx(buy_price_4zhe(10.0, governing_pr))
    assert result["target_price_pr1"] == pytest.approx(target_price_pr1(10.0, governing_pr))


def test_eval_json_omitted_parameters_follow_missing_path():
    completed = _run("eval", "--pe", "12", "--json")
    assert completed.returncode == 0
    result = json.loads(completed.stdout)

    assert result["pr1"] is None
    assert result["pr2"] is None
    assert result["governing_pr"] is None
    assert result["zone"] is None
    assert result["verdict"] is None
    assert result["need_fall_pct"] is None
    assert result["fair_pb"] is None
    assert result["diff_pct"] is None
    assert result["high_line"] == pytest.approx(1.0)
    assert result["missing_inputs"] == ["pb", "roe"]
    assert result["flags"] == ["MISSING_INPUT", "MARKET_UNKNOWN"]
    assert result["computable"] is False
    assert result["code"] is None
    assert result["name"] is None
    assert result["market"] is None
    assert result["cyclical"] is False
    assert result["price"] is None
    assert result["buy_price_4zhe"] is None
    assert result["target_price_pr1"] is None


def test_eval_default_markdown_single_row_table():
    completed = _run("eval", "--pe", "12", "--pb", "1.5", "--roe", "15", "--market", "A")
    assert completed.returncode == 0
    assert completed.stderr == ""
    assert completed.stdout.startswith("| 代码 | 名称 | 市场 | 周期 | PR1 | PR2 | 治理PR | 定档依据 | 折数区间 | 高估线判定 | 4折买点 | 1倍PR目标价 | 距4折还需跌％ | 旗标 |")
    assert "| — | — | A | 否 | 0.8000 | 0.6667 | 0.8000 | 第一公式 | 合理区 | 低于高估线 | — | — | 50.0000 | 正常 |" in completed.stdout


def test_pool_json_price_fields_match_core_evaluate(tmp_path):
    path = _write_pool(tmp_path, {
        "stocks": [{
            "code": "SYN001",
            "name": "合成手算",
            "market": "A",
            "pe": 14.0,
            "pb": 2.8,
            "roe": 20.0,
            "roe_years": 10,
            "cyclical": False,
            "price": 20.0,
        }]
    })
    completed = _run(str(path), "--json")
    assert completed.returncode == 0
    result = json.loads(completed.stdout)["results"][0]
    assert result["price"] == pytest.approx(20.0)

    expected = evaluate(StockInput.from_dict({
        "code": "SYN001",
        "name": "合成手算",
        "market": "A",
        "pe": 14.0,
        "pb": 2.8,
        "roe": 20.0,
        "roe_years": 10,
        "cyclical": False,
        "price": 20.0,
    }))
    assert result["buy_price_4zhe"] == pytest.approx(
        buy_price_4zhe(20.0, expected.governing_pr)
    )
    assert result["target_price_pr1"] == pytest.approx(
        target_price_pr1(20.0, expected.governing_pr)
    )
    assert result["buy_price_4zhe"] == pytest.approx(11.428571428571429)
    assert result["target_price_pr1"] == pytest.approx(28.571428571428573)


def test_eval_json_price_fields_hand_computed():
    completed = _run(
        "eval", "--price", "10", "--pe", "12", "--pb", "1.5", "--roe", "15", "--json"
    )
    assert completed.returncode == 0
    result = json.loads(completed.stdout)

    assert result["price"] == pytest.approx(10.0)
    assert result["governing_pr"] == pytest.approx(0.8)
    assert result["buy_price_4zhe"] == pytest.approx(5.0)
    assert result["target_price_pr1"] == pytest.approx(12.5)


def test_eval_markdown_price_computed_buy_and_target():
    completed = _run(
        "eval", "--price", "10", "--pe", "12", "--pb", "1.5", "--roe", "15",
        "--market", "A",
    )
    assert completed.returncode == 0
    assert completed.stderr == ""
    assert "| 5.0000 | 12.5000 | 50.0000 | 正常 |" in completed.stdout


def test_eval_json_missing_price_has_null_target_fields():
    completed = _run("eval", "--pe", "12", "--pb", "1.5", "--roe", "15", "--json")
    assert completed.returncode == 0
    result = json.loads(completed.stdout)

    assert result["price"] is None
    assert result["buy_price_4zhe"] is None
    assert result["target_price_pr1"] is None


@pytest.mark.parametrize("dirty", ["abc", "nan", "inf", "-inf"])
def test_eval_dirty_pe_exits_1_without_traceback(dirty):
    completed = _run("eval", "--pe", dirty)
    assert completed.returncode == 1
    assert completed.stdout == ""
    assert "数值非法" in completed.stderr
    assert "Traceback" not in completed.stderr


def test_eval_dirty_roe_years_exits_1_without_traceback():
    completed = _run("eval", "--pe", "12", "--pb", "1.5", "--roe", "15", "--roe-years", "5.5")
    assert completed.returncode == 1
    assert completed.stdout == ""
    assert "必须为整数" in completed.stderr
    assert "Traceback" not in completed.stderr


# --------------------------------------------------------------------------- #
# --sort pr（口径计算排序，不是推荐清单）
# --------------------------------------------------------------------------- #

_SORT_POOL = {
    "stocks": [
        {"code": "C", "name": "无法计算", "market": "A", "pe": None, "pb": None, "roe": None,
         "roe_years": None, "cyclical": False, "price": None},
        {"code": "A", "name": "0.8", "market": "A", "pe": 16.0, "pb": 3.2, "roe": 20.0,
         "roe_years": 10, "cyclical": False, "price": 32.0},
        {"code": "B", "name": "0.4", "market": "A", "pe": 8.0, "pb": 1.6, "roe": 20.0,
         "roe_years": 10, "cyclical": False, "price": 16.0},
    ]
}


def test_sort_pr_orders_governing_ascending_with_none_last(tmp_path):
    path = _write_pool(tmp_path, _SORT_POOL)
    completed = _run(str(path), "--sort", "pr", "--json")
    assert completed.returncode == 0
    payload = json.loads(completed.stdout)
    ordered = [(item["code"], item["governing_pr"]) for item in payload["results"]]
    assert ordered == [("B", pytest.approx(0.4)), ("A", pytest.approx(0.8)), ("C", None)]
    assert payload["results"][-1]["governing_pr"] is None


def test_default_pool_order_keeps_input_order(tmp_path):
    path = _write_pool(tmp_path, _SORT_POOL)
    completed = _run(str(path), "--json")
    assert completed.returncode == 0
    payload = json.loads(completed.stdout)
    assert [item["code"] for item in payload["results"]] == ["C", "A", "B"]


def test_sort_pr_ties_keep_input_order(tmp_path):
    path = _write_pool(tmp_path, {
        "stocks": [
            {"code": "X", "market": "A", "pe": 10.0, "pb": 2.0, "roe": 20.0},
            {"code": "Y", "market": "A", "pe": 10.0, "pb": 2.0, "roe": 20.0},
        ]
    })
    completed = _run(str(path), "--sort", "pr", "--json")
    assert completed.returncode == 0
    payload = json.loads(completed.stdout)
    assert [item["code"] for item in payload["results"]] == ["X", "Y"]


# --------------------------------------------------------------------------- #
# console entry point：cli.main 无参调用时读 sys.argv
# --------------------------------------------------------------------------- #

def test_pyproject_declares_console_script():
    text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '[project.scripts]' in text
    assert 'dnpr = "dnpr.cli:main"' in text


def test_main_callable_without_args_reads_sys_argv(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["dnpr", str(REPO_ROOT / "examples" / "synthetic_pool.json")])
    exit_code = main()
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "| 代码 |" in captured.out
    assert "SYN001" in captured.out
