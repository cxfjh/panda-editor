import re
import time
from PySide6 import QtCore
from src.utils.code_proc.nav import visible_symbols
from src.utils.completion_index import CompletionContext, DocumentIndex, build_index, detect_context, filter_items
from src.utils.exceptions import safe_log
from src.utils.syntax_hint import python_hint, vocabulary
from src.utils.syntax_hint.refs import HintRefs
from src.utils.syntax_signature import dedupe


# 中文候选优先, 拼音简写匹配到的中文名排在英文候选前面
_CHINESE_CHAR = re.compile(r"[\u4e00-\u9fff]")


def _chinese_first(items: list[str]) -> list[str]:
    """
    把含中文的候选排到前面, 同类之间保持原顺序

    Args:
        items: 候选词列表

    Returns:
        重排后的候选词列表
    """
    return sorted(items, key=lambda item: 0 if _CHINESE_CHAR.search(item) else 1)


class _PythonHintSignals(QtCore.QObject):
    """后台 Python 补全的信号承载对象"""
    finished = QtCore.Signal(int, int, object)


class _PythonHintWorker(QtCore.QRunnable):
    """在后台线程调用 Jedi 计算 Python 补全, 避免首次分析阻塞界面"""

    def __init__(self, text: str, line: int, prefix: str, kind: str, seq: int, pos: int):
        """
        初始化补全任务

        Args:
            self: 任务实例
            text: 文档全文快照
            line: 光标所在行号
            prefix: 光标前的整行文本
            kind: 补全上下文 global 或 member
            seq: 本次请求序号, 用于丢弃过期结果
            pos: 光标字节位置
        """
        super().__init__()
        self._text = text
        self._line = line
        self._prefix = prefix
        self._kind = kind
        self._seq = seq
        self._pos = pos
        self.signals = _PythonHintSignals()

    def run(self):
        """
        执行 Jedi 补全并回传结果

        Args:
            self: 任务实例
        """
        names: list[str] = []
        try:
            names = python_hint.complete(self._text, self._line, self._prefix, self._kind)
        except Exception as e:
            safe_log(f"Python 补全失败: {e}", "debug")
        try:
            self.signals.finished.emit(self._seq, self._pos, names)
        except RuntimeError as e:
            safe_log(f"Python 补全结果回传失败: {e}", "debug")


class CompletionMixin(HintRefs):
    """补全列表相关方法, 由提示管理器混入使用"""

    # from 模块 import 名字 的尾部, 这种位置需要按模块成员补全, 不能当模块名补全
    _PY_FROM_IMPORT = re.compile(r"\bfrom\s+[\w.]+\s+import\s+[\w]*$")

    def _should_complete(self) -> bool:
        """
        检查是否应该启用补全

        Args:
            self: 当前管理器实例

        Returns:
            True 表示启用补全 False 表示禁用
        """
        if not self._current_file:
            return True  # 无文件路径时默认启用
        return self._current_file.endswith(".cn")  # 仅 .cn 文件启用

    def _mark_index_dirty(self):
        """
        文档发生变化, 索引需要重建

        Args:
            self: 当前管理器实例
        """
        self._index_dirty = True
        self._nav_dirty = True
        self._hint_seq += 1

    def _document_index(self) -> DocumentIndex:
        """
        获取文档符号索引, 文档变动后按需重建, 并限制重建频率

        Args:
            self: 当前管理器实例

        Returns:
            DocumentIndex 实例
        """
        if not self._index_dirty:
            return self._index

        # 连续输入时沿用稍旧的索引, 避免每次按键都全量扫描文档; 大文件放宽窗口
        if self._index.symbols and time.monotonic() - self._index_built_at < vocabulary.index_interval(self._editor.lineCount()):
            return self._index
        try:
            text = self._editor.text_all()
        except UnicodeDecodeError as e:
            safe_log(f"读取编辑器文本失败: {e}", "debug")
            return self._index
        self._index = build_index(text)
        self._index_dirty = False
        self._index_built_at = time.monotonic()
        return self._index

    def _build_candidates(self, context: CompletionContext, pos: int) -> tuple[list[str], int, str]:
        """
        根据上下文构建候选词, 待替换前缀长度与已输入前缀

        Args:
            self: 当前管理器实例
            context: 补全上下文
            pos: 光标字节位置

        Returns:
            候选词列表, 待替换前缀字节长度, 已输入前缀文本
        """
        editor = self._editor
        typed = context.prefix
        entered = len(typed.encode("utf-8"))

        if context.kind == "library":
            ops = self._lib_ops.get(context.lib_name or "", { })
            return dedupe(list(ops.keys())), entered, typed

        if context.kind == "import":
            return vocabulary.IMPORT_ITEMS, entered, typed

        index = self._document_index()

        if context.kind == "member":
            line = editor.lineFromPosition(pos)
            return vocabulary.member_items(context.receiver, line, index), entered, typed

        # 全局补全, 以 Scintilla 的词首位置为准, 并向前吞并 @ 前缀, 如 @库 / @界面库
        start = editor.wordStartPosition(pos, True)
        if start > 0:
            prev = bytes(editor.get_text_range(start - 1, start))  # type: ignore
            if prev == b"@":
                start -= 1
        typed = bytes(editor.get_text_range(start, pos)).decode("utf-8", errors="ignore")  # type: ignore
        entered = pos - start
        core = typed.lstrip("@")
        if not typed:
            return [], 0, ""
        if core[:1].isdigit():
            return [], 0, ""  # 数字字面量不弹补全

        # 中文 1 字即可触发, ASCII 需 2 字符以减少噪音, 单独的 @ 除外
        if core.isascii() and 0 < len(core) < 2:
            return [], 0, ""

        # 有作用域索引时只给当前位置可见的符号, 参数排最前; 解析失败时退回全文符号
        nav = self._nav_index()  # type: ignore
        if nav is not None:
            line = editor.lineFromPosition(pos)
            col = editor.column_of_position(pos)
            return dedupe(tuple(visible_symbols(nav, line, col)) + tuple(vocabulary.STATIC_GLOBALS)), entered, typed
        return vocabulary.global_items(index), entered, typed

    def _request_completion(self):
        """
        按当前上下文弹出补全列表, 候选由本模块自行按前缀筛选

        Args:
            self: 当前管理器实例
        """
        editor = self._editor
        if self._ime_composing or not self._should_complete():
            return

        pos = editor.currentPos()
        line = editor.lineFromPosition(pos)
        prefix = editor.line_text(line)[: editor.column_of_position(pos)]

        context = detect_context(prefix, tuple(self._lib_ops))
        if context.kind == "none":
            editor.autoCCancel()
            return

        # 英文语境交给 Jedi, 中文语境继续使用内置词库与文档索引
        if self._use_python_hint(context):
            # 普通标识符先同步显示本地候选(含中文拼音首字母), Jedi 结果回来后再合并
            if context.kind == "global":
                items, entered, typed = self._build_candidates(context, pos)
                local = _chinese_first(filter_items(items, typed))[: vocabulary.MAX_CANDIDATES]
                if local:
                    self._show_candidates(entered, local)
            self._request_python_completion(pos, line, prefix, context)
            return

        items, entered, typed = self._build_candidates(context, pos)

        # 不依赖 Scintilla 的过滤, 它按"词"比较, @ 等前缀与中文输入法提交都会失效
        filtered = filter_items(items, typed)
        if context.kind == "global":
            filtered = _chinese_first(filtered)
        filtered = filtered[: vocabulary.MAX_CANDIDATES]
        if not filtered:
            editor.autoCCancel()
            return
        self._show_candidates(entered, filtered)

    def _show_candidates(self, entered: int, filtered: list[str]):
        """
        显示补全候选, 相同列表重复触发时不重建, 避免打断方向键选择

        Args:
            self: 当前管理器实例
            entered: 待替换的字节长度
            filtered: 候选词列表
        """
        editor = self._editor
        signature = (entered, tuple(filtered))
        if editor.autoCActive() and signature == self._last_shown:
            return
        self._last_shown = signature

        editor.autoCShow(entered, " ".join(filtered))

        # 列表没弹出来时不能再选, 否则 Scintilla 会访问空列表导致崩溃
        if editor.autoCActive():
            # 让首个候选处于选中态, 回车可直接采纳
            editor.autoCSelect(filtered[0])

    @staticmethod
    def _use_python_hint(context: CompletionContext) -> bool:
        """
        判断当前上下文是否应该交给 Jedi

        Args:
            context: 补全上下文

        Returns:
            True 表示使用 Python 补全
        """
        if context.kind in ("library", "none"):
            return False
        if context.kind == "import":
            return bool(CompletionMixin._PY_FROM_IMPORT.search(context.prefix or ""))
        if context.kind == "member":
            receiver = (context.receiver or "").strip()
            return bool(receiver) and receiver.isascii()
        typed = (context.prefix or "").lstrip("@")
        return bool(typed) and typed.isascii() and len(typed) >= 2 and not typed[:1].isdigit()

    def _request_python_completion(self, pos: int, line: int, prefix: str, context: CompletionContext):
        """
        发起一次后台 Python 补全请求

        Args:
            self: 当前管理器实例
            pos: 光标字节位置
            line: 光标所在行号
            prefix: 光标前的整行文本
            context: 补全上下文
        """
        try:
            text = self._editor.text_all()
        except UnicodeDecodeError as e:
            safe_log(f"读取编辑器文本失败: {e}", "debug")
            return

        self._hint_seq += 1
        seq = self._hint_seq
        worker = _PythonHintWorker(text, line, prefix, context.kind, seq, pos)
        worker.signals.finished.connect(self._on_python_completion)
        self._python_workers[seq] = worker
        self._python_pool.start(worker)

    def _on_python_completion(self, seq: int, pos: int, names: list[str]):
        """
        后台 Python 补全完成后更新候选列表

        Args:
            self: 当前管理器实例
            seq: 请求序号
            pos: 发起请求时的光标位置
            names: Jedi 返回的候选名
        """
        self._python_workers.pop(seq, None)
        editor = self._editor
        try:
            if seq != self._hint_seq or editor.currentPos() != pos:
                return

            line = editor.lineFromPosition(pos)
            prefix = editor.line_text(line)[: editor.column_of_position(pos)]
            context = detect_context(prefix, tuple(self._lib_ops))
            if context.kind == "none":
                return

            typed = context.prefix or ""
            entered = len(typed.encode("utf-8"))

            # 普通标识符补全时保留文档符号与拼音首字母候选, 再叠加 Jedi 的 Python 候选
            extra: list[str] = []
            if context.kind == "global":
                try:
                    extra, _, _ = self._build_candidates(context, pos)
                except (ValueError, RecursionError) as e:
                    safe_log(f"构建本地补全候选失败: {e}", "debug")

            merged = dedupe(tuple(names) + tuple(extra))
            filtered = filter_items(merged, typed)
            if context.kind == "global":
                filtered = _chinese_first(filtered)
            filtered = filtered[: vocabulary.MAX_CANDIDATES]
            if not filtered:
                if editor.autoCActive():
                    editor.autoCCancel()
                return
            self._show_candidates(entered, filtered)
        except RuntimeError:
            return

    def _on_char_added(self, ch: int):
        """
        字符插入信号, 点号立即成员补全, 括号与逗号参数提示

        Args:
            self: 当前管理器实例
            ch: 插入字符的码点
        """
        if not self._should_complete():
            return
        char = chr(ch)
        editor = self._editor

        if char in "（(":
            self._show_call_tip()
            return
        if char in "，,":
            if editor.callTipActive():
                self._show_call_tip()
            self._debounce_timer.start()
            return
        if char in "）)":
            if editor.callTipActive():
                editor.callTipCancel()
            if editor.autoCActive():
                editor.autoCCancel()
            return
        if char in ".。":
            self._request_completion()
            return

        # 词字符与 @ 才触发补全, 中文属于词字符, 其余符号直接关闭列表
        if char == "@" or char == "_" or char.isalnum():
            self._debounce_timer.start()
            return
        if editor.autoCActive():
            editor.autoCCancel()
