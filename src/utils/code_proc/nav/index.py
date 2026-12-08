import ast

from src.module.grammar import grammar
from src.utils.code_proc.ast_index import AstIndex, SourcePos, build_ast_index, name_pos, node_pos, source_line, tail_name_pos
from src.utils.code_proc.nav import cache
from src.utils.code_proc.nav.imports import import_spans
from src.utils.code_proc.nav.model import Definition, NavIndex, Occurrence, OutlineEntry, ScopeRange
from src.utils.code_proc.quality import check_quality


# 定义语句上的引导词, 从节点起点读名字时要跳过
_LEADING_WORDS = frozenset({ "定义", "类", "异步", "def", "class", "async", "lambda", "匿名" })


def _is_name_char(ch: str) -> bool:
    """
    判断字符是否可作为标识符的一部分

    Args:
        ch: 单个字符

    Returns:
        True 表示可构成标识符
    """
    return ch.isalnum() or ch == "_" or "\u4e00" <= ch <= "\u9fff"


def read_name(index: AstIndex, pos: SourcePos, line_text: str | None = None) -> str:
    """
    从原文指定位置向后读取一个标识符

    Args:
        index: AstIndex 实例
        pos: 起始位置
        line_text: 该行原文, 传入可省一次取行

    Returns:
        读到的标识符; 该位置不是标识符时返回空串
    """
    text = line_text if line_text is not None else source_line(index, pos.line)
    end = pos.col
    while end < len(text) and _is_name_char(text[end]):
        end += 1
    return text[pos.col: end]


class _Walker:
    """带作用域栈的语法树遍历器"""

    def __init__(self, index: AstIndex):
        """
        初始化遍历器

        Args:
            self: 类实例自身
            index: AstIndex 实例
        """
        self._index = index
        self._nav = NavIndex(lines=index.source.split("\n"))
        self._scope: tuple[str, ...] = ()

    def build(self) -> NavIndex:
        """
        遍历整棵语法树

        Args:
            self: 类实例自身

        Returns:
            构建完成的导航索引
        """
        self._visit(self._index.tree)
        return self._nav

    def _visit(self, node: ast.AST) -> None:
        """
        按节点类型分派, 未特殊处理的节点继续下钻

        Args:
            self: 类实例自身
            node: 语法树节点
        """
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            self._visit_function(node)
            return
        if isinstance(node, ast.ClassDef):
            self._visit_class(node)
            return
        if isinstance(node, ast.Lambda):
            self._visit_lambda(node)
            return
        if isinstance(node, ast.Name):
            self._add_name(node)
            return
        if isinstance(node, ast.Attribute):
            self._visit(node.value)
            self._add_attr(node)
            return
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            self._add_import(node)
            return
        if isinstance(node, ast.ExceptHandler):
            self._add_bound_name(node)
            for stmt in node.body:
                self._visit(stmt)
            return
        if isinstance(node, (ast.MatchAs, ast.MatchStar)):
            self._add_bound_name(node)
            return
        for child in ast.iter_child_nodes(node):
            self._visit(child)

    def _visit_function(self, node: ast.AST) -> None:
        """
        处理函数定义, 装饰器与默认值留在外层作用域

        Args:
            self: 类实例自身
            node: 函数定义节点
        """
        # 装饰器与默认参数在定义时求值, 作用域仍属于外层
        for decorator in node.decorator_list:  # type: ignore
            self._visit(decorator)
        for default in list(node.args.defaults) + list(node.args.kw_defaults):  # type: ignore
            if default is not None:
                self._visit(default)

        name, pos = self._definition_name(node, node.name)  # type: ignore
        self._define(name, "func", pos)
        self._nav.entries.append(OutlineEntry(name, "func", pos.line, len(self._scope)))
        self._nav.scopes.append(ScopeRange(name, "func", node.lineno - 1, node.end_lineno - 1, len(self._scope)))  # type: ignore

        saved = self._scope
        self._scope = saved + (name,)
        self._add_params(node.args)  # type: ignore
        for stmt in node.body:  # type: ignore
            self._visit(stmt)
        self._scope = saved

    def _visit_class(self, node: ast.AST) -> None:
        """
        处理类定义

        Args:
            self: 类实例自身
            node: 类定义节点
        """
        # 基类表达式同样在外层作用域求值
        for decorator in node.decorator_list:  # type: ignore
            self._visit(decorator)
        for base in node.bases:  # type: ignore
            self._visit(base)

        name, pos = self._definition_name(node, node.name)  # type: ignore
        self._define(name, "class", pos)
        self._nav.entries.append(OutlineEntry(name, "class", pos.line, len(self._scope)))
        self._nav.scopes.append(ScopeRange(name, "class", node.lineno - 1, node.end_lineno - 1, len(self._scope)))  # type: ignore

        saved = self._scope
        self._scope = saved + (name,)
        for stmt in node.body:  # type: ignore
            self._visit(stmt)
        self._scope = saved

    def _visit_lambda(self, node: ast.AST) -> None:
        """
        处理匿名函数, 形参进入新作用域

        Args:
            self: 类实例自身
            node: 匿名函数节点
        """
        # lambda 没有名字, 作用域统一用匿名标记占位
        saved = self._scope
        self._scope = saved + ("匿名",)
        line = node.lineno - 1  # type: ignore
        self._nav.scopes.append(ScopeRange("匿名", "func", line, node.end_lineno - 1, len(saved)), )  # type: ignore
        self._add_params(node.args)  # type: ignore
        self._visit(node.body)  # type: ignore
        self._scope = saved

    def _add_params(self, args: ast.arguments) -> None:
        """
        记录形参定义

        Args:
            self: 类实例自身
            args: 参数节点
        """
        every = list(args.posonlyargs) + list(args.args) + list(args.kwonlyargs)
        if args.vararg is not None:
            every.append(args.vararg)
        if args.kwarg is not None:
            every.append(args.kwarg)
        for arg in every:
            pos = node_pos(self._index, arg)
            name = read_name(self._index, pos) or arg.arg
            self._define(name, "param", pos)

    def _add_name(self, node: ast.Name) -> None:
        """
        记录标识符的定义或引用

        Args:
            self: 类实例自身
            node: 标识符节点
        """
        pos = node_pos(self._index, node)
        name = read_name(self._index, pos) or node.id
        if isinstance(node.ctx, ast.Load):
            self._occur(name, pos)
        else:
            self._define(name, "var", pos)

    def _add_attr(self, node: ast.Attribute) -> None:
        """
        记录属性访问里的成员名, 成员名不在标识符节点里需要单独取

        Args:
            self: 类实例自身
            node: 属性访问节点
        """
        pos = tail_name_pos(self._index, node, node.attr)
        name = read_name(self._index, pos)
        if name:
            self._occur(name, pos, "attr")

    def _add_import(self, node: ast.AST) -> None:
        """
        记录导入名

        Args:
            self: 类实例自身
            node: 导入节点
        """
        spans, star = import_spans(self._index, node)
        if star:
            self._nav.star_import = True
        if spans:
            for name, pos in spans:
                self._define(name, "import", pos)
            return

        # 原文切分失败时退回语法树, 至少保证导入名有定义
        for alias in node.names:  # type: ignore
            if alias.name == "*":
                continue
            name = alias.asname or alias.name.split(".")[0]
            self._define(name, "import", node_pos(self._index, node))

    def _add_bound_name(self, node: ast.AST) -> None:
        """
        记录 except as 与 match 分支捕获的名字

        Args:
            self: 类实例自身
            node: 异常处理或模式匹配节点
        """
        name = getattr(node, "name", None)
        if not name or not isinstance(name, str):
            return
        line_no = max(0, node.lineno - 1)  # type: ignore
        text = source_line(self._index, line_no)

        # 绑定名写在语句末尾, 取最后一次出现, 免得撞上前面同名的片段
        found = text.rfind(name)
        self._define(name, "var", SourcePos(line_no, max(found, 0)))

    def _definition_name(self, node: ast.AST, expected: str) -> tuple[str, SourcePos]:
        """
        取定义名与它在原文中的位置

        Args:
            self: 类实例自身
            node: 定义节点
            expected: 语法树里的名字

        Returns:
            原文名字与实际位置
        """
        pos = name_pos(self._index, node, expected)
        name = read_name(self._index, pos)

        # 原文位置可能先落在 定义 类 异步 这类引导词上, 读到引导词就退回语法树名字
        if not name or name in _LEADING_WORDS:
            return expected, pos
        return name, pos

    def _define(self, name: str, kind: str, pos: SourcePos) -> None:
        """
        记录一处定义

        Args:
            self: 类实例自身
            name: 名字
            kind: 定义种类
            pos: 位置
        """
        if not name:
            return
        length = len(name)
        self._nav.definitions.setdefault(name, []).append(Definition(name, kind, pos, length, self._scope))
        self._nav.occurrences.append(Occurrence(name, pos, length, self._scope, True, is_write=True))

    def _occur(self, name: str, pos: SourcePos, kind: str = "name") -> None:
        """
        记录一处引用

        Args:
            self: 类实例自身
            name: 名字
            pos: 位置
            kind: 出现种类, name 为标识符, attr 为属性成员
        """
        if not name:
            return
        self._nav.occurrences.append(Occurrence(name, pos, len(name), self._scope, False, kind))


def _strip_injected(source: str) -> str:
    """
    把会注入代码的指令行垫成等长空白, 不让注入代码进语法树

    Args:
        source: 中文代码全文

    Returns:
        处理后的全文, 没有这类指令时原样返回
    """
    lines = source.split("\n")
    changed = False
    for index, line in enumerate(lines):
        text = line.strip()
        if not text.startswith(("@", "$")):
            continue
        key = text.split()[0] if text.split() else text
        value = grammar.get(key)
        if isinstance(value, str) and value and value != key:
            # 用等长空格替换, 后续行号列号才能和原文一一对应
            lines[index] = " " * len(line)
            changed = True
    return "\n".join(lines) if changed else source


def _plugin_entries(source: str) -> list[tuple[str, SourcePos]]:
    """
    收集插件指令行绑定的入口名

    Args:
        source: 中文代码全文

    Returns:
        入口名与它在指令行里的位置; 该行不是已注册的插件指令时跳过
    """
    found: list[tuple[str, SourcePos]] = []
    for line_no, line in enumerate(source.split("\n")):
        text = line.strip()
        if not text.startswith("$"):
            continue
        head = text.split()[0] if text.split() else text
        plugin_id = head[1:]
        if not plugin_id.isidentifier():
            continue
        if not isinstance(grammar.get(head), str):
            continue
        found.append((plugin_id, SourcePos(line_no, line.find(plugin_id))))
    return found


def build_nav_index(source: str) -> NavIndex:
    """
    构建导航索引, 同一段文本重复请求时直接返回上次的结果

    Args:
        source: 中文代码全文

    Returns:
        NavIndex, 含定义表, 出现表与大纲
    """
    cached = cache.get(source)
    if cached is not None:
        return cached

    text = _strip_injected(source)
    index = build_ast_index(text)
    nav = _Walker(index).build()
    nav.mask = index.mask

    # 插件入口名只在指令行出现, 那一行已被垫空, 需要单独补成导入定义
    for name, pos in _plugin_entries(source):
        if name in nav.definitions:
            continue
        nav.definitions[name] = [Definition(name, "import", pos, len(name))]

    if text is not source:
        # 行内容仍以原文为准, 垫空只是为了不让注入代码进语法树
        nav.lines = source.split("\n")

    # 语法树用完即弃, 可改进的写法趁这一遍摘出来, 免得下次重新解析
    nav.issues = check_quality(index, nav)

    cache.put(source, nav)
    return nav
