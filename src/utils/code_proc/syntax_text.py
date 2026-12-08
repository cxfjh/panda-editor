_SYNTAX_HINTS = (
    ("unexpected EOF", "代码没有写完, 括号或引号可能没有闭合"),
    ("invalid non-printable character", "有不可见字符, 常见于全角空格"),
    ("inconsistent use of tabs", "Tab 与空格混用缩进"),
    ("invalid character", "有非法字符"),
    ("invalid syntax", "语法不完整或缺少符号"),
    ("unmatched", "括号不成对"),
    ("expected", "缺少符号或关键字"),
)


def syntax_reason(message: str) -> str:
    """
    把 Python 的语法错误原文转成可读说明

    Args:
        message: SyntaxError 附带的英文消息

    Returns:
        中文解释加原始消息; 没有对应解释时原样返回
    """
    if "was never closed" in message:
        return f"括号或引号没有闭合 · {message}"
    for prefix, text in _SYNTAX_HINTS:
        if message.startswith(prefix):
            return f"{text} · {message}"
    return message


def plugin_hint(line_text: str) -> str | None:
    """
    判断语法错误行是不是没展开的插件指令

    Args:
        line_text: 出错行的原文

    Returns:
        针对插件指令的说明; 不是插件指令时返回 None
    """
    text = line_text.strip()
    if not text.startswith("$"):
        return None
    plugin_id = text.split()[0][1:]
    if not plugin_id.isidentifier():
        return None
    return f"插件 {plugin_id} 没有加载, 请先导入插件或检查名字是否写错"


def syntax_detail(message: str, line_text: str) -> str:
    """
    组装语法错误的完整说明

    Args:
        message: SyntaxError 附带的英文消息
        line_text: 出错行的原文

    Returns:
        可读说明, 插件指令会额外指出插件没加载
    """
    hint = plugin_hint(line_text)
    if hint:
        return f"{hint} · {message}"
    return syntax_reason(message)
