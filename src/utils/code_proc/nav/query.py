from src.utils.code_proc.nav.model import Definition, NavIndex, Occurrence


def occurrence_at(nav: NavIndex, line: int, col: int) -> Occurrence | None:
    """
    查找覆盖指定位置的出现

    Args:
        nav: 导航索引
        line: 行号, 0 起
        col: 列号, 0 起字符数

    Returns:
        覆盖该位置的出现, 同一位置有多个时取最短的一个, 没有时返回 None
    """
    best: Occurrence | None = None
    for occ in nav.occurrences:
        if occ.pos.line != line:
            continue
        if occ.pos.col <= col < occ.pos.col + occ.length:
            if best is None or occ.length < best.length:
                best = occ
    return best


def resolve_definition(nav: NavIndex, occ: Occurrence) -> Definition | None:
    """
    解析一处出现真正绑定到的定义

    Args:
        nav: 导航索引
        occ: 待解析的出现

    Returns:
        绑定到的定义, 同名定义不存在时返回 None
    """
    candidates = nav.definitions.get(occ.name)
    if not candidates:
        return None

    best: Definition | None = None
    best_key: tuple[int, int, int, int] | None = None
    for item in candidates:
        if item.scope != occ.scope[: len(item.scope)]:
            continue
        before = int((item.pos.line, item.pos.col) <= (occ.pos.line, occ.pos.col))

        # 作用域越深越优先, 同层取光标之前最近的一处
        key = (len(item.scope), before, item.pos.line, item.pos.col)
        if best_key is None or key > best_key:
            best, best_key = item, key
    if best is not None:
        return best

    # 作用域内找不到时退回全局定义, 再没有就取第一处
    for item in candidates:
        if not item.scope:
            return item
    return candidates[0]


def references_of(nav: NavIndex, occ: Occurrence) -> list[Occurrence]:
    """
    查找与指定出现绑定到同一符号的全部出现

    Args:
        nav: 导航索引
        occ: 待查找的出现

    Returns:
        按位置排序的出现列表, 不含传入的出现本身
    """
    target = resolve_definition(nav, occ)

    result: list[Occurrence] = []
    for item in nav.occurrences:
        if item.name != occ.name:
            continue
        if item.pos == occ.pos and item.is_definition == occ.is_definition:
            continue

        bound = resolve_definition(nav, item)
        if target is not None and bound is not None:
            if (bound.pos.line, bound.pos.col, bound.scope) != (target.pos.line, target.pos.col, target.scope):
                continue
        elif bound is not target:
            continue
        result.append(item)
    result.sort(key=lambda one: (one.pos.line, one.pos.col))
    return result


def symbol_spans(nav: NavIndex, occ: Occurrence) -> list[tuple[int, int, int]]:
    """
    取重命名需要替换的全部区间

    Args:
        nav: 导航索引
        occ: 光标处的出现

    Returns:
        行号, 列号, 名字长度组成的列表, 去重后按位置排序
    """
    spans = { (occ.pos.line, occ.pos.col, occ.length) }
    for item in references_of(nav, occ):
        spans.add((item.pos.line, item.pos.col, item.length))
    return sorted(spans)


def scope_chain(nav: NavIndex, line: int) -> tuple[str, ...]:
    """
    取指定行所在的作用域链

    Args:
        nav: 导航索引
        line: 行号, 0 起

    Returns:
        由外到内的作用域名元组, 全局位置返回空元组
    """
    by_depth: dict[int, str] = { }
    by_start: dict[int, int] = { }
    for item in nav.scopes:
        if not item.start <= line <= item.end:
            continue

        # 同深度取起点更晚的那个, 即更内层的代码块
        if item.depth not in by_depth or item.start >= by_start[item.depth]:
            by_depth[item.depth] = item.name
            by_start[item.depth] = item.start
    return tuple(by_depth[depth] for depth in sorted(by_depth))


def _visibility_rank(item: Definition, chain: tuple[str, ...], line: int, col: int) -> int | None:
    """
    判断一个定义在指定位置是否可见, 给出排序权重

    Args:
        item: 定义
        chain: 光标处的作用域链
        line: 行号
        col: 列号

    Returns:
        权重, 数字越小越靠前; 不可见时返回 None
    """
    depth = len(item.scope)
    if depth > len(chain) or item.scope != chain[:depth]:
        return None

    at_current = depth == len(chain)
    if item.kind == "param":
        # 参数在嵌套函数里仍然可见, 闭包会沿作用域链向外查找
        return 0 if at_current else 2
    if item.kind == "attr":
        return None

    # 函数和类允许先用后定义, 变量必须写在使用之前
    if item.kind not in ("func", "class") and (item.pos.line, item.pos.col) > (line, col):
        return None
    if at_current:
        return 1
    if depth > 0:
        return 2
    return 3 if item.kind in ("var", "import") else 4


def visible_symbols(nav: NavIndex, line: int, col: int = 0) -> list[str]:
    """
    取指定位置可见的符号, 按参数 局部 外层 全局的顺序排列

    Args:
        nav: 导航索引
        line: 光标所在行, 0 起
        col: 光标所在列, 0 起

    Returns:
        可见符号名列表, 同名只保留最靠前的一处
    """
    chain = scope_chain(nav, line)
    best: dict[str, tuple[int, int]] = { }
    for name, items in nav.definitions.items():
        for order, item in enumerate(items):
            rank = _visibility_rank(item, chain, line, col)
            if rank is None:
                continue
            current = best.get(name)
            if current is None or (rank, order) < current:
                best[name] = (rank, order)
    return sorted(best, key=lambda one: best[one])
