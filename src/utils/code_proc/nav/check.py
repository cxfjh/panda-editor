import builtins
from src.module.builtin_map import builtin
from src.module.keyword_map import keyword
from src.utils.code_proc.nav.model import NavIndex, Occurrence


# Python 自带的名字, 混写 Python 代码时不应被当成未定义引用
_PYTHON_NAMES = frozenset(dir(builtins)) | frozenset({
    "__name__", "__file__", "__doc__", "__package__", "__spec__", "__loader__", "__builtins__",
    "self", "cls",
})

# 内置名带星号, 星号只是语法标记; 关键字里有一类会翻译成值, 比如 父类 翻译成 super
_BUILTIN_NAMES = frozenset(key.rstrip("*") for key in builtin) | frozenset(keyword) | _PYTHON_NAMES


def _visible_in_chain(nav: NavIndex, occ: Occurrence) -> bool:
    """
    判断名字在引用处的作用域链上是否已有定义

    Args:
        nav: 导航索引
        occ: 待判断的引用

    Returns:
        True 表示链上存在同名定义
    """
    for item in nav.definitions.get(occ.name, ()):
        depth = len(item.scope)
        if depth <= len(occ.scope) and item.scope == occ.scope[:depth]:
            return True
    return False


def undefined_references(nav: NavIndex) -> list[Occurrence]:
    """
    找出作用域链上找不到定义的引用

    Args:
        nav: 导航索引

    Returns:
        未定义引用列表, 按位置排序; 文件存在星号导入时返回空列表
    """
    if nav.star_import:
        return []

    result: list[Occurrence] = []
    for occ in nav.occurrences:
        if occ.is_definition or occ.kind == "attr":
            continue
        if occ.name in _BUILTIN_NAMES:
            continue
        if _visible_in_chain(nav, occ):
            continue
        result.append(occ)
    result.sort(key=lambda one: (one.pos.line, one.pos.col))
    return result
