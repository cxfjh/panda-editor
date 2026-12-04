from __future__ import annotations

from dataclasses import dataclass, field
from src.utils.code_proc.format_check import FormatIssue, check_format
from src.utils.code_proc.nav import NavIndex, build_nav_index, undefined_references
from src.utils.code_proc.syntax_text import syntax_detail
from src.utils.exceptions import safe_log


@dataclass
class AnalysisResult:
    """一次全文分析的结果, 可在后台线程生成后再交给界面绘制"""
    nav: NavIndex | None = None
    error_line: int = -1
    note: str = ""
    issues: list[FormatIssue] = field(default_factory=list)
    missing: list = field(default_factory=list)
    first: tuple[int, int] | None = None
    revision: int = 0
    seq: int = 0


def analyze(text: str) -> AnalysisResult:
    """
    解析全文并收集诊断信息, 纯计算不碰界面

    Args:
        text: 文档全文

    Returns:
        分析结果, 语法错误时 nav 为 None 且 note 给出中文说明
    """
    nav: NavIndex | None = None
    error_line = -1
    note = ""

    try:
        nav = build_nav_index(text)
    except SyntaxError as exc:
        lines = text.split("\n")
        error_line = max(0, min((exc.lineno or 1) - 1, len(lines) - 1))
        detail = syntax_detail(exc.msg, lines[error_line] if 0 <= error_line < len(lines) else "")
        note = f"第 {error_line + 1} 行: 语法错误（{detail}）"
    except (UnicodeDecodeError, RecursionError, ValueError) as e:
        safe_log(f"构建导航索引失败: {e}", "debug")
        nav = None

    issues: list[FormatIssue] = []
    try:
        issues = check_format(text, nav.mask if nav is not None else None)
    except (ValueError, RecursionError) as e:
        safe_log(f"格式检查失败: {e}", "debug")

    missing = undefined_references(nav) if nav is not None else []
    return AnalysisResult(nav=nav, error_line=error_line, note=note, issues=issues, missing=missing)
