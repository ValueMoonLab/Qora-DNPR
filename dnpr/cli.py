"""极简命令行界面：``python3 -m dnpr``。

支持两种模式：

- 池模式：``python3 -m dnpr [--json] [--sort pr] <json路径>``
- 单只即时评估：``python3 -m dnpr eval [参数...]``
"""

from __future__ import annotations

import dataclasses
import json
import math
import sys
from typing import Any, List, Optional, Sequence

from .core import (
    StockInput,
    buy_price_4zhe,
    evaluate,
    normalize_market,
    target_price_pr1,
)


DASH = "—"
SYNTHETIC_WARNING = "⚠ 示例为合成数据（synthetic），非真实标的"

HEADERS = [
    "代码",
    "名称",
    "市场",
    "周期",
    "PR1",
    "PR2",
    "治理PR",
    "定档依据",
    "折数区间",
    "高估线判定",
    "4折买点",
    "1倍PR目标价",
    "距4折还需跌％",
    "旗标",
]

POOL_USAGE = "用法：python3 -m dnpr [--json] [--sort pr] <json路径>"
EVAL_USAGE = (
    "用法：python3 -m dnpr eval --pe <pe> --pb <pb> --roe <roe> "
    "[--market A|HK] [--cyclical] [--price <price>] [--roe-years <years>] "
    "[--name <name>] [--code <code>] [--json]"
)


def _display_number(value: Optional[float]) -> str:
    return DASH if value is None else f"{value:.4f}"


def _display_text(value: Optional[str]) -> str:
    return DASH if value is None else str(value)


def _load_pool(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _synthetic_warning(payload: Any) -> Optional[str]:
    """返回池数据的 synthetic 警告；无合成旗标时返回 ``None``。"""

    if not isinstance(payload, dict):
        return None
    meta = payload.get("_meta")
    if isinstance(meta, dict) and bool(meta.get("synthetic")):
        return SYNTHETIC_WARNING
    return None


def _pool_stocks(payload: Any) -> List[tuple]:
    """校验池 JSON 并逐只评估，返回 ``(StockInput, PRResult)`` 列表。"""

    if not isinstance(payload, dict) or not isinstance(payload.get("stocks"), list):
        raise ValueError("JSON 顶层必须是包含 stocks 数组的对象")

    rows: List[tuple] = []
    for raw in payload["stocks"]:
        if not isinstance(raw, dict):
            raise ValueError("stocks 数组元素必须是对象")
        stock = StockInput.from_dict(raw)
        rows.append((stock, evaluate(stock)))
    return rows


def _governing_pr_sort_key(pair: tuple) -> tuple:
    """``None`` 排最后；其余按治理 PR 升序。"""

    governing = pair[1].governing_pr
    if governing is None:
        return (1, 0.0)
    return (0, governing)


def _stock_record(stock: StockInput, result: Any) -> dict:
    """把评估结果转成 JSON 友好字典：PRResult 全字段 + 输入/派生价格回显。"""

    record = dataclasses.asdict(result)
    record["code"] = stock.code
    record["name"] = stock.name
    record["market"] = stock.market
    record["cyclical"] = stock.cyclical
    record["price"] = stock.price
    record["buy_price_4zhe"] = buy_price_4zhe(stock.price, result.governing_pr)
    record["target_price_pr1"] = target_price_pr1(stock.price, result.governing_pr)
    return record


def _render_stock_markdown(stock: StockInput, result: Any) -> str:
    flags = "、".join(result.flags) if result.flags else "正常"
    buy_price = buy_price_4zhe(stock.price, result.governing_pr)
    target_price = target_price_pr1(stock.price, result.governing_pr)
    row = [
        _display_text(stock.code),
        _display_text(stock.name),
        _display_text(stock.market),
        "是" if stock.cyclical else "否",
        _display_number(result.pr1),
        _display_number(result.pr2),
        _display_number(result.governing_pr),
        _display_text(result.basis),
        _display_text(result.zone),
        _display_text(result.verdict),
        _display_number(buy_price),
        _display_number(target_price),
        _display_number(result.need_fall_pct),
        flags,
    ]
    return "| " + " | ".join(row) + " |"


def render_markdown(payload: Any, sort_pr: bool = False) -> str:
    """把已解析的池 JSON 渲染成 Markdown 表格文本。"""

    rows = _pool_stocks(payload)

    # 对非 dict 的 _meta（如 list/str）宽容处理，视为无元信息，
    # 不因坏元数据阻断整张表的渲染（R5-B3）。
    meta = payload.get("_meta")
    if not isinstance(meta, dict):
        meta = {}

    lines: List[str] = []
    warning = _synthetic_warning(payload)
    if warning is not None:
        lines.append(warning)
        lines.append("")

    lines.append("| " + " | ".join(HEADERS) + " |")
    lines.append("|" + "|".join(["---"] * len(HEADERS)) + "|")

    if sort_pr:
        rows.sort(key=_governing_pr_sort_key)

    for stock, result in rows:
        lines.append(_render_stock_markdown(stock, result))

    return "\n".join(lines)


def render_pool_json(payload: Any, sort_pr: bool = False) -> str:
    """把已解析的池 JSON 渲染成 Agent 友好的 JSON 文本。

    ``meta`` 透传原 ``_meta``（非 dict 时按 ``{}`` 处理）；``results``
    每项为 PRResult 全字段加 code/name/market/cyclical/price 输入回显
    与 buy_price_4zhe/target_price_pr1 买点/目标价。
    """

    rows = _pool_stocks(payload)

    meta = payload.get("_meta")
    if not isinstance(meta, dict):
        meta = {}

    if sort_pr:
        rows.sort(key=_governing_pr_sort_key)

    results = [_stock_record(stock, result) for stock, result in rows]
    return json.dumps({"meta": meta, "results": results}, ensure_ascii=False)


def _parse_eval_float(value: str, option: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(
            f"错误：{option} 数值非法：{value!r}（需要数字，如 12 或 1.5）"
        ) from None
    if not math.isfinite(number):
        raise ValueError(
            f"错误：{option} 数值非法：{value!r}（NaN 与 Infinity 不允许）"
        )
    return number


def _parse_eval_int(value: str, option: str) -> int:
    number = _parse_eval_float(value, option)
    if not number.is_integer():
        raise ValueError(f"错误：{option} 必须为整数：{value!r}")
    return int(number)


def _main_eval(args: Sequence[str]) -> int:
    json_out = False
    cyclical = False
    pe: Optional[float] = None
    pb: Optional[float] = None
    roe: Optional[float] = None
    price: Optional[float] = None
    roe_years: Optional[int] = None
    market: Optional[str] = None
    name: Optional[str] = None
    code: Optional[str] = None

    value_options = {"--pe", "--pb", "--roe", "--price", "--roe-years",
                     "--market", "--name", "--code"}

    index = 0
    try:
        while index < len(args):
            token = args[index]
            if token == "--json":
                json_out = True
                index += 1
                continue
            if token == "--cyclical":
                cyclical = True
                index += 1
                continue

            option, has_value, inline = token.partition("=")
            if option in value_options:
                if has_value:
                    value = inline
                    index += 1
                else:
                    if index + 1 >= len(args):
                        print(f"错误：{option} 需要一个值", file=sys.stderr)
                        print(EVAL_USAGE, file=sys.stderr)
                        return 2
                    value = args[index + 1]
                    index += 2

                if option == "--pe":
                    pe = _parse_eval_float(value, option)
                elif option == "--pb":
                    pb = _parse_eval_float(value, option)
                elif option == "--roe":
                    roe = _parse_eval_float(value, option)
                elif option == "--price":
                    price = _parse_eval_float(value, option)
                elif option == "--roe-years":
                    roe_years = _parse_eval_int(value, option)
                elif option == "--market":
                    market = normalize_market(value)
                elif option == "--name":
                    name = value
                elif option == "--code":
                    code = value
                continue

            if token != "-" and token.startswith("-"):
                print(f"错误：eval 未知参数 {token!r}", file=sys.stderr)
                print(EVAL_USAGE, file=sys.stderr)
                return 2
            print(f"错误：eval 不接受位置参数 {token!r}", file=sys.stderr)
            print(EVAL_USAGE, file=sys.stderr)
            return 2
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        print(EVAL_USAGE, file=sys.stderr)
        return 1

    stock = StockInput(
        code=code,
        name=name,
        market=market,
        pe=pe,
        pb=pb,
        roe=roe,
        roe_years=roe_years,
        cyclical=cyclical,
        price=price,
    )
    result = evaluate(stock)

    if json_out:
        print(json.dumps(_stock_record(stock, result), ensure_ascii=False))
        return 0

    lines = [
        "| " + " | ".join(HEADERS) + " |",
        "|" + "|".join(["---"] * len(HEADERS)) + "|",
        _render_stock_markdown(stock, result),
    ]
    print("\n".join(lines))
    return 0


def _main_pool(args: Sequence[str]) -> int:
    path: Optional[str] = None
    json_out = False
    sort_pr = False
    index = 0

    while index < len(args):
        token = args[index]
        if token == "--json":
            json_out = True
            index += 1
            continue
        if token == "--sort":
            if index + 1 >= len(args):
                print("错误：--sort 需要一个值 pr", file=sys.stderr)
                print(POOL_USAGE, file=sys.stderr)
                return 2
            value = args[index + 1]
            if value != "pr":
                print(
                    f"错误：--sort 仅支持 pr（口径计算排序，非推荐清单），收到 {value!r}",
                    file=sys.stderr,
                )
                print(POOL_USAGE, file=sys.stderr)
                return 2
            sort_pr = True
            index += 2
            continue
        if token.startswith("--sort="):
            value = token.split("=", 1)[1]
            if value != "pr":
                print(
                    f"错误：--sort 仅支持 pr（口径计算排序，非推荐清单），收到 {value!r}",
                    file=sys.stderr,
                )
                print(POOL_USAGE, file=sys.stderr)
                return 2
            sort_pr = True
            index += 1
            continue
        if token != "-" and token.startswith("-"):
            print(f"错误：未知参数 {token!r}", file=sys.stderr)
            print(POOL_USAGE, file=sys.stderr)
            return 2

        if path is not None:
            print("错误：只能指定一个池文件路径", file=sys.stderr)
            print(POOL_USAGE, file=sys.stderr)
            return 2
        path = token
        index += 1

    if path is None:
        print(POOL_USAGE, file=sys.stderr)
        return 2

    try:
        payload = _load_pool(path)
        if json_out:
            warning = _synthetic_warning(payload)
            if warning is not None:
                print(warning, file=sys.stderr)
            output = render_pool_json(payload, sort_pr=sort_pr)
        else:
            output = render_markdown(payload, sort_pr=sort_pr)
    except OSError as exc:
        print(f"错误：无法读取文件 {path}：{exc}", file=sys.stderr)
        return 1
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"错误：JSON 非法：{exc}", file=sys.stderr)
        return 1
    except (TypeError, ValueError) as exc:
        print(f"错误：数据格式非法：{exc}", file=sys.stderr)
        return 1

    print(output)
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print(POOL_USAGE, file=sys.stderr)
        return 2

    if args[0] == "eval":
        return _main_eval(args[1:])
    return _main_pool(args)


if __name__ == "__main__":
    raise SystemExit(main())
