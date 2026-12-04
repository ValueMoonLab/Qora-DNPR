"""折数区间与高估线的边界测试。"""

import pytest

from dnpr.core import (HIGH_LINE_A, HIGH_LINE_HK, HIGH_LINE_HK_ALT, StockInput,
                       evaluate, high_line, zone)


EPS = 1e-9


@pytest.mark.parametrize(
    "boundary,below,at,above",
    [
        (0.40, "4折区", "4折区", "5折区"),
        (0.50, "5折区", "5折区", "6折区"),
        (0.60, "6折区", "6折区", "合理区"),
        (0.80, "合理区", "合理区", "偏贵"),
    ],
)
def test_zone_boundaries_both_sides(boundary, below, at, above):
    assert zone(boundary - EPS) == below
    assert zone(boundary) == at
    assert zone(boundary + EPS) == above


def test_zone_none_and_nonpositive_are_unbucketed():
    assert zone(None) is None
    assert zone(0) is None
    assert zone(-0.01) is None
    assert zone(1e-12) == "4折区"


def test_high_line_constants_and_selection():
    assert HIGH_LINE_A == 1.00
    assert HIGH_LINE_HK == 0.72
    assert HIGH_LINE_HK_ALT == 0.80
    assert high_line("A") == 1.00
    assert high_line("HK") == 0.72


def _stock_with_pr(value):
    return StockInput(
        code="SYN-X",
        name="合成边界",
        market="A",
        pe=value,
        pb=1.0,
        roe=1.0,
        cyclical=False,
    )


@pytest.mark.parametrize(
    "line",
    [HIGH_LINE_A, HIGH_LINE_HK],
)
def test_high_line_verdict_both_sides(line):
    market = "HK" if line == HIGH_LINE_HK else "A"

    below = _stock_with_pr(line - EPS)
    below.market = market
    assert evaluate(below).verdict == "低于高估线"

    at = _stock_with_pr(line)
    at.market = market
    assert evaluate(at).verdict == "低于高估线"

    above = _stock_with_pr(line + EPS)
    above.market = market
    assert evaluate(above).verdict == "高于高估线"


def test_hk_and_a_share_lines_disagree_for_same_pr():
    stock = StockInput(
        code="SYN-Y",
        name="合成港股",
        market="HK",
        pe=16.0,
        pb=3.2,
        roe=20.0,
        cyclical=False,
    )
    assert evaluate(stock).verdict == "高于高估线"
    stock.market = "A"
    assert evaluate(stock).verdict == "低于高估线"

