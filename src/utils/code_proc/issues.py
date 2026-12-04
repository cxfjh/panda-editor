from dataclasses import dataclass


@dataclass
class CodeIssue:
    """一处可改进的写法, 与语法错误和格式问题分开统计"""
    line: int
    col: int
    length: int
    kind: str  # unused 未使用 / redef 重复定义 / unreachable 不可达 / empty 空块
    name: str = ""  # 涉及的名字, 空块与不可达没有
