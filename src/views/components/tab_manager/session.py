import os
from src.utils.app_dialog import MessageDialog
from src.utils.config_service import get_config_service
from src.utils.exceptions import safe_log
from src.utils.text_io import read_text_file_with_encoding
from src.views.components.tab_manager.refs import TabsRefs


class SessionMixin(TabsRefs):
    """标签页会话持久化方法, 由标签管理器混入使用"""

    def save_tabs_state(self):
        """
        保存当前标签页状态到配置

        Args:
            self: 类实例自身
        """
        tabs_info = []
        for index in range(self.tab_widget.count()):
            tab_data = self.tab_data_map.get(index)
            if not tab_data:
                continue

            # 未保存或未命名的标签才需要把全文写进会话, 其余从磁盘恢复
            content = ""
            if tab_data.editor and (tab_data.has_unsaved_changes or not tab_data.file_path):
                content = tab_data.editor.text_all()

            # 没有文件也没有内容的空标签不写进会话, 下次启动就不会多出一个未命名
            if not tab_data.file_path and not content.strip():
                continue

            tabs_info.append({ "file_path": tab_data.file_path or "", "content": content, "has_unsaved": tab_data.has_unsaved_changes })

        get_config_service().update_session_config("last_tabs", tabs_info)
        get_config_service().update_session_config("last_active_tab", self.tab_widget.currentIndex())

    def restore_tabs_state(self):
        """
        从配置恢复上次打开的标签页

        Args:
            self: 类实例自身
        """
        tabs_info = get_config_service().get_session_config("last_tabs") or []
        last_active_tab = get_config_service().get_session_config("last_active_tab") or 0

        if not tabs_info:
            return

        # 释放现有标签页的控件资源再清空
        for tab_data in self.tab_data_map.values():
            if tab_data.editor:
                tab_data.editor.deleteLater()
            if tab_data.find_replace_dialog:
                tab_data.find_replace_dialog.deleteLater()
        self.tab_widget.clear()
        self.tab_data_map.clear()

        for tab_info in tabs_info:
            file_path = tab_info.get("file_path") or None
            content = tab_info.get("content", "")
            encoding = "utf-8"
            has_unsaved = bool(tab_info.get("has_unsaved", False))

            # 没有关联文件也没有内容的空标签不必恢复, 否则会凭空多出一个未命名
            if not file_path and not content.strip():
                continue

            # 关联的文件已经不在了, 标签没有恢复的意义, 直接丢掉
            if file_path and not os.path.exists(file_path):  # type: ignore
                safe_log(f"标签 {file_path} 对应的文件已不存在, 跳过恢复")
                continue

            # 仅当文件存在且没有未保存修改时才用磁盘内容覆盖
            if file_path and not has_unsaved:
                try:
                    content, encoding = read_text_file_with_encoding(file_path)  # type: ignore
                except Exception as e:
                    safe_log(f"读取文件 {file_path} 失败: {e}")

            tab_index = self.create_new_tab(file_path=file_path, content=content, encoding=encoding)

            # 恢复未保存标记
            if has_unsaved:
                restored_data = self.tab_data_map.get(tab_index)
                if restored_data:
                    restored_data.has_unsaved_changes = True
                    self._update_tab_title(tab_index)

        # 恢复上次激活的标签页
        if 0 <= last_active_tab < self.tab_widget.count():
            self.tab_widget.setCurrentIndex(last_active_tab)
        safe_log(f"恢复上次标签页完成, 共 {self.tab_widget.count()} 个", "debug")

    def close_tab(self, index: int) -> bool:
        """
        关闭指定标签页

        Args:
            self: 类实例自身
            index: 标签页索引

        Returns:
            是否成功关闭
        """
        if index < 0 or index >= self.tab_widget.count():
            return False

        tab_data = self.tab_data_map.get(index)
        if tab_data and tab_data.has_unsaved_changes:
            save_dialog = MessageDialog(self.tab_widget, "保存文件", f"文件 '{self._get_tab_name(tab_data.file_path)}' 尚未保存, 是否保存？", "question", ("保存", "不保存", "取消"), True)
            save_dialog.exec_centered()

            if save_dialog.clicked_button == "保存":
                if not self.save_tab(index):  # 保存失败则取消关闭
                    return False
            elif save_dialog.clicked_button == "取消":
                return False  # 用户取消操作

        # 清理标签页资源
        if tab_data:
            if tab_data.syntax_hint:
                tab_data.syntax_hint = None  # 父对象为编辑器, 随编辑器一并释放
            if tab_data.highlighter:
                tab_data.highlighter = None  # 父对象为编辑器, 随编辑器一并释放
            if tab_data.find_replace_dialog:
                tab_data.find_replace_dialog.close()
                tab_data.find_replace_dialog.deleteLater()
                tab_data.find_replace_dialog = None

        self.tab_widget.removeTab(index)
        if tab_data and tab_data.editor:
            tab_data.editor.deleteLater()
        if index in self.tab_data_map:
            del self.tab_data_map[index]

        self._remap_tab_data()

        safe_log(f"已关闭标签页: {tab_data.file_path if tab_data else '未知'}", "debug")
        self.tab_count_changed.emit(self.tab_widget.count())
        return True

    def close_all_tabs(self, force: bool = False) -> bool:
        """
        关闭所有标签页

        Args:
            self: 类实例自身
            force: True 表示未保存的标签也一并关闭, 关闭前先静默存盘

        Returns:
            True 表示已全部处理; 有标签无法自动保存时返回 False 并保留该标签
        """
        for index in range(self.tab_widget.count() - 1, -1, -1):
            tab_data = self.tab_data_map.get(index)
            if tab_data and tab_data.has_unsaved_changes:
                if not force:
                    continue

                # 静默存盘失败时不能丢内容, 可能是只读或未命名或编码异常, 交回调用方提示用户
                if not self.save_tab(index, interactive=False):
                    safe_log(f"关闭所有标签时保存失败, 保留标签: {tab_data.file_path or '未命名'}", "warning")
                    return False
                tab_data.has_unsaved_changes = False
            self.close_tab(index)
        return True

    def _remap_tab_data(self):
        """
        重新映射标签页数据

        Args:
            self: 类实例自身
        """
        new_map = { }
        for i in range(self.tab_widget.count()):
            widget = self.tab_widget.widget(i)

            # 查找与该编辑器组件对应的 TabData
            for old_index, tab_data in self.tab_data_map.items():
                if tab_data.editor == widget:
                    new_map[i] = tab_data
                    break
        self.tab_data_map = new_map
