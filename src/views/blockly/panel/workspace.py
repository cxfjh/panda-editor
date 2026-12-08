import os
from src.utils.blockly.workspace_io import EMPTY_WORKSPACE_XML, default_directory, load_workspace_xml, read_workspace_file, save_workspace_xml, workspace_path_for, write_workspace_silently
from src.utils.config_service import get_config_service
from src.utils.dialog_utils import DialogUtils
from src.utils.exceptions import safe_log
from src.views.blockly.panel import constants
from src.views.blockly.panel.refs import PanelRefs


# 切换文件时等待页面回传工作区的上限, 超时就直接切, 避免卡住
SWITCH_TIMEOUT_MS = 800

# 保存/自动保存等待页面回传的上限, 超时后复位挂起状态
PENDING_TIMEOUT_MS = 2000


class WorkspaceMixin(PanelRefs):
    """工作区 XML 读写相关方法, 由积木面板混入使用"""

    @staticmethod
    def _load_workspace_file() -> str:
        """
        从配置读取上次生成代码时自动保存的积木文件

        Returns:
            积木文件路径, 未配置时返回空字符串
        """
        value = get_config_service().get_app_config(constants.CONFIG_WORKSPACE_FILE)
        return value if isinstance(value, str) else ""

    def _restore_workspace(self):
        """
        面板打开后自动加载上次生成代码时保存的积木

        Args:
            self: 当前面板实例
        """
        # 优先用上次记录的积木快照, 没有时再看代码文件同名的 xml
        for path in (self._workspace_file, workspace_path_for(self._target_path)):
            xml = read_workspace_file(path)
            if not xml:
                continue
            self._workspace_file = path
            self.bridge.load_workspace_requested.emit(xml)
            return

    def sync_with_code_file(self, code_path: str):
        """
        让积木跟随当前打开的代码文件

        Args:
            self: 当前面板实例
            code_path: 代码文件路径
        """
        target = os.path.normpath(code_path) if code_path else ""
        if not target or not target.lower().endswith(constants.CODE_SUFFIX):
            return
        if target == self._target_path:
            return

        # 已经有输出文件时, 先把旧工作区存盘再切走
        if self._page_ready and self._target_path:
            self._pending_switch_to = target
            self._queue_pending_save("switch")
            self.bridge.workspace_requested.emit()
            return
        self._apply_code_file(target)

    def _queue_pending_save(self, mode: str):
        """
        记录等待中的保存动作并启动超时兜底

        Args:
            self: 当前面板实例
            mode: 等待的动作, 取值见 _on_workspace_submitted
        """
        self._pending_save_mode = mode
        timeout = SWITCH_TIMEOUT_MS if mode == "switch" else PENDING_TIMEOUT_MS
        self._pending_timer.start(timeout)

    def _on_pending_timeout(self):
        """页面迟迟不回传工作区时复位挂起状态"""
        mode = self._pending_save_mode
        if not mode:
            return
        if mode == "switch" and self._pending_switch_to:
            self._force_pending_switch()
            return
        self._pending_save_mode = ""
        self._set_status_result("积木工作区回传超时, 本次保存已跳过")

    def _force_pending_switch(self):
        """
        兜底: 页面迟迟不回传工作区时, 直接完成切换, 不让积木卡在旧文件上

        Args:
            self: 当前面板实例
        """
        self._pending_timer.stop()
        pending = self._pending_switch_to
        if not pending:
            return
        self._pending_switch_to = ""
        self._pending_save_mode = ""
        self._apply_code_file(pending)

    def _apply_code_file(self, target: str):
        """
        真正把面板切到指定代码文件对应的积木

        Args:
            self: 当前面板实例
            target: 代码文件路径
        """
        xml_path = workspace_path_for(target)
        self.set_target_path(target, confirmed=True)
        self._workspace_file = xml_path

        # 只加载已存在的积木文件, 不再因为切标签就在用户工程里凭空建 xml, 真正写入发生在第一次生成或保存时
        xml = read_workspace_file(xml_path) or EMPTY_WORKSPACE_XML
        if self._page_ready:
            self.bridge.load_workspace_requested.emit(xml)

    def _request_workspace_autosave(self):
        """
        生成代码后请求页面回传工作区, 以便保存到代码文件同名的 xml

        Args:
            self: 当前面板实例
        """
        if not self._target_path or self._pending_save_mode:
            return
        self._queue_pending_save("auto")
        self.bridge.workspace_requested.emit()

    def save_workspace(self):
        """
        请求页面回传工作区并保存为 XML 文件

        Args:
            self: 当前面板实例
        """
        if not self._page_ready:
            self._set_status("积木编辑器尚未就绪, 请稍候")
            return
        self._queue_pending_save("dialog")
        self.bridge.workspace_requested.emit()

    def _on_workspace_submitted(self, xml: str):
        """
        接收页面回传的工作区 XML, 按等待中的动作落盘

        Args:
            self: 当前面板实例
            xml: Blockly 原生 XML 文本
        """
        self._pending_timer.stop()
        mode = self._pending_save_mode
        self._pending_save_mode = ""
        if mode == "dialog":
            file_path = save_workspace_xml(self.window(), xml, default_directory())
            if file_path:
                self._set_status(f"积木已保存: {os.path.basename(file_path)}")
            return
        if mode == "auto" and self._target_path:
            self._save_workspace_beside_code(xml)
            return
        if mode == "switch":
            # 先把旧文件的工作区存盘, 再切到新文件
            if self._target_path:
                self._save_workspace_beside_code(xml)
            pending = self._pending_switch_to
            self._pending_switch_to = ""
            if pending:
                self._apply_code_file(pending)

    def _save_workspace_beside_code(self, xml: str):
        """
        把工作区静默保存到代码文件同名的 xml, 并记录到配置

        Args:
            self: 当前面板实例
            xml: Blockly 原生 XML 文本
        """
        file_path = workspace_path_for(self._target_path)
        if not write_workspace_silently(file_path, xml):
            return
        self._workspace_file = file_path
        get_config_service().update_app_config(constants.CONFIG_WORKSPACE_FILE, file_path)

    def load_workspace(self):
        """
        从 XML 文件加载工作区

        Args:
            self: 当前面板实例
        """
        if not self._page_ready:
            self._set_status("积木编辑器尚未就绪, 请稍候")
            return
        xml = load_workspace_xml(self.window(), default_directory())
        if not xml:
            return
        self.bridge.load_workspace_requested.emit(xml)
        self._set_status_result("已加载积木工作区")

    def clear_workspace(self):
        """
        确认后清空工作区

        Args:
            self: 当前面板实例
        """
        if not self._page_ready:
            self._set_status("积木编辑器尚未就绪, 请稍候")
            return
        if not DialogUtils.ask_question(self.window(), "清空积木", "确定要清空当前积木工作区吗？此操作无法撤销"):
            return
        self.bridge.clear_workspace_requested.emit()
        self._discard_workspace_snapshot()
        self._set_status_result("工作区已清空")

    def _discard_workspace_snapshot(self):
        """
        删除生成代码时自动保存的积木快照, 免得清空后下次打开又被恢复

        Args:
            self: 当前面板实例
        """
        path = self._workspace_file or workspace_path_for(self._target_path)
        if path and os.path.isfile(path):
            try:
                os.remove(path)
            except OSError as e:
                safe_log(f"删除积木快照失败: {e}")
        self._workspace_file = ""
        get_config_service().update_app_config(constants.CONFIG_WORKSPACE_FILE, "")
