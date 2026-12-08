import os
from src.utils.exceptions import safe_log
from src.utils.plugin_common import MANIFEST_NAME, _read_json, plugins_root
from src.utils.plugin_scan import _unregister_previous, load_plugin


# 加载结果缓存, 界面就绪后从这里取积木定义
_block_payload: dict = { "categories": [] }
_loaded: list = []


def load_all() -> list:
    """
    扫描并加载全部插件, 单个插件失败不影响其他插件

    Returns:
        每个插件的加载结果列表
    """
    global _block_payload, _loaded
    _block_payload = { "categories": [] }
    _loaded = []
    _unregister_previous()

    root = plugins_root()
    if not root or not os.path.isdir(root):
        _reset_translate_cache()
        return _loaded

    seen_ids: set = set()
    used_names: set = set()
    disabled = set(disabled_plugin_ids())

    for name in sorted(os.listdir(root)):
        plugin_dir = os.path.join(root, name)  # type: ignore
        if not os.path.isdir(plugin_dir):
            continue
        manifest_path = os.path.join(plugin_dir, MANIFEST_NAME)
        if not os.path.isfile(manifest_path):
            continue

        # 被用户禁用的插件整段跳过, 既不出现在面板, 也不注册语法
        manifest = _read_json(manifest_path)
        plugin_id = str(manifest.get("id") or name).strip()
        if plugin_id in disabled:
            continue
        try:
            info, metas = load_plugin(plugin_dir, seen_ids)
        except Exception as e:
            # 一个插件的清单写得离谱不能让其余插件一起消失
            safe_log(f"插件 {name} 加载失败: {e}")
            info = { "id": name, "name": name, "version": "0", "path": plugin_dir, "ok": False, "reason": f'加载时出错: {e}', "blocks": 0 }
            metas = []
        _loaded.append(info)
        if not info["ok"] or not metas:
            continue

        # 显示名重复时补上 id, 否则两套积木都挂在同名分类下, 后一套在面板上看不到
        category_name = f"扩展·{info['name']}"
        if category_name in used_names:
            category_name = f"{category_name} · {info['id']}"
        used_names.add(category_name)
        category = { "kind": "category", "name": category_name, "colour": metas[0]["colour"], "contents": [{ "kind": "block", "type": meta["type"] } for meta in metas] }
        _block_payload["categories"].append({ "category": category, "metas": metas })

    _reset_translate_cache()
    safe_log(f"插件加载完成, 成功 {sum((1 for item in _loaded if item["ok"]))} 个, 共 {len(_loaded)} 个")
    return _loaded


def _reset_translate_cache() -> None:
    """丢弃转译与导航缓存, 让带插件调用的代码重新分析一次"""
    try:
        from src.utils.code_proc.nav import cache as nav_cache
        from src.utils.code_proc.translate import reset_cache

        reset_cache()

        # 导航索引里存着按旧语法算出来的位置, 插件换了语法就得重来
        nav_cache.clear()
    except Exception as e:
        safe_log(f"清理转译缓存失败: {e}")


def disabled_plugin_ids() -> list[str]:
    """
    取被禁用的插件标识

    Returns:
        插件标识列表, 未配置时为空列表
    """
    from src.utils.config_service import get_config_service

    value = get_config_service().get_app_config("disabled_plugins")
    return [str(item) for item in value] if isinstance(value, list) else []


def set_disabled_plugin_ids(ids: list[str]) -> None:
    """
    记录被禁用的插件标识

    Args:
        ids: 插件标识列表
    """
    from src.utils.config_service import get_config_service

    get_config_service().update_app_config("disabled_plugins", sorted(set(ids)))


def installed_plugins() -> list[dict]:
    """
    列出插件目录里已安装的插件, 含被禁用的

    Returns:
        每项含 id name path enabled 的列表
    """
    root = plugins_root()
    if not root or not os.path.isdir(root):
        return []
    disabled = set(disabled_plugin_ids())
    result = []
    for name in sorted(os.listdir(root)):
        plugin_dir = os.path.join(root, name)  # type: ignore
        manifest_path = os.path.join(plugin_dir, MANIFEST_NAME)
        if not os.path.isfile(manifest_path):
            continue
        manifest = _read_json(manifest_path)
        plugin_id = str(manifest.get("id") or name).strip()
        result.append({ "id": plugin_id, "name": str(manifest.get("name") or plugin_id), "path": plugin_dir, "enabled": plugin_id not in disabled })
    return result


def block_payload() -> dict:
    """
    取界面注册积木需要的载荷

    Returns:
        分类与积木元数据, 界面据此注册 Blockly 积木并重建工具箱
    """
    return _block_payload


def loaded_plugins() -> list:
    """
    取上次加载结果

    Returns:
        插件信息列表
    """
    return _loaded
