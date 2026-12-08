import ast
from src.utils.cn_tokens import TOKEN_IDENT, TOKEN_OP, tokenize_file
from src.utils.code_proc.ast_index import AstIndex, SourcePos, source_line


# 导入语句里的引导词与别名标记
_IMPORT_LEAD = frozenset({ "引入", "import", "来自", "from" })
_IMPORT_ALIAS = frozenset({ "简称", "as" })


def import_spans(index: AstIndex, node: ast.AST) -> tuple[list[tuple[str, SourcePos]], bool]:
    """
    从导入语句的原文里切出真正绑定的名字

    引入 甲 简称 乙 -> 乙
    引入 甲 -> 甲
    来自 甲 引入 乙, 丙 -> 乙 与 丙

    Args:
        index: AstIndex 实例
        node: 导入节点

    Returns:
        名字与位置组成的列表, 以及语句里是否存在星号导入
    """
    first = max(0, node.lineno - 1)  # type: ignore
    last = max(first, node.end_lineno - 1)  # type: ignore
    text = "\n".join(source_line(index, line) for line in range(first, last + 1))
    isinstance(node, ast.ImportFrom)

    spans: list[tuple[str, SourcePos]] = []
    pending: list[tuple[str, int]] = []
    star = False
    offset = 0
    after_lead = False

    for kind, piece in tokenize_file(text):
        if kind == TOKEN_OP and piece in (",", "，"):
            _close_segment(pending, spans, text, first)
            pending = []
        elif kind == TOKEN_OP and piece == "*":
            star = True
        elif kind == TOKEN_IDENT and piece in _IMPORT_LEAD:
            after_lead = True
            pending = []
        elif kind == TOKEN_IDENT and after_lead:
            pending.append((piece, offset))

        # token 依次拼接就是原文, 长度可以直接累加成偏移
        offset += len(piece)

    _close_segment(pending, spans, text, first)
    return spans, star


def _close_segment(idents: list[tuple[str, int]], spans: list[tuple[str, SourcePos]], text: str, first: int) -> None:
    """
    结算一段导入里的绑定名

    Args:
        idents: 该段内的标识符与原文偏移
        spans: 收集结果的列表, 直接追加
        text: 语句覆盖的原文
        first: 语句起始行号
    """
    if not idents:
        return

    name, offset = idents[0]

    # 有别名时取别名标记后面的名字, 否则取段内第一个标识符
    for position, (word, _) in enumerate(idents):
        if word in _IMPORT_ALIAS and position + 1 < len(idents):
            name, offset = idents[position + 1]
            break

    spans.append((name, _offset_pos(text, first, offset)))


def _offset_pos(text: str, first: int, offset: int) -> SourcePos:
    """
    把语句内偏移换算成原文行列

    Args:
        text: 语句覆盖的原文
        first: 语句起始行号
        offset: 相对语句开头的偏移

    Returns:
        SourcePos 实例
    """
    line_index = text.count("\n", 0, offset)
    line_start = text.rfind("\n", 0, offset) + 1
    return SourcePos(first + line_index, offset - line_start)
