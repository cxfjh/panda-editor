import os
from PySide6 import QtCore, QtWidgets
from PySide6.QtGui import QFont
from src.utils.config_service import get_config_service
from src.utils.dialog_utils import DialogUtils
from src.utils.exceptions import safe_log
from src.utils.syntax_high import CnHighlighter
from src.utils.syntax_hint import SyntaxHintManager
from src.views.components.editor import CodeEditor
from src.views.components.event_filters import FontSizeFilter
from src.views.components.find_replace import FindReplaceDialog
from src.views.components.tab_manager.appearance import AppearanceMixin
from src.views.components.tab_manager.file_ops import FileTabMixin
from src.views.components.tab_manager.models import TabData
from src.views.components.tab_manager.session import SessionMixin


class TabManager(FileTabMixin, SessionMixin, AppearanceMixin, QtCore.QObject):
    """标签页管理器"""

    # 信号定义
    tab_changed = QtCore.Signal()  # 标签页切换或光标位置变化时触发
    tab_count_changed = QtCore.Signal(int)  # 标签页数量变化时触发
    file_saved_as = QtCore.Signal(str)  # 未命名标签另存为后发出, 参数为新路径
    diagnostics_changed = QtCore.Signal()  # 当前标签的诊断结果有更新

    def __init__(self, tab_widget: QtWidgets.QTabWidget, parent=None):
        """
        初始化标签页管理器

        Args:
            self: 类实例自身
            tab_widget: QTabWidget 实例, UI 标签页组件
            parent: 父对象
        """
        super().__init__(parent)
        self.tab_widget = tab_widget
        self.tab_data_map: dict[int, TabData] = { }  # 标签索引
        self._dark_mode = True  # 默认深色主题
        self._font_size = 25  # 默认字体大小
        self._font_family = self._load_font_family()  # 编辑器字体族
        self._syntax_highlight = True  # 默认启用语法高亮
        self._syntax_theme = self._load_syntax_theme()  # 语法高亮配色主题
        self._max_tabs = 12  # 最大标签页数量限制

        self._setup_tab_style()

        self.tab_widget.currentChanged.connect(self._on_tab_changed)
        self.tab_widget.tabCloseRequested.connect(self._on_tab_close_requested)

        # 拖拽排序会改变索引, 必须同步重建 tab_data_map, 否则保存与关闭会落到别的文件上
        self.tab_widget.tabBar().tabMoved.connect(self._on_tab_moved)

    @property
    def dark_mode(self) -> bool:
        """
        获取当前是否为深色模式

        Returns:
            当前为深色模式返回 True, 否则返回 False
        """
        return self._dark_mode

    @property
    def font_family(self) -> str:
        """
        获取编辑器使用的字体族

        Returns:
            字体族名称
        """
        return self._font_family

    @property
    def font_size(self) -> int:
        """
        获取编辑器当前字号

        Returns:
            字号, 单位磅
        """
        return self._font_size

    @staticmethod
    def _load_font_family() -> str:
        """
        从配置读取编辑器字体族

        Returns:
            字体族名称, 未配置时返回默认值
        """
        family = get_config_service().get_personal_config("fontFamily")
        return family if isinstance(family, str) and family.strip() else "Cascadia Mono"

    @staticmethod
    def _load_syntax_theme() -> str:
        """
        从配置读取语法高亮配色主题

        Returns:
            主题名, 只认 cute, 其余一律按 default 处理
        """
        theme = get_config_service().get_personal_config("syntaxTheme")
        return "cute" if theme == "cute" else "default"

    def apply_editor_font(self, family: str, size: int):
        """
        同时应用字体族与字号到所有标签页

        Args:
            self: 类实例自身
            family: 字体族名称
            size: 字号, 单位磅
        """
        if family and family.strip():
            self._font_family = family.strip()
        self._font_size = max(6, min(90, int(size)))
        font = QFont(self._font_family, self._font_size)
        for tab_data in self.tab_data_map.values():
            if tab_data.editor:
                tab_data.editor.set_editor_font(font)

    def create_new_tab(self, file_path: str | None = None, content: str = "", encoding: str = "utf-8") -> int:
        """
        创建新标签页

        Args:
            self: 类实例自身
            file_path: 文件路径
            content: 初始内容
            encoding: 文件原始编码

        Returns:
            新标签页的索引
        """

        # 检查文件是否已经打开
        if file_path:
            for index, tab_data in self.tab_data_map.items():
                if tab_data.file_path == file_path:
                    self.tab_widget.setCurrentIndex(index)  # 切换到已打开的标签页
                    return index

        # 标签页数量达到上限时不再自动关闭已有标签, 交给用户处理
        if self.tab_widget.count() >= self._max_tabs:
            safe_log(f"标签页达到上限 {self._max_tabs}, 忽略打开请求: {file_path or '未命名'}", "warning")
            DialogUtils.show_warning(self.tab_widget, "标签页已达上限", f'最多同时打开 {self._max_tabs} 个标签页, 请先关闭部分标签页')
            return self.tab_widget.currentIndex()

        editor = CodeEditor(parent=self.tab_widget, dark_mode=self._dark_mode)
        editor.set_editor_font(QFont(self._font_family, self._font_size))  # 更纱黑体
        editor.set_file_path(file_path)  # 先定语言, 非 .cn 文件不启用诊断
        editor.set_text(content)

        tab_data = TabData(file_path)
        tab_data.encoding = encoding
        tab_data.editor = editor

        font_filter = FontSizeFilter(editor, self._on_editor_font_size_changed)
        editor.installEventFilter(font_filter)
        tab_data.font_filter = font_filter

        # 编辑器先建好并设置字体, 高亮器构造时会按当前字号整篇着色
        self._sync_language_features(tab_data)

        # 查找替换对话框改为首次 Ctrl+F 时再创建, 节省每个标签的控件开销
        tab_data.find_replace_dialog = None

        # 为每个标签页创建语法补全管理器, 未命名文件同样可用, 非 .cn 文件内部自动禁用
        tab_data.syntax_hint = SyntaxHintManager(editor, dark_mode=self._dark_mode)
        tab_data.syntax_hint.set_current_file(file_path)

        tab_name = self._get_tab_name(file_path)
        tab_index = self.tab_widget.addTab(editor, tab_name)
        self.tab_data_map[tab_index] = tab_data

        self.tab_widget.setCurrentIndex(tab_index)

        # 首个标签页在 addTab 时就已成当前页, 那时数据还没入表, 这里补发一次
        self.tab_changed.emit()

        editor.updateUi.connect(self._on_cursor_position_changed)  # 光标移动 选区变化
        editor.notifyChange.connect(self._on_text_changed)  # 文本修改
        editor.diagnosticsChanged.connect(self._on_diagnostics_changed)  # 诊断结果更新

        safe_log(f"新建标签页: {file_path or '未命名'} (索引 {tab_index})", "debug")
        self.tab_count_changed.emit(self.tab_widget.count())
        return tab_index

    def _sync_language_features(self, tab_data: TabData):
        """
        按文件路径同步诊断与语法高亮

        Args:
            self: 类实例自身
            tab_data: 标签页数据
        """
        editor = tab_data.editor
        if editor is None:
            return
        editor.set_file_path(tab_data.file_path)
        is_cn = not tab_data.file_path or tab_data.file_path.endswith(".cn")
        want_highlight = bool(self._syntax_highlight and is_cn)

        if want_highlight and not tab_data.highlighter:
            tab_data.highlighter = CnHighlighter(editor, self._dark_mode, self._syntax_theme)
        elif not want_highlight and tab_data.highlighter:
            tab_data.highlighter.remove()
            tab_data.highlighter.deleteLater()
            tab_data.highlighter = None

    def get_current_tab_data(self) -> TabData | None:
        """
        获取当前标签页数据

        Returns:
            当前标签页数据, 无当前标签页时返回 None
        """
        current_index = self.tab_widget.currentIndex()
        if current_index < 0:
            return None
        return self.tab_data_map.get(current_index)

    def get_current_editor(self) -> CodeEditor | None:
        """
        获取当前标签页的编辑器

        Returns:
            当前标签页的编辑器, 无可用编辑器时返回 None
        """
        tab_data = self.get_current_tab_data()
        if tab_data:
            return tab_data.editor
        return None

    def get_current_file_path(self) -> str | None:
        """
        获取当前标签页的文件路径

        Returns:
            当前标签页的文件路径, 无可用路径时返回 None
        """
        tab_data = self.get_current_tab_data()
        if tab_data:
            return tab_data.file_path
        return None

    def get_find_dialog(self) -> FindReplaceDialog | None:
        """
        取当前标签的查找替换对话框, 没有就按需创建

        Returns:
            当前标签的查找替换对话框, 无当前标签时为 None
        """
        tab_data = self.get_current_tab_data()
        if not tab_data or not tab_data.editor:
            return None
        if tab_data.find_replace_dialog is None:
            tab_data.find_replace_dialog = FindReplaceDialog(tab_data.editor, parent=self.tab_widget, dark_mode=self._dark_mode)
        return tab_data.find_replace_dialog

    def index_of_path(self, file_path: str) -> int:
        """
        查找文件对应的标签页索引

        Args:
            self: 类实例自身
            file_path: 文件路径

        Returns:
            标签页索引, 文件未打开时返回 -1
        """
        if not file_path:
            return -1
        target = os.path.normcase(os.path.normpath(os.path.abspath(file_path)))
        for index, tab_data in self.tab_data_map.items():
            if not tab_data.file_path:
                continue
            current = os.path.normcase(os.path.normpath(os.path.abspath(tab_data.file_path)))
            if current == target:
                return index
        return -1

    def mark_tab_modified(self, index: int, modified: bool = True):
        """
        标记指定标签页的修改状态并刷新标题

        Args:
            self: 类实例自身
            index: 标签页索引
            modified: 是否有未保存的修改
        """
        tab_data = self.tab_data_map.get(index)
        if tab_data:
            tab_data.has_unsaved_changes = modified
            self._update_tab_title(index)

    def mark_current_tab_modified(self, modified: bool = True):
        """
        标记当前标签页为已修改

        Args:
            self: 类实例自身
            modified: 是否有未保存的修改
        """
        self.mark_tab_modified(self.tab_widget.currentIndex(), modified)

    def _on_tab_changed(self):
        """
        标签页切换时的回调

        Args:
            self: 类实例自身
        """
        self.tab_changed.emit()

    def _on_tab_close_requested(self, index: int):
        """
        关闭标签页请求

        Args:
            self: 类实例自身
            index: 要关闭的标签页索引
        """
        self.close_tab(index)

    def _on_tab_moved(self):
        """
        标签页被拖拽排序后重建索引映射

        Args:
            self: 类实例自身
        """
        self._remap_tab_data()
        self.tab_changed.emit()

    def _on_cursor_position_changed(self):
        """
        光标位置变化时发出信号

        Args:
            self: 类实例自身
        """
        self.tab_changed.emit()

    def _on_text_changed(self):
        """
        文本内容变化时标记为已修改

        Args:
            self: 类实例自身
        """
        self.mark_current_tab_modified(True)

    def _on_diagnostics_changed(self, *_):
        """
        诊断结果更新时转发信号, 让状态栏刷新计数

        Args:
            self: 类实例自身
            _: 编辑器传来的诊断明细, 状态栏统一从当前编辑器重新读取
        """
        self.diagnostics_changed.emit()
