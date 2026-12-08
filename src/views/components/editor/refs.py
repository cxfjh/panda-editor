from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING
from PySide6.QtCore import SignalInstance
from pyside6_scintilla import ScintillaEdit


if TYPE_CHECKING:
    from src.utils.code_proc.nav import NavIndex


class EditorRefs(ScintillaEdit):
    """编辑器共享成员的声明"""
    _dark_mode: bool
    _show_line_numbers: bool
    _cn_file: bool
    _margin_digits: int
    _marks_dirty: bool
    cn_file: bool
    file_path: str | None
    fontChanged: SignalInstance
    diagnosticsChanged: SignalInstance
    _apply_theme: Callable[..., None]
    _handle_english_bracket_completion: Callable[..., bool]
    _pair_cn_bracket_after_commit: Callable[..., None]
    _skip_closing_bracket: Callable[..., bool]
    _toggle_comment: Callable[..., None]
    _update_line_margin_width: Callable[..., None]
    _hide_hover: Callable[..., None]
    column_of_position: Callable[..., int]
    line_text: Callable[..., str]
    text_all: Callable[..., str]
    replace_spans: Callable[..., None]
    word_at_cursor: Callable[..., tuple[str, int, int] | None]
    goto_source_pos: Callable[..., None]
    scope_path: Callable[..., tuple[str, ...]]
    diagnostic_summary: Callable[..., tuple[int, int, int, int]]
    diagnostic_details: Callable[..., list[str]]
    first_problem: Callable[..., tuple[int, int] | None]
    nav_index: NavIndex | None
    fresh_nav_index: NavIndex | None
