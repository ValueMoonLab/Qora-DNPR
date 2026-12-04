"""可选 akshare 适配层测试：纯映射（可离线）＋ 导入隔离。

网络函数 ``fetch_stock`` 需要真实行情接口，本仓库沙箱无网络，故**不测网络**；
只测两件事：

1. 无 akshare 时 ``import dnpr`` / ``import dnpr.core`` 正常，且显式导入
   ``fetch_stock`` 会抛 ``ImportError``（若当前环境恰好装了 akshare 则 skip）。
2. 纯映射 ``parse_indicator_row`` 对合成字典的字段映射（正常/缺失/脏值）。
"""

import pytest

import dnpr
import dnpr.core  # noqa: F401

from dnpr.adapters.akshare_adapter import parse_indicator_row
from dnpr.core import StockInput, evaluate


def _akshare_available() -> bool:
    try:
        import akshare  # noqa: F401
    except ImportError:
        return False
    return True


HAVE_AKSHARE = _akshare_available()


# --------------------------------------------------------------------------- #
# 导入隔离
# --------------------------------------------------------------------------- #


def test_core_and_pure_mapping_import_without_akshare():
    """正例：核心与纯映射函数导入不依赖 akshare。"""

    assert hasattr(dnpr, "evaluate")
    assert dnpr.__version__
    assert callable(parse_indicator_row)


@pytest.mark.skipif(
    HAVE_AKSHARE, reason="当前环境已安装 akshare，无法验证缺失时的 ImportError"
)
def test_explicit_import_fetch_stock_raises_without_akshare():
    """反例：未装 akshare 时，显式导入网络入口应抛 ImportError。"""

    with pytest.raises(ImportError):
        from dnpr.adapters.akshare_adapter import fetch_stock  # noqa: F401


@pytest.mark.skipif(not HAVE_AKSHARE, reason="需要 akshare 才可导入网络入口")
def test_explicit_import_fetch_stock_ok_with_akshare():
    """装了 akshare 时，显式导入网络入口应成功且可调用。"""

    from dnpr.adapters.akshare_adapter import fetch_stock

    assert callable(fetch_stock)


# --------------------------------------------------------------------------- #
# 纯映射：正常
# --------------------------------------------------------------------------- #


def test_parse_indicator_row_normal_maps_all_fields():
    row = {
        "code": "SYN-OK",
        "name": "合成正常",
        "market": "A",
        "pe": 14.0,
        "pb": 2.8,
        "roe": 20.0,
        "price": 28.0,
        "roe_years": 10,
        "cyclical": False,
    }
    stock = parse_indicator_row(row)

    assert isinstance(stock, StockInput)
    assert (stock.code, stock.name, stock.market) == ("SYN-OK", "合成正常", "A")
    assert stock.pe == pytest.approx(14.0)
    assert stock.pb == pytest.approx(2.8)
    assert stock.roe == pytest.approx(20.0)
    assert stock.price == pytest.approx(28.0)
    assert stock.roe_years == 10
    assert stock.cyclical is False

    result = evaluate(stock)
    assert result.pr1 == pytest.approx(0.70)
    assert result.pr2 == pytest.approx(0.70)
    assert result.governing_pr == pytest.approx(0.70)
    assert result.computable is True


def test_parse_indicator_row_accepts_strings_and_chinese_aliases():
    row = {
        "代码": "SYN-STR",
        "名称": "合成字符串",
        "市场": "HK",
        "市盈率": "16.0",
        "市净率": "3.2",
        "净资产收益率": "20",
        "最新价": "32",
        "roe_years": "9",
        "cyclical": "true",
    }
    stock = parse_indicator_row(row)

    assert stock.code == "SYN-STR"
    assert stock.name == "合成字符串"
    assert stock.market == "HK"
    assert stock.pe == pytest.approx(16.0)
    assert stock.pb == pytest.approx(3.2)
    assert stock.roe == pytest.approx(20.0)
    assert stock.price == pytest.approx(32.0)
    assert stock.roe_years == 9
    assert stock.cyclical is True


def test_parse_indicator_row_cleans_commas_and_percent_suffix():
    stock = parse_indicator_row(
        {
            "code": "SYN-C",
            "market": "A",
            "pe": "1,234.5",
            "pb": "2.80",
            "roe": "20.5%",
            "price": "8",
        }
    )
    assert stock.pe == pytest.approx(1234.5)
    assert stock.pb == pytest.approx(2.80)
    assert stock.roe == pytest.approx(20.5)
    assert stock.price == pytest.approx(8.0)


# --------------------------------------------------------------------------- #
# 纯映射：缺失
# --------------------------------------------------------------------------- #


def test_parse_indicator_row_missing_fields_become_none_never_filled():
    stock = parse_indicator_row({"code": "SYN-MISS", "market": "A"})

    assert stock.pe is None
    assert stock.pb is None
    assert stock.roe is None
    assert stock.price is None
    assert stock.roe_years is None
    assert stock.cyclical is False  # 默认 False，绝不自动置 True

    result = evaluate(stock)
    assert result.computable is False
    assert result.missing_inputs == ["pe", "pb", "roe"]
    assert result.pr1 is None
    assert result.pr2 is None
    assert result.zone is None


def test_parse_indicator_row_cyclical_only_true_when_explicit():
    assert parse_indicator_row({"code": "S", "market": "A"}).cyclical is False
    assert parse_indicator_row({"code": "S", "market": "A", "cyclical": True}).cyclical is True
    assert parse_indicator_row({"code": "S", "market": "A", "cyclical": "是"}).cyclical is True
    assert parse_indicator_row({"code": "S", "market": "A", "cyclical": "no"}).cyclical is False


def test_parse_indicator_row_does_not_mistake_roe_years_for_roe():
    # 回归：仅有 roe_years、没有 roe 时，不能把年数当作 ROE 数值。
    stock = parse_indicator_row({"code": "S", "market": "A", "roe_years": 10})
    assert stock.roe is None
    assert stock.roe_years == 10
    assert evaluate(stock).missing_inputs == ["pe", "pb", "roe"]


# --------------------------------------------------------------------------- #
# 纯映射：脏值
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "dirty",
    ["", "-", "--", "—", "nan", "NaN", "None", "null", "n/a", "N/A", "abc",
     float("nan"), float("inf"), float("-inf")],
)
def test_parse_indicator_row_dirty_values_become_none(dirty):
    stock = parse_indicator_row(
        {"code": "SYN-D", "market": "A", "pe": dirty, "pb": dirty, "roe": dirty, "price": dirty}
    )
    assert stock.pe is None
    assert stock.pb is None
    assert stock.roe is None
    assert stock.price is None


def test_parse_indicator_row_rejects_non_mapping():
    with pytest.raises(TypeError):
        parse_indicator_row(["not", "a", "dict"])  # type: ignore[arg-type]
