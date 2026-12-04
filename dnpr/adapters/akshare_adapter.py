"""akshare 可选数据适配层：把外部行情/财务行映射为 :class:`dnpr.core.StockInput`。

设计要点
--------
* **核心零依赖**：导入本模块时**不会** ``import akshare``。只有取用网络入口
  ``fetch_stock`` 时才尝试加载 akshare；未安装则抛出带安装提示的
  ``ImportError``。因此 ``import dnpr``、``import dnpr.core`` 以及
  ``from dnpr.adapters.akshare_adapter import parse_indicator_row`` 在无
  akshare 环境完全可用。
* **口径显式**：所有 ROE 一律为**百分数数值**（``20.0`` 表示 20%），PE/PB 为
  无量纲倍数，价格为本币计价（A 股＝人民币，港股＝港元）。若原始数据是
  小数比率（如 ``0.20``），必须由调用方或本适配层**显式 ×100**，绝不静默猜测。
* **缺失即 None**：拿不到、或为脏值（``''``/``'-'``/``'--'``/``'—'``/``'nan'``/
  ``'None'``/``'n/a'``/``NaN``/``inf``）的字段一律映射为 ``None``，交由
  :func:`dnpr.core.evaluate` 的 ``missing_inputs`` 说明，绝不填充或造数。
* **周期不由本库判定**：``fetch_stock`` 的 ``cyclical`` 参数默认 ``False``，
  且不会被任何量化规则自动改写；是否周期须由调用者显式传入（审计 B15）。

沙箱说明
--------
本仓库交付环境**无网络**，下列 akshare 接口的**函数名/列名/口径均未经联网
实测**；注释中标明契约，实际运行以 akshare 当版返回为准。任何一步失败只会让
对应字段变成 ``None``，不会伪造数据。网络取数与纯映射刻意分离：可离线单测
的部分只有 :func:`parse_indicator_row`。
"""

from __future__ import annotations

import math
from typing import Any, Dict, Mapping, Optional, Tuple

from ..core import StockInput


__all__ = ["parse_indicator_row", "fetch_stock"]


_INSTALL_HINT = (
    "需要 akshare 才能使用网络取数函数 fetch_stock，但当前环境未安装 akshare。\n"
    "请任选其一安装后重试：\n"
    "  pip install dnpr[akshare]\n"
    "  pip install akshare\n"
    "若只需离线字段映射，请直接使用 parse_indicator_row(row)。"
)


_MISSING_STRINGS = {"", "-", "--", "—", "nan", "none", "null", "n/a", "na"}


# --------------------------------------------------------------------------- #
# 纯映射层：无 I/O、无第三方依赖，可离线单测。
# --------------------------------------------------------------------------- #

_PE_KEYS = ("pe", "pe_ttm", "市盈率", "市盈率(ttm)", "市盈率-动态", "市盈率(动态)")
_PB_KEYS = ("pb", "市净率")
_ROE_KEYS = ("roe", "净资产收益率", "净资产收益率(%)", "roe_avg", "roe_pct")
_PRICE_KEYS = ("price", "close", "收盘", "收盘价", "最新价", "现价")
_CODE_KEYS = ("code", "symbol", "股票代码", "代码")
_NAME_KEYS = ("name", "名称", "股票名称")
_MARKET_KEYS = ("market", "市场")
_ROE_YEARS_KEYS = ("roe_years", "roe_years_count")
_CYCLICAL_KEYS = ("cyclical",)


def _pick(
    row: Mapping[str, Any],
    keys: Tuple[str, ...],
    avoid: Tuple[str, ...] = (),
) -> Any:
    """按别名取字段：先精确键、再大小写不敏感、最后子串兜底。

    ``avoid`` 列出不得被子串命中的原始键（例如取 ``roe`` 时应排除
    ``roe_years``，否则 ``roe`` 会被 ``roe_years`` 误命中）。
    """

    for key in keys:
        if key in row:
            return row[key]

    lowered = {str(k).strip().lower(): v for k, v in row.items()}
    for key in keys:
        if key.lower() in lowered:
            return lowered[key.lower()]

    avoided = {str(item).strip().lower() for item in avoid}
    for raw_key, value in row.items():
        low = str(raw_key).strip().lower()
        if low in avoided:
            continue
        if any(key.lower() in low for key in keys):
            return value
    return None


def _to_float(value: Any) -> Optional[float]:
    """把可能脏的数值归一为 float；无法解析或非有限值一律 ``None``。"""

    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        text = value.strip().replace(",", "")
        if text.endswith("%"):
            text = text[:-1].strip()
        if text.lower() in _MISSING_STRINGS:
            return None
        try:
            number = float(text)
        except ValueError:
            return None
    else:
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def _to_int(value: Any) -> Optional[int]:
    number = _to_float(value)
    return None if number is None else int(number)


def _to_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y", "是"}
    if value is None:
        return False
    return bool(value)


def _to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        text = value.strip()
        return "" if text.lower() in _MISSING_STRINGS else text
    return str(value)


def parse_indicator_row(row: Mapping[str, Any]) -> StockInput:
    """把一行指标字典映射为 :class:`dnpr.core.StockInput`（纯函数，无 I/O）。

    识别的键（大小写不敏感，含常见中文别名）：

    * ``code`` / ``name`` / ``market``
    * ``pe``（市盈率）/ ``pb``（市净率）/ ``roe``（净资产收益率，**百分数数值**）
    * ``price``（本币现价）/ ``roe_years`` / ``cyclical``

    脏值（``''``/``'-'``/``'--'``/``'—'``/``'nan'``/``'None'``/``'n/a'``/
    ``NaN``/``inf``）一律归一为 ``None``；``cyclical`` 缺省为 ``False``，不会被
    自动置 ``True``。

    注意口径：``roe`` 必须是百分数数值。若原始源返回小数比率（``0.20``），
    请在调用前显式 ``* 100``。
    """

    if not isinstance(row, Mapping):
        raise TypeError("parse_indicator_row 需要一个 dict/Mapping 行")

    roe_year_keys = tuple(
        raw_key
        for raw_key in row
        if any(alias.lower() in str(raw_key).strip().lower() for alias in _ROE_YEARS_KEYS)
    )

    return StockInput(
        code=_to_text(_pick(row, _CODE_KEYS)),
        name=_to_text(_pick(row, _NAME_KEYS)),
        market=_to_text(_pick(row, _MARKET_KEYS)),
        pe=_to_float(_pick(row, _PE_KEYS)),
        pb=_to_float(_pick(row, _PB_KEYS)),
        roe=_to_float(_pick(row, _ROE_KEYS, avoid=roe_year_keys)),
        roe_years=_to_int(_pick(row, _ROE_YEARS_KEYS)),
        cyclical=_to_bool(_pick(row, _CYCLICAL_KEYS)),
        price=_to_float(_pick(row, _PRICE_KEYS)),
    )


# --------------------------------------------------------------------------- #
# 网络取数层：仅在被调用时要求 akshare 存在。所有外部调用都用 ``_safe_call``
# 兜底，失败只让字段变 ``None``，绝不造数。
# --------------------------------------------------------------------------- #


def _ak_module() -> Any:
    """按需导入 akshare；缺失时抛带安装提示的 ``ImportError``。"""

    try:
        import akshare  # type: ignore[import-not-found]
    except ImportError as exc:  # pragma: no cover - 取决于环境是否安装 akshare
        raise ImportError(_INSTALL_HINT) from exc
    return akshare


def _safe_call(func: Any, *args: Any, **kwargs: Any) -> Any:
    """调用外部接口；任何异常返回 ``None``（网络/列名/版本差异都不应崩溃）。"""

    try:
        return func(*args, **kwargs)
    except Exception:  # noqa: BLE001 - 适配层刻意对第三方错误宽进
        return None


def _find_column(frame: Any, keywords: Tuple[str, ...]) -> Optional[str]:
    try:
        columns = [str(column) for column in frame.columns]
    except Exception:  # noqa: BLE001
        return None
    lowered = {column.strip().lower(): column for column in columns}
    for keyword in keywords:
        if keyword.lower() in lowered:
            return lowered[keyword.lower()]
    for column in columns:
        low = column.strip().lower()
        if any(keyword.lower() in low for keyword in keywords):
            return column
    return None


def _sort_by_date(frame: Any) -> Any:
    for candidate in ("日期", "报告期", "date", "trade_date", "时间"):
        column = _find_column(frame, (candidate,))
        if column is not None:
            try:
                return frame.sort_values(by=column)
            except Exception:  # noqa: BLE001
                return frame
    return frame


def _average_series(frame: Any, keywords: Tuple[str, ...], window: int) -> Tuple[Optional[float], int]:
    """从时间序列里取列并计算最近 ``window`` 期的算术均值与实际年数。"""

    if frame is None or getattr(frame, "empty", True):
        return None, 0
    column = _find_column(frame, keywords)
    if column is None:
        return None, 0
    frame = _sort_by_date(frame)
    values = []
    for raw in frame[column].tolist():
        number = _to_float(raw)
        if number is not None:
            values.append(number)
    if not values:
        return None, 0
    if window > 0:
        values = values[-window:]
    return sum(values) / len(values), len(values)


def _lookup_spot_row(frame: Any, code: str, width: int) -> Optional[Dict[str, Any]]:
    if frame is None or getattr(frame, "empty", True):
        return None
    try:
        codes = frame["代码"].astype(str).str.zfill(width)
        matches = frame[codes == code.zfill(width)]
    except Exception:  # noqa: BLE001
        return None
    if matches is None or len(matches) == 0:
        return None
    return dict(matches.iloc[0].to_dict())


def _a_share_symbol(code: str) -> str:
    code = str(code).strip()
    if "." in code:
        return code
    if code.startswith(("6", "9")):
        return f"{code}.SH"
    if code.startswith(("0", "3")):
        return f"{code}.SZ"
    if code.startswith(("4", "8")):
        return f"{code}.BJ"
    return code


def _a_share_row(ak: Any, code: str, window: int) -> Dict[str, Any]:
    """A 股字段来源（口径注释）：

    * 现价：``stock_zh_a_spot_em`` 的「最新价」，单位人民币。
    * PE：优先「市盈率-动态」（**动态口径，非 TTM**）；若需 TTM 请改用其他接口。
    * PB：「市净率」（MRQ）。
    * ROE：「净资产收益率」（百分数），取最近 ``window`` 个年度报告期均值；
      列名/顺序随 akshare 版本可能变化，取不到即 ``None``。
    """

    data: Dict[str, Any] = {}
    spot = _safe_call(ak.stock_zh_a_spot_em)
    spot_row = _lookup_spot_row(spot, code, 6)
    if spot_row:
        data["name"] = spot_row.get("名称")
        data["price"] = spot_row.get("最新价")
        data["pe"] = spot_row.get("市盈率-动态")
        data["pb"] = spot_row.get("市净率")

    frame = _safe_call(
        ak.stock_financial_analysis_indicator_em,
        symbol=_a_share_symbol(code),
        indicator="按年度",
    )
    if frame is None:
        frame = _safe_call(ak.stock_financial_analysis_indicator, symbol=str(code).strip())
    roe, roe_years = _average_series(frame, _ROE_KEYS, window)
    data["roe"] = roe
    data["roe_years"] = roe_years
    return data


def _hk_latest_indicator(ak: Any, code: str, indicator: str) -> Optional[float]:
    frame = _safe_call(
        ak.stock_hk_indicator_eniu,
        symbol=f"hk{code.zfill(5)}",
        indicator=indicator,
    )
    if frame is None or getattr(frame, "empty", True):
        return None
    column = _find_column(frame, (indicator, "value", "数值"))
    if column is None:
        try:
            column = str(frame.columns[-1])
        except Exception:  # noqa: BLE001
            return None
    frame = _sort_by_date(frame)
    for raw in reversed(frame[column].tolist()):
        number = _to_float(raw)
        if number is not None:
            return number
    return None


def _hk_row(ak: Any, code: str, window: int) -> Dict[str, Any]:
    """港股字段来源（口径注释）：

    * 现价/名称：``stock_hk_spot_em`` 的「最新价」/「名称」，单位港元。
    * PE/PB：优先取 ``stock_hk_spot_em``（若含）；否则用
      ``stock_hk_indicator_eniu`` 的「市盈率」「市净率」最新值。
    * ROE：「净资产收益率」（百分数），取最近 ``window`` 个年度均值；
      取不到即 ``None``。所有货币均为港元，PE/PB 无量纲。
    """

    data: Dict[str, Any] = {}
    spot = _safe_call(ak.stock_hk_spot_em)
    spot_row = _lookup_spot_row(spot, code, 5)
    if spot_row:
        data["name"] = spot_row.get("名称")
        data["price"] = spot_row.get("最新价")
        data["pe"] = spot_row.get("市盈率")
        data["pb"] = spot_row.get("市净率")
    if data.get("pe") is None:
        data["pe"] = _hk_latest_indicator(ak, code, "市盈率")
    if data.get("pb") is None:
        data["pb"] = _hk_latest_indicator(ak, code, "市净率")

    frame = _safe_call(
        ak.stock_financial_hk_analysis_indicator_em,
        symbol=code.zfill(5),
        indicator="年度",
    )
    roe, roe_years = _average_series(frame, _ROE_KEYS, window)
    data["roe"] = roe
    data["roe_years"] = roe_years
    return data


def _fetch_stock(code: str, market: str, roe_window: int = 5, *, cyclical: bool = False) -> StockInput:
    """从 akshare 拉取单只标的并返回 :class:`StockInput`（网络函数）。

    参数
    ----
    code:
        A 股用 6 位数字代码，港股用 5 位数字代码。此处仅用字母**非真实占位**：
        A 股 ``"NNNNNN"``、港股 ``"NNNNN"``（均非真实证券代码）。
    market:
        ``"A"``（或 ``"CN"/"SH"/"SZ"``）或 ``"HK"``（或 ``"H"``）。
    roe_window:
        用最近几个年度报告期的 ROE 求均值（百分数）。实际拿到的年数写入
        ``root.roe_years``，不足 5 年会被核心打 ``ROE_YEARS_LT5`` 旗标。
    cyclical:
        **只接受调用者显式传入**，默认 ``False``；本库不做任何自动周期判定
        （审计 B15）。

    说明：任何字段取不到都是 ``None``，请用 :func:`dnpr.core.evaluate` 读取
    ``missing_inputs``，本函数绝不填充或造数。
    """

    try:
        window = int(roe_window)
    except (TypeError, ValueError) as exc:
        raise ValueError("roe_window 必须是正整数") from exc
    if window <= 0:
        raise ValueError("roe_window 必须是正整数")

    ak = _ak_module()
    market_key = str(market).strip().upper()
    code_text = str(code).strip()
    if market_key in {"A", "CN", "SH", "SZ", "ASHARE", "A股"}:
        normalized_market = "A"
        data = _a_share_row(ak, code_text, window)
    elif market_key in {"HK", "H", "港股"}:
        normalized_market = "HK"
        data = _hk_row(ak, code_text, window)
    else:
        raise ValueError(f"不支持的 market={market!r}，仅支持 'A' 或 'HK'")

    data["code"] = code_text
    data["market"] = normalized_market
    data["cyclical"] = bool(cyclical)
    return parse_indicator_row(data)


_fetch_stock.__name__ = "fetch_stock"
_fetch_stock.__qualname__ = "fetch_stock"


# 通过模块级 ``__getattr__`` 暴露网络入口：只有显式取用 ``fetch_stock`` 这个名字
# 时才触发 akshare 导入，未安装即抛出带安装提示的 ImportError。这样既满足
# 「显式 import 才要求 akshare」，又不妨碍同模块的 parse_indicator_row 离线可用。
_NETWORK_EXPORTS = {"fetch_stock": "_fetch_stock"}


def __getattr__(name: str) -> Any:
    target = _NETWORK_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    _ak_module()  # 未安装 akshare 时在此抛出 ImportError（带安装提示）
    return globals()[target]


def __dir__() -> list:
    return sorted(list(globals().keys()) + list(_NETWORK_EXPORTS.keys()))
