from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton


class WindowDragMixin:
    """让宿主控件支持按住左键拖动窗口, 需与 QWidget 子类一起使用"""

    _drag_pos = None  # 按下时记录的全局偏移

    def _window_drag_press(self, event) -> bool:
        """
        处理按下事件, 记录拖拽起点

        Args:
            event: 鼠标事件

        Returns:
            True 表示已进入拖拽状态
        """
        if event.button() != Qt.MouseButton.LeftButton:
            return False

        # 点击在按钮上时不拖拽, 交给按钮自身处理
        child = self.childAt(event.pos())  # type: ignore
        if child and isinstance(child, QPushButton):
            return False
        self._drag_pos = event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()  # type: ignore
        event.accept()
        return True

    def _window_drag_move(self, event) -> None:
        """
        处理移动事件, 窗口跟随鼠标

        Args:
            event: 鼠标事件
        """
        if self._drag_pos is None or event.buttons() != Qt.MouseButton.LeftButton:
            return
        window = self.window()  # type: ignore

        # 最大化状态下拖拽先还原窗口再移动
        if window.isMaximized():
            window.showNormal()
            self._drag_pos = event.globalPosition().toPoint() - window.frameGeometry().topLeft()
        window.move(event.globalPosition().toPoint() - self._drag_pos)
        event.accept()

    def _window_drag_release(self, event) -> None:
        """
        处理释放事件, 清除拖拽状态

        Args:
            event: 鼠标事件
        """
        self._drag_pos = None
        event.accept()
