from src.utils.error_message.models import ErrorReport
from src.utils.error_message.parser import parse_tail
from src.utils.error_message.source import _line_no_usable, _read_lines, _source_path
from src.utils.error_message.translate import exception_name, translate_message
from src.utils.exceptions import safe_log


def build_report(tail: list[str], py_path: str, source_text: str | None = None) -> ErrorReport | None:
    """
    生成追加到终端的错误说明

    Args:
        tail: 终端最后若干行输出
        py_path: 本次运行的 .py 文件路径
        source_text: 编辑器里的源码文本, 传 None 时回退到磁盘上的 .cn

    Returns:
        说明行与需要标红的片段, 不是崩溃或无法识别时返回 None
    """
    error = parse_tail(tail)
    if error is None:
        return None

    # 源码优先用编辑器里的内容, 它和刚才转译的文本完全一致
    source_lines = source_text.splitlines() if source_text else _read_lines(_source_path(py_path))
    if source_lines is None:
        source_lines = []
    source_value = source_text if source_text is not None else "\n".join(source_lines)

    # 转译时记下了每一行 Python 对应哪一行源码, 有库指令也能折回去
    line_no = None
    if source_lines:
        try:
            from src.utils.code_proc.translate import map_generated_line
            line_no = map_generated_line(py_path, source_value, error.line_no)
        except Exception as e:  # type: ignore
            safe_log(f"折回源码行号失败: {e}", "debug")
            line_no = None

    # 没有映射时退回行数比较, 只适用于转译前后行数一致的情况
    if line_no is None and source_lines and _line_no_usable(py_path, source_lines):
        line_no = error.line_no

    name = exception_name(error.type_name)
    mark = "【%s】" % name
    header = "> 运行出错: " + mark
    if line_no is not None:
        header = "> 第 %d 行出错: %s" % (line_no, mark)
    if error.func_name and error.func_name != "<module>":
        header += ", 出错位置在函数 %s 里" % error.func_name

    lines = ["", header]
    if line_no is None and source_lines:
        safe_log(f"源码行号无法对应, 不显示行号: {py_path} 第 {error.line_no} 行", "debug")
        lines.append("> 转译后行号无法对应, 这里不显示行号; 关闭压缩源码后重试通常可以恢复")
    if line_no is not None and 0 < line_no <= len(source_lines):
        text = source_lines[line_no - 1].strip()
        if text.startswith("@"):
            # 错误落在库指令展开的源码里, 指回指令那一行
            lines.append("")
            lines.append("> 出错位置在 " + text + " 展开的库代码里")
            lines.append("")
        elif text:
            # 出错代码单独成段, 上下各留一个空行
            lines.append("")
            lines.append(">     " + text)
            lines.append("")

    # 提示那一行整行标红, 记下它的下标交给视图处理
    hint_index = len(lines)
    lines.append("> 【温馨提示】" + translate_message(error.type_name, error.message))
    return ErrorReport(lines, mark, hint_index)
