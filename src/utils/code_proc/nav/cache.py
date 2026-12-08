import threading
from collections import OrderedDict
from src.utils.code_proc.nav.model import NavIndex


# 同一段文本在一次停顿里会被诊断与补全各请求一次, 缓存下来只解析一遍
_LIMIT = 3

# 原文超过这么多字符就不进缓存, 免得几个大文件把内存顶上去
_MAX_CHARS = 500_000

# 键是全文, 值是解析结果, 最近用到的排在末尾
_store: OrderedDict[str, NavIndex] = OrderedDict()

# 诊断已挪到后台线程, 补全仍在界面线程读缓存, 读写都要加锁
_lock = threading.Lock()


def get(source: str) -> NavIndex | None:
    """
    取缓存中的导航索引

    Args:
        source: 中文代码全文

    Returns:
        命中时返回上次的索引并把它挪到最新, 未命中返回 None
    """
    with _lock:
        nav = _store.get(source)
        if nav is None:
            return None
        _store.move_to_end(source)
        return nav


def put(source: str, nav: NavIndex) -> None:
    """
    把新建的导航索引放进缓存

    Args:
        source: 中文代码全文
        nav: 刚建好的索引
    """
    if len(source) > _MAX_CHARS:
        return
    with _lock:
        _store[source] = nav
        _store.move_to_end(source)
        while len(_store) > _LIMIT:
            _store.popitem(last=False)


def clear() -> None:
    """
    清空导航缓存, 语法或插件变化后旧结果不能再复用
    """
    with _lock:
        _store.clear()
