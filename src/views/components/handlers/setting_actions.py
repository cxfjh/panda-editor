import os
from PySide6 import QtCore
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QDialog, QFileDialog, QFontDialog
from src.utils.config_service import get_config_service
from src.utils.dialog_utils import DialogUtils
from src.utils.exceptions import safe_log
from src.views.components.add_data_dialog import AddDataDialog
from src.views.components.handlers.base import HandlerBase


class SettingActions(HandlerBase):
    """设置项切换动作"""

    def init_menu_states(self):
        """
        初始化菜单项的选中状态, 从配置读取

        Args:
            self: 类实例自身
        """
        try:
            settings = get_config_service().get_personal_config()
            if settings:
                # 读取并应用各项配置
                self.ui.dark_mode_action.setChecked(settings.get("darkMode", True))
                self.ui.syntax_highlight_action.setChecked(settings.get("highlightSyntax", True))
                syntax_theme = "cute" if settings.get("syntaxTheme") == "cute" else "default"
                self._sync_syntax_theme_actions(syntax_theme)
                self.ui.window_top_action.setChecked(settings.get("windowTop", False))
                pip_mirror = settings.get("pipMirror", "taobao")
                self.ui.pip_taobao_action.setChecked(pip_mirror == "taobao")
                self.ui.hide_window_action.setChecked(settings.get("hideWindow", False))
                self.ui.admin_privilege_action.setChecked(settings.get("adminPrivilege", False))
                self.ui.single_file_action.setChecked(settings.get("singleFileMode", True))
                use_default_icon = settings.get("useDefaultCompileIcon", True)
                self.ui.compile_default_icon_action.setChecked(use_default_icon)
                self.ui.compile_icon_action.setEnabled(not use_default_icon)  # 使用默认图标时禁用自定义选项
                self.ui.independent_run_action.setChecked(settings.get("independentRun", False))
                self.ui.compress_source_action.setChecked(settings.get("compressSource", True))
                blockly_visible = bool(settings.get("blocklyPanel", False))

                # 回填勾选状态时先阻断信号, 避免把开关动作再执行一遍
                self.ui.toggle_blockly_action.blockSignals(True)
                self.ui.toggle_blockly_action.setChecked(blockly_visible)
                self.ui.toggle_blockly_action.blockSignals(False)
                self.toggle_blockly(blockly_visible, persist=False)

                # 快捷字体项跟随当前实际使用的字体族
                self._sync_font_actions(self.ui.tab_manager.font_family)
        except Exception as e:
            safe_log(f"初始化菜单项选中状态时出错: {e}")

    def _sync_font_actions(self, family: str):
        """
        同步两个快捷字体项的勾选状态

        Args:
            self: 类实例自身
            family: 当前字体族
        """
        self.ui.font_comic_action.setChecked(family == "Comic Sans MS")
        self.ui.font_cascadia_action.setChecked(family == "Cascadia Mono")

    def _sync_syntax_theme_actions(self, syntax_theme: str):
        """
        同步语法高亮主题的勾选状态

        Args:
            self: 类实例自身
            syntax_theme: 当前主题名
        """
        self.ui.syntax_theme_default_action.setChecked(syntax_theme == "default")
        self.ui.syntax_theme_cute_action.setChecked(syntax_theme == "cute")

    def on_select_font_family(self, family: str):
        """
        从菜单快捷切换编辑器字体族

        Args:
            self: 类实例自身
            family: 字体族名称
        """
        manager = self.ui.tab_manager
        manager.apply_editor_font(family, manager.font_size)
        get_config_service().update_personal_config("fontFamily", family)
        self._sync_font_actions(family)

    def on_choose_font(self):
        """
        选择编辑器字体族与字号并立即应用

        Args:
            self: 类实例自身
        """
        manager = self.ui.tab_manager
        current = QFont(manager.font_family)
        current.setPointSize(manager.font_size)
        result = QFontDialog.getFont(current, self.ui.main_window, "选择编辑器字体")

        # 不同 PySide6 版本 getFont 返回的元组顺序不一致, 这里统一成 是否确认 与 字体
        accepted, font = result if isinstance(result[0], bool) else (result[1], result[0])
        if not accepted:
            return
        size = font.pointSize() if font.pointSize() > 0 else manager.font_size
        manager.apply_editor_font(font.family(), size)
        get_config_service().update_personal_config("fontFamily", font.family())
        get_config_service().update_personal_config("fontSize", size)
        self._sync_font_actions(font.family())

    def on_pip_mirror_changed(self):
        """
        切换 pip 源设置

        Args:
            self: 类实例自身
        """
        is_taobao = self.ui.pip_taobao_action.isChecked()
        get_config_service().update_personal_config("pipMirror", "taobao" if is_taobao else "default")

    def on_independent_run_changed(self):
        """
        切换独立运行设置

        Args:
            self: 类实例自身
        """
        independent = self.ui.independent_run_action.isChecked()
        get_config_service().update_personal_config("independentRun", independent)

    def on_compress_source_changed(self):
        """
        切换源码压缩设置

        Args:
            self: 类实例自身
        """
        compress = self.ui.compress_source_action.isChecked()
        get_config_service().update_personal_config("compressSource", compress)

    def on_hide_window_changed(self):
        """
        切换编译时隐藏窗口设置

        Args:
            self: 类实例自身
        """
        hide = self.ui.hide_window_action.isChecked()
        get_config_service().update_personal_config("hideWindow", hide)

    def on_admin_privilege_changed(self):
        """
        切换编译时管理员权限设置

        Args:
            self: 类实例自身
        """
        admin = self.ui.admin_privilege_action.isChecked()
        get_config_service().update_personal_config("adminPrivilege", admin)

    def on_single_file_changed(self):
        """
        切换编译单文件模式设置

        Args:
            self: 类实例自身
        """
        single_file = self.ui.single_file_action.isChecked()
        get_config_service().update_personal_config("singleFileMode", single_file)

    def on_add_data_changed(self):
        """
        设置编译时导入的资源文件或目录

        Args:
            self: 类实例自身
        """
        try:
            existing_paths = get_config_service().get_personal_config("addDataPaths") or []
            dialog = AddDataDialog(existing_paths, self.ui.main_window)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                paths = dialog.paths()
                get_config_service().update_personal_config("addDataPaths", paths)
                if paths:
                    DialogUtils.show_info(self.ui.main_window, "资源已添加", f'已添加 {len(paths)} 个资源路径')
        except Exception as e:
            safe_log(f"管理资源路径失败: {e}", "error")
            DialogUtils.show_error(self.ui.main_window, "设置失败", f'无法管理资源路径：\n{e}')

    def on_compile_default_icon_changed(self):
        """
        切换编译默认图标设置

        Args:
            self: 类实例自身
        """
        use_default = self.ui.compile_default_icon_action.isChecked()
        get_config_service().update_personal_config("useDefaultCompileIcon", use_default)

        # 如果切换为使用默认图标, 禁用自定义图标菜单
        self.ui.compile_icon_action.setEnabled(not use_default)

    def on_compile_icon_changed(self):
        """
        设置编译时使用的图标

        Args:
            self: 类实例自身
        """
        try:
            icon_path = QFileDialog.getOpenFileName(self.ui.main_window, "选择编译图标", "", "图标文件 (*.ico);;所有文件 (*)")[0]
            if icon_path:
                icon_path = os.path.normpath(icon_path)
                get_config_service().update_personal_config("compileIconPath", icon_path)
                DialogUtils.show_info(self.ui.main_window, "图标已设置", f'编译图标已设置为：\n{icon_path}')
        except Exception as e:
            safe_log(f"设置编译图标失败: {e}", "error")
            DialogUtils.show_error(self.ui.main_window, "设置失败", f'无法设置编译图标：\n{e}')

    def on_dark_mode_changed(self):
        """
        切换深色模式

        Args:
            self: 类实例自身
        """
        dark_mode = self.ui.dark_mode_action.isChecked()
        get_config_service().update_personal_config("darkMode", dark_mode)

        # 使用标签页管理器应用主题
        self.ui.tab_manager.apply_theme(dark_mode)

        # 更新终端和文件树主题
        self.ui.terminal.apply_theme(dark_mode)
        self.ui.file_tree.apply_theme(dark_mode)
        self.ui.blockly_panel.apply_theme(dark_mode)

    def on_syntax_highlight_changed(self):
        """
        切换语法高亮

        Args:
            self: 类实例自身
        """
        highlight = self.ui.syntax_highlight_action.isChecked()
        get_config_service().update_personal_config("highlightSyntax", highlight)

        # 使用标签页管理器切换语法高亮
        self.ui.tab_manager.toggle_syntax_highlight(highlight)

    def on_syntax_theme_changed(self, syntax_theme: str):
        """
        切换语法高亮配色主题

        Args:
            self: 类实例自身
            syntax_theme: default 为默认配色, cute 为可爱配色
        """
        syntax_theme = "cute" if syntax_theme == "cute" else "default"
        get_config_service().update_personal_config("syntaxTheme", syntax_theme)
        self.ui.tab_manager.apply_syntax_theme(syntax_theme)
        self._sync_syntax_theme_actions(syntax_theme)

    def on_window_top_changed(self):
        """
        切换窗口置顶

        Args:
            self: 类实例自身
        """
        window_top = self.ui.window_top_action.isChecked()
        get_config_service().update_personal_config("windowTop", window_top)
        main_window = self.ui.central_widget.window()
        if main_window:
            main_window.setWindowFlag(QtCore.Qt.WindowType.WindowStaysOnTopHint, window_top)

            # 改窗口标志会让窗口隐藏, 必须重新显示一次
            main_window.show()
