"""合成池逐只勾稽：期望表全部手算硬编码，不用被测函数生成期望值。"""

import json
from pathlib import Path

import pytest

from dnpr.core import StockInput, evaluate


REPO_ROOT = Path(__file__).resolve().parents[1]
POOL_PATH = REPO_ROOT / "examples" / "synthetic_pool.json"


EXPECTED = {
    "SYN001": {
        "pr1": 0.70,
        "pr2": 0.70,
        "governing_pr": 0.70,
        "basis": "第一公式",
        "zone": "合理区",
        "verdict": "低于高估线",
        "need_fall_pct": 42.85714285714286,
        "flags": [],
    },
    "SYN002": {
        "pr1": 0.50,
        "pr2": 0.40,
        "governing_pr": 0.40,
        "basis": "第二公式",
        "zone": "4折区",
        "verdict": "低于高估线",
        "need_fall_pct": 20.0,
        "flags": [],
    },
    "SYN003": {
        "pr1": 0.80,
        "pr2": 0.80,
        "governing_pr": 0.80,
        "basis": "第一公式",
        "zone": "合理区",
        "verdict": "高于高估线",
        "need_fall_pct": 50.0,
        "flags": [],
    },
    "SYN004": {
        "pr1": None,
        "pr2": 0.50,
        "governing_pr": 0.50,
        "basis": "第二公式",
        "zone": "5折区",
        "verdict": "低于高估线",
        "need_fall_pct": None,
        "flags": ["MISSING_INPUT"],
    },
    "SYN005": {
        "pr1": 0.80,
        "pr2": 0.3305785123966942,
        "governing_pr": 0.80,
        "basis": "第一公式",
        "zone": "合理区",
        "verdict": "低于高估线",
        "need_fall_pct": 50.0,
        "flags": ["ROE_DISTORTION"],
    },
    "SYN006": {
        "pr1": 0.50,
        "pr2": 0.50,
        "governing_pr": 0.50,
        "basis": "第一公式",
        "zone": "5折区",
        "verdict": "低于高估线",
        "need_fall_pct": 20.0,
        "flags": ["ROE_DISTORTION"],
    },
    "SYN007": {
        "pr1": 0.60,
        "pr2": 0.60,
        "governing_pr": 0.60,
        "basis": "第一公式",
        "zone": "6折区",
        "verdict": "低于高估线",
        "need_fall_pct": 33.33333333333333,
        "flags": ["ROE_YEARS_LT5"],
    },
    "SYN008": {
        "pr1": 0.40,
        "pr2": 0.40,
        "governing_pr": 0.40,
        "basis": "第一公式",
        "zone": "4折区",
        "verdict": "低于高估线",
        "need_fall_pct": 0.0,
        "flags": [],
    },
    "SYN009": {
        "pr1": 0.80,
        "pr2": 0.80,
        "governing_pr": 0.80,
        "basis": "第一公式",
        "zone": "合理区",
        "verdict": "低于高估线",
        "need_fall_pct": 50.0,
        "flags": [],
    },
    "SYN010": {
        "pr1": None,
        "pr2": None,
        "governing_pr": None,
        "basis": "第一公式",
        "zone": None,
        "verdict": None,
        "need_fall_pct": None,
        "flags": ["MISSING_INPUT"],
    },
}


def _load_pool():
    with POOL_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def test_pool_is_explicitly_synthetic_and_has_ten_unique_names():
    payload = _load_pool()
    assert payload["_meta"]["synthetic"] is True
    assert len(payload["stocks"]) == 10
    codes = [item["code"] for item in payload["stocks"]]
    assert codes == [f"SYN{index:03d}" for index in range(1, 11)]
    assert len(set(codes)) == 10


@pytest.mark.parametrize("code", list(EXPECTED))
def test_synthetic_pool_matches_hand_computed_table(code):
    payload = _load_pool()
    raw = next(item for item in payload["stocks"] if item["code"] == code)
    result = evaluate(StockInput.from_dict(raw))
    expected = EXPECTED[code]

    for field in ("pr1", "pr2", "governing_pr", "need_fall_pct"):
        actual = getattr(result, field)
        want = expected[field]
        if want is None:
            assert actual is None, f"{code}.{field} 应为 None"
        else:
            assert actual == pytest.approx(want, rel=0.0, abs=1e-9), f"{code}.{field}"

    assert result.basis == expected["basis"]
    assert result.zone == expected["zone"]
    assert result.verdict == expected["verdict"]
    assert result.flags == expected["flags"]


def test_synthetic_pool_governance_and_identity_cross_checks():
    payload = _load_pool()
    for raw in payload["stocks"]:
        result = evaluate(StockInput.from_dict(raw))
        if result.computable:
            assert result.governing_pr is not None
        if result.pr1 is not None and result.pr2 is not None and result.pr1 != 0:
            assert result.diff_pct is not None

