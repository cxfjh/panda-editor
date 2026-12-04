import ast
from dataclasses import dataclass, field
from src.module.builtin_map import builtin
from src.module.keyword_map import keyword
from src.utils.code_proc.ast_index import AstIndex, SourcePos, node_pos


# 内置函数与关键字的英文名, 这些不算"未定义"
_BUILTIN_ENGLISH = set(builtin.values()) | set(keyword.values()) | {
    "print", "input", "len", "range", "int", "float", "str", "list", "dict", "set",
    "tuple", "bool", "sum", "max", "min", "abs", "round", "pow", "divmod",
    "enumerate", "zip", "sorted", "reversed", "map", "filter", "iter", "next",
    "all", "any", "type", "isinstance", "hash", "open", "exec", "chr", "ord",
    "Exception", "ValueError", "TypeError", "NameError", "IndexError", "KeyError",
    "ZeroDivisionError", "FileNotFoundError", "RuntimeError", "StopIteration",
    "AttributeError", "AssertionError", "NotImplementedError", "RecursionError",
    "TimeoutError", "KeyboardInterrupt", "self", "super", "True", "False", "None",
    "math", "random", "os", "pathlib", "time", "datetime", "turtle",
}


@dataclass
class Symbol:
    """一个符号的定义信息"""
    name: str
    pos: SourcePos
    kind: str


@dataclass
class Reference:
    """一处符号引用"""
    name: str
    pos: SourcePos


@dataclass
class SymbolTable:
    """文档符号表"""
    symbols: dict[str, Symbol] = field(default_factory=dict)
    references: list[Reference] = field(default_factory=list)
    undefined: list[Reference] = field(default_factory=list)
    unused: list[Symbol] = field(default_factory=list)

    def definition_of(self, name: str) -> Symbol | None:
        """
        查符号定义

        Args:
            self: 类实例自身
            name: 符号名

        Returns:
            对应的定义, 没有时返回 None
        """
        return self.symbols.get(name)


def analyze(index: AstIndex) -> SymbolTable:
    """
    扫描 AST 建立符号表

    Args:
        index: AstIndex 实例

    Returns:
        SymbolTable, 含定义, 引用, 未定义与未使用
    """
    table = SymbolTable()
    used: set[str] = set()

    for node in ast.walk(index.tree):
        # 赋值 / 注解赋值 / 增量赋值的目标
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                _record_targets(index, table, target)

        # 函数 / 类 / 导入 / 形参
        elif isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
            table.symbols[node.name] = Symbol(node.name, node_pos(index, node), "func")
            for arg in node.args.args:
                table.symbols[arg.arg] = Symbol(arg.arg, node_pos(index, arg), "param")
        elif isinstance(node, ast.ClassDef):
            table.symbols[node.name] = Symbol(node.name, node_pos(index, node), "class")
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                name = alias.asname or alias.name.split(".")[0]
                table.symbols[name] = Symbol(name, node_pos(index, node), "import")
        elif isinstance(node, (ast.For, ast.AsyncFor)) or isinstance(node, ast.comprehension):
            _record_targets(index, table, node.target)
        elif isinstance(node, ast.withitem):
            if node.optional_vars:
                _record_targets(index, table, node.optional_vars)
        elif isinstance(node, ast.excepthandler):
            if node.name:  # type: ignore
                table.symbols[node.name] = Symbol(node.name, node_pos(index, node), "param")  # type: ignore

        # 引用: Load 上下文的 Name
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            table.references.append(Reference(node.id, node_pos(index, node)))
            used.add(node.id)

    # 未定义: 引用了但没定义, 且不是内置
    for ref in table.references:
        if ref.name not in table.symbols and ref.name not in _BUILTIN_ENGLISH:
            table.undefined.append(ref)

    # 未使用: 定义了但没被 Load 引用, 导入名与内置名不计入
    for name, sym in table.symbols.items():
        if sym.kind in ("import",):
            continue
        if name not in used and name not in _BUILTIN_ENGLISH:
            table.unused.append(sym)

    return table


def _record_targets(index: AstIndex, table: SymbolTable, node: ast.AST) -> None:
    """
    记录赋值目标里的符号定义

    Args:
        index: AstIndex 实例
        table: 符号表
        node: 赋值目标节点
    """
    if isinstance(node, ast.Name):
        table.symbols[node.id] = Symbol(node.id, node_pos(index, node), "var")
    elif isinstance(node, (ast.Tuple, ast.List)):
        for elt in node.elts:
            _record_targets(index, table, elt)
    elif isinstance(node, ast.Starred):
        _record_targets(index, table, node.value)
