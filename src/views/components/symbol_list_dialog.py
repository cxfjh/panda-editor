from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QLabel, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget


class SymbolListDialog(QDialog):
    """符号条目列表, 双击或回车跳到对应位置"""

    def __init__(self, title: str, subtitle: str, items: list[tuple[str, int, int]], parent: QWidget = None):  # type: ignore
        """
        初始化对话框

        Args:
            title: 窗口标题
            subtitle: 列表上方的说明文字, 为空时不显示
            items: 显示文本, 行号, 列号组成的条目列表
            parent: 父窗口
        """
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(520, 380)
        self._target: tuple[int, int] | None = None

        layout = QVBoxLayout(self)
        if subtitle:
            layout.addWidget(QLabel(subtitle))

        self._list = QListWidget()
        for label, line, col in items:
            entry = QListWidgetItem(label)
            entry.setData(Qt.ItemDataRole.UserRole, (line, col))
            self._list.addItem(entry)
        layout.addWidget(self._list)

        close_button = QPushButton("关闭")
        close_button.clicked.connect(self.reject)
        layout.addWidget(close_button, alignment=Qt.AlignmentFlag.AlignRight)

        # 回车与双击都视为激活, 两种操作都能跳转
        self._list.itemActivated.connect(self._on_activated)
        self._list.itemDoubleClicked.connect(self._on_activated)

    def selected(self) -> tuple[int, int] | None:
        """
        取用户选中的跳转目标

        Args:
            self: 类实例自身

        Returns:
            行号与列号; 用户直接关闭时返回 None
        """
        return self._target

    def _on_activated(self, item: QListWidgetItem):
        """
        记住选中条目的位置并关闭对话框

        Args:
            self: 类实例自身
            item: 被激活的条目
        """
        self._target = item.data(Qt.ItemDataRole.UserRole)
        self.accept()
