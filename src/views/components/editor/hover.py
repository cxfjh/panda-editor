from PySide6 import QtCore
from src.utils.code_proc.nav import hover_text, occurrence_at
from src.views.components.editor.refs import EditorRefs


# 鼠标停稳多久后显示提示, 单位毫秒
_DELAY_MS = 700

# 提示框与鼠标之间的距离, 避免遮挡当前行
_TIP_PADDING = 2


class HoverMixin(EditorRefs):
    """悬停提示相关方法, 由编辑器混入使用"""

    def _setup_hover(self):
        """
        初始化悬停计时器

        Args:
            self: 类实例自身
        """
        self._hover_pos = -1
        self._hover_active = False
        self._hover_timer = QtCore.QTimer(self)
        self._hover_timer.setSingleShot(True)
        self._hover_timer.setInterval(_DELAY_MS)
        self._hover_timer.timeout.connect(self._show_hover)
        self.setMouseTracking(True)

    def mouseMoveEvent(self, event):
        """
        鼠标移动时重置悬停计时

        Args:
            self: 类实例自身
            event: 鼠标事件
        """
        super().mouseMoveEvent(event)

        # 非 .cn 文件没有中文语法索引, 不做悬停也不起计时器
        if not self._cn_file:
            return

        # 按住按键拖动选区时不弹提示
        if event.buttons() != QtCore.Qt.MouseButton.NoButton:
            self._hide_hover()
            return

        position = event.position()
        pos = self.positionFromPointClose(int(position.x()), int(position.y() + _TIP_PADDING))
        if pos == self._hover_pos:
            return
        self._hide_hover()
        self._hover_pos = pos  # type: ignore
        if pos >= 0:
            self._hover_timer.start()

    def mousePressEvent(self, event):
        """
        点击时收起提示

        Args:
            self: 类实例自身
            event: 鼠标事件
        """
        self._hide_hover()
        super().mousePressEvent(event)

    def wheelEvent(self, event):
        """
        滚动时收起提示, 否则提示会停在错误的行上

        Args:
            self: 类实例自身
            event: 滚轮事件
        """
        self._hide_hover()
        super().wheelEvent(event)

    def _hide_hover(self):
        """
        停止计时并收起已经显示的提示

        Args:
            self: 类实例自身
        """
        self._hover_timer.stop()
        if self._hover_active:
            self.callTipCancel()
            self._hover_active = False

    def _show_hover(self):
        """
        在鼠标位置显示符号说明

        Args:
            self: 类实例自身
        """
        if self._hover_pos < 0 or not self._cn_file:
            return
        nav = self.nav_index
        if nav is None:
            return

        line = self.lineFromPosition(self._hover_pos)
        col = self.column_of_position(self._hover_pos)
        occ = occurrence_at(nav, line, col)
        if occ is None:
            return

        text = hover_text(nav, occ)
        if not text:
            return
        self.callTipShow(self._hover_pos, text)
        self._hover_active = True
