"""基础公式与恒等关系测试。"""

import random

import pytest

from dnpr.core import diff_pct, fair_pb, need_fall_pct, pr1, pr2


def test_pr1_positive_and_missing_controls():
    assert pr1(20.0, 20.0) == pytest.approx(1.0)
    assert pr1(14.0, 20.0) == pytest.approx(0.7)
    assert pr1(None, 20.0) is None
    assert pr1(20.0, None) is None
    assert pr1(20.0, 0) is None
    assert pr1(20.0, 0.0) is None
    assert pr1(-20.0, 20.0) == pytest.approx(-1.0)


def test_pr2_positive_and_missing_controls():
    assert pr2(4.0, 20.0) == pytest.approx(1.0)
    assert pr2(2.8, 20.0) == pytest.approx(0.7)
    assert pr2(1.6, 20.0) == pytest.approx(0.4)
    assert pr2(None, 20.0) is None
    assert pr2(4.0, None) is None
    assert pr2(4.0, 0) is None
    assert pr2(4.0, 0.0) is None


def test_fair_pb_positive_and_missing_controls():
    assert fair_pb(20.0) == pytest.approx(4.0)
    assert fair_pb(30.0) == pytest.approx(9.0)
    assert fair_pb(0) is None
    assert fair_pb(None) is None


def test_diff_pct_keeps_sign_and_missing_controls():
    assert diff_pct(0.5, 0.4) == pytest.approx(-20.0)
    assert diff_pct(0.5, 0.6) == pytest.approx(20.0)
    assert diff_pct(0.5, 0.5) == pytest.approx(0.0)
    assert diff_pct(-0.5, -0.4) == pytest.approx(20.0)
    assert diff_pct(None, 0.4) is None
    assert diff_pct(0.5, None) is None
    assert diff_pct(0.0, 0.4) is None


def test_diff_and_need_fall_accept_pinned_keyword_names():
    assert diff_pct(pr1=0.5, pr2=0.4) == pytest.approx(-20.0)
    assert need_fall_pct(pr1=0.5) == pytest.approx(20.0)


def test_pr1_equals_pr2_when_pe_is_implied_by_pb_and_roe():
    rng = random.Random(20261204)
    for _ in range(200):
        pb = rng.uniform(0.1, 20.0)
        roe = rng.uniform(0.5, 60.0)
        pe = 100.0 * pb / roe
        assert pr1(pe, roe) == pytest.approx(pr2(pb, roe), rel=0.0, abs=1e-12)


def test_pr2_is_one_iff_pb_equals_fair_pb():
    for roe in (5.0, 12.5, 20.0, 33.3, 50.0):
        # 正例：PB 恰好等于合理 PB ⇒ PR2 恰为 1
        assert pr2(fair_pb(roe), roe) == pytest.approx(1.0, abs=1e-12)
        # 反例：PB 偏离合理 PB ⇒ PR2 不为 1
        assert pr2(fair_pb(roe) * (1.0 + 1e-9), roe) != pytest.approx(1.0, abs=1e-12)

