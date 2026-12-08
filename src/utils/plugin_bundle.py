import ast
import json
import os
import shutil
from src.utils.exceptions import safe_log
from src.utils.plugin_prefix import prefix_blocks, prefix_entry_source, prefix_local_module_source


# 打包时忽略的目录与文件后缀
_IGNORED_DIRS = { "__pycache__", "dist" }
_IGNORED_SUFFIXES = (".pyc", ".pyo")


def _module_name(relative_path: str) -> tuple[str, bool]:
    """
    把项目内的 Python 文件路径转成模块名

    Args:
        relative_path: 相对于插件项目根目录的路径

    Returns:
        模块名与是否为包

    Raises:
        ValueError: 路径中含有非法模块名时抛出
    """

    # 去掉 .py 后缀, 目录包的模块名要去掉末尾的 __init__
    parts = relative_path[:-3].split(os.sep)
    is_package = parts[-1] == "__init__"
    if is_package:
        parts = parts[:-1]

    # 目录名必须能作为 Python 标识符, 否则无法作为模块导入
    if not parts or not all(part.isidentifier() for part in parts):
        raise ValueError(f"模块名不合法: {relative_path}")
    return ".".join(parts), is_package


def collect_local_modules(project_dir: str, entry_path: str) -> tuple[dict[str, str], set[str], int]:
    """
    收集插件项目下除入口文件外的所有本地 Python 模块

    Args:
        project_dir: 插件项目根目录
        entry_path: 入口文件路径, 不参与嵌入

    Returns:
        模块名到源码的映射, 包模块名集合, 实际文件数量

    Raises:
        ValueError: 模块名不合法时抛出
        OSError: 读取模块失败时抛出
    """
    sources: dict[str, str] = { }
    packages: set[str] = set()
    seen: set[str] = set()
    entry_abs = os.path.abspath(entry_path)

    for base, dirs, files in os.walk(project_dir):
        # 跳过缓存、构建产物和隐藏目录
        dirs[:] = [name for name in dirs if name not in _IGNORED_DIRS and (not name.startswith("."))]
        for name in files:
            if not name.endswith(".py"):
                continue
            full = os.path.join(base, name)

            # 入口文件由调用方单独处理, 不把自己再嵌一遍
            if os.path.abspath(full) == entry_abs:
                continue

            relative = os.path.relpath(full, project_dir)
            module_name, is_package = _module_name(relative)

            # 同名模块只能有一个来源, 包和同名 .py 不能同时存在
            if module_name in seen:
                raise ValueError(f"模块名重复: {module_name}")
            seen.add(module_name)

            # 没有 __init__.py 的目录也按空包处理, 兼容命名空间包
            parts = module_name.split(".")
            for index in range(1, len(parts)):
                parent = ".".join(parts[:index])
                packages.add(parent)
                sources.setdefault(parent, "")

            with open(full, encoding="utf-8") as handle:
                sources[module_name] = handle.read()

            # 有 __init__.py 的目录标记成包, 导入时要带上包的搜索路径
            if is_package:
                packages.add(module_name)

    return sources, packages, len(seen)


def _validate_sources(sources: dict[str, str]) -> None:
    """
    在打包前检查每个本地模块的语法

    Args:
        sources: 模块名到源码的映射

    Raises:
        ValueError: 任一模块存在语法错误时抛出
    """
    for module_name, source in sources.items():
        # 空包没有代码, 不需要做语法检查
        if not source.strip():
            continue
        try:
            ast.parse(source)
        except SyntaxError as e:
            raise ValueError(f'本地模块 {module_name} 第 {e.lineno} 行语法错误：{e.msg}') from e


def build_embedded_main(main_source: str, sources: dict[str, str], packages: set[str], plugin_id: str) -> str:
    """
    把本地模块源码嵌入 main.py, 并安装一个内存 import 查找器

    Args:
        main_source: 原始 main.py 源码
        sources: 模块名到源码的映射
        packages: 包模块名集合
        plugin_id: 插件标识, 用于生成唯一的安装函数名

    Returns:
        合并后的 main.py 源码
    """

    # 没有本地模块时只保留入口本身, 不需要安装内存查找器
    if not sources:
        return main_source

    # 生成一段自包含的引导代码: 模块源码作为字符串带进去, 运行时按需执行
    install_name = f"_panda_install_embedded_{plugin_id}"
    lines = [
        f"def {install_name}(main_name):",
        "    import importlib.abc",
        "    import importlib.util",
        "    import inspect",
        "    import sys",
        "",
        f"    sources = {sources!r}",
        f"    packages = {tuple(sorted(packages))!r}",
        "",
        "    # 重新加载插件时清掉上一版嵌入模块, 避免命中旧缓存",
        "    for _name, _module in list(sys.modules.items()):",
        f'        if getattr(_module, "__panda_plugin_id__", None) == {plugin_id!r}:',
        "            sys.modules.pop(_name, None)",
        "",
        "    # 查找器只处理带前缀的本地模块, 其余 import 继续走正常流程",
        "    class _PandaEmbeddedFinder(importlib.abc.MetaPathFinder, importlib.abc.Loader):",
        f"        _panda_plugin_id = {plugin_id!r}",
        "",
        "        def find_spec(self, fullname, path=None, target=None):",
        "            if fullname not in sources:",
        "                return None",
        "            return importlib.util.spec_from_loader(fullname, self, is_package=fullname in packages)",
        "",
        "        def create_module(self, spec):",
        "            return None",
        "",
        "        def exec_module(self, module):",
        f"            module.__panda_plugin_id__ = {plugin_id!r}",
        '            module.__file__ = "<embedded:" + module.__name__ + ">"',
        '            exec(compile(sources[module.__name__], module.__file__, "exec"), module.__dict__)',
        "            # 把模块里定义的函数归到入口模块, 自动推导时才会被当成插件函数",
        "            for _value in list(module.__dict__.values()):",
        '                if inspect.isfunction(_value) and getattr(_value, "__module__", None) == module.__name__:',
        "                    _value.__module__ = main_name",
        "",
        "    # 先摘掉同一插件的旧查找器, 再挂新的, 避免删除的模块还能被旧版本导入",
        f'    sys.meta_path[:] = [_f for _f in sys.meta_path if getattr(_f, "_panda_plugin_id", None) != {plugin_id!r}]',
        "    sys.meta_path.insert(0, _PandaEmbeddedFinder())",
        "",
        f"{install_name}(__name__)",
        f"del {install_name}",
        "",
        "",
    ]
    return "\n".join(lines) + main_source


def _copy_assets(project_dir: str, stage_dir: str) -> None:
    """
    把插件项目的非 Python 文件复制到构建目录

    Args:
        project_dir: 插件项目根目录
        stage_dir: 构建输出目录
    """
    for base, dirs, files in os.walk(project_dir):
        dirs[:] = [name for name in dirs if name not in _IGNORED_DIRS and (not name.startswith("."))]
        for name in files:
            # Python 文件已经合并或改写, 这里只复制清单和资源
            if name.endswith(".py") or name.endswith(_IGNORED_SUFFIXES):
                continue
            full = os.path.join(base, name)
            relative = os.path.relpath(full, project_dir)
            destination = os.path.join(stage_dir, relative)
            os.makedirs(os.path.dirname(destination), exist_ok=True)
            shutil.copy2(full, destination)


def stage_plugin_project(project_dir: str, stage_dir: str, main_source: str, plugin_id: str, entry_path: str, blocks: list | None = None) -> int:
    """
    生成加前缀并合并本地模块的单文件入口

    Args:
        project_dir: 插件项目根目录
        stage_dir: 构建输出目录
        main_source: 原始入口文件源码
        plugin_id: 插件标识
        entry_path: 入口文件路径
        blocks: 需要重写前缀的积木定义, None 表示不写 blocks.json

    Returns:
        合并进入口文件的本地模块数量

    Raises:
        ValueError: 本地模块语法错误、名字遮蔽或合并结果不合法时抛出
    """
    sources, packages, module_count = collect_local_modules(project_dir, entry_path)

    # 先检查原始源码, 语法错误时能直接给出模块名和行号
    _validate_sources(sources)
    local_modules = set(sources)

    # 入口函数与常量加前缀, 本地模块改到插件 id 命名空间
    prefixed_main = prefix_entry_source(main_source, plugin_id, local_modules, packages)
    if sources:
        prefixed_sources = { f'{plugin_id}.{name}': prefix_local_module_source(source, plugin_id, local_modules, packages) for name, source in sources.items() }

        # 合成一个空前缀包, 让插件 id 下的导入成立
        prefixed_sources[plugin_id] = ""
        prefixed_packages = { plugin_id } | { f"{plugin_id}.{name}" for name in packages }
    else:
        # 没有本地模块时不需要合成根包和查找器
        prefixed_sources = { }
        prefixed_packages = set()

    merged = build_embedded_main(prefixed_main, prefixed_sources, prefixed_packages, plugin_id)
    try:
        # 合并后的入口也要过一遍 AST, 防止前缀改写引入语法问题
        ast.parse(merged)
    except SyntaxError as e:
        raise ValueError(f"合并后的入口文件第 {e.lineno} 行语法错误：{e.msg}") from e

    # 入口可能不在项目根目录, 按原始相对路径写回构建目录
    entry_relative = os.path.relpath(entry_path, project_dir)
    if entry_relative == ".." or entry_relative.startswith(".." + os.sep):
        raise ValueError("入口文件不在插件项目目录内")

    # 每次编译都清空旧构建目录, 避免残留上一版模块
    if os.path.isdir(stage_dir):
        shutil.rmtree(stage_dir)
    os.makedirs(stage_dir, exist_ok=True)
    _copy_assets(project_dir, stage_dir)

    # 有 blocks.json 时把 op/func/label 一起换成前缀版本
    if blocks is not None:
        with open(os.path.join(stage_dir, "blocks.json"), "w", encoding="utf-8") as handle:
            json.dump(prefix_blocks(blocks, plugin_id), handle, ensure_ascii=False, indent=4)

    entry_target = os.path.join(stage_dir, entry_relative)
    os.makedirs(os.path.dirname(entry_target), exist_ok=True)
    with open(entry_target, "w", encoding="utf-8") as handle:
        handle.write(merged)

    safe_log(f"插件 {plugin_id} 已合并 {module_count} 个本地模块并给入口名字加前缀")
    return module_count
