from src.utils.config_service import get_config_service
from src.views.main_win.refs import UiRefs


class LayoutStateMixin(UiRefs):
    """分割条尺寸与面板显隐的持久化"""

    def save_layout_state(self):
        """
        保存面板布局, 包括分割条尺寸与三个面板的显示状态

        Args:
            self: 当前 UI 实例
        """
        data = {
            "main": self.main_splitter.sizes(),
            "right": self.right_splitter.sizes(),
            "file_tree": not self.file_tree_wrapper.isHidden(),  # type: ignore
            "terminal": not self.terminal_wrapper.isHidden(),  # type: ignore
            "blockly": not self.blockly_wrapper.isHidden(),
        }
        get_config_service().update_session_config("layout", data)

    def restore_layout_state(self):
        """
        恢复上次关闭时的面板布局

        Args:
            self: 当前 UI 实例
        """
        saved = get_config_service().get_session_config("layout") or { }
        if not isinstance(saved, dict) or not saved:
            return

        panels = (("file_tree", self.toggle_file_tree_action, self.handlers.toggle_file_tree), ("terminal", self.toggle_terminal_action, self.handlers.toggle_terminal), ("blockly", self.toggle_blockly_action, lambda visible: self.handlers.toggle_blockly(visible, persist=False)))  # type: ignore
        for key, action, apply in panels:
            visible = bool(saved.get(key, True))

            # 回填勾选状态时阻断信号, 避免再次触发 toggled 里的显隐逻辑
            action.blockSignals(True)
            action.setChecked(visible)
            action.blockSignals(False)
            apply(visible)

        self._apply_splitter_sizes(self.main_splitter, saved.get("main"))  # type: ignore
        self._apply_splitter_sizes(self.right_splitter, saved.get("right"))  # type: ignore

    @staticmethod
    def _apply_splitter_sizes(splitter, sizes):
        """
        按保存的尺寸恢复分割条, 隐藏的面板保持 0

        Args:
            splitter: 分割器
            sizes: 上次保存的尺寸列表
        """
        if not isinstance(sizes, list) or len(sizes) != splitter.count():
            return
        cleaned = []
        for index, size in enumerate(sizes):
            widget = splitter.widget(index)

            # 隐藏的面板尺寸固定为 0, 其余面板至少保留 60 像素
            if widget is not None and widget.isHidden():
                cleaned.append(0)
                continue
            cleaned.append(max(int(size or 0), 60))
        if sum(cleaned) > 0:
            splitter.setSizes(cleaned)
