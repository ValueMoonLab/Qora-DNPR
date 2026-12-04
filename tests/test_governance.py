"""周期治理、缺失输入与派生价格 helper 测试。"""

import pytest

from dnpr.core import (FLAG_MISSING_INPUT, StockInput, buy_price_4zhe,
                       evaluate, target_price_pr1)


def _stock(**overrides):
    values = dict(
        code="SYN-G",
        name="合成治理",
        market="A",
        pe=10.0,
        pb=1.6,
        roe=20.0,
        roe_years=10,
        cyclical=False,
        price=8.0,
    )
    values.update(overrides)
    return StockInput(**values)


def test_cyclical_uses_pr2_and_noncyclical_uses_pr1():
    cyc = evaluate(_stock(cyclical=True))
    assert cyc.pr1 == pytest.approx(0.5)
    assert cyc.pr2 == pytest.approx(0.4)
    assert cyc.governing_pr == pytest.approx(0.4)
    assert cyc.basis == "第二公式"

    plain = evaluate(_stock(cyclical=False))
    assert plain.pr1 == pytest.approx(0.5)
    assert plain.pr2 == pytest.approx(0.4)
    assert plain.governing_pr == pytest.approx(0.5)
    assert plain.basis == "第一公式"


def test_need_fall_always_uses_pr1_even_for_cyclical():
    result = evaluate(_stock(cyclical=True))
    # PR1=0.50 ⇒ 20%；若误用治理值 PR2=0.40 会得到 0%。
    assert result.need_fall_pct == pytest.approx(20.0)
    assert result.zone == "4折区"

    at_four = evaluate(_stock(cyclical=True, pe=8.0, pb=1.6))
    assert at_four.pr1 == pytest.approx(0.4)
    assert at_four.governing_pr == pytest.approx(0.4)
    assert at_four.need_fall_pct == pytest.approx(0.0)


def test_missing_pe_cyclical_still_computes_pr2_governance():
    result = evaluate(_stock(pe=None, pb=2.0, cyclical=True))
    assert result.pr1 is None
    assert result.pr2 == pytest.approx(0.5)
    assert result.governing_pr == pytest.approx(0.5)
    assert result.computable is True
    assert result.need_fall_pct is None
    assert result.missing_inputs == ["pe"]
    assert result.flags == [FLAG_MISSING_INPUT]


def test_missing_pb_noncyclical_computes_pr1_governance():
    result = evaluate(_stock(pb=None, cyclical=False))
    assert result.pr1 == pytest.approx(0.5)
    assert result.pr2 is None
    assert result.governing_pr == pytest.approx(0.5)
    assert result.computable is True
    assert result.diff_pct is None
    assert result.missing_inputs == ["pb"]


def test_missing_roe_makes_everything_uncomputable():
    result = evaluate(_stock(roe=None))
    assert result.pr1 is None
    assert result.pr2 is None
    assert result.governing_pr is None
    assert result.zone is None
    assert result.verdict is None
    assert result.need_fall_pct is None
    assert result.fair_pb is None
    assert result.diff_pct is None
    assert result.computable is False
    assert result.missing_inputs == ["roe"]


def test_all_missing_is_uncomputable_and_lists_all_inputs():
    result = evaluate(_stock(pe=None, pb=None, roe=None, price=None))
    assert result.computable is False
    assert result.pr1 is None
    assert result.pr2 is None
    assert result.governing_pr is None
    assert result.need_fall_pct is None
    assert result.fair_pb is None
    assert result.diff_pct is None
    assert result.missing_inputs == ["pe", "pb", "roe"]


def test_derived_price_helpers_positive_and_negative_controls():
    assert buy_price_4zhe(28.0, 0.7) == pytest.approx(16.0)
    assert target_price_pr1(28.0, 0.7) == pytest.approx(40.0)

    # PR_LT_010：失真 PR 不输出买点价
    assert buy_price_4zhe(10.0, 0.05) is None
    assert target_price_pr1(10.0, 0.05) is None

    # 0.10 恰为允许边界
    assert buy_price_4zhe(10.0, 0.10) == pytest.approx(40.0)
    assert target_price_pr1(10.0, 0.10) == pytest.approx(100.0)

    assert buy_price_4zhe(None, 0.7) is None
    assert buy_price_4zhe(28.0, None) is None
    assert buy_price_4zhe(28.0, 0.0) is None
    assert buy_price_4zhe(28.0, -0.1) is None
    assert target_price_pr1(None, 0.7) is None
    assert target_price_pr1(28.0, 0.0) is None


def test_pr_nonpositive_has_no_zone():
    result = evaluate(_stock(pe=-5.0, pb=1.6, roe=20.0, cyclical=False))
    assert result.governing_pr == pytest.approx(-0.25)
    assert result.zone is None
    assert result.need_fall_pct is None


def test_from_dict_normalizes_placeholders_ignores_unknown_and_defaults():
    stock = StockInput.from_dict(
        {
            "code": "SYN-D",
            "name": "合成归一",
            "market": "A",
            "pe": "",
            "pb": "-",
            "roe": "--",
            "unknown_field": "ignored",
        }
    )
    assert stock.pe is None
    assert stock.pb is None
    assert stock.roe is None
    assert stock.roe_years is None
    assert stock.cyclical is False
    assert stock.price is None
    assert not hasattr(stock, "unknown_field")

    numeric = StockInput.from_dict(
        {"code": "SYN-N", "name": "合成数值", "market": "HK",
         "pe": "14.5", "pb": 2, "roe": "20", "roe_years": "9",
         "cyclical": "true", "price": "29"}
    )
    assert numeric.pe == pytest.approx(14.5)
    assert numeric.pb == pytest.approx(2.0)
    assert numeric.roe == pytest.approx(20.0)
    assert numeric.roe_years == 9
    assert numeric.cyclical is True
    assert numeric.price == pytest.approx(29.0)

