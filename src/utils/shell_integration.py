import ctypes
import os
import sys
import winreg
from src.utils.config_defaults import ROOT_DIR
from src.utils.exceptions import safe_log


# 文件关联使用的 ProgID 与扩展名
_PROG_ID = "PandaEditor.CnFile"
_EXTENSION = ".cn"

# 注册表路径统一放在 HKCU 下, 不需要管理员权限
_CLASSES_ROOT = r"Software\Classes"
_DIRECTORY_KEY = r"Directory\shell\PandaEditor"
_BACKGROUND_KEY = r"Directory\Background\shell\PandaEditor"
_FILE_MENU_KEY = r"SystemFileAssociations\.cn\shell\PandaEditor"
_BACKUP_KEY = r"Software\PandaEditor\ShellBackup"

# 注册内容版本号, 每次调整菜单或图标时加一, 让资源管理器刷新一次图标缓存
_REGISTRATION_VERSION = 3

# 系统记录 .cn 默认打开方式的位置, 只读不写
_USER_CHOICE_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.cn\UserChoice"

# 通知资源管理器刷新关联的常量
_SHCNE_ASSOCCHANGED = 0x08000000
_SHCNF_IDLIST = 0


def _extension_key() -> str:
    """取 .cn 扩展名的注册表路径"""
    return _CLASSES_ROOT + "\\" + _EXTENSION


def _prog_key() -> str:
    """取本程序文件类型的注册表路径"""
    return _CLASSES_ROOT + "\\" + _PROG_ID


def _directory_key() -> str:
    """取文件夹右键菜单的注册表路径"""
    return _CLASSES_ROOT + "\\" + _DIRECTORY_KEY


def _file_menu_key() -> str:
    """取 .cn 文件右键菜单的注册表路径"""
    return _CLASSES_ROOT + "\\" + _FILE_MENU_KEY


def _background_key() -> str:
    """取文件夹空白处右键菜单的注册表路径"""
    return _CLASSES_ROOT + "\\" + _BACKGROUND_KEY


def _is_compiled() -> bool:
    """
    判断当前是否运行在打包产物里

    Returns:
        True 表示打包模式, False 表示直接跑源码
    """
    main_module = sys.modules.get("__main__")
    return getattr(sys, "frozen", False) or hasattr(main_module, "__compiled__")


def _launch_argv() -> list[str]:
    """
    取注册表命令行里本程序自己的启动参数

    Returns:
        打包模式为 exe 路径, 源码模式为解释器加 main.py; 找不到入口时返回空列表
    """
    if _is_compiled():
        return [os.path.abspath(sys.argv[0])]
    main_script = os.path.join(ROOT_DIR, "main.py")
    if not os.path.isfile(main_script):
        return []

    # 源码模式优先用 pythonw.exe, 避免双击时闪出一个黑色控制台窗口
    exe_path = os.path.abspath(sys.executable)
    pythonw_path = os.path.join(os.path.dirname(exe_path), "pythonw.exe")
    if os.path.isfile(pythonw_path):
        exe_path = pythonw_path
    return [exe_path, main_script]


def _command_line(argv: list[str], target: str = "%1") -> str:
    """
    拼出资源管理器调用本程序的命令行

    Args:
        argv: 本程序自己的启动参数
        target: 路径占位符, 文件夹空白处用 %V

    Returns:
        带引号的命令行, 占位符由系统替换成选中的文件或目录
    """
    prefix = " ".join(f'"{part}"' for part in argv)
    return prefix + f' "{target}"'


def _icon_value(argv: list[str]) -> str:
    """
    取注册表图标值

    Args:
        argv: 本程序自己的启动参数

    Returns:
        形如 "路径",0 的图标值, 打包版直接用 exe 图标, 源码版优先用 logo.ico
    """
    if _is_compiled():
        return f'"{argv[0]}",0'

    icon_path = os.path.join(ROOT_DIR, "src", "static", "logo.ico")
    source = icon_path if os.path.isfile(icon_path) else argv[0]
    return f'"{source}",0'


def _write_value(key_path: str, name: str, value: str) -> None:
    """
    写入注册表字符串值, 键不存在时自动创建

    Args:
        key_path: 相对 HKCU 的键路径
        name: 值名称, 空字符串表示默认值
        value: 字符串内容
    """
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)


def _read_value(key_path: str, name: str) -> str:
    """
    读取注册表字符串值

    Args:
        key_path: 相对 HKCU 的键路径
        name: 值名称, 空字符串表示默认值

    Returns:
        值内容, 键或值不存在时返回空字符串
    """
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            value, _kind = winreg.QueryValueEx(key, name)
            return str(value)
    except OSError:
        return ""


def _has_value(key_path: str, name: str) -> bool:
    """
    判断注册表值是否存在

    Args:
        key_path: 相对 HKCU 的键路径
        name: 值名称, 空字符串表示默认值

    Returns:
        True 表示键和值都存在
    """
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            winreg.QueryValueEx(key, name)
        return True
    except OSError:
        return False


def _delete_value(key_path: str, name: str) -> None:
    """
    删除注册表字符串值, 不存在时忽略

    Args:
        key_path: 相对 HKCU 的键路径
        name: 值名称, 空字符串表示默认值
    """
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, name)
    except OSError as e:
        safe_log(f"删除注册表值失败: {key_path}\\{name}: {e}", "debug")


def _delete_key_tree(key_path: str) -> None:
    """
    递归删除注册表键及其子键

    Args:
        key_path: 相对 HKCU 的键路径
    """
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            names = []
            index = 0
            while True:
                try:
                    names.append(winreg.EnumKey(key, index))
                except OSError:
                    break
                index += 1
    except FileNotFoundError:
        return
    except OSError as e:
        safe_log(f"枚举注册表键失败: {key_path}: {e}", "debug")
        return

    for name in names:
        _delete_key_tree(key_path + "\\" + name)
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key_path)
    except FileNotFoundError:
        pass
    except OSError as e:
        safe_log(f"删除注册表键失败: {key_path}: {e}", "debug")


def _notify_shell() -> None:
    """通知资源管理器文件关联已变化, 让右键菜单和图标立即生效"""
    try:
        ctypes.windll.shell32.SHChangeNotify(_SHCNE_ASSOCCHANGED, _SHCNF_IDLIST, None, None)
    except (AttributeError, OSError) as e:
        safe_log(f"通知资源管理器刷新文件关联失败: {e}", "debug")


def _backup_extension() -> None:
    """覆盖 .cn 关联前先记住原来的打开方式, 卸载时好还回去"""
    current = _read_value(_extension_key(), "")
    if not current or current == _PROG_ID:
        return
    if _read_value(_BACKUP_KEY, "cn_default"):
        return
    _write_value(_BACKUP_KEY, "cn_default", current)


def _is_registered(file_command: str, background_command: str, icon: str) -> bool:
    """
    判断注册表是否已经是最新状态

    Args:
        file_command: 打开文件和文件夹的命令行
        background_command: 文件夹空白处右键的命令行
        icon: 图标值

    Returns:
        True 表示所有需要的值都已就位, 不需要重复写入
    """
    if not _has_value(_extension_key() + r"\OpenWithProgids", _PROG_ID):
        return False
    if _read_value(_BACKUP_KEY, "version") != str(_REGISTRATION_VERSION):
        return False
    expected = [
        (_extension_key(), "", _PROG_ID),
        (_prog_key(), "", "PandaEditor CnLang 源文件"),
        (_prog_key() + r"\DefaultIcon", "", icon),
        (_prog_key() + r"\shell\open\command", "", file_command),
        (_directory_key(), "", "用 PandaEditor 打开"),
        (_directory_key(), "Icon", icon),
        (_directory_key() + r"\command", "", file_command),
        (_file_menu_key(), "", "用 PandaEditor 打开"),
        (_file_menu_key(), "Icon", icon),
        (_file_menu_key() + r"\command", "", file_command),
        (_background_key(), "", "用 PandaEditor 打开"),
        (_background_key(), "Icon", icon),
        (_background_key() + r"\command", "", background_command),
    ]
    return all(_read_value(path, name) == value for path, name, value in expected)


def register_shell_integration() -> bool:
    """
    注册 .cn 文件关联和文件夹右键菜单, 重复调用会自动更新路径

    Returns:
        True 表示已写入并校验通过, 写入失败时返回 False
    """
    argv = _launch_argv()
    if not argv:
        safe_log("找不到 main.py, 无法注册文件关联", "warning")
        return False

    file_command = _command_line(argv)
    background_command = _command_line(argv, "%V")
    icon = _icon_value(argv)
    mode = "打包模式" if _is_compiled() else "源码模式"

    # 已经是目标状态时直接返回, 避免每次启动都写注册表并刷新资源管理器
    if _is_registered(file_command, background_command, icon):
        safe_log("文件关联已是最新, 跳过写入", "debug")
        return True

    original = _read_value(_extension_key(), "")
    previous_icon = _read_value(_prog_key() + r"\DefaultIcon", "")
    previous_version = _read_value(_BACKUP_KEY, "version")
    safe_log(f"开始注册文件关联, {mode}, 原 .cn 打开方式 {original or '未设置'}, 命令 {file_command}", "info")

    try:
        # 覆盖 .cn 之前先备份原来的打开方式
        _backup_extension()
        _write_value(_extension_key(), "", _PROG_ID)

        # 系统已有 UserChoice 时, 至少把本程序加进右键「打开方式」列表
        _write_value(_extension_key() + r"\OpenWithProgids", _PROG_ID, "")
        _write_value(_prog_key(), "", "PandaEditor CnLang 源文件")
        _write_value(_prog_key() + r"\DefaultIcon", "", icon)
        _write_value(_prog_key() + r"\shell\open\command", "", file_command)

        # 右键文件夹本身可以打开项目目录
        _delete_key_tree(_directory_key() + r"\Icon")  # 清理旧版本误写成的图标子键
        _write_value(_directory_key(), "", "用 PandaEditor 打开")
        _write_value(_directory_key(), "Icon", icon)
        _write_value(_directory_key() + r"\command", "", file_command)

        # 在文件夹空白处右键也能打开当前目录, %V 是当前目录
        _delete_key_tree(_background_key() + r"\Icon")
        _write_value(_background_key(), "", "用 PandaEditor 打开")
        _write_value(_background_key(), "Icon", icon)
        _write_value(_background_key() + r"\command", "", background_command)

        # .cn 文件的右键菜单里也提供入口, 不受系统默认打开方式影响
        _delete_key_tree(_file_menu_key() + r"\Icon")
        _write_value(_file_menu_key(), "", "用 PandaEditor 打开")
        _write_value(_file_menu_key(), "Icon", icon)
        _write_value(_file_menu_key() + r"\command", "", file_command)
    except OSError as e:
        safe_log(f"注册文件关联失败: {e}", "warning")
        return False

    # 只有 .cn 默认打开方式第一次被改成我们时才通知资源管理器
    if original != _PROG_ID or previous_icon != icon or previous_version != str(_REGISTRATION_VERSION):
        _notify_shell()
    _write_value(_BACKUP_KEY, "version", str(_REGISTRATION_VERSION))

    registered = _read_value(_extension_key(), "")
    actual_command = _read_value(_prog_key() + r"\shell\open\command", "")
    actual_file_menu = _read_value(_file_menu_key(), "")
    actual_background = _read_value(_background_key(), "")
    actual_icon = _read_value(_directory_key(), "Icon")
    safe_log(f"注册结果: .cn={registered}, 文件菜单={actual_file_menu}, 空白处菜单={actual_background}, 图标={actual_icon}, 命令={actual_command}", "info")
    if registered != _PROG_ID or actual_command != file_command or actual_icon != icon:
        safe_log("文件关联写入后校验失败: 读回值与预期不一致", "error")
        return False

    # UserChoice 的优先级高于 Classes, 已经存在时双击可能仍用旧程序
    user_choice = _read_value(_USER_CHOICE_KEY, "ProgId")
    if user_choice and user_choice != _PROG_ID:
        safe_log(f"系统里 .cn 的 UserChoice 指向 {user_choice}, 双击不会直接生效; 已加入右键「打开方式」列表, 需要手动选择一次并勾选始终", "warning")
    return True


def unregister_shell_integration() -> bool:
    """
    清理 .cn 文件关联与文件夹右键菜单, 供卸载前自动调用

    Returns:
        True 表示已执行清理, 非 Windows 或清理失败时返回 False
    """
    safe_log("开始清理 .cn 文件关联与文件夹右键菜单", "info")

    # 只在关联仍然指向本程序时恢复, 用户后来手动改成别的程序就保持原样
    if _read_value(_extension_key(), "") == _PROG_ID:
        previous = _read_value(_BACKUP_KEY, "cn_default")
        if previous:
            _write_value(_extension_key(), "", previous)
        else:
            _delete_value(_extension_key(), "")
    _delete_key_tree(_prog_key())
    _delete_key_tree(_directory_key())
    _delete_key_tree(_file_menu_key())
    _delete_key_tree(_background_key())
    _delete_key_tree(_BACKUP_KEY)
    _delete_value(_extension_key() + r"\OpenWithProgids", _PROG_ID)

    # UserChoice 受系统保护无法直接删除, 这里只提示用户
    if _read_value(_USER_CHOICE_KEY, "ProgId") == _PROG_ID:
        safe_log("系统默认打开方式仍记录着本程序, 卸载后需要在系统设置里重新选择", "warning")

    _notify_shell()
    safe_log("已清理 .cn 文件关联与文件夹右键菜单", "info")
    return True
