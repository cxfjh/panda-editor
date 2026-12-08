import ast
import hashlib
import os
import traceback
from collections import OrderedDict
import python_minifier
from src.module.grammar import grammar, symbols
from src.utils.cn_tokens import TOKEN_DIRECTIVE, TOKEN_IDENT, TOKEN_OP, TOKEN_STRING, normalize_quotes, tokenize_file
from src.utils.code_proc.config import apply_file_path, get_config
from src.utils.code_proc.syntax_text import plugin_hint
from src.utils.config_service import get_config_service
from src.utils.dialog_utils import DialogUtils
from src.utils.error_message.translate import translate_syntax_message
from src.utils.exceptions import safe_log


# 解析结果缓存
_PARSE_CACHE: "OrderedDict[str, str]" = OrderedDict()
_CACHE_MAX_SIZE = 100  # 最大缓存条目数

# 源文本标识到行映射的缓存, 与解析缓存共用键
_MAP_CACHE: dict[str, list[int] | None] = { }

# 最近一次生成的 .py 对应的源文本标识与行映射, 供错误报告把行号折回源码
_LINE_MAPS: dict[str, tuple[str, list[int] | None]] = { }

# 注释前缀
_COMMENT_PREFIX = "#"

# 压缩时保留的全局名, 这些名字常被外部按字符串查找
_PRESERVE_GLOBALS = ["__all__", "__name__", "__file__", "__doc__"]


def reset_cache() -> None:
    """清空解析结果缓存与行映射缓存"""
    _PARSE_CACHE.clear()
    _MAP_CACHE.clear()
    _LINE_MAPS.clear()


def _translate_token(token_type: str, text: str) -> str:
    """
    对单个 token 做中文到 Python 的映射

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


def _translate_with_map(code_str: str) -> tuple[str, list[int]]:
    """
    把整段中文代码翻译成 Python 代码, 同时记下每一行来自哪一行中文

    Args:
        code_str: 中文代码全文

    Returns:
        翻译后的 Python 代码, 以及翻译后每一行对应的中文行号, 均 0 起
    """
    parts: list[str] = []
    line_map = [0]
    source_line = 0

    for token_type, text in tokenize_file(code_str):
        translated = _translate_token(token_type, text)
        parts.append(translated)

        source_breaks = text.count("\n")
        output_breaks = translated.count("\n")
        if output_breaks == source_breaks:
            line_map.extend(range(source_line + 1, source_line + output_breaks + 1))
        else:
            # @库 这类指令会展开成整段库代码, 展开出来的行都算在指令所在的那一行
            line_map.extend([source_line] * output_breaks)
        source_line += source_breaks

    return "".join(parts), line_map


def _translate(code_str: str) -> str:
    """
    把整段中文代码翻译成 Python 代码

    Args:
        code_str: 中文代码全文

    Returns:
        翻译后的 Python 代码
    """
    return _translate_with_map(code_str)[0]


def _compress_enabled() -> bool:
    """
    读取压缩源码设置

    Returns:
        True 表示开启压缩, 读取失败时按关闭处理
    """
    try:
        return bool(get_config_service().get_personal_config("compressSource"))
    except Exception as e:
        safe_log(f"读取压缩源码设置失败: {e}", "debug")
        return False


def _minify_source(source: str) -> str:
    """
    压缩 Python 源码, 失败时原样返回

    Args:
        source: 转译后的 Python 源码

    Returns:
        压缩后的源码, 未安装压缩库或压缩失败时返回原源码
    """
    try:
        return python_minifier.minify(
            source,
            rename_globals=True,
            preserve_globals=_PRESERVE_GLOBALS,
            remove_asserts=False,
            remove_literal_statements=False,
            prefer_single_line=True,
        )
    except Exception as e:
        safe_log(f"源码压缩失败, 使用未压缩代码: {e}")
        return source


def _get_code_hash(code: str) -> str:
    """
    生成代码内容的哈希值

    Args:
        code: 代码内容字符串

    Returns:
        MD5 哈希值字符串
    """
    return hashlib.md5(code.encode("utf-8")).hexdigest()


def _source_key(code: str) -> str:
    """
    生成源文本标识, 忽略行尾与换行符差异

    Args:
        code: 源文本

    Returns:
        MD5 哈希值字符串
    """
    return _get_code_hash("\n".join(code.splitlines()))


def map_generated_line(py_path: str, source_text: str, py_line: int) -> int | None:
    """
    把生成的 .py 行号折回中文源码行号

    Args:
        py_path: 生成的 .py 路径
        source_text: 当前源码文本, 用于确认与生成时一致
        py_line: Python 报错里的行号, 1 起

    Returns:
        中文源码行号, 1 起; 没有可用映射时返回 None
    """
    if not py_path or py_line <= 0:
        return None
    entry = _LINE_MAPS.get(os.path.abspath(py_path))
    if not entry:
        return None
    source_key, line_map = entry
    if line_map is None or source_key != _source_key(source_text):
        return None
    if not 1 <= py_line <= len(line_map):
        return None
    return line_map[py_line - 1] + 1


def _write_parsed(code_path: str, parsed_str: str) -> None:
    """
    将转换结果写入 .py 文件

    Args:
        code_path: 目标 .py 文件路径
        parsed_str: 转换后的 Python 代码内容
    """
    same = False
    try:
        with open(code_path, "r", encoding="utf-8") as f:
            same = f.read() == parsed_str
    except (OSError, UnicodeDecodeError) as e:
        # 目标文件不存在或不可读, 按内容不同处理
        safe_log(f"读取已生成的代码文件失败, 将重新写入: {e}", "debug")
        same = False
    if same:
        return
    with open(code_path, "w", encoding="utf-8") as f:
        f.write(parsed_str)


def _locate_error(code_str: str, exc: SyntaxError, line_map: list[int] | None = None) -> str:
    """
    把 Python 语法错误定位回中文代码里对应的位置, 并翻译成中文

    Args:
        code_str: 中文代码原文
        exc: Python 抛出的 SyntaxError
        line_map: 翻译后每一行对应的中文行号; 不传时按行号一一对应处理

    Returns:
        可读的中文错误描述
    """
    lines = code_str.split("\n")
    lineno = exc.lineno or 1

    # 指令展开的库代码会把行号顶得很远, 按映射折回中文那一行
    if line_map and 1 <= lineno <= len(line_map):
        source_line = line_map[lineno - 1]
    else:
        source_line = min(max(lineno - 1, 0), max(len(lines) - 1, 0))
    line_text = lines[source_line] if source_line < len(lines) else ""

    # 插件没加载时这一行只会被当成普通符号, 直接说清楚比报语法错误有用
    hint = plugin_hint(line_text)
    if hint:
        return f"第 {source_line + 1} 行: {hint}"

    msg = translate_syntax_message(exc.msg or "")
    return f"第 {source_line + 1} 行: {msg}\n    {line_text}"


def parse_code(code_str: str, file_path: str | None = None) -> bool:
    """
    中文代码到 Python 代码的解析转换

    Args:
        code_str: 中文代码字符串
        file_path: 当前 .cn 文件路径

    Returns:
        转换是否成功
    """
    try:
        config = get_config()
        if not config:
            DialogUtils.show_error(DialogUtils.parent_widget(), "配置错误", "请先正确配置文件路径！")
            return False

        config = apply_file_path(config, file_path)
        os.makedirs(os.path.dirname(config["code_path"]), exist_ok=True)
        safe_log(f"开始转译源码: {config['code_path']}", "debug")

        # 压缩开关也算进缓存键, 切换后不会拿到另一种模式的旧结果
        compress = _compress_enabled()
        code_hash = _get_code_hash(code_str + ("|compress" if compress else ""))
        if code_hash and code_hash in _PARSE_CACHE:
            parsed_str = _PARSE_CACHE[code_hash]
            safe_log(f"转译缓存命中: {config['code_path']}", "debug")

            # 命中后移到末尾, 让有序字典按最近使用顺序淘汰
            _PARSE_CACHE.move_to_end(code_hash)
            _LINE_MAPS[os.path.abspath(config["code_path"])] = (_source_key(code_str), _MAP_CACHE.get(code_hash))
            _write_parsed(config["code_path"], parsed_str)
            return True

        parsed_str, line_map = _translate_with_map(code_str)
        if code_hash:
            # 压缩后行数全变, 记录空映射, 错误报告就不再用行号
            _MAP_CACHE[code_hash] = None if compress else line_map

        # 语法校验, 能提前把错误定位到中文代码
        try:
            ast.parse(parsed_str)
        except SyntaxError as e:
            detail = _locate_error(code_str, e, line_map)
            safe_log(f"语法错误, 已提示用户: {detail.splitlines()[0] if detail else e.msg}", "debug")
            DialogUtils.show_error(DialogUtils.parent_widget(), "语法错误", detail)
            return False

        if compress:
            parsed_str = _minify_source(parsed_str)

        if code_hash:
            if len(_PARSE_CACHE) >= _CACHE_MAX_SIZE:
                # 淘汰旧结果时一并丢掉它的行映射, 避免映射缓存无限增长
                old_key, _old_value = _PARSE_CACHE.popitem(last=False)
                _MAP_CACHE.pop(old_key, None)
            _PARSE_CACHE[code_hash] = parsed_str

        _LINE_MAPS[os.path.abspath(config["code_path"])] = (_source_key(code_str), _MAP_CACHE.get(code_hash))
        _write_parsed(config["code_path"], parsed_str)
        safe_log(f"转译完成: {config['code_path']}", "debug")
        return True
    except Exception as e:
        safe_log(f"代码解析失败: {e!s}\n{traceback.format_exc()}", "error")
        DialogUtils.show_error(DialogUtils.parent_widget(), "代码解析失败", f'解析异常：\n{e!s}')
        return False


def parse_to_python_code_path(text_code: str, file_path: str | None = None) -> str | None:
    """
    解析中文代码并返回转换后的 .py 文件路径

    Args:
        text_code: 中文代码文本
        file_path: 当前 .cn 文件路径

    Returns:
        转换后的 .py 文件路径, 解析失败时返回 None
    """
    if not parse_code(text_code, file_path):
        return None
    if file_path:
        base_name = os.path.splitext(file_path)[0]
        return f"{base_name}.py"
    config = get_config()
    if config:
        return os.path.join(config["source_code_path"], f"{config['code_name']}.py")
    return None


def _process_line_fast(line: str) -> str:
    """
    快速处理单行代码

    Args:
        line: 单行代码

    Returns:
        处理后的代码行
    """
    if not line or line.isspace():
        return line
    stripped = line.lstrip()
    if stripped.startswith(_COMMENT_PREFIX):
        return line
    return _translate(line)
