from PySide6 import QtCore
from src.utils.code_proc.analysis import AnalysisResult, analyze
from src.utils.code_proc.format_check import issue_message
from src.utils.code_proc.nav import NavIndex, scope_chain
from src.utils.code_proc.quality import issue_message as quality_message
from src.utils.exceptions import safe_log
from src.views.components.editor.diagnostic_marks import DiagnosticMarksMixin, INDIC_UNDEFINED


# 文本停止变化到重新诊断的间隔, 单位毫秒
_DELAY_MS = 600

# 超过这个行数不再诊断, 大文件每次停顿都重建索引会卡输入
_MAX_LINES = 3000

# 状态栏悬停详情最多列几条, 太多会撑出屏幕
_MAX_DETAILS = 8


class _AnalysisSignals(QtCore.QObject):
    """后台分析的信号承载对象"""
    finished = QtCore.Signal(object)


class _AnalysisWorker(QtCore.QRunnable):
    """在后台线程对全文做一次分析, 结果通过信号回传给编辑器"""

    def __init__(self, text: str, revision: int, seq: int):
        """
        初始化分析任务

        Args:
            self: 任务实例
            text: 文档全文快照
            revision: 提交时的文本版本号, 用于丢弃过期结果
            seq: 本次请求序号, 用于回收任务引用
        """
        super().__init__()
        self.signals = _AnalysisSignals()
        self._text = text
        self._revision = revision
        self._seq = seq

    def run(self):
        """
        执行分析并回传结果

        Args:
            self: 任务实例
        """
        try:
            result = analyze(self._text)
        except Exception as e:
            safe_log(f"后台诊断失败: {e}", "debug")
            result = AnalysisResult()
        result.revision = self._revision
        result.seq = self._seq
        try:
            self.signals.finished.emit(result)
        except RuntimeError as e:
            safe_log(f"诊断结果回传失败: {e}", "debug")


class DiagnosticsMixin(DiagnosticMarksMixin):
    """诊断的调度与分析, 标记怎么画交给 DiagnosticMarksMixin"""

    def _setup_diagnostics(self):
        """
        初始化诊断用的 indicator 与防抖定时器

        Args:
            self: 类实例自身
        """
        self._setup_indicators()

        # 最近一次成功的导航索引, 供面包屑与悬停直接复用
        self._nav: NavIndex | None = None
        self._nav_stale = True  # 文本改过而索引还没重建, 此时索引里的位置可能已经错位
        self._first_problem: tuple[int, int] | None = None
        self._diag_values = (0, -1, 0, 0)
        self._details: list[str] = []
        self._updating_marks = False  # 自己画波浪线也会触发 modified, 不能因此再排一次诊断

        # 全文解析挪到后台线程: 版本号用于丢弃过期结果, 序号用于回收任务引用
        self._diag_revision = 0
        self._analysis_seq = 0
        self._analysis_workers: dict[int, _AnalysisWorker] = { }

        self._diag_timer = QtCore.QTimer(self)
        self._diag_timer.setSingleShot(True)
        self._diag_timer.setInterval(_DELAY_MS)
        self._diag_timer.timeout.connect(self._run_diagnostics)
        self.modified.connect(self._schedule_diagnostics)

    def _apply_theme(self):
        """
        应用配色, 并让诊断标记跟随主题

        Args:
            self: 类实例自身
        """
        super()._apply_theme()
        self._update_diagnostic_colors()

    def _schedule_diagnostics(self, *_):
        """
        文本变化后重启防抖定时器

        Args:
            self: 类实例自身
            _: 信号附带参数, 忽略
        """

        # 绘制诊断标记本身也算一次修改, 忽略掉, 否则每次诊断都会把下一次诊断再排上
        if self._updating_marks:
            return

        # 索引里的行列已经对不上当前文本, 导航动作要自己重建
        self._nav_stale = True

        # 文本变了, 正在后台跑的分析结果作废
        self._diag_revision += 1

        # 非 .cn 文件不跑中文语法检查, 否则每次输入都要空跑一次解析
        if not self._cn_file:
            return
        self._diag_timer.start()

    @property
    def nav_index(self) -> NavIndex | None:
        """
        取最近一次诊断得到的导航索引

        Returns:
            导航索引; 尚未诊断或上次解析失败时为 None
        """
        return self._nav

    @property
    def fresh_nav_index(self) -> NavIndex | None:
        """
        取与当前文本一致的导航索引

        Returns:
            导航索引; 文本改过但还没重新诊断, 或者解析失败时为 None
        """
        if self._nav_stale:
            return None
        return self._nav

    def scope_path(self) -> tuple[str, ...]:
        """
        取光标所在行的作用域链, 供状态栏面包屑使用

        Returns:
            由外到内的作用域名元组, 无索引时为空
        """
        nav = self._nav
        if nav is None or not self._cn_file:
            return ()
        return scope_chain(nav, self.lineFromPosition(self.currentPos()))

    def diagnostic_summary(self) -> tuple[int, int, int, int]:
        """
        取最近一次诊断的汇总

        Returns:
            未定义引用数, 语法错误行号, 格式问题数, 可改进写法数
        """
        return self._diag_values

    def diagnostic_details(self) -> list[str]:
        """
        取最近一次诊断的逐条说明, 供状态栏悬停显示

        Returns:
            每条为 行号加原因, 最多若干条
        """
        return self._details

    def first_problem(self) -> tuple[int, int] | None:
        """
        取第一处问题的位置, 供状态栏点击跳转

        Returns:
            行号与列号; 没有问题时为 None
        """
        return self._first_problem

    def _reset_diagnostics(self):
        """
        清空诊断状态与标记, 用于关闭功能时

        Args:
            self: 类实例自身
        """
        self._diag_timer.stop()
        self._diag_revision += 1  # 让还在后台跑的分析结果失效
        self._hide_hover()
        self._clear_indicators()
        self._nav = None
        self._nav_stale = True
        self._first_problem = None
        self._details = []
        self._diag_values = (0, -1, 0, 0)
        self.diagnosticsChanged.emit(0, -1, 0, 0)

    def _run_diagnostics(self):
        """
        取文本快照并提交后台分析

        Args:
            self: 类实例自身
        """
        if not self._cn_file:
            self._reset_diagnostics()
            return
        self._hide_hover()
        self._clear_indicators()
        self._nav = None
        self._nav_stale = True
        self._first_problem = None
        self._details = []

        if self.lineCount() > _MAX_LINES:
            self._publish(0, -1, 0, 0)
            return

        try:
            text = self.text_all()
        except UnicodeDecodeError as e:
            safe_log(f"诊断读取文本失败: {e}", "debug")
            self._publish(0, -1, 0, 0)
            return
        if not text.strip():
            self._publish(0, -1, 0, 0)
            return

        self._analysis_seq += 1
        worker = _AnalysisWorker(text, self._diag_revision, self._analysis_seq)
        worker.signals.finished.connect(self._on_analysis_finished)
        self._analysis_workers[self._analysis_seq] = worker
        QtCore.QThreadPool.globalInstance().start(worker)

    def _on_analysis_finished(self, result: AnalysisResult):
        """
        后台分析完成, 校验版本后绘制标记

        Args:
            self: 类实例自身
            result: 分析结果
        """
        self._analysis_workers.pop(result.seq, None)

        # 文本在分析期间又变了, 旧结果的行列位置已经不可信
        if result.revision != self._diag_revision:
            return

        self._updating_marks = True
        try:
            self._apply_result(result)
        finally:
            self._updating_marks = False

    def _apply_result(self, result: AnalysisResult):
        """
        把分析结果画成标记并刷新状态栏

        Args:
            self: 类实例自身
            result: 与当前文本一致的分析结果
        """
        issues = result.issues
        self._mark_format(issues)
        self._details.extend((f'第 {one.line + 1} 行: {issue_message(one)}' for one in issues[:_MAX_DETAILS]))

        # 没有未定义引用时, 状态栏点击落到第一个格式问题
        fallback = (issues[0].line, issues[0].col) if issues else None

        if result.note:
            self._mark_syntax_error(result.error_line)
            self._details.insert(0, result.note)
            self._publish(0, result.error_line, len(issues), 0, fallback)
            return
        if result.nav is None:
            # 语法没写完时不标记未定义, 否则每敲一个字都会闪
            self._publish(0, -1, len(issues), 0, fallback)
            return

        self._nav = result.nav
        self._nav_stale = False
        missing = result.missing
        first = None
        if missing:
            self.setIndicatorCurrent(INDIC_UNDEFINED)
            self.setIndicatorValue(1)
            for occ in missing:
                self._mark_span(INDIC_UNDEFINED, occ.pos.line, occ.pos.col, occ.length)
            first = min((occ.pos.line, occ.pos.col) for occ in missing)
            self._details.extend((f'第 {occ.pos.line + 1} 行: {occ.name} 没有定义' for occ in missing[:_MAX_DETAILS]))

        self._mark_quality(result.nav.issues)

        # 可改进的写法排在最后, 额度按剩余位置给, 免得把真正的错误挤掉
        room = max(0, _MAX_DETAILS - len(self._details))
        self._details.extend((f'第 {one.line + 1} 行: {quality_message(one)}' for one in result.nav.issues[:room]))

        self._publish(len(missing), -1, len(issues), len(result.nav.issues), first or fallback)

    def _publish(self, undefined: int, error_line: int, format_count: int, quality_count: int, first: tuple[int, int] | None = None):
        """
        记录汇总并通知外部刷新状态栏

        Args:
            self: 类实例自身
            undefined: 未定义引用数
            error_line: 语法错误行号, -1 表示没有
            format_count: 格式问题数
            quality_count: 可改进写法数
            first: 第一处未定义的位置, 没有时为 None
        """
        self._diag_values = (undefined, error_line, format_count, quality_count)

        # 点击状态栏跳转时优先落到语法错误, 其次是未定义, 最后是格式问题
        if error_line >= 0:
            self._first_problem = (error_line, 0)
        elif first is not None:
            self._first_problem = first

        self.diagnosticsChanged.emit(undefined, error_line, format_count, quality_count)
