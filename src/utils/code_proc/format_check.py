from dataclasses import dataclass
from src.utils.cn_tokens import TOKEN_COMMENT, TOKEN_STRING, tokenize_file


# 全角空格, 不是 Python 认可的空白字符
FULLWIDTH_SPACE = "\u3000"

# 行尾需要清理的字符, 全角空格归入格式检查单独报告
TRAILING_CHARS = " \t"

# 检查项与提示文案
_MESSAGES = { "fullwidth": "全角空格不是空白字符, 会让 Python 报 invalid non-printable character", "indent": "同一个文件里 Tab 与空格混用缩进, 可能触发 TabError", "trailing": "行尾多了空白字符" }


@dataclass
class FormatIssue:
    """一处格式问题"""
    line: int
    col: int
    length: int
    kind: str


def _protected_mask(text: str) -> bytearray:
    """
    标记字符串与注释覆盖的字符位置, 这些位置不参与格式检查

    Args:
        text: 文件全文

    Returns:
        与全文等长的字节数组, 1 表示该位置在字符串或注释里
    """
    mask = bytearray(len(text))
    cursor = 0
    for kind, chunk in tokenize_file(text):
        if kind in (TOKEN_STRING, TOKEN_COMMENT):
            end = min(cursor + len(chunk), len(text))
            mask[cursor:end] = b"\x01" * (end - cursor)
        cursor += len(chunk)
    return mask


def _fullwidth_spans(line: str, mask: bytearray, offset: int) -> list[tuple[int, int]]:
    """
    取一行里连续全角空格构成的区间

    Args:
        line: 该行文本
        mask: 受保护位置标记
        offset: 该行首字符在全文中的下标

    Returns:
        起始列号与长度组成的列表
    """
    spans: list[tuple[int, int]] = []
    col = 0
    while col < len(line):
        if line[col] != FULLWIDTH_SPACE or mask[offset + col]:
            col += 1
            continue
        end = col
        while end < len(line) and line[end] == FULLWIDTH_SPACE and (not mask[offset + end]):
            end += 1
        spans.append((col, end - col))
        col = end
    return spans


def check_format(text: str, mask: bytearray | None = None) -> list[FormatIssue]:
    """
    检查全文的格式问题

    Args:
        text: 文件全文
        mask: 已有的受保护位置标记, 长度必须与全文一致; 传入可省一次词法切分

    Returns:
        按行列排序的格式问题列表
    """
    if not text:
        return []

    if mask is None or len(mask) != len(text):
        mask = _protected_mask(text)
    lines = text.split("\n")
    issues: list[FormatIssue] = []
    tab_lines: list[int] = []
    space_lines: list[int] = []
    offset = 0

    for line_no, line in enumerate(lines):
        for col, length in _fullwidth_spans(line, mask, offset):
            issues.append(FormatIssue(line_no, col, length, "fullwidth"))

        body = line.rstrip(TRAILING_CHARS)

        # 行尾空白落在字符串或注释里时属于内容, 不报格式问题
        if len(body) < len(line) and (not any((mask[offset + index] for index in range(len(body), len(line))))):
            issues.append(FormatIssue(line_no, len(body), len(line) - len(body), "trailing"))

        # 只有非空行才有缩进语义, 记录两种缩进风格出现的行
        if line.strip():
            indent = line[: len(line) - len(line.lstrip(" \t"))]
            if indent:
                (tab_lines if "\t" in indent else space_lines).append(line_no)

        # 加上换行符本身, 让偏移始终对应全文下标
        offset += len(line) + 1

    # 单一风格不报错, 两种同时出现才可能踩到 TabError
    if tab_lines and space_lines:
        for line_no in tab_lines:
            line = lines[line_no]
            indent = len(line) - len(line.lstrip(" \t"))
            issues.append(FormatIssue(line_no, 0, max(1, indent), "indent"))

    issues.sort(key=lambda one: (one.line, one.col))
    return issues


def issue_message(issue: FormatIssue) -> str:
    """
    取格式问题对应的提示文案

    Args:
        issue: 格式问题

    Returns:
        可读的提示文本
    """
    return _MESSAGES.get(issue.kind, "格式问题")
