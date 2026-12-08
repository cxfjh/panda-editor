import ast
import importlib.util
import inspect
import os
import sys
from src.utils.exceptions import safe_log
from src.utils.plugin_common import API_VERSION, BLOCKS_NAME, DEFAULT_COLOUR, MANIFEST_NAME, SHAPE_MARKS, SKIP_PARAM_KINDS, _as_bool, _as_int, _read_blocks, _read_json


# 已注册进转译表的插件标识, 重新加载前要先撤掉
_registered_ids: list = []


def _build_dispatch(plugin_id: str, ops: list) -> str:
    """
    生成插件操作的分发函数

    Args:
        plugin_id: 插件标识, 同时作为中文代码里的入口名
        ops: 操作列表, 每项含 op 与 func

    Returns:
        可直接拼接在插件源码后的分发函数文本
    """
    lines = [
        f"def {plugin_id}_library(操作, *参数):",
        '    """插件操作入口"""',
        "    操作表 = {",
    ]
    for item in ops:
        lines.append(f'        "{item["op"]}": {item["func"]},')
    lines.append("    }")
    lines.append("    函数 = 操作表.get(操作)")
    lines.append("    if 函数 is None:")
    lines.append('        print("插件不支持的操作: " + str(操作))')
    lines.append("        return None")
    lines.append("    return 函数(*参数)")
    return "\n".join(lines) + "\n"


def _load_module(entry_path: str, plugin_id: str):
    """
    按路径加载插件模块, 只用于校验与取函数名

    Args:
        entry_path: 插件入口文件路径
        plugin_id: 插件标识, 用作模块名

    Returns:
        已加载的模块, 失败时返回 None
    """
    module_name = f"panda_plugin_{plugin_id}"
    try:
        spec = importlib.util.spec_from_file_location(module_name, entry_path)
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)

        # 先放进 sys.modules, 插件里用 dataclass 或相对查找模块时才能找到自己
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module
    except Exception as e:
        safe_log(f"插件 {plugin_id} 导入失败: {e}")
        return None


def _doc_tip(func) -> str:
    """
    取函数 docstring 的第一行作为积木提示

    Args:
        func: 插件函数

    Returns:
        第一行文本, 没有 docstring 时返回空字符串
    """
    doc = (getattr(func, "__doc__", "") or "").strip()
    return doc.splitlines()[0].strip() if doc else ""


def _normalize_ops(blocks: list, module) -> list:
    """
    整理积木清单里的操作, 校验对应函数是否存在

    Args:
        blocks: blocks.json 里的积木列表
        module: 已加载的插件模块

    Returns:
        合法操作列表, 每项含 op func label params shape tip colour
    """
    result = []
    seen_ops: set = set()
    for item in blocks:
        op = str(item.get("op") or "").strip()
        if not op:
            continue

        # 分发函数按操作名建表, 同名会互相覆盖, 只保留先出现的
        if op in seen_ops:
            safe_log(f"插件操作重名, 跳过后者: {op}")
            continue
        func = str(item.get("func") or op).strip()
        if not hasattr(module, func):
            safe_log(f"插件缺少函数 {func}, 跳过操作 {op}")
            continue
        seen_ops.add(op)
        params = item.get("params") or []
        if not isinstance(params, list):
            params = []

        # 没写 tip/shape 时, 用函数 docstring 的第一行兜底
        doc_tip = _doc_tip(getattr(module, func))
        doc_shape = ""
        for mark, marked in SHAPE_MARKS.items():
            if mark in doc_tip:
                doc_shape = marked
                doc_tip = doc_tip.replace(mark, "").strip()
                break

        # 形状优先用清单里声明的值, 其次看 docstring 标记, 都没有时按输出积木处理
        declared_shape = str(item.get("shape") or "").strip()
        shape = declared_shape if declared_shape in ("statement", "output") else doc_shape or "output"

        result.append({ "op": op, "func": func, "label": str(item.get("label") or op), "params": [str(param) for param in params], "shape": shape, "tip": str(item.get("tip") or doc_tip or f'{op}: 插件提供的操作'), "colour": _as_int(item.get("colour"), DEFAULT_COLOUR) })
    return result


def _has_value_return(source: str) -> dict:
    """
    统计源码里哪些函数带返回值的 return

    Args:
        source: 插件源码

    Returns:
        函数名到是否有返回值的映射, 解析失败时返回空字典
    """
    mapping = { }
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        safe_log(f"插件源码解析失败, 积木形状按方块处理: {e}")
        return mapping

    # 只看模块顶层的函数定义, 类方法不参与积木推导
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            mapping[node.name] = any((isinstance(child, ast.Return) and child.value is not None for child in ast.walk(node)))
    return mapping


def _derive_ops(module, source: str, colour: int) -> list:
    """
    从插件源码推导积木定义, 让作者只写函数

    Args:
        module: 已加载的插件模块
        source: 插件源码, 用于判断函数是否有返回值
        colour: 积木颜色

    Returns:
        操作列表, 结构与 blocks.json 解析结果一致
    """
    returns = _has_value_return(source)
    result = []
    for name, func in vars(module).items():
        # 跳过私有名和从别处导入的函数, 只把本模块定义的公开函数做成积木
        if name.startswith("_") or not inspect.isfunction(func) or func.__module__ != module.__name__:
            continue
        try:
            params = [param.name for param in inspect.signature(func).parameters.values() if param.kind not in SKIP_PARAM_KINDS]
        except (TypeError, ValueError) as e:
            safe_log(f"读取插件函数 {name} 的参数失败, 按无参数处理: {e}", "debug")
            params = []

        tip = _doc_tip(func)
        shape = "output" if returns.get(name) else "statement"

        # docstring 首行带 [方块] 或 [椭圆] 标记时, 以标记为准
        for mark, marked in SHAPE_MARKS.items():
            if mark in tip:
                shape = marked
                tip = tip.replace(mark, "").strip()
                break

        result.append({ "op": name, "func": name, "label": name, "params": params, "shape": shape, "tip": tip or f'{name}: 插件提供的操作', "colour": colour })
    return result


def _block_meta(plugin_id: str, plugin_name: str, ops: list) -> list:
    """
    生成积木元数据, 结构与内置扩展库保持一致

    Args:
        plugin_id: 插件标识
        plugin_name: 插件显示名
        ops: 已校验的操作列表

    Returns:
        积木元数据列表, 供界面注册积木使用
    """
    metas = []
    for index, item in enumerate(ops):
        metas.append(
            {
                "type": f"cn_op_plugin_{plugin_id}_{index}",
                "label": item["label"],
                "lib": f"扩展·{plugin_name}",
                "kind": "op",
                "entry": f"{plugin_id}$",
                "op": item["op"],
                "decorator": f"${plugin_id}",
                "args": len(item["params"]),
                "slots": len(item["params"]),
                "labels": item["params"],
                "shape": item["shape"],
                "tip": item["tip"],
                "colour": item["colour"],
            },
        )
    return metas


def _register_python(plugin_id: str, source: str) -> None:
    """
    把插件注册进转译映射表, 让中文代码能调用到它

    Args:
        plugin_id: 插件标识
        source: 插件源码与分发函数的拼接结果
    """
    from src.module import builtin_map, lib_map
    from src.module import grammar as grammar_module

    decorator = f"${plugin_id}"
    entry = f"{plugin_id}$"
    dispatch = f"{plugin_id}_library"

    lib_map.lib[decorator] = source
    builtin_map.builtin[entry] = dispatch

    # 转译表里同时登记 @插件名 与 插件名$ 两种写法, 两者都指向插件源码
    grammar_module.grammar[decorator] = source
    grammar_module.grammar[entry] = dispatch
    if plugin_id not in _registered_ids:
        _registered_ids.append(plugin_id)


def _unregister_previous() -> None:
    """
    移除上一轮注册的插件键

    插件被删除或改名后, 残留的键还能转译出调用, 运行时会因为函数不存在而报错
    """
    if not _registered_ids:
        return

    from src.module import builtin_map, lib_map
    from src.module import grammar as grammar_module

    for plugin_id in _registered_ids:
        decorator = f"${plugin_id}"
        entry = f"{plugin_id}$"
        lib_map.lib.pop(decorator, None)
        builtin_map.builtin.pop(entry, None)
        grammar_module.grammar.pop(decorator, None)
        grammar_module.grammar.pop(entry, None)
    _registered_ids.clear()


def load_plugin(plugin_dir: str, seen_ids: set | None = None) -> tuple:
    """
    加载单个插件

    Args:
        plugin_dir: 插件目录
        seen_ids: 已加载的插件标识集合, 用于拦截重复 id

    Returns:
        插件信息与积木元数据组成的元组, 失败时信息里的 ok 为 False
    """
    manifest = _read_json(os.path.join(plugin_dir, MANIFEST_NAME))
    plugin_id = str(manifest.get("id") or os.path.basename(plugin_dir)).strip()
    info = { "id": plugin_id, "name": str(manifest.get("name") or plugin_id), "version": str(manifest.get("version") or "0"), "path": plugin_dir, "ok": False, "reason": "", "blocks": 0 }
    if not manifest:
        info["reason"] = "plugin.json 缺失, 或内容不是合法的 JSON"
        return info, []

    if not plugin_id.isidentifier():
        info["reason"] = "插件标识只能用字母 数字 下划线"
        return info, []

    # id 决定积木类型, 重复会让两套积木撞在一起, 后加载的直接不认
    if seen_ids is not None:
        if plugin_id in seen_ids:
            info["reason"] = "id 与已加载的插件重复"
            return info, []
        seen_ids.add(plugin_id)

    # 接口版本必须严格相等, 旧插件不能套用新协议运行
    if _as_int(manifest.get("api_version"), 0) != API_VERSION:
        info["reason"] = f"接口版本不匹配, 需要 {API_VERSION}"
        return info, []

    entry_name = str(manifest.get("entry") or "main.py")
    entry_path = os.path.join(plugin_dir, entry_name)
    if not os.path.isfile(entry_path):
        info["reason"] = f"缺少入口文件 {entry_name}"
        return info, []

    module = _load_module(entry_path, plugin_id)
    if module is None:
        info["reason"] = "入口文件导入失败, 详见日志"
        return info, []

    try:
        with open(entry_path, encoding="utf-8") as handle:
            source = handle.read()
    except OSError as e:
        safe_log(f"读取插件入口文件失败: {entry_path}: {e}", "warning")
        info["reason"] = f"读取入口文件失败: {e}"
        return info, []

    # use_blocks 为 false 时忽略 blocks.json, 直接按函数签名推导
    use_blocks = _as_bool(manifest.get("use_blocks"), True)
    declared = manifest.get("blocks", BLOCKS_NAME) if use_blocks else ""
    blocks_path = os.path.join(plugin_dir, str(declared)) if str(declared or "").strip() else ""
    if use_blocks and blocks_path and os.path.isfile(blocks_path):
        ops = _normalize_ops(_read_blocks(blocks_path), module)
    else:
        try:
            colour = int(manifest.get("colour", DEFAULT_COLOUR))
        except (TypeError, ValueError) as e:
            safe_log(f"插件 {plugin_id} 的颜色值非法, 使用默认颜色: {e}", "debug")
            colour = DEFAULT_COLOUR
        ops = _derive_ops(module, source, colour)
    if not ops:
        info["reason"] = "没有可用的操作, 函数不能以下划线开头, 且不能只写可变参数"
        return info, []

    _register_python(plugin_id, source + "\n\n" + _build_dispatch(plugin_id, ops))
    info["ok"] = True
    info["blocks"] = len(ops)
    return info, _block_meta(plugin_id, info["name"], ops)  # type: ignore
