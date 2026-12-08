from PySide6 import QtCore, QtWidgets
from src.utils.app_dialog_basic import AppDialog


class SelectionDialog(AppDialog):
    """列表选择弹窗, 用于从若干条目里挑一个"""

    def __init__(self, parent=None, title: str = "请选择", label: str = "", items=(), dark_mode: bool = True):
        """
        构造列表选择弹窗

        Args:
            parent: 父控件
            title: 标题栏文字
            label: 列表上方的说明文字
            items: 可选项文本
            dark_mode: 是否使用深色主题
        """
        super().__init__(parent, title, dark_mode)
        self.selected = ""
        if label:
            hint = QtWidgets.QLabel(label, self.body)
            hint.setObjectName("DialogText")
            self.body_layout.addWidget(hint)
        self.list_widget = QtWidgets.QListWidget(self.body)
        self.list_widget.addItems(list(items))
        self.list_widget.setMinimumWidth(340)

        # 最多显示 8 行, 再多就滚动, 避免弹窗高过屏幕
        rows = max(1, min(len(items), 8))
        self.list_widget.setFixedHeight(rows * 34 + 16)
        self.list_widget.itemDoubleClicked.connect(lambda _item: self.accept())
        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)
        self.body_layout.addWidget(self.list_widget)
        button_row = QtWidgets.QHBoxLayout()
        button_row.addStretch(1)
        cancel_button = QtWidgets.QPushButton("取消", self.body)
        cancel_button.clicked.connect(self.reject)
        ok_button = QtWidgets.QPushButton("确定", self.body)
        ok_button.setDefault(True)
        ok_button.clicked.connect(self.accept)
        button_row.addWidget(cancel_button)
        button_row.addWidget(ok_button)
        self.body_layout.addLayout(button_row)

    def accept(self) -> None:
        """
        确认时记下选中的条目

        Args:
            self: 类实例自身
        """
        item = self.list_widget.currentItem()
        self.selected = item.text() if item is not None else ""
        super().accept()


class _CheckListWidget(QtWidgets.QListWidget):
    """整行都能点击勾选的复选列表"""

    row_clicked = QtCore.Signal(object)

    def mousePressEvent(self, event):
        """
        点击行内文字区域时抛出行点击, 点中复选框则交给 Qt 自己切

        Args:
            event: 鼠标事件
        """
        position = event.position().toPoint()
        item = self.itemAt(position)

        # 左侧 24 像素是复选框区域, 点到右侧文字才由这里切换, 避免一次点击切两次
        if item is not None and event.button() == QtCore.Qt.MouseButton.LeftButton and (position.x() > self.visualItemRect(item).left() + 24):
            self.row_clicked.emit(item)
        super().mousePressEvent(event)


class MultiSelectionDialog(AppDialog):
    """带复选框的列表弹窗, 支持多选, 并提供一个"全部"快捷按钮"""

    def __init__(self, parent=None, title: str = "请选择", label: str = "", items=(), dark_mode: bool = True, bulk_label: str = ""):
        """
        构造多选弹窗

        Args:
            parent: 父控件
            title: 标题栏文字
            label: 列表上方的说明文字
            items: 可选项文本
            dark_mode: 是否使用深色主题
            bulk_label: 大批量操作按钮的文字, 为空则不显示该按钮
        """
        super().__init__(parent, title, dark_mode)
        self.rows: list[int] = []
        self.bulk_clicked = False

        if label:
            hint = QtWidgets.QLabel(label, self.body)
            hint.setObjectName("DialogText")
            self.body_layout.addWidget(hint)

        self.list_widget = _CheckListWidget(self.body)

        # 靠复选框表达选中, 不用高亮选中, 免得和"点了哪一行"混在一起
        self.list_widget.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.NoSelection)
        for text in items:
            item = QtWidgets.QListWidgetItem(str(text), self.list_widget)
            item.setFlags(QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(QtCore.Qt.CheckState.Unchecked)
        self.list_widget.setMinimumWidth(360)

        # 行高按实际字体算, 写死数值在换字体或多语言时会留一条空档
        row_height = max(self.list_widget.sizeHintForRow(0), 24)
        self.list_widget.setFixedHeight(row_height * max(1, min(len(items), 8)) + 16)

        # 点整行的文字也能勾上, 不必非要点中那个小方块
        self.list_widget.row_clicked.connect(self._toggle_item)
        self.list_widget.itemChanged.connect(self._sync_all_button)
        self.body_layout.addWidget(self.list_widget)

        button_row = QtWidgets.QHBoxLayout()
        self.all_button = QtWidgets.QPushButton("全选", self.body)
        self.all_button.clicked.connect(self._toggle_all)
        button_row.addWidget(self.all_button)
        if bulk_label:
            bulk_button = QtWidgets.QPushButton(bulk_label, self.body)
            bulk_button.clicked.connect(self._choose_bulk)
            button_row.addWidget(bulk_button)
        button_row.addStretch(1)
        cancel_button = QtWidgets.QPushButton("取消", self.body)
        cancel_button.clicked.connect(self.reject)
        ok_button = QtWidgets.QPushButton("确定", self.body)
        ok_button.setDefault(True)
        ok_button.clicked.connect(self.accept)
        button_row.addWidget(cancel_button)
        button_row.addWidget(ok_button)
        self.body_layout.addLayout(button_row)

    def _toggle_item(self, item: QtWidgets.QListWidgetItem) -> None:
        """
        点击条目时切换勾选状态

        Args:
            item: 被点击的条目
        """
        checked = item.checkState() == QtCore.Qt.CheckState.Checked
        item.setCheckState(QtCore.Qt.CheckState.Unchecked if checked else QtCore.Qt.CheckState.Checked)
        self._sync_all_button()

    def _toggle_all(self) -> None:
        """
        全选与全不选之间切换
        """
        target = QtCore.Qt.CheckState.Unchecked if self._all_checked() else QtCore.Qt.CheckState.Checked
        for index in range(self.list_widget.count()):
            self.list_widget.item(index).setCheckState(target)
        self._sync_all_button()

    def _all_checked(self) -> bool:
        """
        判断是否每一项都已勾选

        Returns:
            True 表示全被勾上
        """
        return all((self.list_widget.item(index).checkState() == QtCore.Qt.CheckState.Checked for index in range(self.list_widget.count())))

    def _sync_all_button(self, *_args) -> None:
        """
        全选按钮的文字跟着当前状态变

        Args:
            _args: itemChanged 会带上被改动的条目, 这里用不上
        """
        self.all_button.setText("取消全选" if self._all_checked() else "全选")

    def _choose_bulk(self) -> None:
        """点了大批量操作按钮, 记下标记并关闭"""
        self.bulk_clicked = True
        self.accept()

    def accept(self) -> None:
        """确认时记下勾选的行号, 行号与调用方的列表一一对应"""
        self.rows = [index for index in range(self.list_widget.count()) if self.list_widget.item(index).checkState() == QtCore.Qt.CheckState.Checked]
        super().accept()
