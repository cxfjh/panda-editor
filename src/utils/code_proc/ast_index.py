import ast
from bisect import bisect_right
from dataclasses import dataclass
from src.module.grammar import grammar, symbols
from src.utils.cn_tokens import TOKEN_COMMENT, TOKEN_DIRECTIVE, TOKEN_IDENT, TOKEN_OP, TOKEN_STRING, normalize_quotes, tokenize_file


@dataclass
class SourcePos:
    """原文中的一个字符位置"""
    line: int
    col: int


def _translate_token(token_type: str, text: str) -> str:
    """
    对单个 token 做中文到 Python 的映射, 与 translate.py 保持一致

    Args:
        token_type: token 类型
        text: token 文本

    Returns:
        映射后的文本, 无需映射时原样返回
    """
    if token_type == TOKEN_IDENT:
        return grammar.get(text, text)
    if token_type == TOKEN_OP:
        return symbols.get(text, text)
    if token_type == TOKEN_DIRECTIVE:
        return grammar.get(text, text)
    if token_type == TOKEN_STRING:
        return normalize_quotes(text)
    return text


def _line_starts(text: str) -> list[int]:
    """
    计算每一行首字符在全文中的下标

    Args:
        text: 待切分的文本

    Returns:
        行首下标列表, 下标 i 对应第 i 行
    """
    starts = [0]
    for pos, char in enumerate(text):
        if char == "\n":
            starts.append(pos + 1)
    return starts


@dataclass
class AstIndex:
    """翻译后的 Python 代码与位置映射, 供 AST 分析使用"""
    python: str
    tree: ast.AST
    source: str
    mask: bytearray
    _map: list[int]
    _py_lines: list[str]
    _py_starts: list[int]
    _src_starts: list[int]


def build_ast_index(source: str) -> AstIndex:
    """
    翻译中文代码并解析成 AST, 附带精确的位置映射

    Args:
        source: 中文代码全文

    Returns:
        AstIndex, 含翻译后的 Python, 语法树, 原文与位置映射
    """
    parts: list[str] = []
    mapping: list[int] = []
    src_cursor = 0

    # 顺便记下字符串与注释覆盖的位置, 这些位置不参与格式检查
    mask = bytearray(len(source))

    for token_type, text in tokenize_file(source):
        translated = _translate_token(token_type, text)

        # 这个 token 的原文起止
        src_start = src_cursor
        src_cursor += len(text)

        if token_type in (TOKEN_STRING, TOKEN_COMMENT):
            mask[src_start:src_cursor] = b"\x01" * len(text)

        # 长度相同时逐字符对应, 长度变化时统一落到 token 起点
        for k in range(len(translated)):
            if len(text) == len(translated):
                mapping.append(src_start + k)
            else:
                # 长度不同, 全部映射到 token 起点
                mapping.append(src_start)
        parts.append(translated)

    python = "".join(parts)
    tree = ast.parse(python)

    return AstIndex(python=python, tree=tree, source=source, mask=mask, _map=mapping, _py_lines=python.split("\n"), _py_starts=_line_starts(python), _src_starts=_line_starts(source))


def node_pos(index: AstIndex, node: ast.AST) -> SourcePos:
    """
    取 AST 节点的原文字符位置

    Args:
        index: AstIndex 实例
        node: 语法树节点

    Returns:
        SourcePos, 行号与列号均为 0 起的字符位置
    """
    line_no = max(0, getattr(node, "lineno", 1) - 1)
    if line_no >= len(index._py_lines):  # type: ignore
        return SourcePos(line=0, col=0)

    byte_col = getattr(node, "col_offset", 0)

    # ast 的 col_offset 是 UTF-8 字节数, 先转成翻译后文本里的字符数
    line_text = index._py_lines[line_no]  # type: ignore
    char_col = len(line_text.encode("utf-8")[:byte_col].decode("utf-8", errors="ignore"))

    # 再转成整个文件里的字符下标, 查映射回原文
    py_index = index._py_starts[line_no] + char_col  # type: ignore
    orig_index = index._map[py_index] if py_index < len(index._map) else py_index  # type: ignore

    # 原文字符下标 -> 原文行列, 行起点有序所以二分即可
    orig_line = max(0, bisect_right(index._src_starts, orig_index) - 1)  # type: ignore
    return SourcePos(line=orig_line, col=orig_index - index._src_starts[orig_line])  # type: ignore


def source_line(index: AstIndex, line: int) -> str:
    """
    取原文中指定行的文本

    Args:
        index: AstIndex 实例
        line: 行号, 0 起

    Returns:
        该行文本, 不含换行符; 行号越界时返回空串
    """
    if line < 0 or line >= len(index._src_starts):  # type: ignore
        return ""
    start = index._src_starts[line]  # type: ignore
    end = (index._src_starts[line + 1] - 1 if line + 1 < len(index._src_starts) else len(index.source))  # type: ignore
    return index.source[start:end]


def name_pos(index: AstIndex, node: ast.AST, name: str) -> SourcePos:
    """
    取定义节点的名字位置

    Args:
        index: AstIndex 实例
        node: 定义节点
        name: 定义的名字

    Returns:
        SourcePos, 名字在原文中的起始位置
    """
    base = node_pos(index, node)
    text = source_line(index, base.line)
    found = text.find(name, base.col)
    if found < 0:
        return base
    return SourcePos(line=base.line, col=found)


def tail_name_pos(index: AstIndex, node: ast.AST, name: str) -> SourcePos:
    """
    取节点尾部名字的原文起点

    Args:
        index: AstIndex 实例
        node: 语法树节点
        name: 节点末尾的名字, 取翻译后的名字

    Returns:
        SourcePos, 名字在原文中的起始位置
    """
    line_no = max(0, getattr(node, "end_lineno", 1) - 1)
    if line_no >= len(index._py_lines):  # type: ignore
        return node_pos(index, node)

    byte_col = getattr(node, "end_col_offset", 0)
    char_col = len(
        index._py_lines[line_no]  # type: ignore
        .encode("utf-8")[:byte_col]
        .decode("utf-8", errors="ignore"),
    )

    # AST 只给节点末尾位置, 名字起点等于末尾列减去名字长度
    py_index = index._py_starts[line_no] + max(0, char_col - len(name))  # type: ignore
    orig_index = index._map[py_index] if py_index < len(index._map) else py_index  # type: ignore
    orig_line = max(0, bisect_right(index._src_starts, orig_index) - 1)  # type: ignore
    return SourcePos(line=orig_line, col=orig_index - index._src_starts[orig_line])  # type: ignore
