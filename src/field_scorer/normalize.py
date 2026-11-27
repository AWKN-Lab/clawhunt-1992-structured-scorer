"""字段级归一化函数（ClawHunt #1992，S5-EVAL-005）。

只用 Python 标准库。全部函数都是纯函数：输入确定，输出确定，
不调模型、不读网络、不读环境变量。

归一化口径（与任务描述逐字对应）：
- string：去空白、全半角统一、英文大小写不敏感；
- date：多种写法统一为 ISO（YYYY-MM-DD）；
- money_fen 与 rate_bp：整数严格相等，不设容差；
- uscc：转大写后严格相等；
- enum：按映射表归一化后比对；
- list：按 seq 或主键对齐后逐项比对；
- summary：转交 EVAL-004 的要点评分（见 scorer.py 的注入点）。
"""

from __future__ import annotations

import re
from datetime import datetime

__all__ = [
    "normalize_string",
    "normalize_date",
    "normalize_money_fen",
    "normalize_rate_bp",
    "normalize_uscc",
    "normalize_enum",
]

_FULLWIDTH_SPACE = "\u3000"

_DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%Y.%m.%d",
    "%Y%m%d",
    "%Y-%m-%d %H:%M:%S",
    "%Y/%m/%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
)


def _halfwidth(text: str) -> str:
    """全角字符转半角：全角空格、全角 ASCII（FF01-FF5E）逐字映射。"""
    out = []
    for ch in text:
        code = ord(ch)
        if ch == _FULLWIDTH_SPACE:
            out.append(" ")
        elif 0xFF01 <= code <= 0xFF5E:
            out.append(chr(code - 0xFEE0))
        elif 0xFF10 <= code <= 0xFF19:  # 全角数字，已在上式范围内，留作显式说明
            out.append(chr(code - 0xFEE0))
        else:
            out.append(ch)
    return "".join(out)


def normalize_string(value) -> str | None:
    """string 归一化：去首尾空白、全半角统一、英文小写、内部空白折叠。

    非字符串输入返回 None（调用方判 wrong，不静默转字符串）。
    """
    if not isinstance(value, str):
        return None
    text = _halfwidth(value).strip()
    text = re.sub(r"\s+", " ", text)
    return text.lower()


def normalize_date(value) -> str | None:
    """date 归一化：多种写法统一为 ISO 日期 YYYY-MM-DD。

    接受 YYYY-MM-DD、YYYY/M/D、YYYY.M.D、YYYYMMDD、YYYY年M月D日、
    以及带时分秒的写法（只取日期部分）。无法解析返回 None。
    """
    if not isinstance(value, str):
        return None
    text = _halfwidth(value).strip()
    text = re.sub(r"\s+", " ", text)
    m = re.fullmatch(r"(\d{4})年(\d{1,2})月(\d{1,2})日", text)
    if m:
        year, month, day = (int(g) for g in m.groups())
        try:
            return datetime(year, month, day).strftime("%Y-%m-%d")
        except ValueError:
            return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def _strict_int(value) -> int | None:
    """严格整数：只接受 int（bool 除外）。float、字符串、None 一律 None。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def normalize_money_fen(value) -> int | None:
    """money_fen：整数严格相等，不设容差。非整数返回 None。"""
    return _strict_int(value)


def normalize_rate_bp(value) -> int | None:
    """rate_bp：整数严格相等，不设容差。非整数返回 None。"""
    return _strict_int(value)


def normalize_uscc(value) -> str | None:
    """uscc：去全部空白、转大写后严格相等。非字符串返回 None。"""
    if not isinstance(value, str):
        return None
    text = _halfwidth(value)
    text = re.sub(r"\s+", "", text)
    return text.upper()


def normalize_enum(value, mapping: dict | None = None) -> str | None:
    """enum：先按 string 口径归一化，再查映射表。

    mapping 的键与值都先按 string 口径归一化后建表；查不到时用
    归一化后的原值本身（不抛错、不猜）。
    """
    norm = normalize_string(value)
    if norm is None:
        return None
    if not mapping:
        return norm
    table = {}
    for key, val in mapping.items():
        k = normalize_string(key)
        v = normalize_string(val)
        if k is not None and v is not None:
            table[k] = v
    return table.get(norm, norm)
