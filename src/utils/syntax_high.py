import builtins
import re
from PySide6.QtCore import QObject
from PySide6.QtGui import QColor
from pyside6_scintilla import Scintilla
import src.module.builtin_map as BuiltinMap
import src.module.keyword_map as KeyWordMap
import src.module.lib_map as LibMap
import src.module.method_map as MethodMap
import src.module.punctuation_map as PunctuationMap
import src.module.stdlib_map as stdlib
from src.utils.cn_tokens import TOKEN_CODE, TOKEN_COMMENT, TOKEN_STRING, tokenize_line
from src.utils.exceptions import safe_log
from src.utils.theme import color_int


SC = Scintilla
_COMMON = SC.StylesCommon

# 自定义样式编号, 0-31 可供业务使用
STYLE_TEXT = 0  # 普通文本
STYLE_KEYWORD = 1  # 关键字, 如果, 否则, 遍历...
STYLE_BUILTIN = 2  # 内置函数, 输出, 输入, 长度...
STYLE_LIB = 3  # 库/模块名, 数学库, 系统库...
STYLE_STDLIB = 4  # 标准库函数, 平方根, 随机整数...
STYLE_PUNCTUATION = 5  # 标点符号, 如逗号 句号 顿号 分号 冒号
STYLE_METHOD = 6  # 对象方法, 追加, 删除, 查找...
STYLE_COMMENT = 7  # 注释
STYLE_STRING = 8  # 字符串字面量, 含引号本身
STYLE_NUMBER = 9  # 数字字面量

# 默认深色语法高亮颜色
DEFAULT_DARK_COLORS = {
    "keyword": [86, 156, 214],  # #569CDE - 亮蓝色 - 关键字
    "builtin": [220, 220, 170],  # #DCDC87 - 淡黄色 - 内置函数
    "lib": [210, 160, 210],  # #D2A0D2 - 淡紫色 - 库 / 模块名
    "stdlib": [130, 200, 170],  # #82C8AA - 薄荷绿 - 标准库函数
    "punctuation": [158, 170, 185],  # #9EAAB9 - 雾灰蓝 - 标点符号
    "method": [230, 160, 120],  # #E6A078 - 珊瑚橙 - 对象方法
    "comment": [106, 153, 85],  # #6A9955 - 浅绿色 - 注释行
    "string": [206, 145, 120],  # #CE9178 - 砖橙色 - 字符串字面量
    "number": [181, 206, 168],  # #B5CEA8 - 浅草绿 - 数字字面量
}

# 默认浅色语法高亮颜色
DEFAULT_LIGHT_COLORS = {
    "keyword": [30, 80, 180],  # #1E50B4 - 宝蓝色 - 关键字
    "builtin": [160, 120, 20],  # #A07814 - 琥珀色 - 内置函数
    "lib": [140, 80, 160],  # #8C50A0 - 深紫色 - 库 / 模块名
    "stdlib": [40, 140, 100],  # #288C64 - 翠绿色 - 标准库函数
    "punctuation": [99, 112, 127],  # #63707F - 石墨灰 - 标点符号
    "method": [200, 100, 40],  # #C86428 - 橙红色 - 对象方法
    "comment": [0, 128, 0],  # #008000 - 绿色 - 注释行
    "string": [163, 21, 21],  # #A31515 - 深红色 - 字符串字面量
    "number": [9, 134, 88],  # #098658 - 青绿色 - 数字字面量
}

# 稚嫩深色背景语法高亮颜色
CUTE_DARK_COLORS = {
    "keyword": [255, 126, 182],  # #FF7EB6 - 泡泡糖粉 - 关键字
    "builtin": [110, 198, 255],  # #6EC6FF - 天空蓝 - 内置函数
    "lib": [179, 157, 255],  # #B39DFF - 葡萄紫 - 库 / 模块名
    "stdlib": [99, 230, 190],  # #63E6BE - 薄荷绿 - 标准库函数
    "punctuation": [174, 189, 204],  # #AEBDCC - 云灰 - 标点符号
    "method": [255, 169, 77],  # #FFA94D - 橘子橙 - 对象方法
    "comment": [127, 163, 127],  # #7FA37F - 抹茶绿 - 注释行
    "string": [255, 138, 138],  # #FF8A8A - 草莓红 - 字符串字面量
    "number": [255, 209, 102],  # #FFD166 - 柠檬黄 - 数字字面量
}

# 稚嫩浅色背景语法高亮颜色
CUTE_LIGHT_COLORS = {
    "keyword": [214, 51, 108],  # #D6336C - 覆盆子粉 - 关键字
    "builtin": [15, 108, 189],  # #0F6CBD - 天空蓝 - 内置函数
    "lib": [112, 72, 232],  # #7048E8 - 葡萄紫 - 库/模块名
    "stdlib": [10, 128, 94],  # #0A805E - 青草绿 - 标准库函数
    "punctuation": [95, 107, 120],  # #5F6B78 - 石墨灰 - 标点符号
    "method": [194, 65, 12],  # #C2410C - 南瓜橙 - 对象方法
    "comment": [46, 125, 50],  # #2E7D32 - 树叶绿 - 注释行
    "string": [224, 49, 49],  # #E03131 - 番茄红 - 字符串字面量
    "number": [138, 109, 0],  # #8A6D00 - 芥末黄 - 数字字面量
}

# 词表模块与样式编号的对应关系, 按优先级排序
_CATEGORY_STYLES: list[tuple[str, int]] = [
    ("keyword", STYLE_KEYWORD),
    ("builtin", STYLE_BUILTIN),
    ("lib", STYLE_LIB),
    ("stdlib", STYLE_STDLIB),
    ("method", STYLE_METHOD),
    ("punctuation", STYLE_PUNCTUATION),
]

# 自定义样式编号与配色键的对应关系
_STYLE_KEYS: dict[int, str] = {
    STYLE_KEYWORD: "keyword",
    STYLE_BUILTIN: "builtin",
    STYLE_LIB: "lib",
    STYLE_STDLIB: "stdlib",
    STYLE_PUNCTUATION: "punctuation",
    STYLE_METHOD: "method",
    STYLE_COMMENT: "comment",
    STYLE_STRING: "string",
    STYLE_NUMBER: "number",
}

# 折叠级别缩进深度查找上限
_FOLD_LOOKAHEAD = 100

# 数字字面量, 前后不接词字符, 支持小数与下划线分隔
_NUMBER_PATTERN = re.compile(r"(?<![\w.])\d[\d_]*(?:\.\d[\d_]*)?(?!\w)")

# 混写 Python 代码时一起着色的英文关键字
_PYTHON_KEYWORDS = (
    "False", "None", "True", "and", "as", "assert", "async", "await", "break",
    "class", "continue", "def", "del", "elif", "else", "except", "finally", "for",
    "from", "global", "if", "import", "in", "is", "lambda", "match", "case",
    "nonlocal", "not", "or", "pass", "raise", "return", "try", "while", "with", "yield",
)

# Python 内置函数与异常类, 直接取自 builtins, 不需要额外维护
_PYTHON_BUILTINS = tuple(sorted(name for name in dir(builtins) if not name.startswith("_")))


def _extract_keys(module_name: str) -> tuple[str, ...]:
    """
    从映射字典中提取键

    Args:
        module_name: 模块名称

    Returns:
        词法单元元组
    """
    module_map = {
        "keyword": KeyWordMap.keyword,  # 关键字, 如果, 否则, 遍历...
        "builtin": BuiltinMap.builtin,  # 内置函数, 输出, 输入, 长度...
        "lib": LibMap.lib,  # 库/模块名, 数学库, 系统库...
        "stdlib": stdlib.stdlib,  # 标准库函数, 平方根, 随机整数...
        "punctuation": PunctuationMap.punctuation,  # 标点符号, 如逗号 句号 顿号 分号 冒号
        "method": MethodMap.method,  # 对象方法, 追加, 删除, 查找...
    }
    mapping_dict = module_map.get(module_name, { })
    return tuple(str(k) for k in mapping_dict.keys())


def _build_pattern(items: list[str], is_punctuation: bool = False) -> str | None:
    """
    构建正则模式字符串

    Args:
        items: 词法单元列表
        is_punctuation: 是否为标点符号

    Returns:
        正则模式字符串, 若 items 为空则返回 None
    """
    if not items:
        return None

    # 标点符号使用字符类匹配
    if is_punctuation:
        escaped = "".join(re.escape(str(ch)) for ch in items)
        return f"[{escaped}]"

    # 指令词, 内置库以 @ 开头, 插件以 $ 开头
    if all(str(item)[:1] in ("@", "$") for item in items):
        escaped_items = [re.escape(str(w)) for w in items]

        # 负向前瞻断言确保后面不跟词字符, 含中文
        return "(?:" + "|".join(escaped_items) + r")(?!\w)"

    # 普通词法单元使用前后词边界断言, Python 的 \w 含中文
    escaped_items = [re.escape(str(w)) for w in items]
    return r"(?<!\w)(?:" + "|".join(escaped_items) + r")(?!\w)"


class CnHighlighter(QObject):
    """CnLang 语法高亮器, 容器词法模式, 由 Scintilla 的 styleNeeded 信号驱动"""

    def __init__(self, editor, dark_mode=True, syntax_theme: str = "default"):
        """
        初始化语法高亮器

        Args:
            editor: CodeEditor 实例
            dark_mode: 是否使用深色主题
            syntax_theme: 语法高亮主题, default 为默认配色, cute 为可爱配色
        """
        super().__init__(editor)
        self._editor = editor
        self._dark_mode = dark_mode
        self._syntax_theme = syntax_theme
        self._rules: list[tuple[re.Pattern, int]] = []
        self._styling = False  # 正在着色, 用于拦截 setFoldLevel 引发的重入
        self._compile_rules()
        editor.styleNeeded.connect(self._on_style_needed)

        # 字号变化后 styleClearAll 会清掉自定义样式颜色, 只需把配色写回, 无需重新着色
        editor.fontChanged.connect(self.refresh_colors)

        # 编辑后 Scintilla 只把着色进度推到改动处, 由这里补完后续部分
        editor.notifyChange.connect(self._on_doc_changed)
        self.refresh_styles()

    def _on_doc_changed(self):
        """文档变化后补着色, 只补改动行附近"""
        if self._styling:
            return  # 折叠级别变化同样会发来修改通知, 着色期间忽略
        editor = self._editor

        start = editor.endStyled()
        if start >= editor.textLength():
            return
        line = editor.lineFromPosition(start)
        end_line = min(line + 1, editor.lineCount() - 1)
        end = editor.positionFromLine(end_line + 1) if end_line + 1 < editor.lineCount() else editor.textLength()
        if end > start:
            editor.colourise(start, end)

    def _compile_rules(self):
        """
        预编译全部高亮正则规则

        Args:
            self: 高亮器实例
        """
        rules: list[tuple[re.Pattern, int]] = []
        for module_name, style in _CATEGORY_STYLES:
            items = list(_extract_keys(module_name))
            pattern = _build_pattern(items, is_punctuation=module_name == "punctuation")
            if pattern:
                rules.append((re.compile(pattern), style))

        # 中英混写时, Python 关键字与内置函数使用同样的关键字/内置配色
        for items, style in ((_PYTHON_KEYWORDS, STYLE_KEYWORD), (_PYTHON_BUILTINS, STYLE_BUILTIN)):
            pattern = _build_pattern(list(items))
            if pattern:
                rules.append((re.compile(pattern), style))

        # 词表规则优先, 数字放最后, 避免和关键字里的数字片段抢命中
        rules.append((_NUMBER_PATTERN, STYLE_NUMBER))
        self._rules = rules

    def _palette(self) -> dict[str, list[int]]:
        """
        按当前语法主题与明暗模式取配色

        Returns:
            配色键到 RGB 列表的映射
        """
        if self._syntax_theme == "cute":
            return CUTE_DARK_COLORS if self._dark_mode else CUTE_LIGHT_COLORS
        return DEFAULT_DARK_COLORS if self._dark_mode else DEFAULT_LIGHT_COLORS

    def refresh_colors(self):
        """
        仅重新应用语法配色, 不做整篇重新着色

        Args:
            self: 高亮器实例
        """
        colors = self._palette()
        for style, key in _STYLE_KEYS.items():
            self._editor.styleSetFore(style, color_int(QColor(*colors[key])))

    def refresh_styles(self):
        """
        重新应用语法颜色并重绘整个文档

        Args:
            self: 高亮器实例
        """
        self.refresh_colors()
        self._editor.colourise(0, -1)

    def update_theme(self, dark_mode: bool):
        """
        更新主题

        Args:
            dark_mode: True 为深色主题, False 为浅色主题
        """
        if self._dark_mode == dark_mode:
            return
        self._dark_mode = dark_mode
        self.refresh_styles()

    def update_syntax_theme(self, syntax_theme: str):
        """
        切换语法高亮主题并重绘整篇

        Args:
            syntax_theme: default 为默认配色, cute 为可爱配色
        """
        if self._syntax_theme == syntax_theme:
            return
        self._syntax_theme = syntax_theme
        self.refresh_styles()

    def remove(self):
        """
        解除高亮, 断开信号并将语法样式还原为默认文本色

        Args:
            self: 高亮器实例
        """
        for (signal, slot) in ((self._editor.styleNeeded, self._on_style_needed), (self._editor.fontChanged, self.refresh_colors), (self._editor.notifyChange, self._on_doc_changed)):
            try:
                signal.disconnect(slot)
            except RuntimeError as e:
                # 信号本来就没有连接, 断开失败不影响后续还原
                safe_log(f"断开高亮信号失败(通常可忽略): {e}", "debug")
                continue
        default_fore = self._editor.styleFore(_COMMON.Default)
        for style in range(STYLE_KEYWORD, STYLE_NUMBER + 1):
            self._editor.styleSetFore(style, default_fore)
        self._editor.colourise(0, -1)

    def _on_style_needed(self, end_pos: int):
        """
        Scintilla 请求样式化时按行着色

        Args:
            end_pos: 需要样式化到的字节位置
        """
        if self._styling:
            return
        self._styling = True
        try:
            editor = self._editor
            start = editor.endStyled()
            start = min(start, end_pos)
            first_line = editor.lineFromPosition(start)
            last_line = editor.lineFromPosition(end_pos)

            # 从行首开始样式化, 保证字节计数整齐
            editor.startStyling(editor.positionFromLine(first_line), 0)
            for line in range(first_line, last_line + 1):
                self._style_line(line)

            # 折叠级别必须等整段着色完成后再设, 见 _apply_fold_levels 的说明
            self._apply_fold_levels(first_line, last_line)
        finally:
            self._styling = False

    def _apply_fold_levels(self, first_line: int, last_line: int):
        """
        为指定行区间设置折叠级别

        Args:
            first_line: 起始行
            last_line: 结束行
        """
        editor = self._editor

        # 设置折叠级别会再次触发 styleNeeded, 临时断开避免递归回调
        try:
            editor.styleNeeded.disconnect(self._on_style_needed)
        except RuntimeError as e:
            safe_log(f"折叠级别设置前断开样式信号失败: {e}", "debug")
            return
        try:
            for line in range(first_line, last_line + 1):
                self._set_fold_level(line, editor.line_text(line))
        finally:
            editor.styleNeeded.connect(self._on_style_needed)

    def _style_line(self, line: int):
        """
        样式化单行文本

        Args:
            line: 行号
        """
        editor = self._editor
        text = editor.line_text(line)

        # 按共享分词器切分, 代码段做着色, 字符串/注释各自独立配色
        for token_type, seg in tokenize_line(text):
            if token_type == TOKEN_COMMENT:
                self._style_segment(seg, STYLE_COMMENT)
            elif token_type == TOKEN_STRING:
                self._style_segment(seg, STYLE_STRING)
            elif token_type == TOKEN_CODE:
                self._style_code_segment(seg)
            else:
                self._style_segment(seg, STYLE_TEXT)

        # 行尾换行符使用普通文本样式
        line_end = editor.lineEndPosition(line)
        if line + 1 < editor.lineCount():
            eol_len = editor.positionFromLine(line + 1) - line_end
            if eol_len > 0:
                editor.setStyling(eol_len, STYLE_TEXT)

    def _style_segment(self, seg: str, style: int):
        """
        将文本段整体设为指定样式

        Args:
            seg: 文本段
            style: 样式编号
        """
        self._editor.setStyling(len(seg.encode("utf-8")), style)

    def _style_code_segment(self, seg: str):
        """
        对代码段应用正则规则着色, 未命中部分使用普通文本样式

        Args:
            seg: 代码段文本
        """
        matches: list[tuple[int, int, int, int]] = []
        for rule_index, (regex, style) in enumerate(self._rules):
            for m in regex.finditer(seg):
                matches.append((m.start(), m.end(), style, rule_index))

        # 按起点与规则优先级排序, 丢弃重叠匹配, 先到者优先
        matches.sort(key=lambda item: (item[0], item[3]))
        kept: list[tuple[int, int, int]] = []
        covered_end = 0
        for start, end, style, _ in matches:
            if start >= covered_end:
                kept.append((start, end, style))
                covered_end = end

        cursor = 0
        for start, end, style in kept:
            if start > cursor:
                self._style_segment(seg[cursor:start], STYLE_TEXT)
            self._style_segment(seg[start:end], style)
            cursor = end
        if cursor < len(seg):
            self._style_segment(seg[cursor:], STYLE_TEXT)

    def _set_fold_level(self, line: int, text: str):
        """
        按缩进深度设置行的折叠级别, 类 Python 折叠

        Args:
            line: 行号
            text: 行文本
        """
        editor = self._editor
        fold_level = SC.FoldLevel

        if not text.strip():
            # 空行沿用上一行级别并标记为空白行
            if line > 0:
                prev = editor.foldLevel(line - 1) & fold_level.NumberMask
            else:
                prev = fold_level.Base
            editor.setFoldLevel(line, prev | fold_level.WhiteFlag)
            return

        indent = len(text) - len(text.lstrip())
        depth = indent // max(1, editor.tabWidth())
        level = fold_level.Base + depth

        # 向后查找下一个非空行的缩进深度, 更深则当前行为折叠头
        next_depth = None
        total = editor.lineCount()
        for ahead in range(line + 1, min(line + 1 + _FOLD_LOOKAHEAD, total)):
            ahead_text = editor.line_text(ahead)
            if ahead_text.strip():
                next_depth = (len(ahead_text) - len(ahead_text.lstrip())) // max(1, editor.tabWidth())
                break
        if next_depth is not None and next_depth > depth:
            level |= fold_level.HeaderFlag

        editor.setFoldLevel(line, level)
