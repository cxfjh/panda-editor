import hashlib
import json
import os
import re
import subprocess
import tempfile
import threading
import time
from functools import partial
from src.utils.config_service import get_config_service
from src.utils.exceptions import safe_log


# 依赖清单文件名, 固定放在解释器同目录
MANIFEST_NAME = "requirements.txt"

# 安装依赖时使用的镜像源, 清华源在多数国内网络下比阿里云快很多
MIRROR_URL = "https://pypi.tuna.tsinghua.edu.cn/simple/"

# 单次 pip 安装允许的最长耗时, 单位秒
INSTALL_TIMEOUT = 1800

# 连续这么久没有新输出就认为下载卡死, 主动结束 pip, 单位秒
IDLE_TIMEOUT = 180

# 安装锁超过这个时间视为上次异常退出遗留, 单位秒
LOCK_TIMEOUT = 2 * 60 * 60

# 安装失败时写进日志的尾部输出行数
_TAIL_LINES = 5

# 当前正在运行的 pip 进程, 供程序退出或用户跳过时强制结束
_current_process: subprocess.Popen | None = None
_process_lock = threading.Lock()

# 依赖清单里的包名, 忽略版本约束与 extras
_RE_NAME = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)")

# 行内注释
_RE_COMMENT = re.compile(r"(^|\s)#.*$")

# 依赖写法里锁定的版本
_RE_PIN = re.compile(r"==\s*([^\s,;]+)")


def normalize_name(name: str) -> str:
    """
    把包名规范成可以互相比较的写法

    Args:
        name: 原始包名, 如 pyside6_scintilla

    Returns:
        小写并把点线统一成横线的包名
    """
    return re.sub(r"[-_.]+", "-", str(name)).lower()


def parse_requirements(path: str) -> list[tuple[str, str]]:
    """
    读取依赖清单里声明的包

    Args:
        path: 依赖清单文件路径

    Returns:
        规范化包名与安装写法的二元组列表, 安装写法保留清单里的版本约束
    """
    items: list[tuple[str, str]] = []
    seen: set[str] = set()
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                text = _RE_COMMENT.sub("", line).strip()
                if not text or text.startswith("-"):
                    continue
                match = _RE_NAME.match(text)
                if not match:
                    continue
                name = normalize_name(match.group(1))
                if name in seen:
                    continue
                seen.add(name)
                items.append((name, text))
    except OSError as e:
        safe_log(f"读取依赖清单失败: {e}")
    return items


def installed_packages(python_path: str) -> dict[str, str]:
    """
    取目标解释器里已经装好的包

    Args:
        python_path: 目标 Python 解释器路径

    Returns:
        规范化包名到版本的映射, 查询失败时返回空字典
    """
    args = [python_path, "-m", "pip", "list", "--format=json", "--disable-pip-version-check"]
    try:
        result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="ignore", timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

        # pip 返回空输出时按空列表处理, 避免 json 解析直接报错
        data = json.loads(result.stdout or "[]")
        found: dict[str, str] = { }
        for item in data:
            name = item.get("name") or ""
            if name:
                found[normalize_name(name)] = str(item.get("version", ""))
        return found
    except Exception as e:
        safe_log(f"查询已安装依赖失败: {e}")
        return { }


def pinned_version(spec: str) -> str:
    """
    取依赖写法里锁定的版本

    Args:
        spec: 依赖写法, 如 altgraph==0.17.5

    Returns:
        版本号, 没有锁定版本时返回空字符串
    """
    match = _RE_PIN.search(spec)
    return match.group(1) if match else ""


def needed_packages(required: list[tuple[str, str]], installed: dict[str, str]) -> list[str]:
    """
    挑出没装或者版本对不上的依赖

    Args:
        required: 依赖清单解析结果
        installed: 已安装的包名与版本

    Returns:
        需要交给 pip 的安装写法列表
    """
    todo: list[str] = []
    for name, spec in required:
        current = installed.get(name)
        if current is None:
            todo.append(spec)
            continue
        pinned = pinned_version(spec)
        if pinned and current != pinned:
            safe_log(f'依赖版本不一致: {name} 当前 {current}, 清单要求 {pinned}', "debug")
            todo.append(spec)
    return todo


def find_manifest(python_path: str) -> str:
    """
    取依赖清单文件路径, 清单与解释器固定在同一目录

    Args:
        python_path: 目标 Python 解释器路径

    Returns:
        清单路径, 解释器同级没有清单时返回空字符串
    """
    path = os.path.join(os.path.dirname(python_path), MANIFEST_NAME)
    return path if os.path.isfile(path) else ""


def _local_ratio(text: str) -> float:
    """
    按 pip 输出阶段估算单包内部进度

    Args:
        text: pip 的一行输出

    Returns:
        0 到 1 的包内进度
    """
    if text.startswith("Successfully installed"):
        return 0.7
    if text.startswith("Installing collected packages"):
        return 0.55
    if text.startswith("Downloading") or text.startswith("Using cached"):
        return 0.4
    if text.startswith("Collecting"):
        return 0.2
    return 0.1


def abort_install() -> None:
    """结束正在运行的 pip, 供程序退出或用户跳过安装时调用"""
    with _process_lock:
        process = _current_process
    if process is None:
        return
    try:
        process.kill()
        safe_log("已请求终止正在运行的依赖安装", "warning")
    except OSError as e:
        safe_log(f"终止依赖安装失败: {e}", "debug")


def _install_one(python_path: str, package: str, progress=None) -> bool:
    """
    安装单个包, pip 输出逐行回传

    Args:
        python_path: 目标 Python 解释器路径
        package: 单个包的安装写法
        progress: 进度回调, 接收 pip 的一行输出与包内 0 到 1 的进度, 可以为 None

    Returns:
        True 表示这个包装成功
    """
    global _current_process

    args = [
        python_path, "-m", "pip", "install",
        "--disable-pip-version-check", "--progress-bar", "off",
        "--timeout", "30", "--retries", "2",
        "-i", MIRROR_URL, package,
    ]

    try:
        process = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="ignore", bufsize=1, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception as e:
        safe_log(f"启动 pip 失败: {e}")
        return False

    safe_log(f"pip 命令: {' '.join(args)}", "debug")

    if process.stdout is None:
        safe_log("读取 pip 输出失败")
        return False

    with _process_lock:
        _current_process = process

    # 长时间没有新输出说明连接卡住了, 看门狗直接结束 pip, 避免无限等待
    stopped_by_watchdog = False

    def kill_for_idle() -> None:
        nonlocal stopped_by_watchdog
        stopped_by_watchdog = True
        try:
            process.kill()
        except OSError:
            pass

    watchdog = threading.Timer(IDLE_TIMEOUT, kill_for_idle)
    watchdog.daemon = True
    watchdog.start()

    tail: list[str] = []
    deadline = time.monotonic() + INSTALL_TIMEOUT
    try:
        for line in process.stdout:
            text = line.strip()
            if not text:
                continue
            tail.append(text)
            if len(tail) > _TAIL_LINES:
                tail.pop(0)
            safe_log(f"pip: {text}", "debug")
            if progress:
                progress(text, _local_ratio(text))

            # 每来一行输出就重置空闲计时
            watchdog.cancel()
            watchdog = threading.Timer(IDLE_TIMEOUT, kill_for_idle)
            watchdog.daemon = True
            watchdog.start()

            if time.monotonic() > deadline:
                process.kill()
                safe_log(f"安装 {package} 超时, 已终止 pip")
                return False
    finally:
        watchdog.cancel()
        with _process_lock:
            if _current_process is process:
                _current_process = None

    if stopped_by_watchdog:
        safe_log(f"安装 {package} 超过 {IDLE_TIMEOUT} 秒没有新输出, 已终止 pip", "warning")
        process.wait()
        return False

    if process.wait() != 0:
        safe_log(f"安装 {package} 失败: {' / '.join(tail)}")
        return False

    return True


def _scaled(progress, base: float, span: float, text: str, ratio: float) -> None:
    """
    把单个包的内部进度换算成整体进度

    Args:
        progress: 整体进度回调
        base: 这个包在整体里的起始进度
        span: 这个包占据的进度区间
        text: pip 的一行输出
        ratio: 这个包内部的 0 到 1 进度
    """
    if progress:
        progress(text, base + span * ratio)


def install_packages(python_path: str, packages: list[str], progress=None) -> bool:
    """
    逐个安装缺少的包, 每装完一个推进一次进度

    Args:
        python_path: 目标 Python 解释器路径
        packages: 安装写法列表, 可以带版本约束
        progress: 进度回调, 接收提示文本与 0 到 1 的进度, 可以为 None

    Returns:
        True 表示全部安装成功
    """
    total = len(packages)
    if not total:
        return True

    safe_log(f"开始安装 {total} 个依赖, 镜像 {MIRROR_URL}", "info")

    for index, package in enumerate(packages):
        # 检查阶段占 10%, 安装阶段占 85%, 剩下 5% 留给收尾提示
        base = 0.1 + 0.85 * index / total
        span = 0.85 / total

        if progress:
            progress(f"正在安装 {package}", base)

        if not _install_one(python_path, package, partial(_scaled, progress, base, span)):
            return False

        if progress:
            progress(f"已完成 {index + 1} 个, 共 {total} 个", base + span)

    safe_log(f"依赖安装完成: {'，'.join(packages)}")
    return True


def _lock_path(python_path: str) -> str:
    """
    按解释器路径生成依赖安装锁文件路径

    Args:
        python_path: 目标 Python 解释器路径

    Returns:
        临时目录下的锁文件路径
    """
    key = hashlib.md5(os.path.abspath(python_path).lower().encode("utf-8")).hexdigest()[:12]
    return os.path.join(tempfile.gettempdir(), f"panda-editor-deps-{key}.lock")


def _acquire_lock(python_path: str) -> str | None:
    """
    获取依赖安装锁, 防止多个实例同时往同一个解释器装依赖

    Args:
        python_path: 目标 Python 解释器路径

    Returns:
        锁文件路径, 已有安装在进行时返回 None
    """
    path = _lock_path(python_path)
    try:
        # 上次异常退出可能留下锁, 超时后直接清掉
        if os.path.exists(path) and time.time() - os.path.getmtime(path) > LOCK_TIMEOUT:
            os.remove(path)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return None
    except OSError as e:
        safe_log(f"创建依赖安装锁失败: {e}", "warning")
        return None
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(f"{os.getpid()} {time.strftime('%Y-%m-%d %H:%M:%S')}")
    return path


def _release_lock(path: str) -> None:
    """
    释放依赖安装锁

    Args:
        path: 锁文件路径
    """
    try:
        os.remove(path)
    except OSError:
        pass


def ensure_runtime_dependencies(progress=None) -> bool:
    """
    按依赖清单补齐目标解释器缺少的库

    Args:
        progress: 进度回调, 接收提示文本与 0 到 1 的进度, 可以为 None

    Returns:
        True 表示依赖齐全或安装成功, False 表示仍有缺失
    """
    python_path = get_config_service().get_app_config("python_path") or ""
    if not python_path or not os.path.isfile(python_path):
        return True

    manifest = find_manifest(python_path)
    if not manifest:
        safe_log("解释器同级没有依赖清单, 跳过自动安装", "warning")
        return True

    required = parse_requirements(manifest)
    if not required:
        return True

    if progress:
        progress("正在检查已安装的依赖", 0.05)
    installed = installed_packages(python_path)
    if not installed:
        safe_log("查询已安装依赖失败, 跳过自动安装")
        return False

    todo = needed_packages(required, installed)
    if not todo:
        safe_log("Python 依赖齐全")
        if progress:
            progress("Python 依赖齐全", 1.0)
        return True

    if progress:
        progress(f"正在安装 {len(todo)} 个依赖, 请稍候", 0.1)

    lock_path = _acquire_lock(python_path)
    if lock_path is None:
        safe_log("已有另一个实例正在安装依赖, 本次跳过", "warning")
        if progress:
            progress("已有另一个实例正在安装依赖, 本次跳过", 1.0)
        return True

    try:
        ok = install_packages(python_path, todo, progress)
    finally:
        _release_lock(lock_path)

    if ok and progress:
        progress("依赖安装完成", 1.0)
    return ok