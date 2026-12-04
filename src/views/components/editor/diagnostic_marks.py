from src.utils import theme
from src.utils.code_proc.format_check import FormatIssue
from src.utils.code_proc.issues import CodeIssue
from src.views.components.editor import constants
from src.views.components.editor.refs import EditorRefs


# 诊断 indicator 编号, 8 号起避开语法高亮的 0-7 号
INDIC_UNDEFINED = 8
INDIC_FULLWIDTH = 9
INDIC_INDENT = 10
INDIC_TRAILING = 11
INDIC_SYNTAX = 12
INDIC_UNUSED = 13
INDIC_REDEF = 14
INDIC_UNREACHABLE = 15
INDIC_EMPTY = 16

# 全部诊断用到的 indicator, 清空时要逐个处理
ALL_INDICATORS = (INDIC_UNDEFINED, INDIC_FULLWIDTH, INDIC_INDENT, INDIC_TRAILING, INDIC_SYNTAX, INDIC_UNUSED, INDIC_REDEF, INDIC_UNREACHABLE, INDIC_EMPTY)

# 格式问题种类对应的 indicator
_KIND_INDICATOR = { "fullwidth": INDIC_FULLWIDTH, "indent": INDIC_INDENT, "trailing": INDIC_TRAILING }

# 可改进的写法对应的 indicator
_QUALITY_INDICATOR = { "unused": INDIC_UNUSED, "redef": INDIC_REDEF, "unreachable": INDIC_UNREACHABLE, "empty": INDIC_EMPTY }

# 只是"可以更好"的提示, 画得淡一些, 不抢真正错误的注意力
_FAINT = frozenset({ INDIC_TRAILING, INDIC_UNUSED, INDIC_UNREACHABLE, INDIC_EMPTY })

# 各类问题的颜色, 深色主题用亮色, 浅色主题用暗色
_COLOR = {
    INDIC_UNDEFINED: { True: "#F48771", False: "#C42B1C" },
    INDIC_FULLWIDTH: { True: "#F0A45B", False: "#B45309" },
    INDIC_INDENT: { True: "#D7BA7D", False: "#8A6100" },
    INDIC_TRAILING: { True: "#6E7681", False: "#9E9E9E" },
    INDIC_SYNTAX: { True: "#FF7B72", False: "#A61B1B" },
    INDIC_UNUSED: { True: "#7A8CA8", False: "#5A6A86" },
    INDIC_REDEF: { True: "#E5A26B", False: "#B45309" },
    INDIC_UNREACHABLE: { True: "#6E7681", False: "#9E9E9E" },
    INDIC_EMPTY: { True: "#6E7681", False: "#9E9E9E" },
}

# 各类问题的 indicator 样式, 弱提示用点线降低存在感
_STYLE = {
    INDIC_UNDEFINED: constants.SC.IndicatorStyle.Squiggle,
    INDIC_FULLWIDTH: constants.SC.IndicatorStyle.Squiggle,
    INDIC_INDENT: constants.SC.IndicatorStyle.Squiggle,
    INDIC_TRAILING: constants.SC.IndicatorStyle.Dots,
    INDIC_SYNTAX: constants.SC.IndicatorStyle.Squiggle,
    INDIC_UNUSED: constants.SC.IndicatorStyle.Dots,
    INDIC_REDEF: constants.SC.IndicatorStyle.Squiggle,
    INDIC_UNREACHABLE: constants.SC.IndicatorStyle.Dots,
    INDIC_EMPTY: constants.SC.IndicatorStyle.Dots,
}


class DiagnosticMarksMixin(EditorRefs):
    """诊断标记的注册与绘制, 只管把问题画到编辑器上"""

    def _setup_indicators(self):
        """
        注册诊断用的 indicator 与配色, 并准备标记状态

        Args:
            self: 类实例自身
        """
        for number in ALL_INDICATORS:
            self.indicSetStyle(number, _STYLE[number])
        self._update_diagnostic_colors()
        self._marks_dirty = False  # 有标记时才需要清, 空文档不必逐个 indicator 扫全篇

    def _update_diagnostic_colors(self):
        """
        按当前主题刷新各 indicator 的颜色

        Args:
            self: 类实例自身
        """
        for number in ALL_INDICATORS:
            self.indicSetFore(number, theme.bgr_int(_COLOR[number][self._dark_mode]))
            self.indicSetAlpha(number, 60 if number in _FAINT else 200 if self._dark_mode else 160)

    def _clear_indicators(self):
        """
        清空全部诊断标记

        Args:
            self: 类实例自身
        """
        if not self._marks_dirty:
            return
        length = self.textLength()
        for number in ALL_INDICATORS:
            self.setIndicatorCurrent(number)
            self.indicatorClearRange(0, length)
        self._marks_dirty = False

    def _mark_format(self, issues: list[FormatIssue]):
        """
        按种类给格式问题打标记

        Args:
            self: 类实例自身
            issues: 格式问题列表
        """
        for issue in issues:
            number = _KIND_INDICATOR.get(issue.kind, INDIC_TRAILING)
            self.setIndicatorCurrent(number)
            self.setIndicatorValue(1)
            self._mark_span(number, issue.line, issue.col, issue.length)

    def _mark_quality(self, issues: list[CodeIssue]):
        """
        按种类给可改进的写法打标记

        Args:
            self: 类实例自身
            issues: 问题列表
        """
        for issue in issues:
            number = _QUALITY_INDICATOR.get(issue.kind, INDIC_UNUSED)
            self.setIndicatorCurrent(number)
            self.setIndicatorValue(1)
            self._mark_span(number, issue.line, issue.col, issue.length)

    def _mark_syntax_error(self, line: int):
        """
        把语法错误所在行整行标红

        Args:
            self: 类实例自身
            line: 行号, 0 起
        """
        if line < 0 or line >= self.lineCount():
            return
        text = self.line_text(line)
        if not text:
            return
        self.setIndicatorCurrent(INDIC_SYNTAX)
        self.setIndicatorValue(1)
        self._mark_span(INDIC_SYNTAX, line, 0, len(text))

    def _mark_span(self, number: int, line: int, col: int, length: int):
        """
        在指定行列处按字符长度画当前 indicator

        Args:
            self: 类实例自身
            number: indicator 编号
            line: 行号, 0 起
            col: 列号, 0 起字符数
            length: 字符长度
        """
        if line < 0 or line >= self.lineCount():
            return

        # Scintilla 的位置单位是字节, 列号是字符数, 中间要换算
        text = self.line_text(line)
        if col < 0 or col > len(text):
            return
        start = self.positionFromLine(line) + len(text[:col].encode("utf-8"))
        size = len(text[col: col + max(0, length)].encode("utf-8"))
        if size <= 0:
            return
        self.setIndicatorCurrent(number)
        self.indicatorFillRange(start, size)
        self._marks_dirty = True
