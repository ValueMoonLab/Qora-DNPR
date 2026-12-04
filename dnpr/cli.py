"""极简 Markdown 表格 CLI：``python3 -m dnpr <json路径>``。"""

from __future__ import annotations

import json
import sys
from typing import Any, List, Optional, Sequence

from .core import StockInput, evaluate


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
    "距4折还需跌％",
    "旗标",
]


def _display_number(value: Optional[float]) -> str:
    return DASH if value is None else f"{value:.4f}"


def _display_text(value: Optional[str]) -> str:
    return DASH if value is None else str(value)


def _load_pool(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def render_markdown(payload: Any) -> str:
    """把已解析的池 JSON 渲染成 Markdown 表格文本。"""

    if not isinstance(payload, dict) or not isinstance(payload.get("stocks"), list):
        raise ValueError("JSON 顶层必须是包含 stocks 数组的对象")

    # 对非 dict 的 _meta（如 list/str）宽容处理，视为无元信息，
    # 不因坏元数据阻断整张表的渲染（R5-B3）。
    meta = payload.get("_meta")
    if not isinstance(meta, dict):
        meta = {}
    lines: List[str] = []
    if bool(meta.get("synthetic")):
        lines.append(SYNTHETIC_WARNING)
        lines.append("")

    lines.append("| " + " | ".join(HEADERS) + " |")
    lines.append("|" + "|".join(["---"] * len(HEADERS)) + "|")

    for raw in payload["stocks"]:
        if not isinstance(raw, dict):
            raise ValueError("stocks 数组元素必须是对象")
        stock = StockInput.from_dict(raw)
        result = evaluate(stock)
        flags = "、".join(result.flags) if result.flags else "正常"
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
            _display_number(result.need_fall_pct),
            flags,
        ]
        lines.append("| " + " | ".join(row) + " |")

    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("用法：python3 -m dnpr <json路径>", file=sys.stderr)
        return 2

    path = args[0]
    try:
        payload = _load_pool(path)
        output = render_markdown(payload)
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


if __name__ == "__main__":
    raise SystemExit(main())
