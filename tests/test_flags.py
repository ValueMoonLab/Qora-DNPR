"""旗标正例/反例与并存测试。"""

import pytest

from dnpr.core import (FLAG_MISSING_INPUT, FLAG_PR_LT_010,
                       FLAG_PR_NONPOSITIVE, FLAG_ROE_DISTORTION,
                       FLAG_ROE_YEARS_LT5, StockInput, evaluate)


def _stock(**overrides):
    values = dict(
        code="SYN-F",
        name="合成旗标",
        market="A",
        pe=20.0,
        pb=4.0,
        roe=20.0,
        roe_years=10,
        cyclical=False,
    )
    values.update(overrides)
    return StockInput(**values)


def test_roe_distortion_positive_and_boundary_controls():
    assert FLAG_ROE_DISTORTION in evaluate(_stock(roe=55.0)).flags
    assert FLAG_ROE_DISTORTION not in evaluate(_stock(roe=50.0)).flags
    assert FLAG_ROE_DISTORTION in evaluate(_stock(roe=3.0)).flags
    assert FLAG_ROE_DISTORTION not in evaluate(_stock(roe=5.0)).flags


def test_missing_input_positive_and_complete_control():
    assert FLAG_MISSING_INPUT in evaluate(_stock(pe=None)).flags
    assert FLAG_MISSING_INPUT in evaluate(_stock(pb=None)).flags
    assert FLAG_MISSING_INPUT in evaluate(_stock(roe=None)).flags
    assert FLAG_MISSING_INPUT not in evaluate(_stock()).flags


def test_roe_years_positive_and_boundary_controls():
    assert FLAG_ROE_YEARS_LT5 in evaluate(_stock(roe_years=4)).flags
    assert FLAG_ROE_YEARS_LT5 not in evaluate(_stock(roe_years=5)).flags
    assert FLAG_ROE_YEARS_LT5 not in evaluate(_stock(roe_years=None)).flags


def test_pr_nonpositive_positive_and_negative_controls():
    nonpositive = evaluate(_stock(pe=-5.0, roe=20.0))
    assert nonpositive.governing_pr == pytest.approx(-0.25)
    assert FLAG_PR_NONPOSITIVE in nonpositive.flags

    zero = evaluate(_stock(pe=0.0, roe=20.0))
    assert zero.governing_pr == pytest.approx(0.0)
    assert FLAG_PR_NONPOSITIVE in zero.flags

    positive = evaluate(_stock(pe=2.0, roe=20.0))
    assert positive.governing_pr == pytest.approx(0.1)
    assert FLAG_PR_NONPOSITIVE not in positive.flags


def test_pr_lt_010_positive_boundary_and_above_controls():
    low = evaluate(_stock(pe=1.0, roe=20.0))
    assert low.governing_pr == pytest.approx(0.05)
    assert FLAG_PR_LT_010 in low.flags

    at_ten = evaluate(_stock(pe=2.0, roe=20.0))
    assert at_ten.governing_pr == pytest.approx(0.10)
    assert FLAG_PR_LT_010 not in at_ten.flags

    above_ten = evaluate(_stock(pe=2.5, roe=20.0))
    assert above_ten.governing_pr == pytest.approx(0.125)
    assert FLAG_PR_LT_010 not in above_ten.flags


def test_flags_can_coexist_and_keep_structured_order():
    result = evaluate(_stock(pe=None, roe=55.0, roe_years=4, cyclical=True))
    # 缺 PE 时 pr2 仍可算：100*4/55^2 ≈ 0.1322，不触发 PR_LT_010。
    assert result.flags == [
        FLAG_ROE_DISTORTION,
        FLAG_MISSING_INPUT,
        FLAG_ROE_YEARS_LT5,
    ]


def test_no_flags_is_empty_list():
    assert evaluate(_stock()).flags == []

