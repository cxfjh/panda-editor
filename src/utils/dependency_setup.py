from collections.abc import Callable
from functools import partial
from PySide6 import QtWidgets
from PySide6.QtCore import QThread, QTimer, Qt, Signal
from src.utils.config_defaults import is_compiled
from src.utils.config_service import get_config_service
from src.utils.dependency_install import ensure_runtime_dependencies
from src.utils.dialog_utils import DialogUtils
from src.utils.exceptions import safe_log
from src.utils.tray_notice import show_tray_message


# 进度条走满后停留的时长, 单位毫秒
_CLOSE_DELAY = 250


class DependencyWorker(QThread):
    """在后台线程补齐依赖, 避免阻塞主窗口"""
    progressed = Signal(str, float)  # 当前进度提示与 0 到 1 的进度
    completed = Signal(object)  # True 依赖就绪, False 安装失败, None 没网跳过

    def __init__(self, network_check: Callable[[], bool], parent=None):
        """
        初始化后台任务

        Args:
            network_check: 网络探测函数, 返回 True 表示有网络
            parent: Qt 父对象, 由它接管线程生命周期
        """
        super().__init__(parent)
        self._network_check = network_check

    def run(self) -> None:
        """探测网络并补齐依赖, 结果通过信号交回主线程"""
        if not self._network_check():
            safe_log("当前没有网络, 跳过首次启动的依赖安装", "warning")
            self.completed.emit(None)
            return

        try:
            result = ensure_runtime_dependencies(self.progressed.emit)
            safe_log(f"首次启动依赖检查完成, 结果 {result}", "info")
            self.completed.emit(result)
        except Exception as e:
            safe_log(f"首次启动依赖准备异常: {e}")
            self.completed.emit(False)


def _update_progress(dialog, text: str, ratio: float) -> None:
    """
    把提示文本与进度刷到进度框

    Args:
        dialog: 进度框
        text: pip 或流程给出的一行提示, 过长时截断避免撑宽窗口
        ratio: 0 到 1 的进度, 换算成百分比后给进度条
    """
    label = text.strip()[:60]
    dialog.setLabelText(label)

    # 下载阶段 pip 不汇报具体进度, 改用忙碌条
    if text.startswith(("Downloading", "Using cached")):
        if dialog.maximum() != 0:
            dialog.setRange(0, 0)
        dialog.setLabelText(label + "（下载中，请耐心等待）")
        return

    # 离开下载阶段后恢复百分比进度
    if dialog.maximum() == 0:
        dialog.setRange(0, 100)
    dialog.setValue(int(ratio * 100))


def _close_dialog(dialog) -> None:
    """
    关闭并释放进度框

    Args:
        dialog: 进度框
    """
    dialog.close()
    dialog.deleteLater()


def _finish_setup(dialog, manager, result) -> None:
    """
    关闭进度框并给出结果提示

    Args:
        dialog: 进度框
        manager: 配置服务, 用于写首次启动标记
        result: True 表示依赖就绪, False 表示安装失败, None 表示没网跳过
    """

    # 装完先把进度条走满再停一下, 关得太快会像没跑完
    if result:
        dialog.setValue(100)
        QTimer.singleShot(_CLOSE_DELAY, partial(_close_dialog, dialog))
    else:
        _close_dialog(dialog)

    # 没网时装也装不上, 不写首次标记, 下次联网启动还能自动重试
    if result is None:
        show_tray_message("当前没有网络连接, 首次启动的依赖安装已跳过, 联网后重启会自动补齐")
        return

    # 装不上也写下标记, 免得每次启动都卡在这里, 失败原因已进日志
    manager.update_app_config("first_run", False)
    if not result:
        DialogUtils.show_warning(DialogUtils.parent_widget(), "依赖安装未完成", "部分 Python 库没有装上, 相关功能可能无法使用。\n详情见日志, 也可以稍后在终端里执行 pip install 重试。")


def run_first_launch_setup(app, parent=None, network_check: Callable[[], bool] | None = None) -> DependencyWorker | None:
    """
    首次启动时在后台补齐依赖

    Args:
        app: Qt 应用实例, 作为后台线程的父对象
        parent: 进度框的父窗口, 可以为 None
        network_check: 网络探测函数, 不传时视为有网络

    Returns:
        已启动的后台任务, 脚本模式或不是首次启动时返回 None
    """

    # 脚本模式的依赖由开发者在环境里装好, 不走自动安装也不弹进度框
    if not is_compiled():
        return None

    manager = get_config_service()
    if not manager.get_app_config("first_run"):
        return None

    dialog = QtWidgets.QProgressDialog("正在检查网络, 请稍候", "", 0, 100, parent)
    dialog.setWindowTitle("正在安装环境依赖，请保持网络连接并耐心等待")
    dialog.setCancelButton(None)
    dialog.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, False)
    dialog.setWindowModality(Qt.WindowModality.ApplicationModal)
    dialog.setMinimumWidth(460)
    dialog.setMinimumDuration(0)
    dialog.setAutoClose(False)
    dialog.setAutoReset(False)
    dialog.setValue(0)

    worker = DependencyWorker(network_check or (lambda: True), app)
    worker.progressed.connect(partial(_update_progress, dialog))
    worker.completed.connect(partial(_finish_setup, dialog, manager))

    dialog.show()
    worker.start()
    return worker
