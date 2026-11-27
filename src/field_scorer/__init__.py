"""结构化输出评分器：字段级归一化比对与 F1（ClawHunt #1992）。"""

from .normalize import (
    normalize_date,
    normalize_enum,
    normalize_money_fen,
    normalize_rate_bp,
    normalize_string,
    normalize_uscc,
)
from .scorer import FieldResult, FieldScore, Metrics, metrics_from_counts, score_fields
from .suite import load_suite, parse_suite_text

__all__ = [
    "FieldResult",
    "FieldScore",
    "Metrics",
    "load_suite",
    "metrics_from_counts",
    "normalize_date",
    "normalize_enum",
    "normalize_money_fen",
    "normalize_rate_bp",
    "normalize_string",
    "normalize_uscc",
    "parse_suite_text",
    "score_fields",
]
