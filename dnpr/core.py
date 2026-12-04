"""丁宁市赚率（DNPR）纯计算核心。

本模块只依赖 Python 标准库，不读取数据文件、不访问网络、不执行 I/O。
所有输入 ROE 均为百分数数值口径（``roe=20.0`` 表示 20%），PE/PB 为
无量纲倍数；所有浮点结果保留全精度，四舍五入仅属于展示层。

方法归属：市赚率（PR）方法论归公众号作者 ericwarn丁宁；代码 MIT，AS IS，不构成投资建议。
Attribution: PR methodology by ericwarn丁宁; MIT code, AS IS, not investment advice.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional


__all__ = [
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
    "HIGH_LINE_A",
    "HIGH_LINE_HK",
    "HIGH_LINE_HK_ALT",
    "ZONE_4",
    "ZONE_5",
    "ZONE_6",
    "ZONE_8",
    "FLAG_ROE_DISTORTION",
    "FLAG_MISSING_INPUT",
    "FLAG_ROE_YEARS_LT5",
    "FLAG_PR_NONPOSITIVE",
    "FLAG_PR_LT_010",
]


HIGH_LINE_A = 1.00
HIGH_LINE_HK = 0.72
HIGH_LINE_HK_ALT = 0.80  # 股息税 20% 档备选，默认不使用

ZONE_4 = 0.40
ZONE_5 = 0.50
ZONE_6 = 0.60
ZONE_8 = 0.80

FLAG_ROE_DISTORTION = "ROE_DISTORTION"
FLAG_MISSING_INPUT = "MISSING_INPUT"
FLAG_ROE_YEARS_LT5 = "ROE_YEARS_LT5"
FLAG_PR_NONPOSITIVE = "PR_NONPOSITIVE"
FLAG_PR_LT_010 = "PR_LT_010"


def _is_canonical_missing(value: Any) -> bool:
    """Return True for the canonical missing placeholders used by input data."""

    return value is None or value in ("", "-", "--")


def _as_float(value: Any) -> Optional[float]:
    """Normalize a possibly textual numeric value, mirroring reference ``fnum``."""

    if _is_canonical_missing(value):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_int(value: Any) -> Optional[int]:
    number = _as_float(value)
    return None if number is None else int(number)


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "y", "是")
    return bool(value)


def _as_text(value: Any) -> Optional[str]:
    return None if _is_canonical_missing(value) else str(value)


def pr1(pe: Optional[float], roe: Optional[float]) -> Optional[float]:
    """第一公式：``PR1 = PE / ROE``（ROE 为百分数数值）。

    ``pe is None`` 或 ``roe is None/0`` 时返回 ``None``。
    """

    if pe is None or roe is None or roe == 0:
        return None
    return pe / roe


def pr2(pb: Optional[float], roe: Optional[float]) -> Optional[float]:
    """第二公式：``PR2 = 100 * PB / ROE**2``（ROE 为百分数数值）。

    ``pb is None`` 或 ``roe is None/0`` 时返回 ``None``。
    """

    if pb is None or roe is None or roe == 0:
        return None
    return 100.0 * pb / (roe * roe)


def fair_pb(roe: Optional[float]) -> Optional[float]:
    """PR=1 时的合理 PB：``roe**2 / 100``；``roe is None/0`` 时返回 ``None``。"""

    if roe is None or roe == 0:
        return None
    return roe * roe / 100.0


def diff_pct(
    pr1: Optional[float], pr2: Optional[float]
) -> Optional[float]:
    """两公式差异百分比：``(second - first) / abs(first) * 100``。

    保留符号（审计裁定 B20，不得取绝对值）。任一边为 ``None`` 或
    ``first == 0`` 时返回 ``None``。
    """

    if pr1 is None or pr2 is None or pr1 == 0:
        return None
    return (pr2 - pr1) / abs(pr1) * 100.0


def zone(pr: Optional[float]) -> Optional[str]:
    """按治理 PR 返回折数区间，边界含等号。

    判定顺序：``<=0.40`` 4折区、``<=0.50`` 5折区、``<=0.60`` 6折区、
    ``<=0.80`` 合理区、否则偏贵。

    特殊修正（区别于旧参考实现）：``pr <= 0`` 时返回 ``None``，不给出
    档位；非正 PR 交由 ``PR_NONPOSITIVE`` 旗标处理。``pr is None`` 亦
    返回 ``None``。
    """

    if pr is None or pr <= 0:
        return None
    if pr <= ZONE_4:
        return "4折区"
    if pr <= ZONE_5:
        return "5折区"
    if pr <= ZONE_6:
        return "6折区"
    if pr <= ZONE_8:
        return "合理区"
    return "偏贵"


def high_line(market: str) -> float:
    """返回市场高估线：A 股 1.00，港股 0.72（28% 股息税档保守值）。"""

    return HIGH_LINE_HK if market == "HK" else HIGH_LINE_A


def need_fall_pct(pr1: Optional[float]) -> Optional[float]:
    """距 4 折还需下跌百分比，固定使用第一公式 PR1。

    ``first is None`` 或 ``first <= 0`` 返回 ``None``；``0 < first <= 0.40``
    返回 ``0.0``；否则返回 ``(1 - 0.40 / first) * 100``。
    """

    if pr1 is None or pr1 <= 0:
        return None
    if pr1 <= ZONE_4:
        return 0.0
    return (1.0 - ZONE_4 / pr1) * 100.0


def buy_price_4zhe(
    price: Optional[float], governing_pr: Optional[float]
) -> Optional[float]:
    """按治理 PR 推算 4 折买点价；输入无效或治理 PR<0.10 时返回 ``None``。"""

    if price is None or governing_pr is None or governing_pr <= 0:
        return None
    if governing_pr < 0.10:
        return None
    return price * ZONE_4 / governing_pr


def target_price_pr1(
    price: Optional[float], governing_pr: Optional[float]
) -> Optional[float]:
    """按治理 PR 推算 PR1=1 的目标价；输入无效或治理 PR<0.10 时返回 ``None``。"""

    if price is None or governing_pr is None or governing_pr <= 0:
        return None
    if governing_pr < 0.10:
        return None
    return price / governing_pr


@dataclass
class StockInput:
    """单只标的的原始输入（ROE 为百分数数值）。"""

    code: str
    name: str
    market: str
    pe: Optional[float]
    pb: Optional[float]
    roe: Optional[float]
    roe_years: Optional[int] = None
    cyclical: bool = False
    price: Optional[float] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "StockInput":
        """从字典构造；未知字段忽略，缺失字段为 ``None``。

        字符串 ``''``/``'-'``/``'--'`` 归一为 ``None``（参考 ``fnum``）。
        """

        return cls(
            code=_as_text(data.get("code")) or "",
            name=_as_text(data.get("name")) or "",
            market=_as_text(data.get("market")) or "",
            pe=_as_float(data.get("pe")),
            pb=_as_float(data.get("pb")),
            roe=_as_float(data.get("roe")),
            roe_years=_as_int(data.get("roe_years")),
            cyclical=_as_bool(data.get("cyclical", False)),
            price=_as_float(data.get("price")),
        )


@dataclass
class PRResult:
    """单只标的的评估结果；``None`` 表示不可算或缺失，绝不填零。"""

    pr1: Optional[float]
    pr2: Optional[float]
    governing_pr: Optional[float]
    basis: Optional[str]
    zone: Optional[str]
    high_line: Optional[float]
    verdict: Optional[str]
    need_fall_pct: Optional[float]
    fair_pb: Optional[float]
    diff_pct: Optional[float]
    flags: List[str]
    missing_inputs: List[str]
    computable: bool


def evaluate(stock: StockInput) -> PRResult:
    """评估一只标的，返回完整 :class:`PRResult`。"""

    first = pr1(stock.pe, stock.roe)
    second = pr2(stock.pb, stock.roe)

    if stock.cyclical:
        governing = second
        basis = "第二公式"
    else:
        governing = first
        basis = "第一公式"

    line = high_line(stock.market)
    if governing is None:
        verdict = None
    elif governing > line:
        verdict = "高于高估线"
    else:
        verdict = "低于高估线"

    missing: List[str] = []
    if stock.pe is None:
        missing.append("pe")
    if stock.pb is None:
        missing.append("pb")
    if stock.roe is None:
        missing.append("roe")

    flags: List[str] = []
    if stock.roe is not None and (stock.roe > 50 or stock.roe < 5):
        flags.append(FLAG_ROE_DISTORTION)
    if missing:
        flags.append(FLAG_MISSING_INPUT)
    if stock.roe_years is not None and stock.roe_years < 5:
        flags.append(FLAG_ROE_YEARS_LT5)
    if governing is not None and governing <= 0:
        flags.append(FLAG_PR_NONPOSITIVE)
    if governing is not None and 0 < governing < 0.10:
        flags.append(FLAG_PR_LT_010)

    return PRResult(
        pr1=first,
        pr2=second,
        governing_pr=governing,
        basis=basis,
        zone=zone(governing),
        high_line=line,
        verdict=verdict,
        need_fall_pct=need_fall_pct(first),
        fair_pb=fair_pb(stock.roe),
        diff_pct=diff_pct(first, second),
        flags=flags,
        missing_inputs=missing,
        computable=governing is not None,
    )
