from src.module.builtin_map import builtin
from src.module.grammar import grammar
from src.module.lib_map import lib
from src.module.method_map import method
from src.module.stdlib_map import stdlib
from src.utils.code_proc.nav.model import Definition, NavIndex, Occurrence
from src.utils.code_proc.nav.query import resolve_definition
from src.utils.syntax_signature import signature_params


# 定义种类的中文名
_KIND_TEXT = { "var": "变量", "func": "函数", "class": "类", "param": "参数", "import": "导入" }

# 关键字里属于类型的那部分, 单独称呼更准确
_TYPE_TARGETS = frozenset({ "int", "float", "str", "bool", "list", "dict", "set", "tuple", "bytes", "object" })

# 定义行原文的最大展示长度, 太长会撑破提示框
_MAX_SOURCE = 100


def _python_meta(name: str) -> tuple[str, tuple[str, ...]] | None:
    """
    在词表里查找中文名对应的 Python 目标与参数

    Args:
        name: 中文函数或方法名

    Returns:
        Python 目标名与参数展示文本; 词表里没有时返回 None
    """
    for mapping in (builtin, stdlib, method, lib):
        value = mapping.get(name) or mapping.get(name + "*")

        # 词表里混着整段库源码, 只保留短的纯 Python 目标名
        if not isinstance(value, str) or len(value) > 60 or "\n" in value:
            continue
        return value, signature_params(value) or ()
    return None


def _where(definition: Definition) -> str:
    """
    描述定义所在的位置

    Args:
        definition: 定义

    Returns:
        行号与所属作用域组成的说明
    """
    text = f"第 {definition.pos.line + 1} 行"
    if definition.scope:
        text += f" · 在 {definition.scope[-1]} 中"
    return text


def _python_tip(name: str) -> str | None:
    """
    组装内置函数或方法的提示

    Args:
        name: 中文名

    Returns:
        提示文本; 词表里没有时返回 None
    """
    meta = _python_meta(name)
    if meta is None:
        return _grammar_tip(name)
    py_name, params = meta
    text = f"内置 {name}\nPython: {py_name}"
    if params:
        text += f"（{'，'.join(params)}）"
    return text


def _grammar_tip(name: str) -> str | None:
    """
    组装关键字与类型的提示

    Args:
        name: 中文名

    Returns:
        提示文本; 不是关键字时返回 None
    """
    value = grammar.get(name)
    if not isinstance(value, str) or not value.isidentifier():
        return None
    label = "类型" if value in _TYPE_TARGETS else "关键字"
    return f"{label} {name}\nPython: {value}"


def hover_text(nav: NavIndex, occ: Occurrence) -> str | None:
    """
    组装鼠标悬停时显示的提示

    Args:
        nav: 导航索引
        occ: 鼠标下的出现

    Returns:
        提示文本; 没有可展示的信息时返回 None
    """

    # 属性成员不参与定义表, 只能查词表
    if occ.kind == "attr":
        return _python_tip(occ.name) or f"成员 {occ.name}\n所属的类无法确定"

    definition = resolve_definition(nav, occ)
    if definition is not None:
        lines = [f"{_KIND_TEXT.get(definition.kind, "符号")} {occ.name}", _where(definition)]
        if 0 <= definition.pos.line < len(nav.lines):
            source = nav.lines[definition.pos.line].strip()
            if source and source != occ.name:
                lines.append(source[:_MAX_SOURCE])
        return "\n".join(lines)

    return _python_tip(occ.name)
