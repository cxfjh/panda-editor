import ast
from itertools import pairwise
from typing import TYPE_CHECKING
from src.utils.code_proc.ast_index import AstIndex, SourcePos, node_pos, source_line
from src.utils.code_proc.issues import CodeIssue


if TYPE_CHECKING:
    from src.utils.code_proc.nav.model import NavIndex

# 语句之后的东西一定跑不到, 只认这四种
_TERMINAL = (ast.Return, ast.Raise, ast.Break, ast.Continue)

# 带 body 的控制结构, 空块检查只针对这些
_BLOCK = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try, ast.ExceptHandler)

# 各类问题的说明文案
_KIND_TEXT = { "unused": "{name} 定义了但没被用到", "redef": "{name} 重复定义, 前面的会被覆盖", "unreachable": "这行代码执行不到, 上面的语句已经跳出了", "empty": "这一块还是空的, 只有占位" }


def _span_to_eol(index: AstIndex, pos: SourcePos) -> int:
    """
    取从指定位置到行尾可见内容的长度

    Args:
        index: AstIndex 实例
        pos: 起始位置

    Returns:
        字符长度, 至少为 1 以便画出标记
    """
    text = source_line(index, pos.line)
    return max(1, len(text.rstrip()) - pos.col)


def _unused_names(nav: "NavIndex") -> list[CodeIssue]:
    """
    找出只写不读的变量

    Args:
        nav: 导航索引

    Returns:
        未使用变量的列表
    """

    # 这里不细分作用域, 只看整份文件里有没有读过这个名字
    read_names: set[str] = set()
    for occ in nav.occurrences:
        if occ.is_definition or occ.kind != "name":
            continue
        read_names.add(occ.name)

    # 类体里赋的值是给"实例.属性"用的, 文件内不一定读得到, 报了全是误伤
    class_names = { one.name for one in nav.scopes if one.kind == "class" }

    found: list[CodeIssue] = []
    for name, defs in nav.definitions.items():
        # 下划线开头的名字是"故意不用"的约定
        if name.startswith("_"):
            continue
        if name in read_names:
            continue
        for one in defs:
            if one.kind != "var":
                continue
            if one.scope and one.scope[-1] in class_names:
                continue
            found.append(CodeIssue(one.pos.line, one.pos.col, one.length, "unused", name))
    return found


def _redefined(nav: "NavIndex") -> list[CodeIssue]:
    """
    找出同一作用域里被重复定义的函数或类

    变量的重复赋值是正常写法, 不在此列

    Args:
        nav: 导航索引

    Returns:
        重复定义的位置, 取被覆盖的那一个
    """
    found: list[CodeIssue] = []
    for defs in nav.definitions.values():
        seen: set[tuple[str, ...]] = set()
        for one in defs:
            if one.kind not in ("func", "class"):
                continue
            if one.scope in seen:
                found.append(CodeIssue(one.pos.line, one.pos.col, one.length, "redef", one.name))
                continue
            seen.add(one.scope)
    return found


def _is_empty_block(body: list[ast.stmt]) -> bool:
    """
    判断一个语句块是不是只有占位

    Args:
        body: 语句列表

    Returns:
        True 表示块里只有一个 pass 或一个省略号
    """
    if len(body) != 1:
        return False
    only = body[0]
    if isinstance(only, ast.Pass):
        return True
    return isinstance(only, ast.Expr) and isinstance(only.value, ast.Constant) and (only.value.value is Ellipsis)


def _walk_statements(root: ast.AST):
    """
    只沿语句层级向下走, 不进入表达式内部

    Args:
        root: 语法树根节点

    Returns:
        生成器, 逐次产出每一个语句块节点
    """
    stack = [root]

    # 用显式栈只收集语句节点, 避免 ast.walk 进入表达式内部
    while stack:
        current = stack.pop()
        yield current
        for field in ("body", "orelse", "finalbody", "handlers", "cases"):
            children = getattr(current, field, None)
            if not isinstance(children, list):
                continue
            stack.extend(item for item in children if isinstance(item, (ast.stmt, ast.ExceptHandler, ast.match_case)))


def _scan_structure(index: AstIndex) -> list[CodeIssue]:
    """
    走一遍语句树, 同时找不可达代码与空代码块

    Args:
        index: AstIndex 实例

    Returns:
        这两类问题的列表
    """
    found: list[CodeIssue] = []
    for node in _walk_statements(index.tree):
        # 不可达: 终断语句后面还有同级的语句
        for field in ("body", "orelse", "finalbody"):
            stmts = getattr(node, field, None)
            if not isinstance(stmts, list) or len(stmts) < 2:
                continue
            for current, following in pairwise(stmts):
                if not isinstance(current, _TERMINAL):
                    continue
                pos = node_pos(index, following)
                found.append(CodeIssue(pos.line, pos.col, _span_to_eol(index, pos), "unreachable"))
                break

        # 空块: 函数的占位是正常的骨架, 不报; 否则分支也可能只剩占位
        if not isinstance(node, _BLOCK):
            continue
        for field in ("body", "orelse"):
            body = getattr(node, field, None)
            if not isinstance(body, list) or not body:
                continue
            if not isinstance(body[0], ast.stmt) or not _is_empty_block(body):
                continue
            pos = node_pos(index, body[0])
            found.append(CodeIssue(pos.line, pos.col, _span_to_eol(index, pos), "empty"))
    return found


def check_quality(index: AstIndex, nav: "NavIndex") -> list[CodeIssue]:
    """
    检查语法正确前提下仍可改进的写法

    Args:
        index: AstIndex 实例
        nav: 同一份文本的导航索引

    Returns:
        按行列排序的问题列表, 同一行同一列只保留一条
    """
    found = _unused_names(nav) + _redefined(nav) + _scan_structure(index)
    if not found:
        return []

    found.sort(key=lambda one: (one.line, one.col, one.kind))  # type: ignore

    # 同一位置可能命中多类问题, 只保留排序后的第一条
    unique: list[CodeIssue] = []
    seen: set[tuple[int, int]] = set()
    for one in found:
        key = (one.line, one.col)
        if key in seen:
            continue
        seen.add(key)
        unique.append(one)
    return unique


def issue_message(issue: CodeIssue) -> str:
    """
    把一处问题转成可读的说明

    Args:
        issue: 问题本身

    Returns:
        中文说明
    """
    template = _KIND_TEXT.get(issue.kind, "这里可以改得更清楚")
    return template.format(name=issue.name)
