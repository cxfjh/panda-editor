from PySide6.QtWidgets import QDialog
from src.utils.app_dialog import get_text, show_message
from src.utils.code_proc.nav import Occurrence, build_nav_index, occurrence_at, references_of, resolve_definition, symbol_spans
from src.utils.dialog_utils import DialogUtils
from src.utils.exceptions import safe_log
from src.views.components.handlers.base import HandlerBase
from src.views.components.symbol_list_dialog import SymbolListDialog


# 大纲里的种类文案
_OUTLINE_KIND = { "func": "函数", "class": "类" }


def _occurrence_mark(occ: Occurrence) -> str:
    """
    给一处出现贴标签

    Args:
        occ: 导航索引里的出现

    Returns:
        定义 写 读 三者之一
    """
    if occ.is_definition:
        return "定义"
    return "写" if occ.is_write else "读"


class NavActions(HandlerBase):
    """代码导航动作, 由主窗口处理器混入"""

    def on_goto_definition(self):
        """
        跳转到光标处符号的定义

        Args:
            self: 类实例自身
        """
        target, reason = self._symbol_under_cursor()
        if target is None:
            self._notify(reason)
            return
        editor, nav, occ = target
        definition = resolve_definition(nav, occ)
        if definition is None:
            self._notify(f"没有找到 {occ.name} 的定义")
            return
        if (definition.pos.line, definition.pos.col) == (occ.pos.line, occ.pos.col):
            self._notify(f"光标已经在 {occ.name} 的定义上")
            return
        editor.goto_source_pos(definition.pos.line, definition.pos.col, definition.length)
        self._status(f"已跳到 {occ.name} 的定义, 第 {definition.pos.line + 1} 行")

    def on_find_references(self):
        """
        列出光标处符号的全部出现并支持跳转

        Args:
            self: 类实例自身
        """
        target, reason = self._symbol_under_cursor()
        if target is None:
            self._notify(reason)
            return
        editor, nav, occ = target

        # 用集合按行列去重, 光标处的出现可能同时出现在引用列表里
        rows: set[tuple[int, int, str]] = { (occ.pos.line, occ.pos.col, _occurrence_mark(occ)) }
        definition = resolve_definition(nav, occ)
        if definition is not None:
            rows.add((definition.pos.line, definition.pos.col, "定义"))
        for one in references_of(nav, occ):
            rows.add((one.pos.line, one.pos.col, _occurrence_mark(one)))

        items: list[tuple[str, int, int]] = []
        for line, col, mark in sorted(rows):
            source = nav.lines[line].strip() if line < len(nav.lines) else ""
            items.append((f"{line + 1}   {source}    {mark}", line, col))

        dialog = SymbolListDialog(f'{occ.name} 的引用', f'共 {len(items)} 处, 双击跳转', items, self.ui.main_window)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.selected() is not None:
            line, col = dialog.selected()  # type: ignore
            editor.goto_source_pos(line, col, len(occ.name))

    def on_rename_symbol(self):
        """
        把光标处符号改名, 同一作用域内的出现一并替换

        Args:
            self: 类实例自身
        """
        target, reason = self._symbol_under_cursor()
        if target is None:
            self._notify(reason)
            return
        editor, nav, occ = target

        new_name = get_text(self.ui.main_window, "重命名", f'把 {occ.name} 改为', occ.name, DialogUtils.dark_mode())
        if new_name is None:
            return
        new_name = new_name.strip()
        if not new_name or new_name == occ.name:
            return

        spans = symbol_spans(nav, occ)
        editor.replace_spans(spans, new_name)
        self._status(f"已把 {occ.name} 改为 {new_name}, 共 {len(spans)} 处")

    def on_show_outline(self):
        """
        列出当前文件的函数与类

        Args:
            self: 类实例自身
        """
        editor = self.ui.tab_manager.get_current_editor()
        if editor is None:
            self._notify("当前没有打开的编辑器")
            return
        if not editor.cn_file:
            self._notify("文档大纲只对 .cn 文件生效")
            return
        nav, error = self._nav_for(editor)
        if nav is None:
            self._notify(error)
            return
        if not nav.entries:
            self._notify("当前文件里没有函数或类")
            return

        # 用全角空格按层级缩进, 列表里才能看出嵌套关系
        items = [(f"{'　　' * entry.depth}{_OUTLINE_KIND.get(entry.kind, entry.kind)} {entry.name}", entry.line, 0) for entry in nav.entries]
        dialog = SymbolListDialog("文档大纲", f"共 {len(items)} 项, 双击跳转", items, self.ui.main_window)  # type: ignore
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.selected() is not None:
            line, col = dialog.selected()  # type: ignore
            editor.goto_source_pos(line, col)

    def _symbol_under_cursor(self) -> tuple[tuple | None, str]:
        """
        取光标处符号的编辑器 索引与出现, 失败时给出原因

        Args:
            self: 类实例自身

        Returns:
            编辑器, 导航索引, 出现组成的三元组与空失败原因; 失败时三元组为 None 并带回可读原因
        """
        editor = self.ui.tab_manager.get_current_editor()
        if editor is None:
            return None, "当前没有打开的编辑器"
        if not editor.cn_file:
            return None, "代码导航只对 .cn 文件生效"
        word = editor.word_at_cursor()
        if word is None:
            return None, "光标不在变量名或函数名上, 先把光标放到名字中间再试"

        nav, error = self._nav_for(editor)
        if nav is None:
            return None, error
        occ = occurrence_at(nav, word[1], word[2])
        if occ is None:
            return None, f"没能定位 {word[0]}, 把光标移到名字中间再试"
        return (editor, nav, occ), ""

    def _nav_for(self, editor) -> tuple:
        """
        取当前文本对应的导航索引, 优先复用诊断已经建好的那份

        Args:
            self: 类实例自身
            editor: 当前编辑器

        Returns:
            导航索引与空失败原因; 索引与文本对不上或没有索引时现场构建
        """
        nav = editor.fresh_nav_index
        if nav is not None:
            return nav, ""
        return self._build(editor.text_all())

    @staticmethod
    def _build(source: str) -> tuple:
        """
        构建导航索引, 语法错误时转成可读原因

        Args:
            source: 当前文件全文

        Returns:
            导航索引与空失败原因; 解析失败时索引为 None 并带回可读原因
        """
        try:
            return build_nav_index(source), ""
        except SyntaxError as exc:
            line = getattr(exc, "lineno", None) or 0
            safe_log(f"导航索引构建失败: 第 {line} 行语法错误", "debug")
            return None, f"当前文件有语法错误, 无法解析 (第 {line} 行)"
        except UnicodeDecodeError as e:
            safe_log(f"导航索引构建失败: 编码异常 {e}", "debug")
            return None, "当前文件编码异常, 无法解析"
        except (ValueError, RecursionError) as e:
            safe_log(f"导航索引构建失败: 结构过于复杂 {e}", "debug")
            return None, "当前文件结构过于复杂, 解析失败"

    def _status(self, text: str):
        """
        在状态栏短暂显示一条结果

        Args:
            self: 类实例自身
            text: 提示内容
        """
        status_bar = getattr(self.ui, "status_bar", None)
        if status_bar is not None:
            # 提示 4 秒后自动消失, 不长期占着状态栏
            status_bar.showMessage(text, 4000)

    def _notify(self, text: str):
        """
        弹一条消息提示并同步写状态栏

        Args:
            self: 类实例自身
            text: 提示内容
        """
        self._status(text)
        show_message(self.ui.main_window, "代码导航", text, "info", DialogUtils.dark_mode())
