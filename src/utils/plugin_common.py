import inspect
import json
import os
from src.utils.exceptions import safe_log


# 插件清单与积木清单的固定文件名
MANIFEST_NAME = "plugin.json"
BLOCKS_NAME = "blocks.json"

# 当前程序支持的插件接口版本, 清单里对不上就不加载
API_VERSION = 1

# 没有在清单里指定颜色时用的默认积木色
DEFAULT_COLOUR = 200

# docstring 首行里的形状标记, 用于覆盖按 return 推导出的结果
SHAPE_MARKS = { "[方块]": "statement", "[椭圆]": "output" }

# 不进入积木参数槽的形参类型, 可变参数没法固定成槽位
SKIP_PARAM_KINDS = (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)


def plugins_root() -> str:
    """
    取插件根目录, 与现有扩展库共用 File 目录

    Returns:
        插件根目录路径, 未配置程序根目录时返回空字符串
    """
    from src.utils.config_service import get_config_service

    root = get_config_service().get_app_config("root_dir") or ""
    if not root:
        return ""
    return os.path.join(root, "File")


def _as_int(value, default: int) -> int:
    """
    宽松地把清单里的值转成整数

    Args:
        value: 清单里的原始值, 可能是 1, 1.0, "1", "1.0"
        default: 无法转换时的回退值

    Returns:
        整数, 转换失败时返回回退值
    """
    try:
        return int(value)
    except (TypeError, ValueError):
        # 整数转换失败时再尝试按浮点数转换, 兼容 1.0 这类写法
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return default


def _as_bool(value, default: bool) -> bool:
    """
    宽松地把清单里的值转成布尔

    Args:
        value: 清单里的原始值, 可能是 true/false 或 "true"/"false"
        default: 无法判断时的回退值

    Returns:
        布尔值, 无法判断时返回回退值
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("true", "1", "yes", "on"):
            return True
        if text in ("false", "0", "no", "off"):
            return False
    return default


def _read_json(path: str) -> dict:
    """
    读取 JSON 文件

    Args:
        path: 文件路径

    Returns:
        解析结果, 读取或解析失败时返回空字典
    """
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else { }
    except (OSError, json.JSONDecodeError) as e:
        safe_log(f"读取插件文件 {path} 失败: {e}")
        return { }


def _read_blocks(path: str) -> list:
    """
    读取积木清单

    Args:
        path: blocks.json 路径

    Returns:
        积木定义列表, 失败时返回空列表
    """
    if not os.path.isfile(path):
        return []
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError) as e:
        safe_log(f"读取积木清单 {path} 失败: {e}")
        return []
    return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []
