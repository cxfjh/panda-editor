import ctypes
import os


def _pick_angle_backend() -> str:
    """
    按可用性探测 ANGLE 渲染后端, 返回最合适的一个

    Returns:
        ANGLE 后端名, 探测失败时返回空字符串表示不干预
    """
    try:
        available: list[str] = []
        for dll_name, backend in (("d3d11.dll", "d3d11"), ("d3d10warp.dll", "warp"), ("d3d12.dll", "d3d11on12")):
            try:
                ctypes.WinDLL(dll_name)
                available.append(backend)
            except OSError:
                continue
        if available:
            return available[0]
    except Exception as e:
        print(f"ANGLE 后端探测失败: {e}")
    return ""


os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")

_angle_backend = _pick_angle_backend()
if _angle_backend:
    os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", f"--use-angle={_angle_backend}")

import json
import socket
import sys
from collections.abc import Callable
from datetime import datetime
from functools import partial
from PySide6.QtCore import QTimer, QUrl, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox


# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.utils import plugin_loader
from src.utils.config_service import get_config_service
from src.utils.dependency_install import abort_install
from src.utils.dependency_setup import run_first_launch_setup
from src.utils.exceptions import install_global_exception_handler, safe_log
from src.utils.log_service import install_thread_exception_hook, setup_file_logging
from src.utils.shell_integration import register_shell_integration
from src.utils.tray_notice import ensure_tray_icon, show_tray_message
from src.views.main_win import MainWindowUI


# 设置高 DPI 缩放因子四舍五入策略为向下取整
QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.Floor)

# 远程通知的地址
NOTICE_URL = "https://cxfjh.cn/notice/panda_editor/notice.json"


def _handle_notice_reply(reply, timer, on_notice: Callable[[str], None]) -> None:
    """
    处理通知请求的响应, 校验通过后把正文交给回调

    Args:
        reply: 网络响应对象
        timer: 超时定时器, 收到响应后停掉
        on_notice: 通知正文回调
    """
    timer.stop()
    try:
        if reply.error() != QNetworkReply.NoError:  # type: ignore
            safe_log(f"检查通知失败: {reply.errorString()}", "debug")
            return

        data = json.loads(reply.readAll().data().decode("utf-8"))  # type: ignore
        if not data.get("enable", False):
            return

        end_time_str = data.get("endTime", "")
        if end_time_str:
            try:
                if datetime.now() >= datetime.strptime(end_time_str, "%Y-%m-%d %H:%M:%S"):
                    return
            except ValueError as e:
                safe_log(f"通知日期格式非法: {e}", "debug")

        content = data.get("content", "")
        if content:
            on_notice(content)
    except Exception as e:
        safe_log(f"解析通知异常: {e}", "debug")
    finally:
        reply.deleteLater()


def request_notice(app, on_notice: Callable[[str], None]) -> None:
    """
    请求远程通知, 校验通过后把正文交给回调

    Args:
        app: Qt 应用实例, 同时作为网络请求与超时定时器的父对象
        on_notice: 通知正文回调, 由调用方决定如何展示
    """
    nam = QNetworkAccessManager(app)
    req = QNetworkRequest(QUrl(NOTICE_URL))
    req.setRawHeader(b"User-Agent", b"PandaEditor/0.1.0")

    reply: QNetworkReply = nam.get(req)

    # 5 秒超时定时器
    timer = QTimer(app)
    timer.setSingleShot(True)
    timer.timeout.connect(reply.abort)
    timer.start(5000)

    reply.finished.connect(partial(_handle_notice_reply, reply, timer, on_notice))


def check_network(timeout: int = 2) -> bool:
    """
    探测本机是否能连上外网

    Args:
        timeout: 连接超时时间, 单位秒

    Returns:
        True 表示有网络, False 表示无网络
    """
    try:
        socket.create_connection(("223.5.5.5", 53), timeout=timeout)
        return True
    except OSError:
        return False


def start_editor(app) -> None:
    """
    创建并显示主窗口

    Args:
        app: Qt 应用实例, 远程通知请求挂在它名下
    """
    main_window = QMainWindow()

    # 安装全局异常处理器
    install_global_exception_handler(main_window)

    # 处理命令行参数
    if len(sys.argv) > 1:
        main_window.setProperty("launch_path", sys.argv[1])

    # 初始化主窗口 UI
    MainWindowUI().setup_ui(main_window)
    main_window.show()

    # 请求远程通知, 有内容就弹托盘提示
    request_notice(app, show_tray_message)  # type: ignore


def main():
    """初始化配置并启动主窗口"""
    try:
        get_config_service().init_config()
        safe_log("配置初始化完成", "debug")
    except Exception as e:
        app_tmp = QApplication(sys.argv)
        QMessageBox.critical(None, "启动失败", f"配置文件初始化失败：\n{e}")
        app_tmp.exec()
        sys.exit(1)

    # 插件放在程序目录的 File 下, 加载失败只记日志, 不阻断启动
    try:
        plugin_loader.load_all()
    except Exception as e:
        safe_log(f"插件加载失败: {e}")

    # 日志初始化
    log_path = setup_file_logging()
    install_thread_exception_hook()
    if log_path:
        safe_log(f"应用启动, 日志文件 {log_path}", "info")

    # 注册 .cn 文件关联与文件夹右键菜单, 放在日志初始化之后, 出问题能查到记录
    register_shell_integration()

    # 创建应用实例
    app = QApplication(sys.argv)

    # 关闭程序时结束还在跑的 pip, 避免留下孤儿进程继续占用网络和解释器
    app.aboutToQuit.connect(abort_install)

    # 托盘图标初始化
    ensure_tray_icon(app)

    # 首次启动先把依赖装齐再进编辑器
    setup_worker = run_first_launch_setup(app, None, check_network)
    if setup_worker is None:
        start_editor(app)
    else:
        setup_worker.completed.connect(lambda: start_editor(app))

    # 运行应用主循环
    exit_code = app.exec()
    safe_log(f"应用退出, 退出码 {exit_code}", "info")

    # 依赖还在装时给线程一点时间收尾
    if setup_worker is not None and setup_worker.isRunning():
        setup_worker.wait(3000)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
