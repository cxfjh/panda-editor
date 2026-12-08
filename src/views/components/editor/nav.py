from PySide6.QtWidgets import QWidget
from src.views.components.editor.refs import EditorRefs


def is_name_char(ch: str) -> bool:
    """
    判断字符是否可作为标识符的一部分

    Args:
        ch: 单个字符

    Returns:
        True 表示可构成标识符
    """
    return ch.isalnum() or ch == "_" or "\u4e00" <= ch <= "\u9fff"


class NavMixin(EditorRefs):
    """导航相关方法, 由编辑器混入使用"""

    def word_at_cursor(self) -> tuple[str, int, int] | None:
        """
        取光标处的标识符及其原位置

        Args:
            self: 类实例自身

        Returns:
            名字, 行号, 起始列号; 光标不在标识符上时返回 None
        """
        pos = self.currentPos()
        line = self.lineFromPosition(pos)
        col = self.column_of_position(pos)
        text = self.line_text(line)
        start = min(col, len(text))
        end = start

        while start > 0 and is_name_char(text[start - 1]):
            start -= 1
        while end < len(text) and is_name_char(text[end]):
            end += 1
        if start == end:
            return None
        return text[start:end], line, start

    def goto_source_pos(self, line: int, col: int, length: int = 0):
        """
        把光标移到原文指定行列并滚动到可见

        Args:
            self: 类实例自身
            line: 行号, 0 起
            col: 列号, 0 起字符数
            length: 需要一并选中的字符数, 0 表示只放光标
        """
        if line < 0 or line >= self.lineCount():
            return
        text = self.line_text(line)
        col = max(0, min(col, len(text)))
        length = max(0, min(length, len(text) - col))
        start = self.positionFromLine(line) + len(text[:col].encode("utf-8"))
        end = start + len(text[col: col + length].encode("utf-8"))
        self.setSel(start, end)
        self.scrollCaret()

        # Scintilla 的 setFocus 只是同步内部标志, 真正抢焦点要走 QWidget
        QWidget.setFocus(self)
