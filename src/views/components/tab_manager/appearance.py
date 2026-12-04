from PySide6.QtGui import QFont
from src.utils import theme
from src.views.components.tab_manager.refs import TabsRefs
from src.views.components.tab_manager.styles import build_tab_style


class AppearanceMixin(TabsRefs):
    """标签页主题 字号 高亮与折叠相关方法, 由标签管理器混入使用"""

    def _setup_tab_style(self):
        """
        设置标签页样式, 默认按深色初始化

        Args:
            self: 类实例自身
        """
        self._apply_tab_style(theme.colors(True))

    def _apply_tab_style(self, c: dict[str, str]):
        """
        应用标签页配色

        Args:
            self: 类实例自身
            c: 主题色板
        """
        self.tab_widget.setStyleSheet(build_tab_style(c))
        self.tab_widget.setTabsClosable(True)  # 显示关闭按钮
        self.tab_widget.setMovable(True)  # 允许拖拽排序

    def apply_theme(self, dark_mode: bool):
        """
        应用主题到所有标签页

        Args:
            self: 类实例自身
            dark_mode: True 表示深色主题, False 表示浅色主题
        """
        self._dark_mode = dark_mode
        self._apply_tab_style(theme.colors(dark_mode))
        for tab_data in self.tab_data_map.values():
            if tab_data.editor:
                tab_data.editor.set_dark_mode(dark_mode)

            if tab_data.highlighter:
                tab_data.highlighter.update_theme(dark_mode)
            if tab_data.syntax_hint:
                tab_data.syntax_hint.update_theme(dark_mode)
            if tab_data.find_replace_dialog:
                tab_data.find_replace_dialog.update_theme(dark_mode)

    def apply_syntax_theme(self, syntax_theme: str):
        """
        切换语法高亮配色主题并刷新所有标签页

        Args:
            self: 类实例自身
            syntax_theme: default 为默认配色, cute 为可爱配色
        """
        self._syntax_theme = syntax_theme
        for tab_data in self.tab_data_map.values():
            if tab_data.highlighter:
                tab_data.highlighter.update_syntax_theme(syntax_theme)

    def apply_font_size(self, font_size: int):
        """
        应用字体大小到所有标签页, 语法高亮由 fontChanged 信号自动重新上色

        Args:
            self: 类实例自身
            font_size: 字体大小
        """
        self._font_size = font_size
        for tab_data in self.tab_data_map.values():
            if tab_data.editor:
                tab_data.editor.set_editor_font(QFont(self._font_family, font_size))

    def toggle_syntax_highlight(self, enable: bool):
        """
        切换语法高亮

        Args:
            self: 类实例自身
            enable: True 表示启用, False 表示禁用
        """
        self._syntax_highlight = enable
        for tab_data in self.tab_data_map.values():
            if tab_data.editor:
                self._sync_language_features(tab_data)

    def toggle_line_numbers(self, show: bool):
        """
        切换行号显示

        Args:
            self: 类实例自身
            show: True 表示显示行号, False 表示隐藏
        """
        for tab_data in self.tab_data_map.values():
            if tab_data.editor:
                tab_data.editor.set_show_line_numbers(show)

    def fold_all(self, expand: bool):
        """
        折叠或展开当前标签页的全部代码

        Args:
            self: 类实例自身
            expand: True 表示展开全部, False 表示折叠全部
        """
        editor = self.get_current_editor()
        if editor:
            editor.fold_all(expand)  # type: ignore

    def _on_editor_font_size_changed(self, size: int):
        """
        编辑器通过 Ctrl 加滚轮改变字号时同步管理器状态

        Args:
            self: 类实例自身
            size: 新的字体大小
        """
        self._font_size = size
