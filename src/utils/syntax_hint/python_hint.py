import builtins
import re
import threading
from src.module.grammar import grammar, symbols
from src.utils.cn_tokens import TOKEN_DIRECTIVE, TOKEN_IDENT, TOKEN_OP, TOKEN_STRING, normalize_quotes, tokenize_file
from src.utils.exceptions import safe_log


# Python 关键字, 用于英文补全的静态部分
PYTHON_KEYWORDS: tuple[str, ...] = (
    "False", "None", "True", "and", "as", "assert", "async", "await", "break",
    "class", "continue", "def", "del", "elif", "else", "except", "finally", "for",
    "from", "global", "if", "import", "in", "is", "lambda", "match", "case",
    "nonlocal", "not", "or", "pass", "raise", "return", "try", "while", "with", "yield",
)

# Python 内置函数与异常类, 直接取自 builtins
PYTHON_BUILTINS: tuple[str, ...] = tuple(sorted(name for name in dir(builtins) if not name.startswith("_")))

# Jedi 内部有共享缓存, 串行执行避免并发调用互相干扰
_JEDI_LOCK = threading.Lock()

# 行尾的英文标识符, 用于静态候选前缀
_WORD_TAIL = re.compile(r"[A-Za-z_][A-Za-z0-9_]*$")


def translate(source: str) -> str:
    """
    把 CnLang 源码转成 Jedi 可分析的 Python 代码

    与编辑器执行时使用同一套 token 映射, 但把 @库 指令换成 pass, 避免整段库源码
    进入分析; 每个 token 的输出都不增加换行, 因此行号与源文件保持一致.

    Args:
        source: CnLang 源码片段

    Returns:
        翻译后的 Python 代码
    """
    parts: list[str] = []
    for token_type, text in tokenize_file(source):
        if token_type == TOKEN_IDENT:
            parts.append(grammar.get(text, text))
        elif token_type == TOKEN_OP:
            parts.append(symbols.get(text, text))
        elif token_type == TOKEN_DIRECTIVE:
            parts.append("pass" if text in grammar else text)
        elif token_type == TOKEN_STRING:
            parts.append(normalize_quotes(text))
        else:
            parts.append(text)
    return "".join(parts)


def _static_names(prefix: str) -> list[str]:
    """
    取以指定前缀开头的 Python 关键字与内置函数

    Args:
        prefix: 已输入的英文前缀

    Returns:
        候选名列表, 关键字在前
    """
    match = _WORD_TAIL.search(prefix or "")
    lowered = (match.group(0) if match else "").lower()
    names: list[str] = []
    for name in PYTHON_KEYWORDS + PYTHON_BUILTINS:
        if name.lower().startswith(lowered):
            names.append(name)
    return names


def complete(source: str, line: int, prefix: str, kind: str = "global") -> list[str]:
    """
    用 Jedi 计算 Python 补全候选

    Args:
        source: 当前文档全文
        line: 光标所在行号, 0 起
        prefix: 光标前的整行文本
        kind: 补全上下文, global 为普通补全, member 为点号成员补全

    Returns:
        候选名列表, Jedi 不可用或解析失败时返回静态关键字与内置函数
    """
    names: list[str] = []
    if kind == "global":
        names.extend(_static_names(prefix))

    try:
        import jedi
    except ImportError:
        return names

    try:
        code = translate(source)
        column = len(translate(prefix))
        tail = prefix.rsplit(".", 1)[-1].rsplit("。", 1)[-1]
        hide_private = not tail.startswith("_")
        with _JEDI_LOCK:
            script = jedi.Script(code=code, path=None)
            # Jedi 的行号从 1 开始, 编辑器传入的是 0 起行号
            completions = script.complete(line + 1, column)
        for item in completions:
            name = item.name
            if hide_private and name.startswith("_"):
                continue
            if name and name not in names:
                names.append(name)
    except Exception as e:
        safe_log(f"Jedi 解析失败: {e}")
        return names
    return names
