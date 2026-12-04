"""第 6 轮回归测试：锁定 codex_report_r5.md 中 4 个真 bug 的修复 + 1 处文档口径。

覆盖 R5-B1（非有限输入不造数）、R5-B2（_as_int 脏值不抛异常）、
R5-B3（CLI 非 dict _meta 宽容渲染）、R5-B4（market 归一化与未知市场旗标）、
R5-D1（target_price_pr1 名实口径的文档锁行为）。
"""

import json
import math

import pytest

from dnpr.adapters.akshare_adapter import parse_indicator_row
from dnpr.cli import main
from dnpr.core import (FLAG_MARKET_UNKNOWN, FLAG_MISSING_INPUT,
                       FLAG_ROE_YEARS_LT5, StockInput, evaluate, fair_pb,
                       high_line, normalize_market, pr1, pr2,
                       target_price_pr1)


# --------------------------------------------------------------------------- #
# R5-B1 非有限输入 → None，不造数
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("dirty", ["nan", "inf", "-inf", "1e999"])
def test_from_dict_nonfinite_strings_become_none(dirty):
    stock = StockInput.from_dict(
        {"code": "SYN-R1", "market": "A",
         "pe": dirty, "pb": dirty, "roe": dirty, "price": dirty}
    )
    assert stock.pe is None
    assert stock.pb is None
    assert stock.roe is None
    assert stock.price is None


@pytest.mark.parametrize("dirty", ["nan", "inf"])
def test_evaluate_roe_nonfinite_is_missing_not_fabricated(dirty):
    result = evaluate(StockInput.from_dict(
        {"code": "SYN-R1", "name": "脏roe", "market": "A",
         "pe": 10, "pb": 2, "roe": dirty}
    ))
    assert result.pr1 is None
    assert result.pr2 is None
    assert result.governing_pr is None
    assert result.zone is None
    assert result.verdict is None
    assert result.need_fall_pct is None
    assert result.fair_pb is None
    assert result.diff_pct is None
    assert result.computable is False
    assert FLAG_MISSING_INPUT in result.flags


def test_evaluate_pe_overflow_string_becomes_missing_not_fabricated():
    result = evaluate(StockInput.from_dict(
        {"code": "SYN-R1", "name": "脏pe", "market": "A",
         "pe": "1e999", "pb": 2, "roe": 20}
    ))
    # pe 缺失只影响第一公式；PB/ROE 齐全，第二公式仍可合法计算，不算造数。
    assert result.pr1 is None
    assert result.governing_pr is None
    assert result.computable is False
    assert result.pr2 == pytest.approx(0.5)
    assert result.fair_pb == pytest.approx(4.0)
    assert FLAG_MISSING_INPUT in result.flags


@pytest.mark.parametrize(
    "dirty",
    [float("nan"), float("inf"), float("-inf")],
)
def test_direct_nonfinite_stockinput_all_none_and_missing(dirty):
    result = evaluate(StockInput(
        code="SYN-R1", name="直构非有限", market="A",
        pe=dirty, pb=dirty, roe=dirty, roe_years=None, cyclical=False,
        price=dirty,
    ))
    assert result.pr1 is None
    assert result.pr2 is None
    assert result.governing_pr is None
    assert result.zone is None
    assert result.verdict is None
    assert result.need_fall_pct is None
    assert result.fair_pb is None
    assert result.diff_pct is None
    assert result.computable is False
    assert result.missing_inputs == ["pe", "pb", "roe"]
    assert result.flags == [FLAG_MISSING_INPUT]


def test_formula_entries_reject_nonfinite_numbers():
    assert pr1(float("nan"), 20.0) is None
    assert pr1(float("inf"), 20.0) is None
    assert pr1(20.0, float("-inf")) is None
    assert pr2(float("inf"), 20.0) is None
    assert pr2(4.0, float("nan")) is None
    assert fair_pb(float("nan")) is None
    assert fair_pb(float("-inf")) is None


# --------------------------------------------------------------------------- #
# R5-B2 _as_int 对非有限/无法转 int 的脏值返回 None
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("dirty", ["inf", "nan", "abc"])
def test_roe_years_dirty_values_become_none_without_raising(dirty):
    stock = StockInput.from_dict(
        {"code": "SYN-R2", "market": "A", "pe": 10, "pb": 2,
         "roe": 20, "roe_years": dirty}
    )
    assert stock.roe_years is None
    result = evaluate(stock)
    assert FLAG_ROE_YEARS_LT5 not in result.flags


@pytest.mark.parametrize("dirty", ["inf", "nan"])
def test_cli_roe_years_nonfinite_renders_cleanly(tmp_path, capsys, dirty):
    path = tmp_path / "r5_roe_years.json"
    path.write_text(json.dumps(
        {"stocks": [{"code": "S", "market": "A", "pe": 10, "pb": 2,
                     "roe": 20, "roe_years": dirty}]}
    ), encoding="utf-8")
    exit_code = main([str(path)])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Traceback" not in captured.err
    assert captured.err == ""
    assert "正常" in captured.out


# --------------------------------------------------------------------------- #
# R5-B3 CLI 非 dict _meta 不崩
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("meta", [["x"], "x"])
def test_cli_non_dict_meta_renders_table_exit_0(tmp_path, capsys, meta):
    path = tmp_path / "r5_meta.json"
    path.write_text(json.dumps({"_meta": meta, "stocks": []}), encoding="utf-8")
    exit_code = main([str(path)])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Traceback" not in captured.err
    assert captured.err == ""
    assert "| 代码 |" in captured.out
    assert captured.out.startswith("| 代码 |")


# --------------------------------------------------------------------------- #
# R5-B4 market 归一化与未知市场旗标
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize(
    "raw,expected",
    [
        ("A", "A"),
        ("CN", "A"),
        ("SH", "A"),
        ("SZ", "A"),
        ("A股", "A"),
        ("ASHARE", "A"),
        ("hk", "HK"),
        ("H", "HK"),
        ("港股", "HK"),
        ("HKEX", "HK"),
        ("XX", "XX"),
    ],
)
def test_normalize_market_rules(raw, expected):
    assert normalize_market(raw) == expected


@pytest.mark.parametrize("raw", ["hk", "H", "港股", "HKEX", "HK"])
def test_hk_aliases_from_dict_share_hk_verdict(raw):
    stock = StockInput.from_dict(
        {"code": "H1", "name": "港币别名", "market": raw,
         "pe": 16, "pb": 3.2, "roe": 20}
    )
    assert stock.market == "HK"
    result = evaluate(stock)
    assert result.governing_pr == pytest.approx(0.80)
    assert result.verdict == "高于高估线"
    assert result.high_line == pytest.approx(0.72)


def test_unknown_market_uses_a_line_and_flags():
    stock = StockInput(
        code="SYN-U", name="未知市场", market="XX",
        pe=16, pb=3.2, roe=20, roe_years=10, cyclical=False,
    )
    result = evaluate(stock)
    assert result.high_line == pytest.approx(1.00)
    assert result.verdict == "低于高估线"
    assert FLAG_MARKET_UNKNOWN in result.flags
    assert high_line("XX") == pytest.approx(1.00)


@pytest.mark.parametrize(
    "raw,expected",
    [("港股", "HK"), ("H", "HK"), ("SH", "A"), ("CN", "A")],
)
def test_adapter_parse_uses_shared_market_normalization(raw, expected):
    stock = parse_indicator_row({"code": "S", "market": raw})
    assert stock.market == expected


# --------------------------------------------------------------------------- #
# R5-D1 target_price_pr1 名实口径（不改行为，文档已澄清）
# --------------------------------------------------------------------------- #

def test_target_price_pr1_uses_governing_pr_for_cyclical_and_documents_it():
    stock = StockInput(
        code="SYN-G", name="合成周期", market="A",
        pe=10, pb=1.6, roe=20, roe_years=10, cyclical=True, price=8.0,
    )
    result = evaluate(stock)
    assert result.pr1 == pytest.approx(0.5)
    assert result.pr2 == pytest.approx(0.4)
    assert result.governing_pr == pytest.approx(0.4)

    # 行为钉死：周期股按治理 PR(=PR2) 推算 PR2=1 目标价；若按 PR1 会得到 16.0。
    assert target_price_pr1(8.0, result.governing_pr) == pytest.approx(20.0)
    assert target_price_pr1(8.0, result.pr1) == pytest.approx(16.0)

    # 历史命名：函数名含 pr1，但 docstring 须说明周期股实为 PR2=1 目标价。
    assert "PR2=1" in target_price_pr1.__doc__
    assert "历史命名" in target_price_pr1.__doc__
