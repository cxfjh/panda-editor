from PySide6 import QtWidgets
from src.utils.app_dialog_basic import AppDialog, DialogTitleBar, InputDialog, MessageDialog
from src.utils.app_dialog_selection import MultiSelectionDialog, SelectionDialog


__all__ = [
    "AppDialog",
    "DialogTitleBar",
    "InputDialog",
    "MessageDialog",
    "MultiSelectionDialog",
    "SelectionDialog",
    "ask_question",
    "get_text",
    "select_item",
    "select_items",
    "show_message",
]


def show_message(parent=None, title: str = "提示", text: str = "", icon: str = "info", dark_mode: bool = True) -> None:
    """
    显示一条提示

    Args:
        parent: 父控件, 内部会换成它所在的最外层窗口
        title: 弹窗标题
        text: 正文内容
        icon: 图标类型, info / warning / error / question
        dark_mode: 是否使用深色主题
    """
    MessageDialog(parent, title, text, icon, ("确定",), dark_mode).exec_centered()


def ask_question(parent=None, title: str = "确认", text: str = "", dark_mode: bool = True) -> bool:
    """
    询问用户是否继续

    Args:
        parent: 父控件
        title: 弹窗标题
        text: 正文内容
        dark_mode: 是否使用深色主题

    Returns:
        True 表示点了"是"
    """
    dialog = MessageDialog(parent, title, text, "question", ("是", "否"), dark_mode)
    dialog.exec_centered()
    return dialog.clicked_button == "是"


def get_text(parent=None, title: str = "", label: str = "", default: str = "", dark_mode: bool = True) -> str | None:
    """
    弹窗让用户输入一行文本

    Args:
        parent: 父控件
        title: 弹窗标题
        label: 输入框上方的说明
        default: 默认内容
        dark_mode: 是否使用深色主题

    Returns:
        用户输入的文本, 取消时返回 None
    """
    dialog = InputDialog(parent, title, label, default, dark_mode)
    if dialog.exec_centered() == QtWidgets.QDialog.DialogCode.Accepted:
        return dialog.text_value
    return None


def select_item(parent=None, title: str = "请选择", items=(), label: str = "", dark_mode: bool = True) -> str | None:
    """
    弹窗让用户从列表里选一项

    Args:
        parent: 父控件
        title: 弹窗标题
        items: 可选项文本
        label: 列表上方的说明
        dark_mode: 是否使用深色主题

    Returns:
        选中的条目文本, 取消时返回 None
    """
    if not items:
        return None
    dialog = SelectionDialog(parent, title, label, items, dark_mode)
    if dialog.exec_centered() == QtWidgets.QDialog.DialogCode.Accepted and dialog.selected:
        return dialog.selected
    return None


def select_items(parent=None, title: str = "请选择", items=(), label: str = "", dark_mode: bool = True, bulk_label: str = "") -> tuple[list[int], bool]:
    """
    弹窗让用户从列表里勾选若干项

    Args:
        parent: 父控件
        title: 弹窗标题
        items: 可选项文本
        label: 列表上方的说明
        dark_mode: 是否使用深色主题
        bulk_label: 大批量操作按钮的文字, 点了会以 bulk 标记返回

    Returns:
        勾选的行号列表与是否点了大批量按钮, 取消时返回空列表与 False
    """
    if not items:
        return [], False
    dialog = MultiSelectionDialog(parent, title, label, items, dark_mode, bulk_label)
    if dialog.exec_centered() != QtWidgets.QDialog.DialogCode.Accepted:
        return [], False
    return dialog.rows, dialog.bulk_clicked
