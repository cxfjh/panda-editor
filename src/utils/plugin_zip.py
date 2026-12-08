import json
import os
import shutil
import zipfile
from src.utils.exceptions import safe_log
from src.utils.plugin_common import MANIFEST_NAME, plugins_root


def zip_plugin_info(zip_path: str) -> dict:
    """
    只读压缩包里的插件清单, 不落盘

    Args:
        zip_path: 插件压缩包路径

    Returns:
        含 id 与 name 的字典, 读不到时返回空字典
    """
    try:
        with zipfile.ZipFile(zip_path) as archive:
            name = next((item for item in archive.namelist() if os.path.basename(item) == MANIFEST_NAME), "")
            if not name:
                return { }
            data = json.loads(archive.read(name).decode("utf-8"))
    except (OSError, zipfile.BadZipFile, json.JSONDecodeError, UnicodeDecodeError) as e:
        safe_log(f"读取插件压缩包失败: {e}")
        return { }
    if not isinstance(data, dict):
        return { }
    plugin_id = str(data.get("id") or "").strip()
    return { "id": plugin_id, "name": str(data.get("name") or plugin_id).strip() }


def zip_plugin_id(zip_path: str) -> str:
    """
    只读压缩包里的插件标识, 不落盘

    Args:
        zip_path: 插件压缩包路径

    Returns:
        清单里的 id, 读不到时返回空字符串
    """
    return str(zip_plugin_info(zip_path).get("id", ""))


def import_zip(zip_path: str) -> str:
    """
    从压缩包导入插件

    Args:
        zip_path: 插件压缩包路径

    Returns:
        导入的插件标识

    Raises:
        ValueError: 压缩包结构不合法时抛出
    """
    root = plugins_root()
    if not root:
        raise ValueError("未配置程序根目录")

    with zipfile.ZipFile(zip_path) as archive:
        names = [name for name in archive.namelist() if not name.endswith("/")]
        manifests = [name for name in names if os.path.basename(name) == MANIFEST_NAME]
        manifest_name = manifests[0] if manifests else ""
        if not manifest_name:
            raise ValueError("压缩包里没有 plugin.json")

        # 一个包里塞多个插件时, 以前只装第一个, 用户以为装的是别的那个, 这里直接说清
        prefixes = sorted({ name[: -len(MANIFEST_NAME)] for name in manifests })
        if len(prefixes) > 1:
            shows = "、".join(prefix or "根目录" for prefix in prefixes)
            raise ValueError(f'压缩包里有多份 plugin.json（{shows}）, 一次只能导入一个插件, 请分别打包')

        # 允许整包套一层目录, 以清单所在目录为插件根
        prefix = manifest_name[: -len(MANIFEST_NAME)]
        manifest = json.loads(archive.read(manifest_name).decode("utf-8"))
        plugin_id = str(manifest.get("id") or "").strip()
        if not plugin_id.isidentifier():
            raise ValueError("plugin.json 里的 id 不合法")

        target = os.path.join(root, plugin_id)

        # 同名插件直接覆盖, 避免旧版本遗留的文件混在新版本里
        if os.path.isdir(target):
            shutil.rmtree(target)
        os.makedirs(target, exist_ok=True)
        for name in names:
            if not name.startswith(prefix):
                continue
            relative = name[len(prefix):]

            # 跳过带 .. 的路径, 防止压缩包把文件写到插件目录之外
            if not relative or ".." in relative:
                continue
            destination = os.path.join(target, relative.replace("/", os.sep))
            os.makedirs(os.path.dirname(destination), exist_ok=True)
            with archive.open(name) as source, open(destination, "wb") as handle:
                shutil.copyfileobj(source, handle)  # type: ignore

    safe_log(f"插件 {plugin_id} 已导入到 {target}")
    return plugin_id


def remove_plugin(plugin_id: str) -> None:
    """
    把已加载的插件目录移入回收站

    Args:
        plugin_id: 插件标识

    Raises:
        ValueError: 插件不存在时抛出
        OSError: 移入回收站失败时抛出
    """
    from src.utils.plugin_loader import loaded_plugins
    from src.utils.recycle_bin import move_to_recycle_bin

    target = next((item["path"] for item in loaded_plugins() if item["id"] == plugin_id), "")
    if not target or not os.path.isdir(target):
        raise ValueError(f"插件不存在: {plugin_id}")
    if not move_to_recycle_bin(target):
        raise OSError(f"无法删除插件目录: {target}")
    safe_log(f"插件 {plugin_id} 已移入回收站: {target}")


def zip_plugin_directory(source_dir: str, zip_path: str, plugin_id: str, skip_dirs: tuple[str, ...] = ("__pycache__", "dist")) -> None:
    """
    把任意插件目录打包成可导入的压缩包

    Args:
        source_dir: 插件项目目录
        zip_path: 目标压缩包路径
        plugin_id: 压缩包内的顶层目录名
        skip_dirs: 不参与打包的子目录名
    """
    if not os.path.isdir(source_dir):
        raise ValueError(f"插件目录不存在: {source_dir}")

    parent = os.path.dirname(os.path.abspath(zip_path))
    os.makedirs(parent, exist_ok=True)

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for base, dirs, files in os.walk(source_dir):
            # 原地裁剪 dirs, 后续遍历才不会进入字节码缓存和构建产物目录
            dirs[:] = [name for name in dirs if name not in skip_dirs]
            for name in files:
                if name.endswith((".pyc", ".pyo")):
                    continue
                full = os.path.join(base, name)

                # 压缩包可能就生成在插件目录里, 遍历到时跳过自身
                if os.path.abspath(full) == os.path.abspath(zip_path):
                    continue
                relative = os.path.relpath(full, source_dir)
                archive.write(full, os.path.join(plugin_id, relative).replace(os.sep, "/"))
    safe_log(f"插件 {plugin_id} 已打包到 {zip_path}")


def export_zip(plugin_id: str, zip_path: str) -> None:
    """
    把已安装的插件目录打包成可分享的压缩包

    Args:
        plugin_id: 插件标识
        zip_path: 目标压缩包路径
    """
    root = plugins_root()
    plugin_dir = os.path.join(root or "", plugin_id)
    if not os.path.isdir(plugin_dir):
        raise ValueError(f"插件目录不存在: {plugin_dir}")
    zip_plugin_directory(plugin_dir, zip_path, plugin_id, skip_dirs=("__pycache__",))
