import os
import shutil
import sys
from typing import Any
from platformdirs import user_config_dir
from src.utils.exceptions import safe_log


def is_compiled() -> bool:
    """
    判断当前是否运行在打包产物里

    Returns:
        True 表示 PyInstaller 冻结或 Nuitka 编译, False 表示直接跑源码
    """
    main_module = sys.modules.get("__main__")
    return getattr(sys, "frozen", False) or hasattr(main_module, "__compiled__")


def _resolve_root_dir() -> str:
    """
    解析程序根目录, 编译模式取可执行文件所在目录

    Returns:
        程序根目录的绝对路径
    """
    if is_compiled():
        return os.path.abspath(os.path.dirname(sys.argv[0]))
    return os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def _resolve_config_dir() -> str:
    """
    解析用户配置目录, 使用平台标准的用户配置位置

    Returns:
        用户配置目录的绝对路径
    """
    return user_config_dir("PandaEditor", appauthor=False, roaming=True)


def _legacy_appdata_dir() -> str:
    """
    旧手写版本的配置目录, 用于迁移

    Returns:
        旧配置目录的绝对路径
    """
    appdata = os.environ.get("APPDATA")
    if appdata:
        return os.path.join(appdata, "PandaEditor")
    return os.path.join(os.path.expanduser("~"), ".panda-editor")


# 程序根目录
ROOT_DIR: str = _resolve_root_dir()

# 用户配置目录 %APPDATA% 与旧版安装目录配置
CONFIG_DIR: str = _resolve_config_dir()
LEGACY_CONFIG_DIR: str = os.path.join(ROOT_DIR, "src", "config")

# 配置文件名列表
_CONFIG_FILES = ("AppConfig.json", "FileConfig.json", "SessionConfig.json", "PersonalConfig.json")


def _default_python_path() -> str:
    """
    内置解释器的默认路径

    Returns:
        编译模式为可执行文件同级的 python.exe, 脚本模式为 Environment 下的 python.exe
    """
    folder = "" if is_compiled() else "Environment"
    return os.path.join(ROOT_DIR, folder, "python.exe")


def _migrate_legacy_config() -> None:
    """一次性迁移, 旧版安装目录与旧配置路径的配置迁移到新的用户配置目录"""
    if os.path.isdir(CONFIG_DIR):
        return

    # 旧 AppData 目录里的配置一般比安装目录里的新, 优先采用
    sources = [_legacy_appdata_dir(), LEGACY_CONFIG_DIR]
    for source_dir in sources:
        if not os.path.isdir(source_dir):
            continue
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            copied = False
            for file_name in _CONFIG_FILES:
                legacy_file = os.path.join(source_dir, file_name)
                if os.path.isfile(legacy_file):
                    shutil.copy2(legacy_file, os.path.join(CONFIG_DIR, file_name))
                    copied = True
            if copied:
                safe_log(f"已从 {source_dir} 迁移配置到 {CONFIG_DIR}")
                return
        except Exception as e:
            safe_log(f"迁移旧配置失败: {e}")


# 默认应用配置
DEFAULT_APP_CONFIG: dict[str, Any] = {
    "root_dir": ROOT_DIR,
    "python_path": _default_python_path(),
    "icon_path": os.path.join(ROOT_DIR, "src", "static", "logo.ico"),
    "first_run": True,
    "disabled_plugins": [],
}

# 默认工程目录名与入口文件名
DEFAULT_PROJECT_DIR = "demo"
DEFAULT_ENTRY_NAME = "main.cn"

# 默认文件配置
DEFAULT_FILE_CONFIG: dict[str, Any] = { "source_code_path": "", "code_name": "", "file_ext": ".cn" }

# 默认会话配置
DEFAULT_SESSION_CONFIG: dict[str, Any] = { "last_tabs": [], "last_active_tab": 0 }

# 默认个性化配置
DEFAULT_PERSONAL_CONFIG: dict[str, Any] = {
    "fontSize": 16,
    "fontFamily": "Comic Sans MS",
    "darkMode": True,
    "highlightSyntax": True,
    "syntaxTheme": "default",
    "windowTop": False,
    "pipMirror": "taobao",
    "hideWindow": False,
    "adminPrivilege": False,
    "compileIconPath": "",
    "useDefaultCompileIcon": True,
    "singleFileMode": True,
    "addDataPaths": [],
    "independentRun": False,
    "compressSource": True,
    "blocklyPanel": True,
}

# 文件名到默认值的映射, 配置文件损坏时按此回退
_DEFAULT_CONFIGS: dict[str, dict[str, Any]] = {
    "AppConfig.json": DEFAULT_APP_CONFIG,
    "FileConfig.json": DEFAULT_FILE_CONFIG,
    "SessionConfig.json": DEFAULT_SESSION_CONFIG,
    "PersonalConfig.json": DEFAULT_PERSONAL_CONFIG,
}
