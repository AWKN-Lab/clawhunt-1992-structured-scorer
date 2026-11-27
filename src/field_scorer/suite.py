"""suite.yaml 读取（ClawHunt #1992，S5-EVAL-005）。

只解析本样品 suite.yaml 用到的 YAML 子集，不引入 PyYAML 依赖：
- 顶层 `fields:`，其下是 `- name: ...` 开头的字段条目；
- 每个条目含标量键 type / critical / key；
- 嵌套一层映射：mapping（enum 映射表）与 item_fields（list 子字段类型）。

critical 标记：`critical: true` 的字段出错则用例不通过
（见 scorer.py）。不在子集内的写法直接报 ValueError，不静默猜。
"""

from __future__ import annotations

from pathlib import Path

__all__ = ["load_suite", "parse_suite_text"]


def _scalar(text: str):
    text = text.strip()
    if text in ("true", "True"):
        return True
    if text in ("false", "False"):
        return False
    if text.startswith('"') and text.endswith('"') and len(text) >= 2:
        return text[1:-1]
    if text.startswith("'") and text.endswith("'") and len(text) >= 2:
        return text[1:-1]
    try:
        return int(text)
    except ValueError:
        return text


def parse_suite_text(text: str) -> list[dict]:
    """解析 suite.yaml 文本，返回 field_schema（供 score_fields 用）。"""
    fields: list[dict] = []
    current: dict | None = None
    nested_key: str | None = None
    in_fields = False
    for raw_line in text.splitlines():
        if not raw_line.strip() or raw_line.strip().startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        line = raw_line.strip()
        if indent == 0:
            if line == "fields:":
                in_fields = True
                continue
            raise ValueError("unsupported top-level line: %r" % line)
        if not in_fields:
            raise ValueError("content before fields: %r" % line)
        if indent == 2 and line.startswith("- "):
            current = {}
            fields.append(current)
            nested_key = None
            line = line[2:].strip()
            if not line:
                continue
            if ":" in line:
                key, _, val = line.partition(":")
                current[key.strip()] = _scalar(val)
                continue
            raise ValueError("unsupported field entry line: %r" % raw_line)
        if current is None:
            raise ValueError("field entry without '- ': %r" % line)
        if indent == 6 and nested_key is not None and ":" in line:
            key, _, val = line.partition(":")
            current[nested_key][key.strip()] = _scalar(val)
            continue
        if indent == 4 and line.endswith(":") and line[:-1].strip() in ("mapping", "item_fields"):
            nested_key = line[:-1].strip()
            current[nested_key] = {}
            continue
        if indent == 4 and ":" in line:
            nested_key = None
            key, _, val = line.partition(":")
            current[key.strip()] = _scalar(val)
            continue
        raise ValueError("unsupported suite.yaml line: %r" % raw_line)
    for spec in fields:
        if "name" not in spec or "type" not in spec:
            raise ValueError("field entry missing name/type: %r" % (spec,))
    return fields


def load_suite(path: str | Path) -> list[dict]:
    """从 suite.yaml 文件读取 field_schema。"""
    return parse_suite_text(Path(path).read_text(encoding="utf-8"))
