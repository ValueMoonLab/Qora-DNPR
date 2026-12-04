"""丁宁市赚率（DNPR）开源计算库。

方法归属：市赚率（PR）方法论归公众号作者 ericwarn丁宁；代码 MIT，AS IS，不构成投资建议。
Attribution: PR methodology by ericwarn丁宁; MIT code, AS IS, not investment advice.
"""

from .core import (
    FLAG_MISSING_INPUT,
    FLAG_MARKET_UNKNOWN,
    FLAG_PR_LT_010,
    FLAG_PR_NONPOSITIVE,
    FLAG_ROE_DISTORTION,
    FLAG_ROE_YEARS_LT5,
    HIGH_LINE_A,
    HIGH_LINE_HK,
    HIGH_LINE_HK_ALT,
    PRResult,
    StockInput,
    buy_price_4zhe,
    diff_pct,
    evaluate,
    fair_pb,
    high_line,
    need_fall_pct,
    normalize_market,
    pr1,
    pr2,
    target_price_pr1,
    zone,
)

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "StockInput",
    "PRResult",
    "evaluate",
    "pr1",
    "pr2",
    "fair_pb",
    "diff_pct",
    "zone",
    "need_fall_pct",
    "buy_price_4zhe",
    "target_price_pr1",
    "high_line",
    "normalize_market",
    "HIGH_LINE_A",
    "HIGH_LINE_HK",
    "HIGH_LINE_HK_ALT",
    "FLAG_ROE_DISTORTION",
    "FLAG_MISSING_INPUT",
    "FLAG_ROE_YEARS_LT5",
    "FLAG_PR_NONPOSITIVE",
    "FLAG_PR_LT_010",
    "FLAG_MARKET_UNKNOWN",
]
