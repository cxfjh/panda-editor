from dataclasses import dataclass, field
from src.utils.code_proc.ast_index import SourcePos
from src.utils.code_proc.issues import CodeIssue


@dataclass
class Definition:
    """一处符号定义"""
    name: str
    kind: str
    pos: SourcePos
    length: int
    scope: tuple[str, ...] = ()


@dataclass
class Occurrence:
    """一处符号出现, 定义与引用共用"""
    name: str
    pos: SourcePos
    length: int
    scope: tuple[str, ...]
    is_definition: bool = False
    kind: str = "name"
    is_write: bool = False


@dataclass
class OutlineEntry:
    """大纲里的一个条目"""
    name: str
    kind: str
    line: int
    depth: int


@dataclass
class ScopeRange:
    """一个函数或类在文件里占用的行范围"""
    name: str
    kind: str
    start: int
    end: int
    depth: int


@dataclass
class NavIndex:
    """导航索引, 含定义表, 出现表, 大纲与原文行"""
    definitions: dict[str, list[Definition]] = field(default_factory=dict)
    occurrences: list[Occurrence] = field(default_factory=list)
    entries: list[OutlineEntry] = field(default_factory=list)
    scopes: list[ScopeRange] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)
    star_import: bool = False
    mask: bytearray | None = None
    issues: list[CodeIssue] = field(default_factory=list)
