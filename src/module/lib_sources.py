automation_lib = r'''import ctypes
import os
import subprocess
import tempfile
import time
from ctypes import wintypes
import pyautogui
import pyperclip
from PIL import Image


# 关闭故障保护
pyautogui.FAILSAFE = False

# 设置操作间隔时间
pyautogui.PAUSE = 0.1

# 颜色比对支持的常见颜色名
_automation_COLORS = {
    "红": (255, 0, 0),
    "绿": (0, 255, 0),
    "蓝": (0, 0, 255),
    "黄": (255, 255, 0),
    "紫": (128, 0, 128),
    "橙": (255, 165, 0),
    "白": (255, 255, 255),
    "黑": (0, 0, 0),
    "灰": (128, 128, 128),
}


def _automation_mouse_click(clicks=1, interval=0, x=None, y=None, button="左"):
    """
    鼠标单击操作

    参数:
        clicks: 点击次数
        interval: 多次点击间隔时间, 单位秒
        x: x 坐标, 为 None 时点击当前位置
        y: y 坐标, 为 None 时点击当前位置
        button: 鼠标按钮, 可选 '左'/'右'/'中'
    """
    btn_map = { "左": "left", "右": "right", "中": "middle" }
    btn = btn_map.get(button)
    if btn is None:
        print(f"错误: 不支持的鼠标按钮 '{button}'，可选值: '左'/'右'/'中'")
        return
    try:
        if x is None and y is None:
            pyautogui.click(clicks=clicks, interval=interval, button=btn)
        else:
            pyautogui.click(x, y, clicks=clicks, interval=interval, button=btn)
    except Exception as e:
        print(f"鼠标单击时发生错误: {e}")


def _automation_mouse_move(x, y, move_type="屏幕"):
    """
    鼠标移动操作

    参数:
        x: 目标 x 坐标
        y: 目标 y 坐标
        move_type: 移动类型, 可选 '屏幕'/'相对'
    """
    try:
        if move_type == "屏幕":
            pyautogui.moveTo(x, y)
        elif move_type == "相对":
            pyautogui.move(x, y, duration=0.3, tween=pyautogui.easeInOutQuad)  # type: ignore
        else:
            print(f"错误: 不支持的移动类型 '{move_type}'，可选值: '屏幕'/'相对'")
    except Exception as e:
        print(f"鼠标移动时发生错误: {e}")


def _automation_mouse_scroll(clicks=1):
    """
    鼠标滚轮滚动操作

    参数:
        clicks: 滚动次数, 正数向上滚动, 负数向下滚动
    """
    try:
        pyautogui.scroll(clicks)
    except Exception as e:
        print(f"鼠标滚轮滚动时发生错误: {e}")


def _automation_mouse_press(action="按下", button="左"):
    """
    鼠标按下/松开操作

    参数:
        action: 操作类型, 可选 '按下'/'松开'
        button: 鼠标按钮, 可选 '左'/'右'/'中'
    """
    btn_map = { "左": "left", "右": "right", "中": "middle" }
    btn = btn_map.get(button)
    if btn is None:
        print(f"错误: 不支持的鼠标按钮 '{button}'，可选值: '左'/'右'/'中'")
        return
    try:
        if action == "按下":
            pyautogui.mouseDown(button=btn)
        elif action == "松开":
            pyautogui.mouseUp(button=btn)
        else:
            print(f"错误: 不支持的操作 '{action}'，可选值: '按下'/'松开'")
    except Exception as e:
        print(f"鼠标按键操作时发生错误: {e}")


def _automation_mouse_drag(x, y, duration=0.5, button="左"):
    """
    鼠标拖拽操作

    参数:
        x: 目标 x 坐标
        y: 目标 y 坐标
        duration: 拖拽持续时间, 单位秒
        button: 鼠标按钮, 可选 '左'/'右'/'中'
    """
    btn_map = { "左": "left", "右": "right", "中": "middle" }
    btn = btn_map.get(button)
    if btn is None:
        print(f"错误: 不支持的鼠标按钮 '{button}'，可选值: '左'/'右'/'中'")
        return
    try:
        pyautogui.dragTo(x, y, duration=duration, button=btn)
    except Exception as e:
        print(f"鼠标拖拽时发生错误: {e}")


def _automation_mouse_position():
    """
    获取当前鼠标位置

    返回:
        x, y: 当前鼠标坐标
    """
    try:
        return pyautogui.position()
    except Exception as e:
        print(f"获取鼠标位置时发生错误: {e}")
        return None


def _automation_keyboard_hotkey(*keys):
    """
    键盘快捷键操作

    参数:
        keys: 按键组合, 支持多个按键
    """
    try:
        pyautogui.hotkey(*keys)
    except Exception as e:
        print(f"键盘快捷键操作时发生错误: {e}")


def _automation_keyboard_write(text="", index=1, interval=0):
    """
    键盘输入操作

    参数:
        text: 要输入的文本内容
        index: 每次粘贴的字符数
        interval: 每次粘贴间隔时间, 单位秒
    """
    if not text:
        print("警告: 输入文本为空")
        return
    if not isinstance(index, int) or index < 1:
        print(f"错误: 每次字符数必须是大于 0 的整数, 当前为 {index}")
        return
    try:
        old_clip = pyperclip.paste()
    except Exception as e:
        print(f"获取剪贴板内容失败: {e}")
        old_clip = None
    try:
        for i in range(0, len(text), index):
            pyperclip.copy(text[i: i + index])
            pyautogui.hotkey("ctrl", "v")
            time.sleep(interval)
    except Exception as e:
        print(f"键盘输入时发生错误: {e}")
    finally:
        if old_clip is not None:
            try:
                pyperclip.copy(old_clip)
            except Exception as e:
                print(f"恢复剪贴板内容失败: {e}")


def _automation_keyboard_type(text, interval=0):
    """
    模拟键盘逐字输入

    参数:
        text: 要输入的文本
        interval: 每个字符间隔时间, 单位秒
    """
    if not text:
        print("警告: 输入文本为空")
        return
    try:
        pyautogui.typewrite(text, interval=interval)
    except Exception as e:
        print(f"逐字输入时发生错误: {e}")


def _automation_keyboard_press(key, presses=1, interval=0):
    """
    按下指定按键

    参数:
        key: 按键名称, 如 'enter', 'tab', 'esc', 'f1' 等
        presses: 按键次数
        interval: 多次按键间隔时间, 单位秒
    """
    try:
        pyautogui.press(key, presses=presses, interval=interval)
    except Exception as e:
        print(f"按键操作时发生错误: {e}")


def _automation_screenshot(filename="screenshot.png", region=None):
    """
    屏幕截图

    参数:
        filename: 保存文件名
        region: 截图区域, x, y, width, height, 为 None 时截取全屏
    """
    try:
        if region:
            img = pyautogui.screenshot(region=region)
        else:
            img = pyautogui.screenshot()
        img.save(filename)
        print(f"截图已保存: {filename}")
    except Exception as e:
        print(f"截图时发生错误: {e}")


def _automation_find_image(image, confidence=0.9):
    """
    屏幕找图

    参数:
        image: 图片路径
        confidence: 匹配置信度, 0 到 1

    返回:
        locateOnScreen 找到的位置, 失败时回退到默认置信度再找一次
    """
    try:
        return pyautogui.locateOnScreen(image, confidence=confidence)
    except Exception as e:
        if "confidence" not in str(e):
            print(f"找图时发生错误: {e}")
        return pyautogui.locateOnScreen(image)


def _automation_locate_image(image, confidence=0.9):
    """
    在屏幕上查找图片位置

    参数:
        image: 图片路径
        confidence: 匹配置信度, 0-1 之间

    返回:
        x, y, width, height: 图片左上角坐标与宽高, 未找到返回 None
    """
    try:
        box = _automation_find_image(image, confidence)
        return tuple(int(value) for value in box) if box else None
    except Exception as e:
        print(f"查找图片时发生错误: {e}")
        return None


def _automation_click_image(image, clicks=1, confidence=0.9):
    """
    查找并点击图片

    参数:
        image: 图片路径
        clicks: 点击次数
        confidence: 匹配置信度, 0-1 之间
    """
    try:
        box = _automation_find_image(image, confidence)
        if box:
            left, top, width, height = [int(value) for value in box]
            pyautogui.click(left + width // 2, top + height // 2, clicks=clicks)
            return
        print(f"未找到图片: {image}")
    except Exception as e:
        print(f"点击图片时发生错误: {e}")


def _automation_wait_image(image, timeout=10, interval=0.5, confidence=0.9):
    """
    等待图片出现在屏幕上

    参数:
        image: 图片路径
        timeout: 最长等待秒数
        interval: 每次重试的间隔秒数
        confidence: 匹配置信度, 0-1 之间

    返回:
        x, y, width, height: 找到时返回位置, 超时返回 None
    """
    start = time.time()
    while True:
        try:
            box = _automation_find_image(image, confidence)
        except Exception as e:
            print(f"等待图片时发生错误: {e}")
            return None
        if box:
            return tuple(int(value) for value in box)
        if time.time() - start >= timeout:
            print(f"等待 {timeout} 秒仍未找到图片: {image}")
            return None
        time.sleep(interval)


def _automation_wait(seconds=1):
    """
    等待一段时间

    参数:
        seconds: 等待的秒数, 支持小数, 如 0.5
    """
    try:
        time.sleep(max(0.0, float(seconds)))
    except Exception as e:
        print(f"等待时发生错误: {e}")


def _automation_get_clipboard():
    """
    读取剪贴板里的文本

    返回:
        str: 剪贴板文本, 失败返回空字符串
    """
    try:
        return pyperclip.paste() or ""
    except Exception as e:
        print(f"读取剪贴板失败: {e}")
        return ""


def _automation_set_clipboard(text=""):
    """
    把文本写入剪贴板

    参数:
        text: 要写入的文本
    """
    try:
        pyperclip.copy(str(text))
    except Exception as e:
        print(f"写入剪贴板失败: {e}")


def _automation_screen_size():
    """
    获取屏幕宽高

    返回:
        width, height: 屏幕宽度与高度, 单位为像素, 失败返回 None
    """
    try:
        width, height = pyautogui.size()
        return int(width), int(height)
    except Exception as e:
        print(f"获取屏幕尺寸失败: {e}")
        return None


def _automation_parse_color(color):
    """
    把颜色写成文本或元组, 统一转成红绿蓝三个整数

    参数:
        color: 支持 "255,0,0"、常见颜色名如 红 绿 蓝, 也支持 (255, 0, 0)

    返回:
        r, g, b: 三个 0-255 的整数
    """
    if isinstance(color, (tuple, list)) and len(color) == 3:
        return tuple(int(value) for value in color)  # type: ignore
    text = str(color).strip()
    named = _automation_COLORS.get(text)
    if named:
        return named
    parts = [item for item in text.replace("，", ",").replace(" ", ",").split(",") if item]
    if len(parts) != 3:
        raise ValueError(f"颜色写法不对: {color}")
    return tuple(int(item) for item in parts)


def _automation_pixel_color(x, y):
    """
    读取屏幕上某一点的颜色

    参数:
        x: 横坐标
        y: 纵坐标

    返回:
        r, g, b: 红绿蓝三个分量, 取值 0-255, 失败返回 None
    """
    try:
        red, green, blue = pyautogui.pixel(int(x), int(y))
        return int(red), int(green), int(blue)
    except Exception as e:
        print(f"读取颜色失败: {e}")
        return None


def _automation_pixel_matches(x, y, color, tolerance=10):
    """
    判断某一点的颜色是否与目标颜色接近

    参数:
        x: 横坐标
        y: 纵坐标
        color: 目标颜色, 可写 "255,0,0" 或 红 绿 蓝 等名称
        tolerance: 允许偏差, 0-255, 越大越宽松, 默认 10

    返回:
        bool: 颜色接近返回 True, 否则 False
    """
    try:
        red, green, blue = _automation_parse_color(color)
        matched = pyautogui.pixelMatchesColor(int(x), int(y), (red, green, blue), tolerance=int(tolerance))
        return bool(matched)
    except Exception as e:
        print(f"颜色比对失败: {e}")
        return False


def _automation_key_down(key):
    """
    按住指定按键不放

    参数:
        key: 按键名称, 如 shift, a, 空格
    """
    try:
        pyautogui.keyDown(str(key))
    except Exception as e:
        print(f"按住按键失败: {e}")


def _automation_key_up(key):
    """
    松开指定按键

    参数:
        key: 按键名称, 与按住时保持一致
    """
    try:
        pyautogui.keyUp(str(key))
    except Exception as e:
        print(f"松开按键失败: {e}")


def _automation_find_color(x, y, width, height, color, tolerance=10):
    """
    在屏幕区域内查找颜色

    参数:
        x: 区域左上角横坐标
        y: 区域左上角纵坐标
        width: 区域宽度
        height: 区域高度
        color: 目标颜色, 可写 "255,0,0" 或 红 绿 蓝 等名称
        tolerance: 允许偏差, 0-255, 越大越宽松, 默认 10

    返回:
        list: 命中点的横纵坐标, 没找到返回 None
    """
    try:
        left, top = int(x), int(y)
        image = pyautogui.screenshot(region=(left, top, int(width), int(height)))
        target = _automation_parse_color(color)
        limit = int(tolerance)
        pixels = image.load()
        for offset_x in range(image.width):
            for offset_y in range(image.height):
                red, green, blue = pixels[offset_x, offset_y][:3]
                if abs(red - target[0]) <= limit and abs(green - target[1]) <= limit and abs(blue - target[2]) <= limit:
                    return [left + offset_x, top + offset_y]
        return None
    except Exception as e:
        print(f"查找颜色失败: {e}")
        return None


def _automation_wait_color(x, y, width, height, color, tolerance=10, timeout=10, interval=0.5):
    """
    等待屏幕区域里出现指定颜色

    参数:
        x: 区域左上角横坐标
        y: 区域左上角纵坐标
        width: 区域宽度
        height: 区域高度
        color: 目标颜色
        tolerance: 允许偏差, 默认 10
        timeout: 最长等待秒数, 默认 10
        interval: 每次检测间隔秒数, 默认 0.5

    返回:
        list: 命中点的横纵坐标, 超时返回 None
    """
    try:
        deadline = time.time() + float(timeout)
        while True:
            found = _automation_find_color(x, y, width, height, color, tolerance)
            if found is not None:
                return found
            if time.time() >= deadline:
                return None
            time.sleep(float(interval))
    except Exception as e:
        print(f"等待颜色失败: {e}")
        return None


# Windows 自带 OCR 的 PowerShell 脚本, 通过 WinRT 调用 Windows.Media.Ocr
_automation_OCR_SCRIPT = r"""
param([string]$ImagePath)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and
    $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

function Await($Operation, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $task = $asTask.Invoke($null, @($Operation))
    $task.Wait(-1) | Out-Null
    $task.Result
}

[Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime] | Out-Null
[Windows.Storage.FileAccessMode, Windows.Storage, ContentType=WindowsRuntime] | Out-Null
[Windows.Storage.Streams.IRandomAccessStream, Windows.Storage, ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrResult, Windows.Media.Ocr, ContentType=WindowsRuntime] | Out-Null

$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImagePath)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) {
    Write-Error 'No OCR language pack available'
    exit 1
}
$result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
$result.Lines | ForEach-Object { $_.Text }
"""


def _automation_ocr(source):
    """
    识别图片中的文字, 使用 Windows 自带 OCR

    参数:
        source: 图片路径或图片对象

    返回:
        str: 识别出的文本, 失败返回空字符串
    """
    temp_files = []
    try:
        if isinstance(source, Image.Image):
            handle, image_path = tempfile.mkstemp(suffix=".png")
            os.close(handle)
            temp_files.append(image_path)
            source.save(image_path)
        else:
            image_path = str(source or "").strip()
        if not image_path or not os.path.exists(image_path):
            print(f"错误: 找不到要识别的图片 {image_path}")
            return ""
        handle, script_path = tempfile.mkstemp(suffix=".ps1")
        os.close(handle)
        temp_files.append(script_path)
        with open(script_path, "w", encoding="utf-8-sig") as file:
            file.write(_automation_OCR_SCRIPT)
        process = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script_path, image_path],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=120,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if process.returncode != 0:
            detail = (process.stderr or "").strip()
            print(f"OCR 识别失败: {detail or '未知错误'}")
            return ""
        return (process.stdout or "").strip()
    except Exception as e:
        print(f"OCR 识别时发生错误: {e}")
        return ""
    finally:
        for path in temp_files:
            try:
                os.remove(path)
            except Exception as e:
                print(f"删除临时文件 {path} 时发生错误: {e}")


def _automation_all_windows():
    """
    枚举所有可见且有标题的窗口

    返回:
        list: 每项含 标题 句柄 进程ID, 失败返回空列表
    """
    try:
        user32 = ctypes.windll.user32
        user32.IsWindowVisible.argtypes = [wintypes.HWND]
        user32.IsWindowVisible.restype = wintypes.BOOL
        user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
        user32.GetWindowTextLengthW.restype = ctypes.c_int
        user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetWindowTextW.restype = ctypes.c_int
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        user32.EnumWindows.restype = wintypes.BOOL
        result = []
        callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def callback(hwnd):
            try:
                if not user32.IsWindowVisible(hwnd):
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                if length <= 0:
                    return True
                buffer = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buffer, length + 1)
                title = buffer.value.strip()
                if not title:
                    return True
                pid = wintypes.DWORD(0)
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                result.append({ "标题": title, "句柄": int(hwnd), "进程ID": int(pid.value) })
            except Exception as err:
                print(f"获取窗口信息失败: {err}")
            return True

        user32.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
        user32.EnumWindows(callback_type(callback), 0)
        return result
    except Exception as e:
        print(f"枚举窗口失败: {e}")
        return []


def _automation_find_window(title):
    """
    按标题查找窗口句柄, 不区分大小写包含匹配

    参数:
        title: 窗口标题片段

    返回:
        int: 窗口句柄, 未找到返回 None
    """
    text = str(title or "").strip().lower()
    if not text:
        return None
    for window in _automation_all_windows():
        if text in window["标题"].lower():
            return window["句柄"]
    return None


def _automation_window_screenshot(title, filename="window.png"):
    """
    截取指定窗口的画面并保存

    参数:
        title: 窗口标题, 不区分大小写包含匹配
        filename: 保存文件名

    返回:
        str: 保存路径, 失败返回空字符串
    """
    try:
        hwnd = _automation_find_window(title)
        if not hwnd:
            print(f"未找到窗口: {title}")
            return ""

        class RECT(ctypes.Structure):
            _fields_ = [
                ("left", wintypes.LONG),
                ("top", wintypes.LONG),
                ("right", wintypes.LONG),
                ("bottom", wintypes.LONG),
            ]

        user32 = ctypes.windll.user32
        user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
        user32.GetWindowRect.restype = wintypes.BOOL
        rect = RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            print(f"获取窗口位置失败: {title}")
            return ""
        width = int(rect.right - rect.left)
        height = int(rect.bottom - rect.top)
        if width <= 0 or height <= 0:
            print("错误: 窗口尺寸无效, 可能已最小化")
            return ""
        image = pyautogui.screenshot(region=(int(rect.left), int(rect.top), width, height))
        image.save(str(filename))
        return str(filename)
    except Exception as e:
        print(f"窗口截图时发生错误: {e}")
        return ""


def _automation_parse_hotkey(keys):
    """
    解析组合键文本

    参数:
        keys: 组合键文本, 如 ctrl+alt+a

    返回:
        tuple: 修饰键与虚拟键码, 解析失败返回 None
    """
    modifier_map = {
        "ctrl": 0x0002,
        "control": 0x0002,
        "alt": 0x0001,
        "shift": 0x0004,
        "win": 0x0008,
        "windows": 0x0008,
    }
    tokens = [item.strip().lower() for item in str(keys or "").replace("＋", "+").split("+") if item.strip()]
    if not tokens:
        print("错误: 热键不能为空")
        return None
    modifiers = 0
    virtual_key = None
    for token in tokens:
        if token in modifier_map:
            modifiers |= modifier_map[token]
        elif len(token) == 1:
            virtual_key = ord(token.upper())
        else:
            print(f"错误: 不支持的按键 '{token}'")
            return None
    if virtual_key is None:
        print("错误: 热键必须包含一个主按键, 如 ctrl+alt+a")
        return None
    return modifiers, virtual_key


def _automation_wait_hotkey(keys, timeout=10):
    """
    等待组合热键被按下

    参数:
        keys: 组合键文本, 如 ctrl+alt+a
        timeout: 最长等待秒数

    返回:
        bool: 按时触发返回 True, 超时返回 False
    """
    parsed = _automation_parse_hotkey(keys)
    if parsed is None:
        return False
    modifiers, virtual_key = parsed
    user32 = ctypes.windll.user32
    hotkey_id = 1
    user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    user32.RegisterHotKey.restype = wintypes.BOOL
    user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.UnregisterHotKey.restype = wintypes.BOOL
    user32.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
    user32.PeekMessageW.restype = wintypes.BOOL
    user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.TranslateMessage.restype = wintypes.BOOL
    user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.DispatchMessageW.restype = wintypes.LPARAM
    if not user32.RegisterHotKey(None, hotkey_id, modifiers, virtual_key):
        print(f"注册热键失败: {keys}, 可能已被其他程序占用")
        return False
    try:
        message = wintypes.MSG()
        deadline = time.time() + max(0.0, float(timeout))
        while time.time() < deadline:
            if user32.PeekMessageW(ctypes.byref(message), None, 0, 0, 1):  # PM_REMOVE
                if message.message == 0x0312:  # WM_HOTKEY
                    return True
                user32.TranslateMessage(ctypes.byref(message))
                user32.DispatchMessageW(ctypes.byref(message))
            time.sleep(0.01)
        return False
    except Exception as e:
        print(f"等待热键时发生错误: {e}")
        return False
    finally:
        user32.UnregisterHotKey(None, hotkey_id)


def _automation_monitor_list():
    """
    列出所有显示器的位置与尺寸

    返回:
        list: 每项含 x y 宽 高, 失败返回空列表
    """
    try:
        class RECT(ctypes.Structure):
            _fields_ = [
                ("left", wintypes.LONG),
                ("top", wintypes.LONG),
                ("right", wintypes.LONG),
                ("bottom", wintypes.LONG),
            ]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("rcMonitor", RECT),
                ("rcWork", RECT),
                ("dwFlags", wintypes.DWORD),
            ]

        user32 = ctypes.windll.user32
        user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]
        user32.GetMonitorInfoW.restype = wintypes.BOOL
        user32.EnumDisplayMonitors.restype = wintypes.BOOL
        monitors = []
        callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, ctypes.c_void_p, wintypes.HDC, ctypes.POINTER(RECT), wintypes.LPARAM)

        def callback(hmonitor):
            try:
                info = MONITORINFO()
                info.cbSize = ctypes.sizeof(MONITORINFO)
                if user32.GetMonitorInfoW(hmonitor, ctypes.byref(info)):
                    rect = info.rcMonitor
                    monitors.append(
                        {
                            "x": int(rect.left),
                            "y": int(rect.top),
                            "宽": int(rect.right - rect.left),
                            "高": int(rect.bottom - rect.top),
                        },
                    )
            except Exception as err:
                print(f"获取显示器信息失败: {err}")
            return True

        user32.EnumDisplayMonitors.argtypes = [wintypes.HDC, ctypes.POINTER(RECT), callback_type, wintypes.LPARAM]
        user32.EnumDisplayMonitors(None, None, callback_type(callback), 0)
        return monitors
    except Exception as e:
        print(f"获取显示器列表失败: {e}")
        return []


def _automation_mouse_trail(x, y, duration=0.5):
    """
    按平滑轨迹把鼠标移动到目标位置

    参数:
        x: 目标横坐标
        y: 目标纵坐标
        duration: 移动过程持续秒数
    """
    try:
        pyautogui.moveTo(int(x), int(y), duration=max(0.0, float(duration)), tween=pyautogui.easeInOutQuad)  # type: ignore
    except Exception as e:
        print(f"鼠标轨迹移动时发生错误: {e}")


def _automation_operations() -> dict:
    """
    返回本库的操作表

    返回:
        操作名到处理函数的映射
    """
    return {
        "鼠标单击": _automation_mouse_click,
        "鼠标移动": _automation_mouse_move,
        "鼠标滚轮": _automation_mouse_scroll,
        "鼠标按键": _automation_mouse_press,
        "鼠标拖拽": _automation_mouse_drag,
        "获取鼠标位置": _automation_mouse_position,
        "键盘快捷键": _automation_keyboard_hotkey,
        "键盘输入": _automation_keyboard_write,
        "逐字输入": _automation_keyboard_type,
        "按键": _automation_keyboard_press,
        "截图": _automation_screenshot,
        "屏幕尺寸": _automation_screen_size,
        "查找图片": _automation_locate_image,
        "点击图片": _automation_click_image,
        "等待图片": _automation_wait_image,
        "读取颜色": _automation_pixel_color,
        "颜色比对": _automation_pixel_matches,
        "查找颜色": _automation_find_color,
        "等待颜色": _automation_wait_color,
        "按住按键": _automation_key_down,
        "松开按键": _automation_key_up,
        "等待": _automation_wait,
        "读取剪贴板": _automation_get_clipboard,
        "写入剪贴板": _automation_set_clipboard,
        "OCR识别": _automation_ocr,
        "窗口截图": _automation_window_screenshot,
        "等待热键": _automation_wait_hotkey,
        "显示器列表": _automation_monitor_list,
        "鼠标轨迹": _automation_mouse_trail,
    }


def _automation_describe() -> list:
    """
    列出本库支持的操作

    Returns:
        操作名列表, 按注册顺序
    """
    return list(_automation_operations())


def automation_lib(operation, *args):
    """
    自动化操作统一入口

    参数:
        operation: 操作名称
        args: 操作参数

    返回:
        操作结果, 未知操作或出错时返回 False
    """
    try:
        operation_func = _automation_operations().get(operation)
        if operation_func:
            return operation_func(*args)  # type: ignore
        else:
            print(f"错误: 未知的自动化操作 '{operation}'")
            return False
    except Exception as e:
        print(f"执行自动化操作 '{operation}' 时发生错误: {e}")
        return False
'''

concurrent_lib = r'''import asyncio
import concurrent.futures
import queue
import threading
import time


def _concurrent_run_thread(fun, args=()):
    """
    创建并启动单个线程

    参数:
        fun: 要执行的函数
        args: 函数参数元组, 默认空元组

    返回:
        Thread: 创建的线程对象
    """
    try:
        t = threading.Thread(target=fun, args=args, daemon=True)
        t.start()
        return t
    except Exception as e:
        print(f"创建线程时发生错误: {e}")
        return None


def _concurrent_run_threads(funcs, args_list=None):
    """
    运行多个线程

    参数:
        funcs: 函数列表
        args_list: 参数列表, 每个函数对应一组参数, 可选

    返回:
        list: 线程对象列表
    """
    try:
        threads = []

        # 如果没有提供参数列表使用空元组
        if args_list is None:
            args_list = [() for _ in funcs]

        # 确保参数列表长度与函数列表一致
        while len(args_list) < len(funcs):
            args_list.append(())

        for fun, args in zip(funcs, args_list):
            t = threading.Thread(
                target=fun,
                args=args if isinstance(args, tuple) else tuple(args),
                daemon=True,
            )
            t.start()
            threads.append(t)

        return threads
    except Exception as e:
        print(f"运行多线程时发生错误: {e}")
        return []


def _concurrent_run_thread_result(fun, args=()):
    """
    运行线程并获取返回值

    参数:
        fun: 要执行的函数
        args: 函数参数元组

    返回:
        任意类型: 函数返回值
    """
    result = [None]
    error = [None]

    def _concurrent_wrapper():
        """执行原函数并把返回值或异常存入外部列表"""
        try:
            result[0] = fun(*args)
        except Exception as e:
            error[0] = e  # type: ignore

    t = threading.Thread(target=_concurrent_wrapper, daemon=True)
    t.start()
    t.join()  # 等待线程完成
    if error[0] is not None:
        print(f"线程执行发生错误: {error[0]}")
        return None
    return result[0]


async def _concurrent_run_async_internal(funcs):
    """
    内部异步运行函数

    参数:
        funcs: 异步函数列表
    """
    tasks = [asyncio.create_task(func()) for func in funcs]
    await asyncio.gather(*tasks)


def _concurrent_run_async(funcs):
    """
    运行多个异步函数

    参数:
        funcs: 异步函数列表
    """
    try:
        asyncio.run(_concurrent_run_async_internal(funcs))
    except Exception as e:
        print(f"运行异步任务时发生错误: {e}")


def _concurrent_run_async_result(funcs):
    """
    运行异步函数并获取返回值

    参数:
        funcs: 异步函数列表

    返回:
        list: 所有异步函数的返回值列表
    """

    async def _concurrent_gather_results():
        """
        汇集全部异步任务的返回值

        返回:
            所有异步函数返回值组成的列表
        """
        tasks = [asyncio.create_task(func()) for func in funcs]
        return await asyncio.gather(*tasks)

    try:
        return asyncio.run(_concurrent_gather_results())
    except Exception as e:
        print(f"运行异步任务并获取结果时发生错误: {e}")
        return []


def _concurrent_sleep_thread(seconds):
    """
    线程休眠

    参数:
        seconds: 休眠时间, 单位秒
    """
    try:
        time.sleep(seconds)
    except Exception as e:
        print(f"线程休眠时发生错误: {e}")


def _concurrent_sleep_async(seconds):
    """
    异步休眠

    参数:
        seconds: 休眠时间, 单位秒
    """
    try:
        time.sleep(seconds)
    except Exception as e:
        print(f"异步休眠时发生错误: {e}")


def _concurrent_start_timer(interval, fun, args=(), repeat=False) -> threading.Timer | None:
    """
    创建定时器

    参数:
        interval: 间隔时间, 单位秒
        fun: 要执行的函数
        args: 函数参数元组
        repeat: 是否重复执行, 默认 False 只执行一次

    返回:
        Timer: 定时器对象, 可交给取消定时器停止
    """
    stop_event = threading.Event()
    state = { "current": None }

    def _concurrent_tick():
        """执行一次定时任务, 按需安排下一次"""
        if stop_event.is_set():
            return
        try:
            fun(*args)
        except Exception as err:
            print(f"定时器执行时发生错误: {err}")
        if repeat and not stop_event.is_set():
            _concurrent_schedule()

    def _concurrent_schedule():
        """安排下一次定时器触发"""
        t = threading.Timer(interval, _concurrent_tick)
        t.daemon = True
        t._cn_stop = stop_event  # type: ignore
        t._cn_state = state  # type: ignore
        state["current"] = t  # type: ignore
        t.start()

    try:
        _concurrent_schedule()
        return state["current"]
    except Exception as e:
        print(f"创建定时器时发生错误: {e}")
        return None


def _concurrent_start_repeat_timer(interval, fun, args=(), repeat=True):
    """
    创建重复定时器

    参数:
        interval: 间隔时间, 单位秒
        fun: 要执行的函数
        args: 函数参数元组
        repeat: 是否重复执行, 默认 True

    返回:
        Timer: 定时器对象
    """
    return _concurrent_start_timer(interval, fun, args, repeat)


def _concurrent_stop_timer(timer):
    """
    取消定时器

    参数:
        timer: 定时器或重复定时器返回的定时器对象
    """
    if timer is None:
        print("错误: 没有可取消的定时器, 请先用「定时器」或「重复定时器」的返回值")
        return
    try:
        stop_event = getattr(timer, "_cn_stop", None)
        if stop_event is not None:
            stop_event.set()  # type: ignore
        state = getattr(timer, "_cn_state", None)
        pending = state.get("current") if state else None  # type: ignore
        if pending is not None:
            pending.cancel()  # type: ignore
        timer.cancel()
    except Exception as e:
        print(f"取消定时器时发生错误: {e}")


def _concurrent_create_lock():
    """
    创建线程锁, 多个线程修改同一个变量时用它避免冲突

    返回:
        threading.Lock: 锁对象, 交给加锁与解锁使用
    """
    return threading.Lock()


def _concurrent_lock_acquire(lock, timeout=None):
    """
    加锁, 锁被别人占着时会在这里等待

    参数:
        lock: 锁对象
        timeout: 最长等待秒数, 不填则一直等

    返回:
        bool: 拿到锁返回 True, 等待超时返回 False
    """
    try:
        if timeout is None:
            lock.acquire()
            return True
        return bool(lock.acquire(timeout=float(timeout)))
    except Exception as e:
        print(f"加锁失败: {e}")
        return False


def _concurrent_lock_release(lock):
    """
    解锁, 交还给其他线程

    参数:
        lock: 锁对象
    """
    try:
        lock.release()
    except Exception as e:
        print(f"解锁失败: {e}")


def _concurrent_join_thread(thread, timeout=None):
    """
    等待线程结束

    参数:
        thread: 线程对象
        timeout: 最长等待秒数, 不填时一直等

    返回:
        bool: True 表示线程已经结束
    """
    try:
        thread.join(timeout if timeout is not None else None)
        return not thread.is_alive()
    except Exception as e:
        print(f"等待线程失败: {e}")
        return False


def _concurrent_thread_alive(thread):
    """
    判断线程是否还在运行

    参数:
        thread: 线程对象

    返回:
        bool: True 表示线程还在运行
    """
    try:
        return bool(thread.is_alive())
    except Exception as e:
        print(f"判断线程状态失败: {e}")
        return False


def _concurrent_create_queue(maxsize=0):
    """
    创建线程队列

    参数:
        maxsize: 队列最大长度, 0 表示不限制, 默认 0

    返回:
        queue.Queue: 队列对象
    """
    return queue.Queue(maxsize=int(maxsize))


def _concurrent_queue_put(queue_obj, item):
    """
    把数据放进队列

    参数:
        queue_obj: 队列对象
        item: 要放入的数据
    """
    try:
        queue_obj.put(item)
    except Exception as e:
        print(f"放入队列失败: {e}")


def _concurrent_queue_get(queue_obj, timeout=None):
    """
    从队列取出数据, 队列为空时会等待

    参数:
        queue_obj: 队列对象
        timeout: 最长等待秒数, 不填时一直等

    返回:
        object: 取出的数据, 超时返回 None
    """
    try:
        return queue_obj.get() if timeout is None else queue_obj.get(timeout=float(timeout))
    except queue.Empty:
        return None
    except Exception as e:
        print(f"取出队列失败: {e}")
        return None


def _concurrent_queue_size(queue_obj):
    """
    获取队列里的数据数量

    参数:
        queue_obj: 队列对象

    返回:
        int: 数据数量
    """
    try:
        return int(queue_obj.qsize())
    except Exception as e:
        print(f"读取队列长度失败: {e}")
        return 0


def _concurrent_create_event():
    """
    创建线程事件

    返回:
        threading.Event: 事件对象
    """
    return threading.Event()


def _concurrent_wait_event(event, timeout=None):
    """
    等待事件被触发

    参数:
        event: 事件对象
        timeout: 最长等待秒数, 不填时一直等

    返回:
        bool: True 表示事件已触发
    """
    try:
        return bool(event.wait(timeout if timeout is not None else None))
    except Exception as e:
        print(f"等待事件失败: {e}")
        return False


def _concurrent_set_event(event):
    """
    触发事件, 唤醒所有等待它的线程

    参数:
        event: 事件对象
    """
    try:
        event.set()
    except Exception as e:
        print(f"触发事件失败: {e}")


def _concurrent_args_tuple(args):
    """
    把任务参数统一成元组

    参数:
        args: 任务参数, 可以是元组, 列表或单个值

    返回:
        tuple: 参数元组
    """
    if args is None:
        return ()
    if isinstance(args, tuple):
        return args
    try:
        return tuple(args)
    except TypeError:
        return (args,)


def _concurrent_create_thread_pool(max_workers=4):
    """
    创建线程池, 适合一次提交多个小任务

    参数:
        max_workers: 最多同时运行的线程数, 默认 4

    返回:
        ThreadPoolExecutor: 线程池对象, 失败返回 None
    """
    try:
        return concurrent.futures.ThreadPoolExecutor(max_workers=int(max_workers))
    except Exception as e:
        print(f"创建线程池失败: {e}")
        return None


def _concurrent_submit_thread_task(pool, func, args=()):
    """
    提交一个任务到线程池

    参数:
        pool: 线程池对象
        func: 要执行的函数
        args: 函数参数, 不是元组时会自动转成元组

    返回:
        Future: 任务对象, 交给等待线程池任务取结果
    """
    try:
        if pool is None:
            print("错误: 线程池为空, 请先用「创建线程池」的返回值")
            return None
        return pool.submit(func, *_concurrent_args_tuple(args))
    except Exception as e:
        print(f"提交线程池任务失败: {e}")
        return None


def _concurrent_wait_thread_task(future, timeout=None):
    """
    等待线程池任务结束并取回结果

    参数:
        future: 提交任务时返回的任务对象
        timeout: 最长等待秒数, 不填则一直等

    返回:
        任意类型: 任务返回值, 超时或出错返回 None
    """
    try:
        if future is None:
            print("错误: 任务对象为空, 请先用「提交线程池任务」的返回值")
            return None
        wait = None if timeout is None else float(timeout)
        return future.result(wait)
    except concurrent.futures.TimeoutError:
        print(f"等待线程池任务超时, 已等待 {timeout} 秒")
        return None
    except Exception as e:
        print(f"等待线程池任务失败: {e}")
        return None


def _concurrent_cancel_thread_task(future):
    """
    取消还没开始执行的线程池任务

    参数:
        future: 提交任务时返回的任务对象

    返回:
        bool: 取消成功返回 True, 已经开始或已结束返回 False
    """
    try:
        if future is None:
            print("错误: 任务对象为空, 请先用「提交线程池任务」的返回值")
            return False
        return bool(future.cancel())
    except Exception as e:
        print(f"取消线程池任务失败: {e}")
        return False


def _concurrent_shutdown_thread_pool(pool, wait=True):
    """
    关闭线程池, 关闭后不能再提交任务

    参数:
        pool: 线程池对象
        wait: 是否等已有任务执行完, 默认 True
    """
    try:
        if pool is None:
            print("错误: 线程池为空, 无需关闭")
            return
        pool.shutdown(wait=bool(wait))
    except Exception as e:
        print(f"关闭线程池失败: {e}")


def _concurrent_create_semaphore(value=1):
    """
    创建信号量, 用来限制同时访问某个资源的线程数量

    参数:
        value: 初始可用的许可数量, 默认 1

    返回:
        threading.Semaphore: 信号量对象, 失败返回 None
    """
    try:
        return threading.Semaphore(int(value))
    except Exception as e:
        print(f"创建信号量失败: {e}")
        return None


def _concurrent_semaphore_acquire(sem, timeout=None):
    """
    获取一个信号量许可, 没有许可时会等待

    参数:
        sem: 信号量对象
        timeout: 最长等待秒数, 不填则一直等

    返回:
        bool: 拿到许可返回 True, 超时返回 False
    """
    try:
        if sem is None:
            print("错误: 信号量为空, 请先用「创建信号量」的返回值")
            return False
        if timeout is None:
            return bool(sem.acquire())
        return bool(sem.acquire(timeout=float(timeout)))
    except Exception as e:
        print(f"获取信号量失败: {e}")
        return False


def _concurrent_semaphore_release(sem):
    """
    释放一个信号量许可

    参数:
        sem: 信号量对象
    """
    try:
        if sem is None:
            print("错误: 信号量为空, 请先用「创建信号量」的返回值")
            return
        sem.release()
    except Exception as e:
        print(f"释放信号量失败: {e}")


def _concurrent_create_condition():
    """
    创建条件变量, 用来让线程等待某个条件成立

    返回:
        threading.Condition: 条件变量对象
    """
    return threading.Condition()


def _concurrent_condition_wait(cond, timeout=None):
    """
    等待条件成立, 等待前要先用加锁锁住条件变量

    参数:
        cond: 条件变量对象
        timeout: 最长等待秒数, 不填则一直等

    返回:
        bool: 被通知返回 True, 超时返回 False
    """
    try:
        if cond is None:
            print("错误: 条件变量为空, 请先用「创建条件变量」的返回值")
            return False
        with cond:
            if timeout is None:
                return bool(cond.wait())
            return bool(cond.wait(timeout=float(timeout)))
    except Exception as e:
        print(f"等待条件失败: {e}")
        return False


def _concurrent_condition_notify(cond, alls=False):
    """
    通知等待中的线程

    参数:
        cond: 条件变量对象
        all: 是否唤醒全部线程, 默认 False 只唤醒一个
    """
    try:
        if cond is None:
            print("错误: 条件变量为空, 请先用「创建条件变量」的返回值")
            return
        with cond:
            if alls:
                cond.notify_all()
            else:
                cond.notify()
    except Exception as e:
        print(f"通知条件失败: {e}")


def _concurrent_operations() -> dict:
    """
    返回本库的操作表

    返回:
        操作名到处理函数的映射
    """
    return {
        "创建线程": _concurrent_run_thread,
        "线程": _concurrent_run_threads,
        "线程返回": _concurrent_run_thread_result,
        "线程休眠": _concurrent_sleep_thread,
        "定时器": _concurrent_start_timer,
        "重复定时器": _concurrent_start_repeat_timer,
        "取消定时器": _concurrent_stop_timer,
        "异步": _concurrent_run_async,
        "异步返回": _concurrent_run_async_result,
        "异步休眠": _concurrent_sleep_async,
        "创建锁": _concurrent_create_lock,
        "加锁": _concurrent_lock_acquire,
        "解锁": _concurrent_lock_release,
        "等待线程": _concurrent_join_thread,
        "线程是否运行": _concurrent_thread_alive,
        "创建队列": _concurrent_create_queue,
        "放入队列": _concurrent_queue_put,
        "取出队列": _concurrent_queue_get,
        "队列大小": _concurrent_queue_size,
        "创建事件": _concurrent_create_event,
        "等待事件": _concurrent_wait_event,
        "触发事件": _concurrent_set_event,
        "创建线程池": _concurrent_create_thread_pool,
        "提交线程池任务": _concurrent_submit_thread_task,
        "等待线程池任务": _concurrent_wait_thread_task,
        "取消线程池任务": _concurrent_cancel_thread_task,
        "关闭线程池": _concurrent_shutdown_thread_pool,
        "创建信号量": _concurrent_create_semaphore,
        "获取信号量": _concurrent_semaphore_acquire,
        "释放信号量": _concurrent_semaphore_release,
        "创建条件变量": _concurrent_create_condition,
        "等待条件": _concurrent_condition_wait,
        "通知条件": _concurrent_condition_notify,
    }


def _concurrent_describe() -> list:
    """
    列出本库支持的操作

    Returns:
        操作名列表, 按注册顺序
    """
    return list(_concurrent_operations())


def concurrent_lib(operation, *args):
    """
    并发操作统一入口

    参数:
        operation: 操作名称
        args: 操作参数

    返回:
        操作结果, 未知操作或出错时返回 False
    """
    try:
        operation_func = _concurrent_operations().get(operation)
        if operation_func:
            return operation_func(*args)  # type: ignore
        else:
            print(f"错误: 未知的并发操作 '{operation}'")
            return False
    except Exception as e:
        print(f"执行并发操作 '{operation}' 时发生错误: {e}")
        return False
'''

document_lib = r'''import csv
import hashlib
import json
import msvcrt
import os
import shutil
import statistics
import sys
import tempfile
import time
import zipfile


def _document_append_file(filename, content, encoding="utf-8"):
    """
    追加文件内容

    参数:
        filename: 文件路径, 支持相对路径和绝对路径
        content: 要追加的内容
        encoding: 文本编码, 默认 utf-8
    """
    try:
        dir_path = os.path.dirname(filename)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)  # type: ignore
        with open(filename, "a", encoding=encoding) as f:
            f.write(content)
    except Exception as e:
        print(f"追加文件 {filename} 时发生错误: {e}")


def _document_delete_file(filename):
    """
    删除文件

    参数:
        filename: 文件路径
    """
    try:
        if not os.path.exists(filename):
            print(f"警告: 文件 {filename} 不存在")
            return
        os.remove(filename)
    except FileNotFoundError:
        print(f"错误: 文件 {filename} 不存在")
    except PermissionError:
        print(f"错误: 文件 {filename} 正在使用中，无法删除")
    except Exception as e:
        print(f"删除文件 {filename} 时发生错误: {e}")


def _document_write_file(filename, content, encoding="utf-8"):
    """
    覆盖文件内容

    参数:
        filename: 文件路径
        content: 新内容
        encoding: 文本编码, 默认 utf-8
    """
    try:
        dir_path = os.path.dirname(filename)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)  # type: ignore
        with open(filename, "w", encoding=encoding) as f:
            f.write(content)
    except Exception as e:
        print(f"覆盖文件 {filename} 时发生错误: {e}")


def _document_read_file(filename, encoding="utf-8"):
    """
    读取文件内容

    参数:
        filename: 文件路径
        encoding: 文本编码, 默认 utf-8

    返回:
        str: 文件内容, 失败返回 None
    """
    try:
        if not os.path.exists(filename):
            print(f"警告: 文件 {filename} 不存在")
            return None
        with open(filename, "r", encoding=encoding) as f:
            content = f.read()
        return content
    except UnicodeDecodeError:
        print(f"错误: 文件 {filename} 不是文本文件，无法读取")
        return None
    except Exception as e:
        print(f"读取文件 {filename} 时发生错误: {e}")
        return None


def _document_copy_file(src, dst):
    """
    复制文件

    参数:
        src: 源文件路径
        dst: 目标文件路径
    """
    try:
        if not os.path.exists(src):
            print(f"错误: 源文件 {src} 不存在")
            return
        dst_dir = os.path.dirname(dst)
        if dst_dir:
            os.makedirs(dst_dir, exist_ok=True)  # type: ignore
        shutil.copy2(src, dst)
    except Exception as e:
        print(f"复制文件 {src} 到 {dst} 时发生错误: {e}")


def _document_move_file(src, dst):
    """
    移动文件

    参数:
        src: 源文件路径
        dst: 目标文件路径
    """
    try:
        if not os.path.exists(src):
            print(f"错误: 源文件 {src} 不存在")
            return
        dst_dir = os.path.dirname(dst)
        if dst_dir:
            os.makedirs(dst_dir, exist_ok=True)  # type: ignore
        shutil.move(src, dst)
    except Exception as e:
        print(f"移动文件 {src} 到 {dst} 时发生错误: {e}")


def _document_rename_file(src, dst):
    """
    重命名文件

    参数:
        src: 原文件路径
        dst: 新文件路径
    """
    try:
        if not os.path.exists(src):
            print(f"错误: 文件 {src} 不存在")
            return
        os.rename(src, dst)
    except Exception as e:
        print(f"重命名文件 {src} 到 {dst} 时发生错误: {e}")


def _document_is_file(filename):
    """
    检查文件是否存在

    参数:
        filename: 文件路径

    返回:
        bool: 文件是否存在
    """
    return os.path.isfile(filename)


def _document_file_size(filename):
    """
    获取文件大小

    参数:
        filename: 文件路径

    返回:
        int: 文件大小, 单位字节, 失败返回 None
    """
    try:
        if not os.path.exists(filename):
            print(f"错误: 文件 {filename} 不存在")
            return None
        return os.path.getsize(filename)
    except Exception as e:
        print(f"获取文件大小 {filename} 时发生错误: {e}")
        return None


def _document_file_name(filename):
    """
    获取文件名

    参数:
        filename: 文件完整路径

    返回:
        str: 文件名, 含扩展名
    """
    return os.path.basename(filename)


def _document_file_ext(filename):
    """
    获取文件扩展名

    参数:
        filename: 文件路径

    返回:
        str: 文件扩展名, 含点号
    """
    return os.path.splitext(filename)[1]


def _document_delete_dir(path):
    """
    删除目录, 递归删除

    参数:
        path: 目录路径
    """
    try:
        if not os.path.exists(path):
            print(f"警告: 目录 {path} 不存在")
            return
        shutil.rmtree(path)
    except FileNotFoundError:
        print(f"错误: 目录 {path} 不存在")
    except PermissionError:
        print(f"错误: 目录 {path} 中的文件正在使用中，无法删除")
    except Exception as e:
        print(f"删除目录 {path} 时发生错误: {e}")


def _document_create_dir(path):
    """
    创建目录, 支持递归创建

    参数:
        path: 目录路径
    """
    try:
        os.makedirs(path, exist_ok=True)
    except Exception as e:
        print(f"创建目录 {path} 时发生错误: {e}")


def _document_copy_dir(src, dst):
    """
    复制目录

    参数:
        src: 源目录路径
        dst: 目标目录路径
    """
    try:
        if not os.path.exists(src):
            print(f"错误: 源目录 {src} 不存在")
            return
        shutil.copytree(src, dst, dirs_exist_ok=True)
    except Exception as e:
        print(f"复制目录 {src} 到 {dst} 时发生错误: {e}")


def _document_move_dir(src, dst):
    """
    移动目录

    参数:
        src: 源目录路径
        dst: 目标目录路径
    """
    try:
        if not os.path.exists(src):
            print(f"错误: 源目录 {src} 不存在")
            return
        shutil.move(src, dst)
    except Exception as e:
        print(f"移动目录 {src} 到 {dst} 时发生错误: {e}")


def _document_rename_dir(src, dst):
    """
    重命名目录

    参数:
        src: 原目录路径
        dst: 新目录路径
    """
    try:
        if not os.path.exists(src):
            print(f"错误: 目录 {src} 不存在")
            return
        os.rename(src, dst)
    except Exception as e:
        print(f"重命名目录 {src} 到 {dst} 时发生错误: {e}")


def _document_list_dir(path):
    """
    列出目录下的文件和子目录

    参数:
        path: 目录路径

    返回:
        list: 文件和目录名称列表, 失败返回 None
    """
    try:
        if not os.path.exists(path):
            print(f"错误: 目录 {path} 不存在")
            return None
        return os.listdir(path)
    except Exception as e:
        print(f"列出目录 {path} 时发生错误: {e}")
        return None


def _document_is_dir(path):
    """
    检查目录是否存在

    参数:
        path: 目录路径

    返回:
        bool: 目录是否存在
    """
    return os.path.isdir(path)


def _document_current_dir():
    """
    获取当前工作目录

    返回:
        str: 当前工作目录路径
    """
    return os.getcwd()


def _document_change_dir(path):
    """
    切换当前工作目录

    参数:
        path: 目标目录路径
    """
    try:
        if not os.path.exists(path):
            print(f"错误: 目录 {path} 不存在")
            return
        os.chdir(path)
    except Exception as e:
        print(f"切换目录 {path} 时发生错误: {e}")


def _document_list_files(path, extension=None):
    """
    列出目录下的文件

    参数:
        path: 目录路径
        extension: 文件扩展名过滤, 如 '.txt', 为 None 时列出所有文件

    返回:
        list: 文件路径列表
    """
    try:
        if not os.path.exists(path):
            print(f"错误: 目录 {path} 不存在")
            return []
        files = []
        want = None
        if extension:
            want = extension.lower()
            if not want.startswith("."):
                want = "." + want
        for item in os.listdir(path):
            full_path = os.path.join(path, item)
            if os.path.isfile(full_path):
                if want is None or item.lower().endswith(want):
                    files.append(full_path)
        return files
    except Exception as e:
        print(f"列出文件 {path} 时发生错误: {e}")
        return []


def _document_read_lines(filename, encoding="utf-8"):
    """
    按行读取文件

    参数:
        filename: 文件路径
        encoding: 文本编码, 默认 utf-8

    返回:
        list: 每一行文本组成的列表, 不含行尾换行符, 失败返回 None
    """
    try:
        if not os.path.exists(filename):
            print(f"警告: 文件 {filename} 不存在")
            return None
        with open(filename, "r", encoding=encoding) as f:
            return [line.rstrip("\r\n") for line in f]
    except UnicodeDecodeError:
        print(f"错误: 文件 {filename} 不是文本文件，无法读取")
        return None
    except Exception as e:
        print(f"按行读取文件 {filename} 时发生错误: {e}")
        return None


def _document_join_path(*parts):
    """
    拼接路径

    参数:
        *parts: 任意段路径, 如 './data', '2024', 'log.txt'

    返回:
        str: 拼接后的路径, 自动使用当前系统的分隔符
    """
    try:
        valid = [str(item) for item in parts if item is not None and str(item) != ""]
        if not valid:
            return ""
        return os.path.join(*valid)
    except Exception as e:
        print(f"拼接路径 {parts} 时发生错误: {e}")
        return ""


def _document_absolute_path(filename):
    """
    获取绝对路径

    参数:
        filename: 相对路径或绝对路径

    返回:
        str: 转换后的绝对路径, 同时去掉 . 和 ..
    """
    try:
        return os.path.abspath(filename)
    except Exception as e:
        print(f"获取绝对路径 {filename} 时发生错误: {e}")
        return ""


def _document_modified_time(filename):
    """
    获取文件修改时间

    参数:
        filename: 文件路径

    返回:
        str: 格式为 年-月-日 时:分:秒 的文本, 失败返回 None
    """
    try:
        if not os.path.exists(filename):
            print(f"警告: 文件 {filename} 不存在")
            return None
        stamp = os.path.getmtime(filename)
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(stamp))
    except Exception as e:
        print(f"获取文件修改时间 {filename} 时发生错误: {e}")
        return None


def _document_format_size(size_bytes):
    """
    格式化文件大小

    参数:
        size_bytes: 字节数, 通常来自「文件大小」操作

    返回:
        str: 带单位的文本, 如 1.20 MB
    """
    try:
        size = float(size_bytes)
    except (TypeError, ValueError):
        print(f"错误: 格式化大小需要数字, 收到 {size_bytes!r}")
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    step = 0
    while size >= 1024 and step < len(units) - 1:
        size /= 1024
        step += 1
    return f"{size:.0f} {units[step]}" if step == 0 else f"{size:.2f} {units[step]}"


def _document_walk_files(path, extension=None):
    """
    递归列出目录下的所有文件

    参数:
        path: 目录路径
        extension: 扩展名过滤, 如 '.py', 为 None 时列出所有文件

    返回:
        list: 所有层级文件的完整路径列表
    """
    want = None
    if extension:
        want = extension.lower()
        if not want.startswith("."):
            want = "." + want
    try:
        if not os.path.exists(path):
            print(f"错误: 目录 {path} 不存在")
            return []
        found = []
        for root, _, names in os.walk(path):
            for item in names:
                if want is None or item.lower().endswith(want):
                    found.append(os.path.join(root, item))  # type: ignore
        return found
    except Exception as e:
        print(f"递归列出文件 {path} 时发生错误: {e}")
        return []


def _document_resource_path(relative_path):
    """
    获取资源文件真实路径, 兼容打包前后

    参数:
        relative_path: 相对路径, 如 'data/config.json'

    返回:
        str: 完整路径, 包含文件名
    """
    if hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS  # type: ignore
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


def _document_zip(path, output=None):
    """
    把文件或文件夹压缩成 zip

    参数:
        path: 要压缩的文件或文件夹路径
        output: 生成的 zip 路径, 不填则放在原路径旁边, 名字沿用原路径

    返回:
        str: 生成的 zip 路径, 失败返回空字符串
    """
    try:
        source = os.path.abspath(str(path))
        if not os.path.exists(source):
            print(f"压缩失败, 路径不存在: {path}")
            return ""
        target = str(output) if output else source.rstrip("\\/") + ".zip"
        base_dir = os.path.dirname(source)
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            if os.path.isdir(source):
                for folder, _dirs, files in os.walk(source):
                    for item in files:
                        full = os.path.join(folder, item)
                        archive.write(full, os.path.relpath(full, base_dir))
            else:
                archive.write(source, os.path.basename(source))
        return target
    except Exception as e:
        print(f"压缩失败: {e}")
        return ""


def _document_unzip(zip_path, target_dir=None):
    """
    解压 zip 到指定目录

    参数:
        zip_path: zip 文件路径
        target_dir: 解压到哪个目录, 不填则解压到压缩包所在的目录

    返回:
        str: 解压后的目录路径, 失败返回空字符串
    """
    try:
        source = os.path.abspath(str(zip_path))
        if not os.path.isfile(source):
            print(f"解压失败, 文件不存在: {zip_path}")
            return ""
        folder = str(target_dir) if target_dir else os.path.dirname(source)
        root = os.path.abspath(folder)
        os.makedirs(root, exist_ok=True)
        with zipfile.ZipFile(source) as archive:
            for member in archive.namelist():
                target_path = os.path.abspath(os.path.join(root, member))
                if target_path != root and not target_path.startswith(root + os.sep):
                    print(f"跳过越界的压缩项: {member}")
                    continue
                archive.extract(member, root)
        return root
    except Exception as e:
        print(f"解压失败: {e}")
        return ""


def _document_read_json(filename):
    """
    读取 JSON 文件

    参数:
        filename: JSON 文件路径

    返回:
        dict/list: 解析后的数据, 文件不存在或格式错误时返回 None
    """
    try:
        if not os.path.exists(filename):
            print(f"警告: 文件 {filename} 不存在")
            return None
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        print(f"错误: JSON 格式不正确, {e}")
        return None
    except Exception as e:
        print(f"读取 JSON {filename} 时发生错误: {e}")
        return None


def _document_write_json(filename, data):
    """
    写入 JSON 文件

    参数:
        filename: JSON 文件路径
        data: 要写入的数据, 支持字典和列表
    """
    try:
        dir_path = os.path.dirname(filename)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)  # type: ignore
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"写入 JSON {filename} 时发生错误: {e}")


def _document_read_table(filename):
    """
    读取 CSV 表格

    参数:
        filename: CSV 文件路径

    返回:
        list: 二维文本列表, 每行一个列表, 失败返回 None
    """
    try:
        if not os.path.exists(filename):
            print(f"警告: 文件 {filename} 不存在")
            return None
        with open(filename, "r", encoding="utf-8-sig", newline="") as f:
            return [list(row) for row in csv.reader(f)]
    except Exception as e:
        print(f"读取表格 {filename} 时发生错误: {e}")
        return None


def _document_write_table(filename, rows):
    """
    写入 CSV 表格

    参数:
        filename: CSV 文件路径
        rows: 二维数据列表
    """
    try:
        dir_path = os.path.dirname(filename)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)  # type: ignore
        with open(filename, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerows(rows or [])
    except Exception as e:
        print(f"写入表格 {filename} 时发生错误: {e}")


def _document_append_table_row(filename, row):
    """
    追加一行到 CSV 表格

    参数:
        filename: CSV 文件路径
        row: 一行数据, 列表或元组
    """
    try:
        dir_path = os.path.dirname(filename)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)  # type: ignore
        with open(filename, "a", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerow(row if isinstance(row, (list, tuple)) else [row])
    except Exception as e:
        print(f"追加表格行 {filename} 时发生错误: {e}")


def _document_table_column(rows, column):
    """
    取表格的一列

    参数:
        rows: 二维数据列表
        column: 列号, 从 0 开始

    返回:
        list: 该列的所有单元格, 越界的行会被跳过
    """
    try:
        index = int(column)
        return [row[index] for row in rows or [] if len(row) > index]
    except Exception as e:
        print(f"取表格列失败: {e}")
        return []


def _document_table_sort(rows, column=0, reverse=False):
    """
    按指定列排序表格

    参数:
        rows: 二维数据列表
        column: 排序列号, 从 0 开始, 默认 0
        reverse: 是否倒序, 默认假

    返回:
        list: 排序后的新列表, 不修改原列表
    """
    try:
        index = int(column)

        def key(row):
            """把单元格转成可比较的值, 数字优先按数值比较"""
            value = row[index] if len(row) > index else ""
            try:
                return 0, float(value)
            except (TypeError, ValueError):
                return 1, str(value)

        return sorted(list(rows or []), key=key, reverse=bool(reverse))
    except Exception as e:
        print(f"排序表格失败: {e}")
        return []


def _document_table_filter(rows, column, value):
    """
    筛选表格中某列等于指定值的行

    参数:
        rows: 二维数据列表
        column: 列号, 从 0 开始
        value: 要匹配的值, 按文本比较

    返回:
        list: 匹配的行组成的列表
    """
    try:
        index = int(column)
        target = str(value).strip().lower()
        return [row for row in rows or [] if len(row) > index and str(row[index]).strip().lower() == target]
    except Exception as e:
        print(f"筛选表格失败: {e}")
        return []


def _document_average(values):
    """
    求平均值

    参数:
        values: 数字列表

    返回:
        float: 平均值, 列表为空或不是数字时返回 0
    """
    try:
        numbers = [float(item) for item in values or []]
        return sum(numbers) / len(numbers) if numbers else 0
    except (TypeError, ValueError) as e:
        print(f"求平均值失败: {e}")
        return 0


def _document_median(values):
    """
    求中位数

    参数:
        values: 数字列表

    返回:
        float: 中位数, 列表为空或不是数字时返回 0
    """
    try:
        numbers = [float(item) for item in values or []]
        return statistics.median(numbers) if numbers else 0
    except (TypeError, ValueError) as e:
        print(f"求中位数失败: {e}")
        return 0


def _document_unique(values):
    """
    去重并保持原顺序

    参数:
        values: 原始列表

    返回:
        list: 去重后的新列表
    """
    result = []
    seen = set()
    for item in values or []:
        key = repr(item)
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def _document_count(values, value=None):
    """
    统计列表长度或某个值出现的次数

    参数:
        values: 原始列表
        value: 要统计的值, 不填时返回列表长度

    返回:
        int: 数量
    """
    items = list(values or [])
    if value is None:
        return len(items)
    target = str(value).strip().lower()
    return sum(1 for item in items if str(item).strip().lower() == target)


def _document_replace_text(filename, old, new):
    """
    在文本文件里查找并替换

    参数:
        filename: 文件路径
        old: 要查找的文本
        new: 替换后的文本

    返回:
        int: 替换次数, 读取失败时返回 0
    """
    content = _document_read_file(filename)
    if content is None:
        return 0
    count = content.count(old)
    if count:
        _document_write_file(filename, content.replace(old, new))
    return count


def _document_open_folder(path):
    """
    在资源管理器中打开文件所在目录或指定目录

    参数:
        path: 文件或目录路径
    """
    try:
        folder = path if os.path.isdir(path) else os.path.dirname(os.path.abspath(path))
        os.startfile(folder)
    except Exception as e:
        print(f"打开所在目录 {path} 时发生错误: {e}")


def _document_dir_name(filename):
    """
    获取文件所在目录

    参数:
        filename: 文件路径

    返回:
        str: 所在目录路径
    """
    return os.path.dirname(filename)


def _document_file_hash(filename, algorithm="md5"):
    """
    计算文件哈希值

    参数:
        filename: 文件路径
        algorithm: 哈希算法, 如 md5, sha1, sha256, 默认 md5

    返回:
        str: 十六进制哈希值, 失败返回空字符串
    """
    try:
        hasher = hashlib.new(str(algorithm).lower())
        with open(filename, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hasher.update(chunk)
        return hasher.hexdigest()
    except Exception as e:
        print(f"计算文件哈希 {filename} 时发生错误: {e}")
        return ""


def _document_read_bytes(filename):
    """
    读取二进制文件

    参数:
        filename: 文件路径

    返回:
        bytes: 文件字节内容, 失败返回 None
    """
    try:
        with open(filename, "rb") as f:
            return f.read()
    except Exception as e:
        print(f"读取二进制文件 {filename} 时发生错误: {e}")
        return None


def _document_write_bytes(filename, data):
    """
    写入二进制文件

    参数:
        filename: 文件路径
        data: 字节内容, 可以是 bytes, 整数列表或文本
    """
    try:
        if isinstance(data, str):
            payload = data.encode("utf-8")
        elif isinstance(data, (list, tuple)):
            payload = bytes(int(item) for item in data)  # type: ignore
        else:
            payload = bytes(data)
        dir_path = os.path.dirname(filename)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)  # type: ignore
        with open(filename, "wb") as f:
            f.write(payload)
    except Exception as e:
        print(f"写入二进制文件 {filename} 时发生错误: {e}")


def _document_temp_file(suffix=".txt"):
    """
    创建临时文件

    参数:
        suffix: 文件后缀, 默认 .txt

    返回:
        str: 临时文件路径
    """
    try:
        handle, path = tempfile.mkstemp(suffix=str(suffix or ""))
        os.close(handle)
        return path
    except Exception as e:
        print(f"创建临时文件失败: {e}")
        return ""


def _document_temp_dir():
    """
    创建临时目录

    返回:
        str: 临时目录路径
    """
    try:
        return tempfile.mkdtemp()
    except Exception as e:
        print(f"创建临时目录失败: {e}")
        return ""


def _document_relative_path(path, start=None):
    """
    获取相对路径

    参数:
        path: 目标路径
        start: 相对起点, 不填时相对当前目录

    返回:
        str: 相对路径
    """
    try:
        return os.path.relpath(path, start) if start else os.path.relpath(path)
    except Exception as e:
        print(f"获取相对路径 {path} 时发生错误: {e}")
        return ""


def _document_create_file(filename, content="", encoding="utf-8"):
    """
    创建文件, 不存在时写入初始内容

    参数:
        filename: 文件路径, 会自动创建父目录
        content: 创建时写入的内容, 默认空
        encoding: 文本编码, 默认 utf-8
    """
    try:
        dir_path = os.path.dirname(filename)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)  # type: ignore
        if os.path.exists(filename):
            print(f"文件 {filename} 已存在, 未覆盖")
            return
        with open(filename, "w", encoding=encoding) as f:
            f.write("" if content is None else str(content))
    except Exception as e:
        print(f"创建文件 {filename} 时发生错误: {e}")


def _document_append_line(filename, line, encoding="utf-8"):
    """
    在文件末尾追加一行

    参数:
        filename: 文件路径, 会自动创建父目录
        line: 要追加的行内容
        encoding: 文本编码, 默认 utf-8
    """
    try:
        dir_path = os.path.dirname(filename)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)  # type: ignore
        need_newline = False
        if os.path.exists(filename) and os.path.getsize(filename) > 0:
            with open(filename, "rb") as old:
                old.seek(-1, os.SEEK_END)
                need_newline = old.read(1) not in (b"\n", b"\r")
        with open(filename, "a", encoding=encoding) as f:
            if need_newline:
                f.write("\n")
            f.write(str(line) + "\n")
    except Exception as e:
        print(f"追加一行到 {filename} 时发生错误: {e}")


def _document_read_line(filename, line_no, encoding="utf-8"):
    """
    读取文件的指定行

    参数:
        filename: 文件路径
        line_no: 行号, 从 1 开始
        encoding: 文本编码, 默认 utf-8

    返回:
        str: 该行内容, 不含换行符, 越界或失败返回空字符串
    """
    try:
        index = int(line_no)
        if index < 1 or not os.path.exists(filename):
            return ""
        with open(filename, "r", encoding=encoding) as f:
            for current, text in enumerate(f, 1):
                if current == index:
                    return text.rstrip("\r\n")
        return ""
    except Exception as e:
        print(f"读取文件 {filename} 第 {line_no} 行时发生错误: {e}")
        return ""


def _document_created_time(filename):
    """
    获取文件创建时间

    参数:
        filename: 文件路径

    返回:
        str: 格式为 年-月-日 时:分:秒 的文本, 失败返回空字符串
    """
    try:
        if not os.path.exists(filename):
            print(f"警告: 文件 {filename} 不存在")
            return ""
        stamp = os.path.getctime(filename)
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(stamp))
    except Exception as e:
        print(f"获取文件创建时间 {filename} 时发生错误: {e}")
        return ""


def _document_dir_size(path):
    """
    递归统计目录下所有文件的总字节数

    参数:
        path: 目录路径

    返回:
        int: 总字节数, 失败返回 0
    """
    total = 0
    try:
        if not os.path.isdir(path):
            print(f"错误: 目录 {path} 不存在")
            return 0
        for root, _dirs, files in os.walk(path):
            for item in files:
                try:
                    total += os.path.getsize(os.path.join(root, item))
                except OSError:
                    continue
        return total
    except Exception as e:
        print(f"统计目录大小 {path} 时发生错误: {e}")
        return 0


def _document_disk_free(path="."):
    """
    获取指定路径所在磁盘的剩余空间

    参数:
        path: 磁盘上的任意路径, 默认当前目录

    返回:
        dict: 键为 剩余GB 总GB 使用百分比, 失败返回 None
    """
    try:
        usage = shutil.disk_usage(path)
        percent = round(usage.used / usage.total * 100, 1) if usage.total else 0
        return {
            "剩余GB": round(usage.free / 1024 ** 3, 1),
            "总GB": round(usage.total / 1024 ** 3, 1),
            "使用百分比": percent,
        }
    except Exception as e:
        print(f"获取磁盘剩余空间失败: {e}")
        return None


def _document_wait_file_change(filename, timeout=30.0):
    """
    等待文件修改时间发生变化

    参数:
        filename: 文件路径
        timeout: 最长等待秒数, 默认 30

    返回:
        bool: 文件被修改返回真, 超时或文件不存在返回假
    """
    try:
        if not os.path.exists(filename):
            print(f"错误: 文件 {filename} 不存在")
            return False
        start = os.path.getmtime(filename)
        deadline = time.time() + float(timeout)
        while time.time() < deadline:
            time.sleep(0.2)
            try:
                if os.path.getmtime(filename) != start:
                    return True
            except OSError:
                continue
        return False
    except Exception as e:
        print(f"等待文件变化 {filename} 时发生错误: {e}")
        return False


def _document_atomic_write(filename, content, encoding="utf-8"):
    """
    原子写入文件, 先写同目录临时文件再替换

    参数:
        filename: 文件路径
        content: 要写入的内容
        encoding: 文本编码, 默认 utf-8
    """
    try:
        dir_path = os.path.dirname(os.path.abspath(filename))
        os.makedirs(dir_path, exist_ok=True)
        handle, temp_path = tempfile.mkstemp(dir=dir_path, prefix=".tmp_", suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding=encoding) as f:
                f.write("" if content is None else str(content))
            os.replace(temp_path, filename)
        except Exception:
            try:
                os.remove(temp_path)
            except OSError:
                pass
            raise
    except Exception as e:
        print(f"原子写入文件 {filename} 时发生错误: {e}")


def _document_batch_rename(directory, old, new):
    """
    批量替换目录下文件名中的文本

    参数:
        directory: 目录路径
        old: 原文件名中要替换的文本
        new: 替换后的文本

    返回:
        int: 重命名成功的文件数量, 失败返回 0
    """
    count = 0
    try:
        if not os.path.isdir(directory):
            print(f"错误: 目录 {directory} 不存在")
            return 0
        old_text = str(old)
        new_text = str(new)
        if not old_text:
            print("错误: 要替换的文本不能为空")
            return 0
        for item in os.listdir(directory):
            full = os.path.join(directory, item)
            if not os.path.isfile(full) or old_text not in item:
                continue
            target = os.path.join(directory, item.replace(old_text, new_text))
            try:
                os.rename(full, target)
                count += 1
            except OSError as e:
                print(f"重命名 {full} 失败: {e}")
        return count
    except Exception as e:
        print(f"批量重命名 {directory} 时发生错误: {e}")
        return 0


def _document_file_locked(filename):
    """
    检查文件是否被其他程序占用

    参数:
        filename: 文件路径

    返回:
        bool: 被占用返回真, 文件不存在或可独占返回假
    """
    try:
        if not os.path.exists(filename):
            return False
        with open(filename, "a+b") as f:
            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                return True
        return False
    except PermissionError:
        return True
    except Exception as e:
        print(f"检查文件 {filename} 是否被占用时发生错误: {e}")
        return False


def _document_operations() -> dict:
    """
    返回本库的操作表

    返回:
        操作名到处理函数的映射
    """
    return {
        "追加文件": _document_append_file,
        "删除文件": _document_delete_file,
        "覆盖文件": _document_write_file,
        "读取文件": _document_read_file,
        "复制文件": _document_copy_file,
        "移动文件": _document_move_file,
        "重命名文件": _document_rename_file,
        "文件存在": _document_is_file,
        "文件大小": _document_file_size,
        "文件名": _document_file_name,
        "文件扩展名": _document_file_ext,
        "真实路径": _document_resource_path,
        "读取文件行": _document_read_lines,
        "创建文件": _document_create_file,
        "追加一行": _document_append_line,
        "读取指定行": _document_read_line,
        "文件创建时间": _document_created_time,
        "目录大小": _document_dir_size,
        "磁盘剩余": _document_disk_free,
        "等待文件变化": _document_wait_file_change,
        "原子写入": _document_atomic_write,
        "批量重命名": _document_batch_rename,
        "文件是否被占用": _document_file_locked,
        "拼接路径": _document_join_path,
        "绝对路径": _document_absolute_path,
        "修改时间": _document_modified_time,
        "格式化大小": _document_format_size,
        "压缩": _document_zip,
        "解压": _document_unzip,
        "创建目录": _document_create_dir,
        "删除目录": _document_delete_dir,
        "复制目录": _document_copy_dir,
        "移动目录": _document_move_dir,
        "重命名目录": _document_rename_dir,
        "列出目录": _document_list_dir,
        "目录存在": _document_is_dir,
        "当前目录": _document_current_dir,
        "切换目录": _document_change_dir,
        "列出文件": _document_list_files,
        "递归列出文件": _document_walk_files,
        "读取JSON": _document_read_json,
        "写入JSON": _document_write_json,
        "读取表格": _document_read_table,
        "写入表格": _document_write_table,
        "追加表格行": _document_append_table_row,
        "取表格列": _document_table_column,
        "排序表格": _document_table_sort,
        "筛选表格": _document_table_filter,
        "求平均": _document_average,
        "求中位数": _document_median,
        "去重": _document_unique,
        "计数": _document_count,
        "文本替换": _document_replace_text,
        "打开所在文件夹": _document_open_folder,
        "所在目录": _document_dir_name,
        "文件哈希": _document_file_hash,
        "读取二进制": _document_read_bytes,
        "写入二进制": _document_write_bytes,
        "创建临时文件": _document_temp_file,
        "创建临时目录": _document_temp_dir,
        "相对路径": _document_relative_path,
    }


def _document_describe() -> list:
    """
    列出本库支持的操作

    Returns:
        操作名列表, 按注册顺序
    """
    return list(_document_operations())


def document_lib(operation, *args):
    """
    文件操作统一入口

    参数:
        operation: 操作名称
        args: 操作参数

    返回:
        操作结果, 未知操作或出错时返回 False
    """
    try:
        operation_func = _document_operations().get(operation)
        if operation_func:
            return operation_func(*args)  # type: ignore
        else:
            print(f"错误: 未知的文件操作 '{operation}'")
            return False
    except Exception as e:
        print(f"执行文件操作 '{operation}' 时发生错误: {e}")
        return False
'''

image_lib = r'''import os
from PIL import ExifTags, Image, ImageColor, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps


# 中文颜色名到 RGB 的对照, 英文名与十六进制交给 Pillow 解析
_image_COLORS = {
    "红": (255, 0, 0),
    "绿": (0, 255, 0),
    "蓝": (0, 0, 255),
    "黄": (255, 255, 0),
    "紫": (128, 0, 128),
    "橙": (255, 165, 0),
    "白": (255, 255, 255),
    "黑": (0, 0, 0),
    "灰": (128, 128, 128),
    "青": (0, 255, 255),
    "粉": (255, 192, 203),
    "棕": (165, 42, 42),
}


def _image_color(value, default=(0, 0, 0)):
    """
    把颜色文本或序列转成 RGB 元组

    参数:
        value: 中文颜色名, 英文颜色名, #RRGGBB 或 三个数字的序列
        default: 解析失败时使用的颜色

    返回:
        tuple: RGB 三元组, 失败返回 default
    """
    try:
        if isinstance(value, (tuple, list)):
            return tuple(int(item) for item in value)
        text = str(value or "").strip()
        if text in _image_COLORS:
            return _image_COLORS[text]
        return ImageColor.getrgb(text)
    except Exception as e:
        print(f"解析颜色时发生错误: {e}")
        return default


def _image_load(value):
    """
    把图片路径或图片对象统一转成图片对象

    参数:
        value: 图片路径或已打开的图片对象

    返回:
        Image: 图片对象, 失败返回 None
    """
    try:
        if isinstance(value, Image.Image):
            return value
        text = str(value or "").strip()
        if not text:
            return None
        with Image.open(text) as img:
            img.load()
            copy = img.copy()
            copy.format = img.format
            return copy
    except Exception as e:
        print(f"读取图片时发生错误: {e}")
        return None


def _image_font(size):
    """
    按字号取一个可用的字体

    参数:
        size: 字号, 单位像素

    返回:
        ImageFont: 字体对象, 找不到系统字体时退回默认字体
    """
    for name in ("msyh.ttc", "simhei.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, int(size))
        except Exception as e:
            print(f"加载字体 {name} 时发生错误: {e}")
            continue
    return ImageFont.load_default()


def _image_open(filename):
    """
    打开图片

    参数:
        filename: 图片文件路径

    返回:
        Image: 图片对象, 失败返回 None
    """
    image = _image_load(filename)
    if image is None:
        print("错误: 无法打开图片, 请检查文件路径")
        return None
    return image


def _image_save(image, filename, quality=90):
    """
    保存图片

    参数:
        image: 图片对象或图片路径
        filename: 保存到的文件路径
        quality: JPEG 质量, 取值 1 到 100
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效, 无法保存")
            return
        target = str(filename or "").strip()
        if not target:
            print("错误: 保存路径不能为空")
            return
        suffix = os.path.splitext(target)[1].lower()
        if suffix in (".jpg", ".jpeg") and img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        img.save(target, quality=int(quality))
    except Exception as e:
        print(f"保存图片时发生错误: {e}")


def _image_new(width, height, color="白"):
    """
    新建一块纯色画布

    参数:
        width: 画布宽度
        height: 画布高度
        color: 背景颜色, 默认为白

    返回:
        Image: 新建的图片, 失败返回 None
    """
    try:
        w = int(width)
        h = int(height)
        if w <= 0 or h <= 0:
            print(f"错误: 画布尺寸必须大于0, 收到 {width} x {height}")
            return None
        rgba = len(_image_color(color)) == 4  # type: ignore
        mode = "RGBA" if rgba else "RGB"
        return Image.new(mode, (w, h), _image_color(color))  # type: ignore
    except Exception as e:
        print(f"新建画布时发生错误: {e}")
        return None


def _image_copy(image):
    """
    复制一份图片, 后续修改不会影响原图

    参数:
        image: 图片对象或图片路径

    返回:
        Image: 复制出来的图片, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    return img.copy()


def _image_width(image):
    """
    获取图片宽度

    参数:
        image: 图片对象或图片路径

    返回:
        int: 宽度像素数, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    return img.width


def _image_height(image):
    """
    获取图片高度

    参数:
        image: 图片对象或图片路径

    返回:
        int: 高度像素数, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    return img.height


def _image_size(image):
    """
    获取图片尺寸

    参数:
        image: 图片对象或图片路径

    返回:
        tuple: 宽与高组成的元组, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    return img.size


def _image_format(image):
    """
    获取图片格式

    参数:
        image: 图片对象或图片路径

    返回:
        str: 格式名, 如 PNG JPEG, 失败返回空字符串
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return ""
    return img.format or ""


def _image_mode(image):
    """
    获取图片颜色模式

    参数:
        image: 图片对象或图片路径

    返回:
        str: 模式名, 如 RGB RGBA L, 失败返回空字符串
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return ""
    return img.mode


def _image_info(filename):
    """
    读取图片基本信息

    参数:
        filename: 图片文件路径

    返回:
        dict: 含 宽 高 格式 模式 四项, 失败返回 None
    """
    try:
        with Image.open(str(filename)) as img:
            return {
                "宽": img.width,
                "高": img.height,
                "格式": img.format or "",
                "模式": img.mode,
            }
    except Exception as e:
        print(f"读取图片信息时发生错误: {e}")
        return None


def _image_grayscale(image):
    """
    转成灰度图

    参数:
        image: 图片对象或图片路径

    返回:
        Image: 灰度图片, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    return img.convert("L")


def _image_convert(image, mode="RGB"):
    """
    转换颜色模式

    参数:
        image: 图片对象或图片路径
        mode: 目标模式, 如 RGB RGBA L

    返回:
        Image: 转换后的图片, 失败返回 None
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return None
        return img.convert(str(mode).strip().upper())
    except Exception as e:
        print(f"转换颜色模式时发生错误: {e}")
        return None


def _image_resize(image, width, height):
    """
    缩放到指定宽高

    参数:
        image: 图片对象或图片路径
        width: 目标宽度
        height: 目标高度

    返回:
        Image: 缩放后的图片, 失败返回 None
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return None
        w = int(width)
        h = int(height)
        if w <= 0 or h <= 0:
            print(f"错误: 目标尺寸必须大于0, 收到 {width} x {height}")
            return None
        return img.resize((w, h), Image.Resampling.LANCZOS)
    except Exception as e:
        print(f"缩放图片时发生错误: {e}")
        return None


def _image_scale(image, width):
    """
    按宽度等比例缩放

    参数:
        image: 图片对象或图片路径
        width: 目标宽度

    返回:
        Image: 缩放后的图片, 失败返回 None
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return None
        w = int(width)
        if w <= 0:
            print(f"错误: 目标宽度必须大于0, 收到 {width}")
            return None
        h = max(1, round(img.height * w / img.width))
        return img.resize((w, h), Image.Resampling.LANCZOS)
    except Exception as e:
        print(f"等比例缩放时发生错误: {e}")
        return None


def _image_crop(image, left, top, right, bottom):
    """
    裁剪出一块矩形区域

    参数:
        image: 图片对象或图片路径
        left: 左边界
        top: 上边界
        right: 右边界
        bottom: 下边界

    返回:
        Image: 裁剪后的图片, 失败返回 None
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return None
        box = (int(left), int(top), int(right), int(bottom))
        if box[2] <= box[0] or box[3] <= box[1]:
            print(f"错误: 裁剪区域无效, 收到 {box}")
            return None
        return img.crop(box)
    except Exception as e:
        print(f"裁剪图片时发生错误: {e}")
        return None


def _image_rotate(image, angle, expand=True):
    """
    旋转图片

    参数:
        image: 图片对象或图片路径
        angle: 旋转角度, 逆时针为正
        expand: 是否扩大画布以容纳完整图片

    返回:
        Image: 旋转后的图片, 失败返回 None
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return None
        return img.rotate(float(angle), expand=bool(expand), resample=Image.Resampling.BICUBIC)
    except Exception as e:
        print(f"旋转图片时发生错误: {e}")
        return None


def _image_flip(image, direction="水平"):
    """
    翻转图片

    参数:
        image: 图片对象或图片路径
        direction: 水平 或 垂直

    返回:
        Image: 翻转后的图片, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    text = str(direction).strip()
    if text == "水平":
        return img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if text == "垂直":
        return img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    print(f"错误: 翻转方向只能是 水平 或 垂直, 收到 {direction}")
    return None


def _image_blur(image, radius=2):
    """
    高斯模糊

    参数:
        image: 图片对象或图片路径
        radius: 模糊半径, 越大越糊

    返回:
        Image: 模糊后的图片, 失败返回 None
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return None
        return img.filter(ImageFilter.GaussianBlur(float(radius)))
    except Exception as e:
        print(f"模糊图片时发生错误: {e}")
        return None


def _image_sharpen(image):
    """
    锐化图片

    参数:
        image: 图片对象或图片路径

    返回:
        Image: 锐化后的图片, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    return img.filter(ImageFilter.SHARPEN)


def _image_edges(image):
    """
    提取边缘轮廓

    参数:
        image: 图片对象或图片路径

    返回:
        Image: 边缘图, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    return img.filter(ImageFilter.FIND_EDGES)


def _image_emboss(image):
    """
    生成浮雕效果

    参数:
        image: 图片对象或图片路径

    返回:
        Image: 浮雕图, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    return img.filter(ImageFilter.EMBOSS)


def _image_pixelate(image, block=10):
    """
    生成马赛克

    参数:
        image: 图片对象或图片路径
        block: 马赛克块大小, 越大越糊

    返回:
        Image: 马赛克图片, 失败返回 None
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return None
        size = int(block)
        if size <= 1:
            print(f"错误: 马赛克块大小必须大于1, 收到 {block}")
            return None
        small = img.resize((max(1, img.width // size), max(1, img.height // size)), Image.Resampling.NEAREST)
        return small.resize(img.size, Image.Resampling.NEAREST)
    except Exception as e:
        print(f"生成马赛克时发生错误: {e}")
        return None


def _image_brightness(image, factor=1.5):
    """
    调整亮度

    参数:
        image: 图片对象或图片路径
        factor: 亮度倍数, 1 为原图, 小于 1 变暗

    返回:
        Image: 调整后的图片, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    return ImageEnhance.Brightness(img).enhance(float(factor))


def _image_contrast(image, factor=1.5):
    """
    调整对比度

    参数:
        image: 图片对象或图片路径
        factor: 对比度倍数, 1 为原图

    返回:
        Image: 调整后的图片, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    return ImageEnhance.Contrast(img).enhance(float(factor))


def _image_saturation(image, factor=1.5):
    """
    调整饱和度

    参数:
        image: 图片对象或图片路径
        factor: 饱和度倍数, 1 为原图, 0 为灰度

    返回:
        Image: 调整后的图片, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    return ImageEnhance.Color(img).enhance(float(factor))


def _image_invert(image):
    """
    反色处理

    参数:
        image: 图片对象或图片路径

    返回:
        Image: 反色后的图片, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    return ImageOps.invert(img.convert("RGB"))


def _image_border(image, width=10, color="白"):
    """
    给图片加一圈纯色边框

    参数:
        image: 图片对象或图片路径
        width: 边框宽度
        color: 边框颜色

    返回:
        Image: 加边框后的图片, 失败返回 None
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return None
        border = int(width)
        if border < 0:
            print(f"错误: 边框宽度不能为负, 收到 {width}")
            return None
        return ImageOps.expand(img, border=border, fill=_image_color(color))  # type: ignore
    except Exception as e:
        print(f"添加边框时发生错误: {e}")
        return None


def _image_round_corner(image, radius=20):
    """
    生成圆角图片

    参数:
        image: 图片对象或图片路径
        radius: 圆角半径

    返回:
        Image: 圆角图片, 失败返回 None
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return None
        corner = max(0, int(radius))
        rgba = img.convert("RGBA")
        mask = Image.new("L", rgba.size, 0)
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle((0, 0, rgba.width - 1, rgba.height - 1), radius=corner, fill=255)
        rgba.putalpha(mask)
        return rgba
    except Exception as e:
        print(f"生成圆角图片时发生错误: {e}")
        return None


def _image_average_color(image):
    """
    取图片的平均颜色

    参数:
        image: 图片对象或图片路径

    返回:
        tuple: RGB 三元组, 失败返回 None
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return None
    return img.convert("RGB").resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))


def _image_get_pixel(image, x, y):
    """
    读取一个像素的颜色

    参数:
        image: 图片对象或图片路径
        x: 横坐标
        y: 纵坐标

    返回:
        tuple: RGBA 四元组, 失败返回 None
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return None
        return img.convert("RGBA").getpixel((int(x), int(y)))
    except Exception as e:
        print(f"读取像素时发生错误: {e}")
        return None


def _image_set_pixel(image, x, y, color):
    """
    修改一个像素的颜色

    参数:
        image: 图片对象或图片路径
        x: 横坐标
        y: 纵坐标
        color: 目标颜色
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return
        img.putpixel((int(x), int(y)), _image_color(color))
    except Exception as e:
        print(f"修改像素时发生错误: {e}")


def _image_paste(image, other, x=0, y=0):
    """
    把一张图片贴到另一张图片上

    参数:
        image: 底图, 会被直接修改
        other: 要贴上去的图片
        x: 粘贴位置的横坐标
        y: 粘贴位置的纵坐标
    """
    try:
        base = _image_load(image)
        top = _image_load(other)
        if base is None or top is None:
            print("错误: 图片无效")
            return
        base_rgba = base.convert("RGBA")
        top_rgba = top.convert("RGBA")
        base_rgba.paste(top_rgba, (int(x), int(y)), top_rgba)
        base.paste(base_rgba.convert(base.mode))
    except Exception as e:
        print(f"粘贴图片时发生错误: {e}")


def _image_line(image, x1, y1, x2, y2, color="红", width=2):
    """
    画一条直线

    参数:
        image: 图片对象或图片路径
        x1: 起点横坐标
        y1: 起点纵坐标
        x2: 终点横坐标
        y2: 终点纵坐标
        color: 线条颜色
        width: 线条宽度
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return
        draw = ImageDraw.Draw(img)
        draw.line((int(x1), int(y1), int(x2), int(y2)), fill=_image_color(color), width=int(width))  # type: ignore
    except Exception as e:
        print(f"画线时发生错误: {e}")


def _image_rectangle(image, left, top, right, bottom, color="红", width=2):
    """
    画一个矩形

    参数:
        image: 图片对象或图片路径
        left: 左边界
        top: 上边界
        right: 右边界
        bottom: 下边界
        color: 线条颜色
        width: 线条宽度
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return
        draw = ImageDraw.Draw(img)
        draw.rectangle((int(left), int(top), int(right), int(bottom)), outline=_image_color(color), width=int(width))  # type: ignore
    except Exception as e:
        print(f"画矩形时发生错误: {e}")


def _image_ellipse(image, left, top, right, bottom, color="红", width=2):
    """
    画一个椭圆

    参数:
        image: 图片对象或图片路径
        left: 左边界
        top: 上边界
        right: 右边界
        bottom: 下边界
        color: 线条颜色
        width: 线条宽度
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return
        draw = ImageDraw.Draw(img)
        draw.ellipse((int(left), int(top), int(right), int(bottom)), outline=_image_color(color), width=int(width))  # type: ignore
    except Exception as e:
        print(f"画椭圆时发生错误: {e}")


def _image_text(image, text, x, y, size=24, color="黑"):
    """
    在图片上写文字

    参数:
        image: 图片对象或图片路径
        text: 要写的文字
        x: 起始横坐标
        y: 起始纵坐标
        size: 字号
        color: 文字颜色
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return
        draw = ImageDraw.Draw(img)
        draw.text((int(x), int(y)), str(text), font=_image_font(size), fill=_image_color(color))  # type: ignore
    except Exception as e:
        print(f"写文字时发生错误: {e}")


def _image_read_exif(filename):
    """
    读取图片的 EXIF 信息

    参数:
        filename: 图片文件路径

    返回:
        dict: 标签名或编号到值的映射, 失败返回空字典
    """
    try:
        with Image.open(str(filename)) as img:
            result = { }
            for tag_id, value in img.getexif().items():
                name = ExifTags.TAGS.get(tag_id, tag_id)
                if isinstance(value, bytes):
                    try:
                        value = value.decode("utf-8")
                    except UnicodeDecodeError:
                        pass
                elif isinstance(value, str) and any(ord(ch) > 127 for ch in value):
                    try:
                        value = value.encode("latin-1").decode("utf-8")
                    except (UnicodeEncodeError, UnicodeDecodeError):
                        pass
                result[name] = value
            return result
    except Exception as e:
        print(f"读取 EXIF 时发生错误: {e}")
        return { }


def _image_write_exif(filename, tag, value):
    """
    写入图片的 EXIF 信息

    参数:
        filename: 图片文件路径
        tag: 标签名或编号, 支持 作者/描述/软件/拍摄时间 或 315/270/305/36867
        value: 要写入的值
    """
    tag_map = { "作者": 315, "描述": 270, "软件": 305, "拍摄时间": 36867 }
    try:
        tag_id = tag_map.get(str(tag).strip())
        if tag_id is None:
            text = str(tag).strip()
            if not text.isdigit():
                print(f"错误: 不支持的 EXIF 标签 {tag}")
                return
            tag_id = int(text)
        with Image.open(str(filename)) as img:
            img.load()
            image_format = img.format or os.path.splitext(str(filename))[1].lstrip(".").upper()
            exif = img.getexif()
            if isinstance(value, str) and any(ord(ch) > 127 for ch in value):
                value = value.encode("utf-8")
            exif[tag_id] = value
            exif_bytes = exif.tobytes()
            payload = img.copy()
        if image_format.upper() in ("JPG", "JPEG") and payload.mode not in ("RGB", "L"):
            payload = payload.convert("RGB")
        payload.save(str(filename), format=image_format, exif=exif_bytes)
    except Exception as e:
        print(f"写入 EXIF 时发生错误: {e}")


def _image_add_watermark(image, text, position="右下", opacity=128, size=24, color="#FFFFFF"):
    """
    给图片加上半透明文字水印

    参数:
        image: 图片对象或图片路径
        text: 水印文字
        position: 位置, 可选 左上/右上/左下/右下/居中
        opacity: 文字不透明度, 0 到 255
        size: 字号
        color: 文字颜色

    返回:
        Image: 加好水印的新图片, 失败返回 None
    """
    try:
        img = _image_load(image)
        if img is None:
            print("错误: 图片无效")
            return None
        base = img.convert("RGBA")
        overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        font = _image_font(size)  # type: ignore
        content = str(text)
        red, green, blue = _image_color(color)[:3]  # type: ignore
        alpha = max(0, min(255, int(opacity)))
        box = draw.textbbox((0, 0), content, font=font)
        left, top, right, bottom = box
        text_width = right - left
        text_height = bottom - top
        margin = 10
        positions = {
            "左上": (margin, margin),
            "右上": (base.width - text_width - margin, margin),
            "左下": (margin, base.height - text_height - margin),
            "右下": (base.width - text_width - margin, base.height - text_height - margin),
            "居中": ((base.width - text_width) // 2, (base.height - text_height) // 2),
        }
        spot = positions.get(str(position).strip(), positions["右下"])
        draw.text((spot[0] - left, spot[1] - top), content, font=font, fill=(red, green, blue, alpha))
        return Image.alpha_composite(base, overlay)
    except Exception as e:
        print(f"添加水印时发生错误: {e}")
        return None


def _image_batch(directory, func, output_dir="", suffix=""):
    """
    批量处理目录中的图片

    参数:
        directory: 图片所在目录
        func: 处理函数, 接收图片返回图片或 None
        output_dir: 输出目录, 为空时保存到原目录
        suffix: 输出文件名后缀

    返回:
        int: 成功处理的图片数量, 失败返回 0
    """
    try:
        source_dir = str(directory or "").strip()
        if not source_dir or not os.path.isdir(source_dir):
            print(f"错误: 目录不存在 {source_dir}")
            return 0
        if not callable(func):
            print("错误: 处理函数无效")
            return 0
        target_dir = str(output_dir or "").strip() or source_dir
        os.makedirs(target_dir, exist_ok=True)
        extensions = (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff")
        count = 0
        for name in os.listdir(source_dir):
            source_path = os.path.join(source_dir, name)
            if not os.path.isfile(source_path):
                continue
            if os.path.splitext(name)[1].lower() not in extensions:
                continue
            try:
                with Image.open(source_path) as img:
                    img.load()
                    image = img.copy()
                    image.format = img.format
                result = func(image)
                if result is None:
                    continue
                if not isinstance(result, Image.Image):
                    print(f"警告: 处理结果不是有效图片, 跳过 {name}")
                    continue
                output = result
                base, ext = os.path.splitext(name)
                target = os.path.join(target_dir, base + str(suffix) + ext)
                if os.path.splitext(target)[1].lower() in (".jpg", ".jpeg") and output.mode not in ("RGB", "L"):  # type: ignore
                    output = output.convert("RGB")  # type: ignore
                output.save(target)  # type: ignore
                count += 1
            except Exception as e:
                print(f"处理图片 {name} 时发生错误: {e}")
        return count
    except Exception as e:
        print(f"批量处理时发生错误: {e}")
        return 0


def _image_read_gif(filename):
    """
    读取 GIF 的所有帧

    参数:
        filename: GIF 文件路径

    返回:
        list: 帧图片列表, 失败返回空列表
    """
    try:
        frames = []
        with Image.open(str(filename)) as img:
            for index in range(getattr(img, "n_frames", 1)):
                img.seek(index)
                frames.append(img.convert("RGBA").copy())
        return frames
    except Exception as e:
        print(f"读取 GIF 时发生错误: {e}")
        return []


def _image_save_gif(frames, filename, duration=100, loop=0):
    """
    把多张图片保存成 GIF

    参数:
        frames: 帧图片列表, 元素可为路径或图片对象
        filename: 保存的文件名
        duration: 每帧持续时间, 单位毫秒
        loop: 循环次数, 0 表示无限循环
    """
    try:
        if not isinstance(frames, (list, tuple)) or not frames:
            print("错误: 帧列表不能为空")
            return
        target = str(filename or "").strip()
        if not target:
            print("错误: 保存路径不能为空")
            return
        images = []
        for frame in frames:
            image = _image_load(frame)  # type: ignore
            if image is None:
                print("错误: 存在无效的帧图片")
                return
            images.append(image.convert("RGBA"))
        images[0].save(
            target,
            save_all=True,
            append_images=images[1:],
            duration=max(0, int(duration)),
            loop=int(loop),
        )
    except Exception as e:
        print(f"保存 GIF 时发生错误: {e}")


def _image_histogram(image):
    """
    统计图片的直方图

    参数:
        image: 图片对象或图片路径

    返回:
        list: 长度为 256 的灰度直方图, 彩色图按 R G B 依次拼接
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return []
    if img.mode in ("RGB", "RGBA"):
        result = []
        for channel in ("R", "G", "B"):
            result.extend(img.getchannel(channel).histogram())
        return [int(value) for value in result]
    return [int(value) for value in img.convert("L").histogram()]


def _image_split_channels(image):
    """
    分离图片的颜色通道

    参数:
        image: 图片对象或图片路径

    返回:
        list: 按模式拆分出的通道图片, 失败返回空列表
    """
    img = _image_load(image)
    if img is None:
        print("错误: 图片无效")
        return []
    return list(img.split())


def _image_merge_channels(red, green, blue):
    """
    合并红绿蓝三张通道图为彩色图

    参数:
        red: 红色通道图片
        green: 绿色通道图片
        blue: 蓝色通道图片

    返回:
        Image: 合并后的 RGB 图片, 失败返回 None
    """
    try:
        red_img = _image_load(red)
        green_img = _image_load(green)
        blue_img = _image_load(blue)
        if red_img is None or green_img is None or blue_img is None:
            print("错误: 通道图片无效")
            return None
        return Image.merge("RGB", (red_img.convert("L"), green_img.convert("L"), blue_img.convert("L")))
    except Exception as e:
        print(f"合并通道时发生错误: {e}")
        return None


def _image_operations() -> dict:
    """
    返回本库的操作表

    返回:
        操作名到处理函数的映射
    """
    return {
        "打开": _image_open,
        "保存": _image_save,
        "新建": _image_new,
        "复制": _image_copy,
        "宽": _image_width,
        "高": _image_height,
        "尺寸": _image_size,
        "格式": _image_format,
        "模式": _image_mode,
        "信息": _image_info,
        "转灰度": _image_grayscale,
        "转模式": _image_convert,
        "缩放": _image_resize,
        "等比缩放": _image_scale,
        "裁剪": _image_crop,
        "旋转": _image_rotate,
        "翻转": _image_flip,
        "模糊": _image_blur,
        "锐化": _image_sharpen,
        "边缘": _image_edges,
        "浮雕": _image_emboss,
        "马赛克": _image_pixelate,
        "亮度": _image_brightness,
        "对比度": _image_contrast,
        "饱和度": _image_saturation,
        "反色": _image_invert,
        "边框": _image_border,
        "圆角": _image_round_corner,
        "平均颜色": _image_average_color,
        "取像素": _image_get_pixel,
        "设像素": _image_set_pixel,
        "粘贴": _image_paste,
        "画线": _image_line,
        "画矩形": _image_rectangle,
        "画椭圆": _image_ellipse,
        "写文字": _image_text,
        "读取EXIF": _image_read_exif,
        "写入EXIF": _image_write_exif,
        "添加水印": _image_add_watermark,
        "批量处理": _image_batch,
        "读取GIF": _image_read_gif,
        "保存GIF": _image_save_gif,
        "直方图": _image_histogram,
        "分离通道": _image_split_channels,
        "合并通道": _image_merge_channels,
    }


def _image_describe() -> list:
    """
    列出本库支持的操作

    Returns:
        操作名列表, 按注册顺序
    """
    return list(_image_operations())


def image_lib(operation=None, *args):
    """
    图像操作统一入口

    参数:
        operation: 操作名称
        args: 操作参数

    返回:
        操作结果, 未知操作或出错时返回 False
    """
    try:
        operation_func = _image_operations().get(operation)
        if operation_func:
            return operation_func(*args)  # type: ignore
        else:
            print(f"错误: 不支持的图像操作 '{operation}'")
            return False
    except Exception as e:
        print(f"执行图像操作 '{operation}' 时发生错误: {e}")
        return False
'''

interface_lib = r'''import sys
from PySide6 import QtGui
from PySide6.QtCore import QDate, QTime, QTimer, Qt
from PySide6.QtWidgets import QAbstractButton, QApplication, QCheckBox, QColorDialog, QComboBox, QDateEdit, QFileDialog, QGroupBox, QHBoxLayout, QInputDialog, QLabel, QLayout, QLineEdit, QListWidget, QMainWindow, QMenu, QMessageBox, QProgressBar, QPushButton, QRadioButton, QSlider, QSpinBox, QSystemTrayIcon, QTabWidget, QTableWidget, QTableWidgetItem, QTextEdit, QTimeEdit, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget


# 托盘对象必须一直持有, 否则会被回收导致图标消失
_interface_trays = []


def _interface_create_window(title, x, y, width, height, icon="", size=None, style_sheet=""):
    """
    创建主窗口

    参数:
        title: 窗口标题
        x: 窗口 x 坐标
        y: 窗口 y 坐标
        width: 窗口宽度
        height: 窗口高度
        icon: 图标路径, 默认空
        size: 是否固定大小, 为 True 时窗口大小不可调整, 默认 None
        style_sheet: 样式表, 默认空

    返回:
        tuple: 应用对象, 窗口对象
    """
    app = QApplication.instance() or QApplication(sys.argv)
    window = QMainWindow()
    window.setWindowTitle(title)
    window.setGeometry(x, y, width, height)
    if icon:
        window.setWindowIcon(QtGui.QIcon(icon))
    if style_sheet:
        window.setStyleSheet(style_sheet)
    if size:
        window.setFixedSize(width, height)
    return app, window


def _interface_close_window(window):
    """
    关闭窗口

    参数:
        window: 窗口对象或应用窗口元组
    """
    try:
        target = window[1] if isinstance(window, tuple) else window
        target.close()
    except Exception as e:
        print(f"关闭窗口失败: {e}")


def _interface_set_window_title(window, title):
    """
    修改窗口标题

    参数:
        window: 窗口对象或应用窗口元组
        title: 新标题
    """
    try:
        target = window[1] if isinstance(window, tuple) else window
        target.setWindowTitle(str(title))
    except Exception as e:
        print(f"设置窗口标题失败: {e}")


def _interface_create_menubar(window):
    """
    创建菜单栏

    参数:
        window: 窗口对象或应用窗口元组

    返回:
        QMenuBar: 菜单栏对象, 交给添加菜单项使用
    """
    try:
        target = window[1] if isinstance(window, tuple) else window
        return target.menuBar()
    except Exception as e:
        print(f"创建菜单栏失败: {e}")
        return None


def _interface_add_menu_item(menubar, menu_name, item_name, func=None):
    """
    在菜单栏上添加菜单项, 同名菜单会复用

    参数:
        menubar: 菜单栏对象
        menu_name: 菜单名称, 如 文件
        item_name: 菜单项名称, 如 打开
        func: 点击后执行的函数, 可选
    """
    try:
        menu = None
        for action in menubar.actions():
            if action.text() == str(menu_name):
                menu = action.menu()
                break
        if menu is None:
            menu = menubar.addMenu(str(menu_name))
        item = menu.addAction(str(item_name))  # type: ignore
        if func:
            item.triggered.connect(func)
    except Exception as e:
        print(f"添加菜单项失败: {e}")


def _interface_ask_text(title="请输入", prompt="", default=""):
    """
    弹出输入对话框, 让用户填一行文字

    参数:
        title: 弹窗标题
        prompt: 提示文字
        default: 输入框里的默认内容

    返回:
        str: 用户填的内容, 点取消返回 None
    """
    try:
        if QApplication.instance() is None:
            QApplication(sys.argv)
        text, confirmed = QInputDialog.getText(None, str(title), str(prompt), text=str(default))
        return text if confirmed else None
    except Exception as e:
        print(f"输入对话框弹出失败: {e}")
        return None


def _interface_create_container(window, x, y, width, height, style_sheet=""):
    """
    创建容器

    参数:
        window: 窗口对象或应用窗口元组
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        style_sheet: 样式表

    返回:
        QWidget: 容器对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    div = QWidget(parent=parent)
    div.setGeometry(x, y, width, height)
    if style_sheet:
        div.setStyleSheet(style_sheet)
    return div


def _interface_create_label(window, title, x, y, width, height, font_size=10, style_sheet=""):
    """
    创建标签

    参数:
        window: 窗口对象或应用窗口元组
        title: 标签文本
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        font_size: 字体大小, 默认 10
        style_sheet: 样式表

    返回:
        QLabel: 标签对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    label = QLabel(title, parent=parent)
    label.move(x, y)
    label.resize(width, height)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)
    font = label.font()
    font.setPointSize(font_size)
    label.setFont(font)
    if style_sheet:
        label.setStyleSheet(style_sheet)
    return label


def _interface_create_input(window, placeholder, x, y, width, height, font_size=10, style_sheet=""):
    """
    创建单行输入框

    参数:
        window: 窗口对象或应用窗口元组
        placeholder: 占位符文本
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        font_size: 字体大小, 默认 10
        style_sheet: 样式表

    返回:
        QLineEdit: 输入框对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    input_box = QLineEdit(parent=parent)
    input_box.setPlaceholderText(placeholder)
    input_box.move(x, y)
    input_box.resize(width, height)
    font = input_box.font()
    font.setPointSize(font_size)
    input_box.setFont(font)
    if style_sheet:
        input_box.setStyleSheet(style_sheet)
    return input_box


def _interface_create_textbox(window, x, y, width, height, font_size=10, style_sheet=""):
    """
    创建多行文本框

    参数:
        window: 窗口对象或应用窗口元组
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        font_size: 字体大小, 默认 10
        style_sheet: 样式表

    返回:
        QTextEdit: 文本框对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    text_box = QTextEdit(parent=parent)
    text_box.move(x, y)
    text_box.resize(width, height)
    font = text_box.font()
    font.setPointSize(font_size)
    text_box.setFont(font)
    if style_sheet:
        text_box.setStyleSheet(style_sheet)
    return text_box


def _interface_create_combobox(window, items, x, y, width, height, font_size=10, style_sheet=""):
    """
    创建下拉框

    参数:
        window: 窗口对象或应用窗口元组
        items: 选项列表
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        font_size: 字体大小, 默认 10
        style_sheet: 样式表

    返回:
        QComboBox: 下拉框对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    combo_box = QComboBox(parent=parent)
    combo_box.addItems(items)
    combo_box.move(x, y)
    combo_box.resize(width, height)
    font = combo_box.font()
    font.setPointSize(font_size)
    combo_box.setFont(font)
    if style_sheet:
        combo_box.setStyleSheet(style_sheet)
    return combo_box


def _interface_create_button(window, title, x, y, width, height, click_func=None, font_size=10, style_sheet=""):
    """
    创建按钮

    参数:
        window: 窗口对象或应用窗口元组
        title: 按钮文本
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        click_func: 点击事件函数, 可选
        font_size: 字体大小, 默认 10
        style_sheet: 样式表

    返回:
        QPushButton: 按钮对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    button = QPushButton(title, parent=parent)
    button.move(x, y)
    button.resize(width, height)
    font = button.font()
    font.setPointSize(font_size)
    button.setFont(font)
    if style_sheet:
        button.setStyleSheet(style_sheet)
    if click_func:
        button.clicked.connect(click_func)
    return button


def _interface_create_checkbox(window, title, x, y, width, height, checked=False, font_size=10, style_sheet=""):
    """
    创建复选框

    参数:
        window: 窗口对象或应用窗口元组
        title: 复选框文本
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        checked: 是否默认选中, 默认 False
        font_size: 字体大小, 默认 10
        style_sheet: 样式表

    返回:
        QCheckBox: 复选框对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    check_box = QCheckBox(title, parent=parent)
    check_box.move(x, y)
    check_box.resize(width, height)
    check_box.setChecked(checked)
    font = check_box.font()
    font.setPointSize(font_size)
    check_box.setFont(font)
    if style_sheet:
        check_box.setStyleSheet(style_sheet)
    return check_box


def _interface_create_radiobutton(window, title, x, y, width, height, checked=False, font_size=10, style_sheet=""):
    """
    创建单选框

    参数:
        window: 窗口对象或应用窗口元组
        title: 单选框文本
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        checked: 是否默认选中, 默认 False
        font_size: 字体大小, 默认 10
        style_sheet: 样式表

    返回:
        QRadioButton: 单选框对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    radio_button = QRadioButton(title, parent=parent)
    radio_button.move(x, y)
    radio_button.resize(width, height)
    radio_button.setChecked(checked)
    font = radio_button.font()
    font.setPointSize(font_size)
    radio_button.setFont(font)
    if style_sheet:
        radio_button.setStyleSheet(style_sheet)
    return radio_button


def _interface_create_progressbar(window, x, y, width, height, value=0, style_sheet=""):
    """
    创建进度条

    参数:
        window: 窗口对象或应用窗口元组
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        value: 初始值, 0 到 100, 默认 0
        style_sheet: 样式表

    返回:
        QProgressBar: 进度条对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    progress_bar = QProgressBar(parent=parent)
    progress_bar.move(x, y)
    progress_bar.resize(width, height)
    progress_bar.setValue(value)
    if style_sheet:
        progress_bar.setStyleSheet(style_sheet)
    return progress_bar


def _interface_create_slider(window, x, y, width, height, min_value=0, max_value=100, value=50, style_sheet=""):
    """
    创建滑块

    参数:
        window: 窗口对象或应用窗口元组
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        min_value: 最小值, 默认 0
        max_value: 最大值, 默认 100
        value: 初始值, 默认 50
        style_sheet: 样式表

    返回:
        QSlider: 滑块对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    slider = QSlider(Qt.Orientation.Horizontal, parent=parent)
    slider.move(x, y)
    slider.resize(width, height)
    slider.setRange(min_value, max_value)
    slider.setValue(value)
    if style_sheet:
        slider.setStyleSheet(style_sheet)
    return slider


def _interface_create_spinbox(window, x, y, width, height, min_value=0, max_value=100, value=50, font_size=10, style_sheet=""):
    """
    创建数字输入框

    参数:
        window: 窗口对象或应用窗口元组
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        min_value: 最小值, 默认 0
        max_value: 最大值, 默认 100
        value: 初始值, 默认 50
        font_size: 字体大小, 默认 10
        style_sheet: 样式表

    返回:
        QSpinBox: 数字输入框对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    spin_box = QSpinBox(parent=parent)
    spin_box.move(x, y)
    spin_box.resize(width, height)
    spin_box.setRange(min_value, max_value)
    spin_box.setValue(value)
    font = spin_box.font()
    font.setPointSize(font_size)
    spin_box.setFont(font)
    if style_sheet:
        spin_box.setStyleSheet(style_sheet)
    return spin_box


def _interface_create_groupbox(window, title, x, y, width, height, style_sheet=""):
    """
    创建分组框

    参数:
        window: 窗口对象或应用窗口元组
        title: 分组框标题
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        style_sheet: 样式表

    返回:
        QGroupBox: 分组框对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    group_box = QGroupBox(title, parent=parent)
    group_box.setGeometry(x, y, width, height)
    if style_sheet:
        group_box.setStyleSheet(style_sheet)
    return group_box


def _interface_show_alert(title, message, btn="确定", icon=""):
    """
    创建信息弹窗

    参数:
        title: 弹窗标题
        message: 弹窗内容
        btn: 按钮文本, 默认确定
        icon: 图标路径, 默认空
    """
    if QApplication.instance() is None:
        QApplication(sys.argv)
    msg_box = QMessageBox()
    if icon:
        msg_box.setWindowIcon(QtGui.QIcon(icon))
    msg_box.setWindowTitle(title)
    msg_box.setText(message)
    msg_box.setIcon(QMessageBox.Icon.Information)
    ok_button = msg_box.addButton(btn, QMessageBox.ButtonRole.AcceptRole)
    msg_box.exec()
    if msg_box.clickedButton() == ok_button:
        return


def _interface_show_confirm(title, message, btn1="确定", btn2="取消", icon=""):
    """
    创建确认弹窗

    参数:
        title: 弹窗标题
        message: 弹窗内容
        btn1: 确认按钮文本, 默认确定
        btn2: 取消按钮文本, 默认取消
        icon: 图标路径, 默认空

    返回:
        bool: 点击确认返回 True, 点击取消返回 False
    """
    if QApplication.instance() is None:
        QApplication(sys.argv)
    msg_box = QMessageBox()
    if icon:
        msg_box.setWindowIcon(QtGui.QIcon(icon))
    msg_box.setWindowTitle(title)
    msg_box.setText(message)
    msg_box.setIcon(QMessageBox.Icon.Question)
    ok_button = msg_box.addButton(btn1, QMessageBox.ButtonRole.AcceptRole)
    cancel_button = msg_box.addButton(btn2, QMessageBox.ButtonRole.RejectRole)
    msg_box.exec()
    if msg_box.clickedButton() == ok_button:
        return True
    if msg_box.clickedButton() == cancel_button:
        return False
    return None


def _interface_show_warning(title, message, btn="确定", icon=""):
    """
    创建警告弹窗

    参数:
        title: 弹窗标题
        message: 弹窗内容
        btn: 按钮文本, 默认确定
        icon: 图标路径, 默认空
    """
    if QApplication.instance() is None:
        QApplication(sys.argv)
    msg_box = QMessageBox()
    if icon:
        msg_box.setWindowIcon(QtGui.QIcon(icon))
    msg_box.setWindowTitle(title)
    msg_box.setText(message)
    msg_box.setIcon(QMessageBox.Icon.Warning)
    ok_button = msg_box.addButton(btn, QMessageBox.ButtonRole.AcceptRole)
    msg_box.exec()
    if msg_box.clickedButton() == ok_button:
        return


def _interface_show_error(title, message, btn="确定", icon=""):
    """
    创建错误弹窗

    参数:
        title: 弹窗标题
        message: 弹窗内容
        btn: 按钮文本, 默认确定
        icon: 图标路径, 默认空
    """
    if QApplication.instance() is None:
        QApplication(sys.argv)
    msg_box = QMessageBox()
    if icon:
        msg_box.setWindowIcon(QtGui.QIcon(icon))
    msg_box.setWindowTitle(title)
    msg_box.setText(message)
    msg_box.setIcon(QMessageBox.Icon.Critical)
    ok_button = msg_box.addButton(btn, QMessageBox.ButtonRole.AcceptRole)
    msg_box.exec()
    if msg_box.clickedButton() == ok_button:
        return


def _interface_get_value(input_box):
    """
    获取输入框, 下拉框, 数字框, 滑块或文本框的内容

    参数:
        input_box: 输入类组件对象

    返回:
        文本内容, 数字框和滑块返回数字, 类型为 str 或 int
    """
    if isinstance(input_box, QComboBox):
        return input_box.currentText()
    if isinstance(input_box, (QSpinBox, QSlider)):
        return input_box.value()
    if isinstance(input_box, QTextEdit):
        return input_box.toPlainText()
    return input_box.text()


def _interface_set_value(input_box, text):
    """
    设置输入框或标签的内容

    参数:
        input_box: 输入框, 下拉框, 数字框或标签对象
        text: 要设置的文本, 数字框会自动转成整数
    """
    if isinstance(input_box, QLineEdit):
        input_box.setText(str(text))
        return
    if isinstance(input_box, QLabel):
        input_box.setText(str(text))
        return
    if isinstance(input_box, QComboBox):
        index = input_box.findText(str(text))
        if index >= 0:
            input_box.setCurrentIndex(index)
            return
        print(f"错误: 下拉框里没有选项 {text}")
        return
    if isinstance(input_box, QSpinBox):
        input_box.setValue(int(text))
        return


def _interface_set_password_mode(input_box, enabled=True):
    """
    设置输入框是否隐藏输入内容

    参数:
        input_box: 输入框对象
        enabled: 真为隐藏输入显示圆点, 假为正常显示, 默认真
    """
    if isinstance(input_box, QLineEdit):
        mode = QLineEdit.EchoMode.Password if enabled else QLineEdit.EchoMode.Normal
        input_box.setEchoMode(mode)


def _interface_set_textbox(text_box, text):
    """
    设置多行文本框的内容

    参数:
        text_box: 文本框对象
        text: 要设置的文本
    """
    if isinstance(text_box, QTextEdit):
        text_box.setPlainText(text)
        return


def _interface_get_textbox(text_box):
    """
    获取多行文本框的内容

    参数:
        text_box: 文本框对象

    返回:
        str: 文本内容
    """
    if isinstance(text_box, QTextEdit):
        return text_box.toPlainText()
    return ""


def _interface_set_progress(progress_bar, value):
    """
    设置进度条的值

    参数:
        progress_bar: 进度条对象
        value: 进度值, 0 到 100
    """
    if isinstance(progress_bar, QProgressBar):
        progress_bar.setValue(value)
        return


def _interface_is_checked(check_box):
    """
    获取复选框或单选框的选中状态

    参数:
        check_box: 复选框或单选框对象

    返回:
        bool: 是否选中
    """
    if isinstance(check_box, (QCheckBox, QRadioButton)):
        return check_box.isChecked()
    return False


def _interface_set_checked(check_box, checked):
    """
    设置复选框或单选框的选中状态

    参数:
        check_box: 复选框或单选框对象
        checked: 是否选中
    """
    if isinstance(check_box, (QCheckBox, QRadioButton)):
        check_box.setChecked(checked)
        return


def _interface_set_enabled(widget, enabled):
    """
    设置组件的启用或禁用状态

    参数:
        widget: 任意界面组件对象
        enabled: 是否启用
    """
    try:
        widget.setEnabled(enabled)
    except Exception as e:
        print(f"设置组件状态时发生错误: {e}")


def _interface_set_visible(widget, visible):
    """
    设置组件的显示或隐藏状态

    参数:
        widget: 任意界面组件对象
        visible: 是否显示
    """
    try:
        widget.setVisible(visible)
    except Exception as e:
        print(f"设置组件可见性时发生错误: {e}")


def _interface_select_file(title="选择文件", files_filter="所有文件 (*)"):
    """
    打开选择文件对话框

    参数:
        title: 对话框标题
        files_filter: 文件类型过滤, 如 文本文件 *.txt;;图片 *.png *.jpg

    返回:
        str: 选中的文件完整路径, 取消返回空字符串
    """
    try:
        path, _ = QFileDialog.getOpenFileName(None, title, "", files_filter)
        return path
    except Exception as e:
        print(f"打开文件对话框时发生错误: {e}")
        return ""


def _interface_select_dir(title="选择目录"):
    """
    打开选择目录对话框

    参数:
        title: 对话框标题

    返回:
        str: 选中的目录完整路径, 取消返回空字符串
    """
    try:
        return QFileDialog.getExistingDirectory(None, title)
    except Exception as e:
        print(f"打开目录对话框时发生错误: {e}")
        return ""


def _interface_write_table(table, rows):
    """
    把二维列表填进表格, 单元格一律转成文本

    参数:
        table: 表格对象
        rows: 二维数据列表
    """
    data = [list(row) for row in rows]
    table.setRowCount(len(data))
    for r, row in enumerate(data):
        for c, cell in enumerate(row):
            table.setItem(r, c, QTableWidgetItem(str(cell)))


def _interface_create_table(window, headers, rows, x, y, width, height, style_sheet=""):
    """
    创建表格

    参数:
        window: 窗口对象或应用窗口元组
        headers: 表头列表
        rows: 数据列表
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        style_sheet: 样式表

    返回:
        QTableWidget: 表格对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    table = QTableWidget(parent=parent)
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels([str(h) for h in headers])
    _interface_write_table(table, rows)
    table.move(x, y)
    table.resize(width, height)
    if style_sheet:
        table.setStyleSheet(style_sheet)
    return table


def _interface_set_table_data(table, rows):
    """
    更新表格的全部数据

    参数:
        table: 表格对象
        rows: 新的数据列表
    """
    try:
        if not isinstance(table, QTableWidget):
            print("错误: 第一个参数必须是表格创建的对象")
            return
        _interface_write_table(table, rows)
    except Exception as e:
        print(f"更新表格数据时发生错误: {e}")


def _interface_get_table_data(table):
    """
    读取表格的全部数据

    参数:
        table: 表格对象

    返回:
        list: 二维文本列表, 失败返回 None
    """
    try:
        if not isinstance(table, QTableWidget):
            print("错误: 参数必须是表格创建的对象")
            return None
        result = []
        for r in range(table.rowCount()):
            row = []
            for c in range(table.columnCount()):
                item = table.item(r, c)
                row.append(item.text() if item else "")
            result.append(row)
        return result
    except Exception as e:
        print(f"读取表格数据时发生错误: {e}")
        return None


def _interface_create_listbox(window, items, x, y, width, height, font_size=10, style_sheet=""):
    """
    创建列表组件

    参数:
        window: 窗口对象或应用窗口元组
        items: 选项列表
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        font_size: 字体大小, 默认 10
        style_sheet: 样式表

    返回:
        QListWidget: 列表对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    list_widget = QListWidget(parent=parent)
    list_widget.addItems([str(item) for item in items])
    list_widget.move(x, y)
    list_widget.resize(width, height)
    font = list_widget.font()
    font.setPointSize(font_size)
    list_widget.setFont(font)
    if style_sheet:
        list_widget.setStyleSheet(style_sheet)
    return list_widget


def _interface_get_selected(list_widget):
    """
    获取列表当前选中的项

    参数:
        list_widget: 列表对象

    返回:
        str: 选中的文本, 没有选中返回 None
    """
    try:
        item = list_widget.currentItem()
        return item.text() if item else None
    except Exception as e:
        print(f"读取列表选中项时发生错误: {e}")
        return None


def _interface_create_imagebox(window, image_path, x, y, width, height, style_sheet=""):
    """
    创建图片显示框

    参数:
        window: 窗口对象或应用窗口元组
        image_path: 图片文件路径
        x: x 坐标
        y: y 坐标
        width: 宽度
        height: 高度
        style_sheet: 样式表

    返回:
        QLabel: 图片框对象
    """
    parent = window[1] if isinstance(window, tuple) else window
    label = QLabel(parent=parent)
    pix = QtGui.QPixmap(image_path)
    if not pix.isNull():
        label.setPixmap(
            pix.scaled(
                width,
                height,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ),
        )
    else:
        print(f"警告: 无法加载图片 {image_path}")
    label.move(x, y)
    label.resize(width, height)
    if style_sheet:
        label.setStyleSheet(style_sheet)
    return label


def _interface_start_gui_timer(milliseconds, fun, repeat=True):
    """
    创建界面定时器

    参数:
        milliseconds: 间隔毫秒数, 1 秒等于 1000
        fun: 到点要执行的函数
        repeat: 是否重复执行, 默认 True

    返回:
        QTimer: 定时器对象, 可交给停止界面定时器
    """
    try:
        timer = QTimer()
        timer.timeout.connect(fun)
        timer.setSingleShot(not repeat)
        timer.start(int(milliseconds))
        return timer
    except Exception as e:
        print(f"创建界面定时器时发生错误: {e}")
        return None


def _interface_stop_gui_timer(timer):
    """
    停止界面定时器

    参数:
        timer: 界面定时器返回的对象
    """
    try:
        if timer is None:
            print("错误: 没有可停止的定时器, 请先用界面定时器的返回值")
            return
        timer.stop()
    except Exception as e:
        print(f"停止界面定时器时发生错误: {e}")


def _interface_set_layout(container, direction="纵向", margin=10, spacing=10):
    """
    给容器或窗口设置布局

    参数:
        container: 窗口对象, 容器对象或应用窗口元组
        direction: 排列方向, 纵向或横向
        margin: 四周留白, 像素, 默认 10
        spacing: 组件间距, 像素, 默认 10
    """
    try:
        parent = container[1] if isinstance(container, tuple) else container
        layout = QHBoxLayout() if str(direction) == "横向" else QVBoxLayout()
        central = None
        if isinstance(parent, QMainWindow):
            central = QWidget()
            parent.setCentralWidget(central)
            central.setLayout(layout)
        else:
            parent.setLayout(layout)
        layout.setContentsMargins(margin, margin, margin, margin)
        layout.setSpacing(spacing)
        children = parent.findChildren(QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly)
        for child in children:
            if central is not None and child is central:
                continue
            layout.addWidget(child)
        layout.activate()
    except Exception as e:
        print(f"设置布局时发生错误: {e}")


def _interface_run_app(wins):
    """
    启动程序, 显示窗口

    参数:
        wins: 应用对象和窗口对象元组
    """
    window = wins[1] if isinstance(wins, tuple) else wins
    window.show()
    app = wins[0] if isinstance(wins, tuple) else QApplication.instance()
    sys.exit(app.exec())  # type: ignore


def _interface_widget(target):
    """
    取窗口对象, 兼容应用窗口元组

    参数:
        target: 窗口对象或应用窗口元组

    返回:
        QWidget: 实际窗口对象
    """
    return target[1] if isinstance(target, tuple) else target


def _interface_set_text(widget, text):
    """
    设置组件的文字

    参数:
        widget: 标签, 按钮, 复选框, 单选框或分组框对象
        text: 新文字
    """
    if isinstance(widget, (QLabel, QAbstractButton, QGroupBox)):
        widget.setText(str(text))  # type: ignore
        return
    print("错误: 该组件不支持设置文字")


def _interface_set_position(widget, x, y):
    """
    设置组件位置

    参数:
        widget: 任意界面组件对象
        x: 横坐标
        y: 纵坐标
    """
    try:
        widget.move(int(x), int(y))
    except Exception as e:
        print(f"设置组件位置时发生错误: {e}")


def _interface_set_size(widget, width, height):
    """
    设置组件大小

    参数:
        widget: 任意界面组件对象
        width: 宽度
        height: 高度
    """
    try:
        widget.resize(int(width), int(height))
    except Exception as e:
        print(f"设置组件大小时发生错误: {e}")


def _interface_set_window_size(window, width, height):
    """
    设置窗口大小

    参数:
        window: 窗口对象或应用窗口元组
        width: 宽度
        height: 高度
    """
    try:
        _interface_widget(window).resize(int(width), int(height))
    except Exception as e:
        print(f"设置窗口大小时发生错误: {e}")


def _interface_center_window(window):
    """
    把窗口移到屏幕中央

    参数:
        window: 窗口对象或应用窗口元组
    """
    try:
        target = _interface_widget(window)
        screen = target.screen() or QApplication.primaryScreen()
        if screen is None:
            return
        area = screen.availableGeometry()
        frame = target.frameGeometry()
        target.move(area.center().x() - frame.width() // 2, area.center().y() - frame.height() // 2)
    except Exception as e:
        print(f"窗口居中时发生错误: {e}")


def _interface_set_fullscreen(window, fullscreen=True):
    """
    设置窗口全屏或还原

    参数:
        window: 窗口对象或应用窗口元组
        fullscreen: 真为全屏, 假为还原, 默认真
    """
    try:
        target = _interface_widget(window)
        if fullscreen:
            target.showFullScreen()
        else:
            target.showNormal()
    except Exception as e:
        print(f"设置窗口全屏时发生错误: {e}")


def _interface_set_always_on_top(window, top=True):
    """
    设置窗口是否置顶

    参数:
        window: 窗口对象或应用窗口元组
        top: 真为置顶, 假为取消置顶, 默认真
    """
    try:
        target = _interface_widget(window)
        target.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, bool(top))
        target.show()
    except Exception as e:
        print(f"设置窗口置顶时发生错误: {e}")


def _interface_table_add_row(table, row=None):
    """
    给表格添加一行

    参数:
        table: 表格对象
        row: 一行数据, 可选, 不填时添加空行

    返回:
        int: 新行的行号
    """
    if not isinstance(table, QTableWidget):
        print("错误: 第一个参数必须是表格创建的对象")
        return -1
    index = table.rowCount()
    table.insertRow(index)
    if row:
        for column, value in enumerate(row):
            if column < table.columnCount():
                table.setItem(index, column, QTableWidgetItem(str(value)))
    return index


def _interface_table_delete_row(table, index=None):
    """
    删除表格的一行

    参数:
        table: 表格对象
        index: 行号, 不填时删除当前选中行
    """
    if not isinstance(table, QTableWidget):
        print("错误: 第一个参数必须是表格创建的对象")
        return
    target = table.currentRow() if index is None else int(index)
    if target >= 0:
        table.removeRow(target)


def _interface_table_cell(table, row_index, column):
    """
    读取表格单元格

    参数:
        table: 表格对象
        row_index: 行号
        column: 列号

    返回:
        str: 单元格文本, 不存在时返回空字符串
    """
    if not isinstance(table, QTableWidget):
        print("错误: 第一个参数必须是表格创建的对象")
        return ""
    item = table.item(int(row_index), int(column))
    return item.text() if item else ""


def _interface_table_set_cell(table, row_index, column, value):
    """
    设置表格单元格

    参数:
        table: 表格对象
        row_index: 行号
        column: 列号
        value: 新内容
    """
    if not isinstance(table, QTableWidget):
        print("错误: 第一个参数必须是表格创建的对象")
        return
    table.setItem(int(row_index), int(column), QTableWidgetItem(str(value)))


def _interface_table_current_row(table):
    """
    获取表格当前选中行

    参数:
        table: 表格对象

    返回:
        int: 行号, 没有选中时返回 -1
    """
    return table.currentRow() if isinstance(table, QTableWidget) else -1


def _interface_list_add(list_widget, item):
    """
    给列表添加一项

    参数:
        list_widget: 列表对象
        item: 要添加的文本
    """
    if isinstance(list_widget, QListWidget):
        list_widget.addItem(str(item))


def _interface_list_remove(list_widget, index=None):
    """
    删除列表的一项

    参数:
        list_widget: 列表对象
        index: 项序号, 不填时删除当前选中项
    """
    if not isinstance(list_widget, QListWidget):
        return
    target = list_widget.currentRow() if index is None else int(index)
    if target >= 0:
        list_widget.takeItem(target)


def _interface_list_clear(list_widget):
    """
    清空列表

    参数:
        list_widget: 列表对象
    """
    if isinstance(list_widget, QListWidget):
        list_widget.clear()


def _interface_list_count(list_widget):
    """
    获取列表项数

    参数:
        list_widget: 列表对象

    返回:
        int: 项数
    """
    return list_widget.count() if isinstance(list_widget, QListWidget) else 0


def _interface_set_image(image_label, image_path):
    """
    更换图片框里的图片

    参数:
        image_label: 图片框对象
        image_path: 图片文件路径
    """
    if not isinstance(image_label, QLabel):
        print("错误: 第一个参数必须是图片框创建的对象")
        return
    pix = QtGui.QPixmap(str(image_path))
    if pix.isNull():
        print(f"错误: 无法读取图片 {image_path}")
        return
    image_label.setPixmap(pix.scaled(image_label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))


def _interface_set_tooltip(widget, text):
    """
    设置组件提示文字

    参数:
        widget: 任意界面组件对象
        text: 鼠标悬停时显示的文字
    """
    try:
        widget.setToolTip(str(text))
    except Exception as e:
        print(f"设置组件提示时发生错误: {e}")


def _interface_set_style(widget, style_sheet):
    """
    设置组件样式表

    参数:
        widget: 任意界面组件对象
        style_sheet: Qt 样式表文本
    """
    try:
        widget.setStyleSheet(str(style_sheet))
    except Exception as e:
        print(f"设置组件样式时发生错误: {e}")


def _interface_set_font(widget, family, size=10):
    """
    设置组件字体

    参数:
        widget: 任意界面组件对象
        family: 字体名称
        size: 字号, 默认 10
    """
    try:
        font = QtGui.QFont(str(family))
        font.setPointSize(int(size))
        widget.setFont(font)
    except Exception as e:
        print(f"设置组件字体时发生错误: {e}")


def _interface_set_color(widget, color):
    """
    设置组件文字颜色

    参数:
        widget: 任意界面组件对象
        color: 颜色文本, 如 red 或 #ff0000
    """
    try:
        widget.setStyleSheet(f"{widget.styleSheet()}\ncolor: {color};")
    except Exception as e:
        print(f"设置组件颜色时发生错误: {e}")


def _interface_set_status(window, text):
    """
    设置窗口状态栏文字

    参数:
        window: 窗口对象或应用窗口元组
        text: 状态栏文字
    """
    try:
        target = _interface_widget(window)
        bar = target.statusBar() if hasattr(target, "statusBar") else None
        if bar is not None:
            bar.showMessage(str(text))  # type: ignore
    except Exception as e:
        print(f"设置状态栏时发生错误: {e}")


def _interface_get_position(widget):
    """
    获取组件位置

    参数:
        widget: 任意界面组件对象

    返回:
        list: 横坐标与纵坐标
    """
    return [widget.x(), widget.y()]


def _interface_get_size(widget):
    """
    获取组件大小

    参数:
        widget: 任意界面组件对象

    返回:
        list: 宽度与高度
    """
    return [widget.width(), widget.height()]


def _interface_target_layout(parent):
    """
    取控件可用的布局, 兼容应用窗口元组 主窗口 普通控件 布局

    参数:
        parent: 窗口对象, 应用窗口元组, 容器控件或布局

    返回:
        QLayout: 可直接添加控件的布局, 找不到时返回 None
    """
    try:
        if parent is None:
            return None
        target = parent[1] if isinstance(parent, tuple) else parent
        if isinstance(target, QLayout):
            return target
        if isinstance(target, QMainWindow):
            central = target.centralWidget()
            if central is None:
                central = QWidget()
                target.setCentralWidget(central)
            layout = central.layout()
            if layout is None:
                layout = QVBoxLayout(central)
            return layout
        if isinstance(target, QWidget):
            layout = target.layout()
            if layout is None:
                layout = QVBoxLayout(target)
            return layout
        print("错误: 无法从该对象获取布局")
    except Exception as e:
        print(f"获取布局时发生错误: {e}")
    return None


def _interface_save_file(title="保存文件", default_name="", file_filter="所有文件 (*.*)"):
    """
    打开保存文件对话框

    参数:
        title: 对话框标题, 默认 保存文件
        default_name: 默认文件名, 默认空
        file_filter: 文件类型过滤, 默认 所有文件 (*.*)

    返回:
        str: 选中的保存路径, 取消返回空字符串
    """
    try:
        if QApplication.instance() is None:
            QApplication(sys.argv)
        path, _ = QFileDialog.getSaveFileName(None, str(title), str(default_name), str(file_filter))
        return path
    except Exception as e:
        print(f"打开保存对话框时发生错误: {e}")
        return ""


def _interface_create_tray(icon_path="", tooltip="熊猫编辑器"):
    """
    创建系统托盘图标并显示

    参数:
        icon_path: 图标文件路径, 为空时使用应用默认图标
        tooltip: 鼠标悬停提示, 默认 熊猫编辑器

    返回:
        QSystemTrayIcon: 托盘对象, 失败返回 None
    """
    try:
        if QApplication.instance() is None:
            QApplication(sys.argv)
        tray = QSystemTrayIcon()
        icon = QtGui.QIcon(str(icon_path)) if icon_path else QApplication.windowIcon()
        tray.setIcon(icon)
        tray.setToolTip(str(tooltip))
        tray.show()
        _interface_trays.append(tray)
        return tray
    except Exception as e:
        print(f"创建托盘失败: {e}")
        return None


def _interface_tray_message(tray, title, message, timeout=3000):
    """
    弹出托盘消息

    参数:
        tray: 托盘对象
        title: 消息标题
        message: 消息内容
        timeout: 显示时长, 单位毫秒, 默认 3000
    """
    try:
        if tray is None:
            print("错误: 托盘对象无效, 请先使用托盘")
            return
        tray.showMessage(str(title), str(message), QSystemTrayIcon.MessageIcon.Information, int(timeout))
    except Exception as e:
        print(f"弹出托盘消息失败: {e}")


def _interface_create_tabs(window):
    """
    在窗口中央创建标签页控件

    参数:
        window: 窗口对象或应用窗口元组

    返回:
        QTabWidget: 标签页控件
    """
    try:
        tabs = QTabWidget()
        layout = _interface_target_layout(window)
        if layout is not None:
            layout.addWidget(tabs)
        return tabs
    except Exception as e:
        print(f"创建标签页失败: {e}")
        return None


def _interface_add_tab(tabs, title, widget):
    """
    给标签页控件添加一页

    参数:
        tabs: 标签页控件
        title: 标签页标题
        widget: 该页显示的控件
    """
    try:
        if not isinstance(tabs, QTabWidget):
            print("错误: 第一个参数必须是标签页创建的对象")
            return
        tabs.addTab(widget, str(title))
    except Exception as e:
        print(f"添加标签页失败: {e}")


def _interface_remove_tab(tabs, index):
    """
    移除标签页控件的一页

    参数:
        tabs: 标签页控件
        index: 页序号, 从 0 开始
    """
    try:
        if not isinstance(tabs, QTabWidget):
            print("错误: 第一个参数必须是标签页创建的对象")
            return
        tabs.removeTab(int(index))
    except Exception as e:
        print(f"移除标签页失败: {e}")


def _interface_create_tree(parent):
    """
    创建树形控件

    参数:
        parent: 窗口对象, 容器对象或布局

    返回:
        QTreeWidget: 树形控件
    """
    try:
        tree = QTreeWidget()
        tree.setHeaderLabels(["节点"])
        layout = _interface_target_layout(parent)
        if layout is not None:
            layout.addWidget(tree)
        return tree
    except Exception as e:
        print(f"创建树形控件失败: {e}")
        return None


def _interface_add_tree_node(tree, text, parent_text=""):
    """
    给树形控件添加节点

    参数:
        tree: 树形控件
        text: 节点文字
        parent_text: 父节点文字, 为空时添加根节点, 默认空
    """
    try:
        if not isinstance(tree, QTreeWidget):
            print("错误: 第一个参数必须是树形控件创建的对象")
            return
        if not parent_text:
            QTreeWidgetItem(tree, [str(text)])
            return
        matches = tree.findItems(
            str(parent_text),
            Qt.MatchFlag.MatchExactly | Qt.MatchFlag.MatchRecursive,
            0,
        )
        if not matches:
            print(f"错误: 未找到父节点 {parent_text}")
            return
        QTreeWidgetItem(matches[0], [str(text)])
    except Exception as e:
        print(f"添加树节点失败: {e}")


def _interface_tree_selected(tree):
    """
    获取树形控件当前选中的节点

    参数:
        tree: 树形控件

    返回:
        str: 选中节点的文字, 没有选中返回空字符串
    """
    try:
        item = tree.currentItem()
        return item.text(0) if item else ""
    except Exception as e:
        print(f"读取树选中节点时发生错误: {e}")
        return ""


def _interface_show_context_menu(widget, items):
    """
    在控件上弹出右键菜单

    参数:
        widget: 任意界面组件对象
        items: 菜单项文本列表

    返回:
        str: 选中的菜单项文字, 取消返回空字符串
    """
    try:
        if QApplication.instance() is None:
            QApplication(sys.argv)
        target = widget if isinstance(widget, QWidget) else None
        menu = QMenu(target)
        entries = [menu.addAction(str(item)) for item in items]
        if target is not None:
            position = target.mapToGlobal(target.rect().center())
        else:
            position = QtGui.QCursor.pos()
        action = menu.exec(position)
        if action in entries:
            return action.text()
        return ""
    except Exception as e:
        print(f"弹出右键菜单失败: {e}")
        return ""


def _interface_create_date(parent):
    """
    创建日期选择控件

    参数:
        parent: 窗口对象, 容器对象或布局

    返回:
        QDateEdit: 日期选择控件
    """
    try:
        editor = QDateEdit()
        editor.setDate(QDate.currentDate())
        editor.setCalendarPopup(True)
        editor.setDisplayFormat("yyyy-MM-dd")
        layout = _interface_target_layout(parent)
        if layout is not None:
            layout.addWidget(editor)
        return editor
    except Exception as e:
        print(f"创建日期选择控件失败: {e}")
        return None


def _interface_set_date(editor, text):
    """
    设置日期选择控件的日期

    参数:
        editor: 日期选择控件
        text: 日期文本, 格式 yyyy-MM-dd
    """
    try:
        date = QDate.fromString(str(text), "yyyy-MM-dd")
        if not date.isValid():
            print(f"日期格式错误, 应为 yyyy-MM-dd: {text}")
            return
        editor.setDate(date)
    except Exception as e:
        print(f"设置日期失败: {e}")


def _interface_get_date(editor):
    """
    读取日期选择控件的日期

    参数:
        editor: 日期选择控件

    返回:
        str: yyyy-MM-dd 格式的日期, 失败返回空字符串
    """
    try:
        return editor.date().toString("yyyy-MM-dd")
    except Exception as e:
        print(f"读取日期失败: {e}")
        return ""


def _interface_create_time(parent):
    """
    创建时间选择控件

    参数:
        parent: 窗口对象, 容器对象或布局

    返回:
        QTimeEdit: 时间选择控件
    """
    try:
        editor = QTimeEdit()
        editor.setTime(QTime.currentTime())
        editor.setDisplayFormat("HH:mm:ss")
        layout = _interface_target_layout(parent)
        if layout is not None:
            layout.addWidget(editor)
        return editor
    except Exception as e:
        print(f"创建时间选择控件失败: {e}")
        return None


def _interface_set_time(editor, text):
    """
    设置时间选择控件的时间

    参数:
        editor: 时间选择控件
        text: 时间文本, 格式 HH:mm:ss
    """
    try:
        moment = QTime.fromString(str(text), "HH:mm:ss")
        if not moment.isValid():
            print(f"时间格式错误, 应为 HH:mm:ss: {text}")
            return
        editor.setTime(moment)
    except Exception as e:
        print(f"设置时间失败: {e}")


def _interface_get_time(editor):
    """
    读取时间选择控件的时间

    参数:
        editor: 时间选择控件

    返回:
        str: HH:mm:ss 格式的时间, 失败返回空字符串
    """
    try:
        return editor.time().toString("HH:mm:ss")
    except Exception as e:
        print(f"读取时间失败: {e}")
        return ""


def _interface_pick_color(title="选择颜色", default="#FFFFFF"):
    """
    打开颜色选择对话框

    参数:
        title: 对话框标题, 默认 选择颜色
        default: 默认颜色, 默认 #FFFFFF

    返回:
        str: 选中的颜色, 格式 #RRGGBB, 取消返回空字符串
    """
    try:
        if QApplication.instance() is None:
            QApplication(sys.argv)
        color = QColorDialog.getColor(QtGui.QColor(str(default)), None, str(title))
        return color.name() if color.isValid() else ""
    except Exception as e:
        print(f"打开颜色对话框时发生错误: {e}")
        return ""


def _interface_create_canvas(parent, width=400, height=300, background="#FFFFFF"):
    """
    创建画布

    参数:
        parent: 窗口对象, 容器对象或布局
        width: 画布宽度, 默认 400
        height: 画布高度, 默认 300
        background: 背景色, 默认 #FFFFFF

    返回:
        QLabel: 画布控件, 交给画布相关的操作使用
    """
    try:
        widget_width = int(width)
        widget_height = int(height)
        canvas = QLabel()
        canvas.setFixedSize(widget_width, widget_height)
        canvas.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        pixmap = QtGui.QPixmap(widget_width, widget_height)
        pixmap.fill(QtGui.QColor(str(background)))
        canvas.setPixmap(pixmap)
        canvas._interface_pixmap = pixmap  # type: ignore
        canvas._interface_background = str(background)  # type: ignore
        layout = _interface_target_layout(parent)
        if layout is not None:
            layout.addWidget(canvas)
        return canvas
    except Exception as e:
        print(f"创建画布失败: {e}")
        return None


def _interface_canvas_pixmap(canvas):
    """
    取画布的位图, 顺便校验对象

    参数:
        canvas: 画布控件

    返回:
        QPixmap: 画布位图, 不是画布时返回 None
    """
    pixmap = getattr(canvas, "_interface_pixmap", None)
    if pixmap is None:
        print("错误: 第一个参数必须是画布创建的对象")
    return pixmap


def _interface_canvas_pen(color, width=1):
    """
    创建画布用的画笔

    参数:
        color: 颜色文本, 如 #ff0000
        width: 线宽

    返回:
        QPen: 画笔对象
    """
    pen = QtGui.QPen(QtGui.QColor(str(color)))
    pen.setWidth(max(1, int(width)))
    return pen


def _interface_canvas_line(canvas, x1, y1, x2, y2, color="#000000", width=2):
    """
    在画布上画直线

    参数:
        canvas: 画布控件
        x1: 起点横坐标
        y1: 起点纵坐标
        x2: 终点横坐标
        y2: 终点纵坐标
        color: 线条颜色, 默认 #000000
        width: 线宽, 默认 2
    """
    pixmap = _interface_canvas_pixmap(canvas)
    if pixmap is None:
        return
    try:
        painter = QtGui.QPainter(pixmap)
        painter.setPen(_interface_canvas_pen(color, width))
        painter.drawLine(int(x1), int(y1), int(x2), int(y2))
        painter.end()
        canvas.setPixmap(pixmap)
    except Exception as e:
        print(f"画布画线失败: {e}")


def _interface_canvas_rect(canvas, x, y, width, height, color="#000000", fill=False):
    """
    在画布上画矩形

    参数:
        canvas: 画布控件
        x: 左上角横坐标
        y: 左上角纵坐标
        width: 矩形宽度
        height: 矩形高度
        color: 线条颜色, 默认 #000000
        fill: 是否填充, 默认假
    """
    pixmap = _interface_canvas_pixmap(canvas)
    if pixmap is None:
        return
    try:
        painter = QtGui.QPainter(pixmap)
        painter.setPen(_interface_canvas_pen(color, 2))
        if fill:
            painter.setBrush(QtGui.QBrush(QtGui.QColor(str(color))))
        painter.drawRect(int(x), int(y), int(width), int(height))
        painter.end()
        canvas.setPixmap(pixmap)
    except Exception as e:
        print(f"画布画矩形失败: {e}")


def _interface_canvas_circle(canvas, x, y, radius, color="#000000", fill=False):
    """
    在画布上画圆

    参数:
        canvas: 画布控件
        x: 圆心横坐标
        y: 圆心纵坐标
        radius: 半径
        color: 线条颜色, 默认 #000000
        fill: 是否填充, 默认假
    """
    pixmap = _interface_canvas_pixmap(canvas)
    if pixmap is None:
        return
    try:
        diameter = max(1, int(radius) * 2)
        painter = QtGui.QPainter(pixmap)
        painter.setPen(_interface_canvas_pen(color, 2))
        if fill:
            painter.setBrush(QtGui.QBrush(QtGui.QColor(str(color))))
        painter.drawEllipse(int(x) - int(radius), int(y) - int(radius), diameter, diameter)
        painter.end()
        canvas.setPixmap(pixmap)
    except Exception as e:
        print(f"画布画圆失败: {e}")


def _interface_canvas_text(canvas, x, y, text, color="#000000", size=16):
    """
    在画布上写字

    参数:
        canvas: 画布控件
        x: 文字横坐标
        y: 文字纵坐标
        text: 要写的文字
        color: 文字颜色, 默认 #000000
        size: 字号, 默认 16
    """
    pixmap = _interface_canvas_pixmap(canvas)
    if pixmap is None:
        return
    try:
        painter = QtGui.QPainter(pixmap)
        painter.setPen(_interface_canvas_pen(color, 1))
        font = painter.font()
        font.setPointSize(int(size))
        painter.setFont(font)
        painter.drawText(int(x), int(y), str(text))
        painter.end()
        canvas.setPixmap(pixmap)
    except Exception as e:
        print(f"画布写字失败: {e}")


def _interface_canvas_clear(canvas):
    """
    用背景色清空画布

    参数:
        canvas: 画布控件
    """
    pixmap = _interface_canvas_pixmap(canvas)
    if pixmap is None:
        return
    try:
        background = getattr(canvas, "_interface_background", "#FFFFFF")
        pixmap.fill(QtGui.QColor(str(background)))
        canvas.setPixmap(pixmap)
    except Exception as e:
        print(f"清空画布失败: {e}")


def _interface_canvas_save(canvas, filename):
    """
    把画布保存成图片

    参数:
        canvas: 画布控件
        filename: 保存路径, 支持 PNG 和 JPG

    返回:
        bool: 保存成功返回 True, 失败返回 False
    """
    pixmap = _interface_canvas_pixmap(canvas)
    if pixmap is None:
        return False
    try:
        return bool(pixmap.save(str(filename)))
    except Exception as e:
        print(f"保存画布失败: {e}")
        return False


def _interface_set_column_width(table, column, width):
    """
    设置表格列宽

    参数:
        table: 表格对象
        column: 列号, 从 0 开始
        width: 列宽, 像素
    """
    try:
        if not isinstance(table, QTableWidget):
            print("错误: 第一个参数必须是表格创建的对象")
            return
        table.setColumnWidth(int(column), int(width))
    except Exception as e:
        print(f"设置表格列宽失败: {e}")


def _interface_set_table_sorting(table, enable=True):
    """
    设置表格是否允许点击表头排序

    参数:
        table: 表格对象
        enable: 是否允许排序, 默认真
    """
    try:
        if not isinstance(table, QTableWidget):
            print("错误: 第一个参数必须是表格创建的对象")
            return
        table.setSortingEnabled(bool(enable))
    except Exception as e:
        print(f"设置表格排序失败: {e}")


def _interface_set_window_icon(window, icon_path):
    """
    设置窗口图标

    参数:
        window: 窗口对象或应用窗口元组
        icon_path: 图标文件路径
    """
    try:
        _interface_widget(window).setWindowIcon(QtGui.QIcon(str(icon_path)))
    except Exception as e:
        print(f"设置窗口图标失败: {e}")


def _interface_set_window_opacity(window, opacity=0.9):
    """
    设置窗口透明度

    参数:
        window: 窗口对象或应用窗口元组
        opacity: 透明度, 0 到 1, 默认 0.9
    """
    try:
        value = max(0.0, min(1.0, float(opacity)))
        _interface_widget(window).setWindowOpacity(value)
    except Exception as e:
        print(f"设置窗口透明度失败: {e}")


def _interface_operations() -> dict:
    """
    返回本库的操作表

    返回:
        操作名到处理函数的映射
    """
    return {
        "窗口": _interface_create_window,
        "关闭窗口": _interface_close_window,
        "设置标题": _interface_set_window_title,
        "菜单栏": _interface_create_menubar,
        "添加菜单项": _interface_add_menu_item,
        "盒子": _interface_create_container,
        "分组框": _interface_create_groupbox,
        "标签": _interface_create_label,
        "输入框": _interface_create_input,
        "文本框": _interface_create_textbox,
        "下拉框": _interface_create_combobox,
        "按钮": _interface_create_button,
        "复选框": _interface_create_checkbox,
        "单选框": _interface_create_radiobutton,
        "进度条": _interface_create_progressbar,
        "滑块": _interface_create_slider,
        "数字框": _interface_create_spinbox,
        "表格": _interface_create_table,
        "列表": _interface_create_listbox,
        "图片": _interface_create_imagebox,
        "输入对话框": _interface_ask_text,
        "弹窗": _interface_show_alert,
        "确认框": _interface_show_confirm,
        "警告": _interface_show_warning,
        "错误": _interface_show_error,
        "选择文件": _interface_select_file,
        "选择目录": _interface_select_dir,
        "内容": _interface_get_value,
        "设置内容": _interface_set_value,
        "密码模式": _interface_set_password_mode,
        "获取文本": _interface_get_textbox,
        "设置文本": _interface_set_textbox,
        "设置进度": _interface_set_progress,
        "是否选中": _interface_is_checked,
        "设置选中": _interface_set_checked,
        "启用": _interface_set_enabled,
        "显示": _interface_set_visible,
        "设置表格": _interface_set_table_data,
        "表格内容": _interface_get_table_data,
        "列表选中项": _interface_get_selected,
        "设置文字": _interface_set_text,
        "设置位置": _interface_set_position,
        "设置大小": _interface_set_size,
        "设置窗口大小": _interface_set_window_size,
        "窗口居中": _interface_center_window,
        "窗口全屏": _interface_set_fullscreen,
        "窗口置顶": _interface_set_always_on_top,
        "设置提示": _interface_set_tooltip,
        "设置样式": _interface_set_style,
        "设置字体": _interface_set_font,
        "设置颜色": _interface_set_color,
        "设置状态栏": _interface_set_status,
        "控件位置": _interface_get_position,
        "控件大小": _interface_get_size,
        "表格添加行": _interface_table_add_row,
        "表格删除行": _interface_table_delete_row,
        "表格取单元格": _interface_table_cell,
        "表格设置单元格": _interface_table_set_cell,
        "表格选中行": _interface_table_current_row,
        "列表添加项": _interface_list_add,
        "列表删除项": _interface_list_remove,
        "列表清空": _interface_list_clear,
        "列表项数": _interface_list_count,
        "更换图片": _interface_set_image,
        "表格列宽": _interface_set_column_width,
        "表格排序": _interface_set_table_sorting,
        "保存文件": _interface_save_file,
        "颜色选择": _interface_pick_color,
        "托盘": _interface_create_tray,
        "托盘消息": _interface_tray_message,
        "右键菜单": _interface_show_context_menu,
        "标签页": _interface_create_tabs,
        "添加标签页": _interface_add_tab,
        "移除标签页": _interface_remove_tab,
        "树形控件": _interface_create_tree,
        "添加树节点": _interface_add_tree_node,
        "树选中项": _interface_tree_selected,
        "日期选择": _interface_create_date,
        "设置日期": _interface_set_date,
        "读取日期": _interface_get_date,
        "时间选择": _interface_create_time,
        "设置时间": _interface_set_time,
        "读取时间": _interface_get_time,
        "画布": _interface_create_canvas,
        "画布画线": _interface_canvas_line,
        "画布画矩形": _interface_canvas_rect,
        "画布画圆": _interface_canvas_circle,
        "画布写字": _interface_canvas_text,
        "画布清除": _interface_canvas_clear,
        "画布保存": _interface_canvas_save,
        "设置窗口图标": _interface_set_window_icon,
        "设置窗口透明度": _interface_set_window_opacity,
        "运行": _interface_run_app,
        "界面定时器": _interface_start_gui_timer,
        "停止界面定时器": _interface_stop_gui_timer,
        "布局": _interface_set_layout,
    }


def _interface_describe() -> list:
    """
    列出本库支持的操作

    Returns:
        操作名列表, 按注册顺序
    """
    return list(_interface_operations())


def interface_lib(operation, *args):
    """
    界面操作统一入口

    参数:
        operation: 操作名称
        args: 操作参数

    返回:
        操作结果, 未知操作或出错时返回 False
    """

    try:
        operation_func = _interface_operations().get(operation)
        if operation_func:
            return operation_func(*args)  # type: ignore
        else:
            print(f"错误: 未知的界面操作 '{operation}'")
            return False
    except Exception as e:
        print(f"执行界面操作 '{operation}' 时发生错误: {e}")
        return False
'''

memory_lib = r'''import ctypes
import re
import struct
from ctypes import wintypes
import pymem
import pymem.pattern
import pymem.process


PAGE_EXECUTE_READWRITE = 0x40
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_virtual_protect = _kernel32.VirtualProtectEx
_virtual_protect.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
_virtual_protect.restype = wintypes.BOOL


class _MEMORY_BASIC_INFORMATION(ctypes.Structure):
    """VirtualQueryEx 返回的内存区域信息"""

    _fields_ = [
        ("BaseAddress", ctypes.c_void_p),
        ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wintypes.DWORD),
        ("RegionSize", ctypes.c_size_t),
        ("State", wintypes.DWORD),
        ("Protect", wintypes.DWORD),
        ("Type", wintypes.DWORD),
    ]


class _THREADENTRY32(ctypes.Structure):
    """Thread32First 与 Thread32Next 使用的线程信息"""

    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ThreadID", wintypes.DWORD),
        ("th32OwnerProcessID", wintypes.DWORD),
        ("tpBasePri", wintypes.LONG),
        ("tpDeltaPri", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
    ]


_virtual_query_ex = _kernel32.VirtualQueryEx
_virtual_query_ex.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.POINTER(_MEMORY_BASIC_INFORMATION), ctypes.c_size_t]
_virtual_query_ex.restype = ctypes.c_size_t
_create_snapshot = _kernel32.CreateToolhelp32Snapshot
_create_snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
_create_snapshot.restype = wintypes.HANDLE
_thread32_first = _kernel32.Thread32First
_thread32_first.argtypes = [wintypes.HANDLE, ctypes.POINTER(_THREADENTRY32)]
_thread32_first.restype = wintypes.BOOL
_thread32_next = _kernel32.Thread32Next
_thread32_next.argtypes = [wintypes.HANDLE, ctypes.POINTER(_THREADENTRY32)]
_thread32_next.restype = wintypes.BOOL
_close_handle = _kernel32.CloseHandle
_close_handle.argtypes = [wintypes.HANDLE]
_close_handle.restype = wintypes.BOOL
_INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
TH32CS_SNAPTHREAD = 0x00000004
DEFAULT_STRING_BYTES = 32


def _memory_attach(name):
    """
    打开一个正在运行的进程

    参数:
        name: 进程名, 如 notepad.exe, 也可以直接填进程编号

    返回:
        Pymem: 进程对象, 失败返回 None
    """
    try:
        text = str(name).strip()
        if text.isdigit():
            return pymem.Pymem(int(text))
        return pymem.Pymem(text)
    except Exception as e:
        print(f"打开进程失败: {name}, 错误: {e}")
        return None


def _memory_close(process):
    """
    关闭进程句柄, 读写结束后调用

    参数:
        process: 打开进程得到的进程对象
    """
    try:
        process.close_process()
    except Exception as e:
        print(f"关闭进程失败: {e}")


def _memory_pid(process):
    """
    获取进程编号

    参数:
        process: 进程对象

    返回:
        int: 进程编号, 失败返回 None
    """
    try:
        return int(process.process_id)
    except Exception as e:
        print(f"获取进程编号失败: {e}")
        return None


def _memory_is_64(process):
    """
    判断目标进程是不是 64 位

    参数:
        process: 进程对象

    返回:
        bool: 64 位返回 True, 32 位返回 False
    """
    try:
        return bool(process.is_64_bit)
    except Exception as e:
        print(f"判断进程位数失败: {e}")
        return False


def _memory_base(process, module=""):
    """
    获取模块加载到内存后的起始地址

    参数:
        process: 进程对象
        module: 模块名, 如 user32.dll, 留空则取主程序的基址

    返回:
        int: 模块基址, 失败返回 0
    """
    try:
        name = str(module or "").strip()
        if not name:
            return int(process.base_address)
        info = pymem.process.module_from_name(process.process_handle, name)
        return int(info.lpBaseOfDll)
    except Exception as e:
        print(f"获取模块基址失败: {module}, 错误: {e}")
        return 0


def _memory_modules(process):
    """
    列出进程加载的所有模块

    参数:
        process: 进程对象

    返回:
        list: 每项是 {名称, 基址, 大小}, 失败返回空列表
    """
    try:
        result = []
        for item in process.list_modules():
            result.append(
                {
                    "name": item.name,
                    "base": int(item.lpBaseOfDll),
                    "size": int(item.SizeOfImage),
                },
            )
        return result
    except Exception as e:
        print(f"获取模块列表失败: {e}")
        return []


def _memory_read_int(process, address):
    """
    读取 4 字节整数

    参数:
        address: 内存地址, 支持 0x 开头的十六进制写法

    返回:
        int: 读到的整数, 失败返回 None
    """
    try:
        return int(process.read_int(_memory_to_address(address)))
    except Exception as e:
        print(f"读取整数失败: {address}, 错误: {e}")
        return None


def _memory_read_float(process, address):
    """
    读取 4 字节小数

    参数:
        address: 内存地址

    返回:
        float: 读到的小数, 失败返回 None
    """
    try:
        return float(process.read_float(_memory_to_address(address)))
    except Exception as e:
        print(f"读取小数失败: {address}, 错误: {e}")
        return None


def _memory_read_str(process, address, byte_size=DEFAULT_STRING_BYTES):
    """
    从指定地址读取一段文本

    参数:
        address: 内存地址
        byte_size: 最多读多少字节, 默认 32

    返回:
        str: 读到的文本, 失败返回空字符串
    """
    try:
        raw = process.read_bytes(_memory_to_address(address), int(byte_size))
        return raw.split(b"\x00", 1)[0].decode("utf-8", errors="replace")
    except Exception as e:
        print(f"读取文本失败: {address}, 错误: {e}")
        return ""


def _memory_read_pointer(process, address):
    """
    读取某个地址里存着的指针值

    参数:
        address: 存放指针的内存地址

    返回:
        int: 指针指向的地址, 失败返回 0
    """
    try:
        target = _memory_to_address(address)
        if process.is_64_bit:
            return int(process.read_longlong(target)) & 0xFFFFFFFFFFFFFFFF
        return int(process.read_int(target)) & 0xFFFFFFFF
    except Exception as e:
        print(f"读取指针失败: {address}, 错误: {e}")
        return 0


def _memory_offsets(process, address, offsets):
    """
    按多级偏移一层层找到最终地址

    参数:
        address: 起始地址, 一般填模块基址
        offsets: 偏移列表, 如 [0x10, 0x2C, 0x8]

    返回:
        int: 最终地址, 失败返回 0
    """
    try:
        chain = [_memory_to_address(item) for item in (offsets or [])]
        if not chain:
            return _memory_to_address(address)
        return int(process.resolve_offsets(_memory_to_address(address), chain))
    except Exception as e:
        print(f"按偏移找地址失败: {address}, 错误: {e}")
        return 0


def _memory_pack(value, kind):
    """
    按数据类型把值打包成内存里的字节

    参数:
        value: 要转换的值
        kind: 数据类型, 可选 整数 / 小数 / 文本

    返回:
        bytes: 内存字节
    """
    text = str(kind).strip()
    if text == "小数":
        return struct.pack("<f", float(value))
    if text == "双精度":
        return struct.pack("<d", float(value))
    if text == "长整数":
        return struct.pack("<q", int(value))
    if text == "文本":
        return str(value).encode("utf-8")
    return struct.pack("<i", int(value))


def _memory_scan(process, value, kind="整数", module="", limit=0):
    """
    在内存里搜索指定的值, 返回命中的地址列表

    参数:
        value: 要找的值, 按数据类型解释
        kind: 数据类型, 可选 整数 / 小数 / 文本
        module: 只在某个模块里搜, 如 game.exe, 留空则搜整个进程
        limit: 最多返回多少个地址, 填 0 表示全部返回, 默认 0

    返回:
        list: 命中的地址列表, 没找到返回空列表

    说明:
        同一个数值在内存里可能出现很多次, 只靠一次搜索很难确定哪个才是目标。
        正确做法是 搜索地址 拿到一批候选, 让数值变化一次, 再用 过滤地址 筛掉没变的。
    """
    try:
        raw = _memory_pack(value, kind)
        pattern = re.escape(raw)
        if str(module or "").strip():
            info = pymem.process.module_from_name(process.process_handle, str(module).strip())
            found = process.pattern_scan_module(pattern, info, return_multiple=True)
        else:
            found = process.pattern_scan_all(pattern, return_multiple=True)
        addresses = [int(item) for item in (found or [])]
        keep = int(limit or 0)
        if len(addresses) > 100000:
            print(f"共命中 {len(addresses)} 个, 数量偏多; 建议先限定到某个模块, 或缩小数值范围")
        if keep > 0:
            return addresses[:keep]
        return addresses
    except Exception as e:
        print(f"搜索数值失败: {value}, 错误: {e}")
        return []


def _memory_filter(process, addresses, value, kind="整数"):
    """
    从一批地址里筛出当前值仍然等于给定值的那些

    参数:
        addresses: 上一次搜索或过滤得到的地址列表
        value: 现在应该是的值
        kind: 数据类型, 与搜索时保持一致

    返回:
        list: 还匹配的地址列表

    说明:
        这是确定目标地址的关键一步。搜索到的候选地址先留着, 让程序里的数值变化,
        再用新值过滤一遍, 剩下的通常就只有一两个。
    """
    try:
        raw = _memory_pack(value, kind)
        size = len(raw)
        kept = []
        for item in addresses or []:
            try:
                address = _memory_to_address(item)
                if process.read_bytes(address, size) == raw:
                    kept.append(address)
            except Exception as e:
                print(f"读地址失败: {e}")
                continue
        return kept
    except Exception as e:
        print(f"过滤地址失败: {e}")
        return []


def _memory_unprotect(process, address, size):
    """
    临时把目标内存改成可读可写, 因为有些页是只读的, 直接写会失败

    参数:
        address: 内存地址
        size: 要改多少字节

    返回:
        int: 原来的保护标志, 失败返回 None
    """
    old = wintypes.DWORD()
    ok = _virtual_protect(
        wintypes.HANDLE(process.process_handle),
        ctypes.c_void_p(int(address)),
        ctypes.c_size_t(int(size)),
        wintypes.DWORD(PAGE_EXECUTE_READWRITE),
        ctypes.byref(old),
    )
    return int(old.value) if ok else None


def _memory_restore(process, address, size, old):
    """
    写完把内存保护恢复成原来的样子, 不留隐患

    参数:
        address: 内存地址
        size: 改了多少字节
        old: 解除保护时拿到的原标志
    """
    if old is None:
        return
    tmp = wintypes.DWORD()
    _virtual_protect(
        wintypes.HANDLE(process.process_handle),
        ctypes.c_void_p(int(address)),
        ctypes.c_size_t(int(size)),
        wintypes.DWORD(int(old)),
        ctypes.byref(tmp),
    )


def _memory_write_int(process, address, value):
    """
    把整数写入指定地址, 只读页会自动解除保护

    参数:
        address: 内存地址
        value: 要写入的整数
    """
    target = _memory_to_address(address)
    old = _memory_unprotect(process, target, 4)
    try:
        process.write_int(target, int(value))
    except Exception as e:
        print(f"写入整数失败: {address}, 错误: {e}")
    finally:
        _memory_restore(process, target, 4, old)


def _memory_write_float(process, address, value):
    """
    把小数写入指定地址, 只读页会自动解除保护

    参数:
        address: 内存地址
        value: 要写入的小数
    """
    target = _memory_to_address(address)
    old = _memory_unprotect(process, target, 4)
    try:
        process.write_float(target, float(value))
    except Exception as e:
        print(f"写入小数失败: {address}, 错误: {e}")
    finally:
        _memory_restore(process, target, 4, old)


def _memory_write_str(process, address, text):
    """
    把文本写入指定地址, 以 0 结尾, 只读页会自动解除保护

    参数:
        address: 内存地址
        text: 要写入的文本
    """
    target = _memory_to_address(address)
    size = len(str(text).encode("utf-8")) + 1
    old = _memory_unprotect(process, target, size)
    try:
        process.write_string(target, str(text))
    except Exception as e:
        print(f"写入文本失败: {address}, 错误: {e}")
    finally:
        _memory_restore(process, target, size, old)


def _memory_alloc(process, size=1024):
    """
    在目标进程里申请一块内存

    参数:
        size: 申请多少字节, 默认 1024

    返回:
        int: 申请到的地址, 失败返回 0
    """
    try:
        return int(process.allocate(int(size)))
    except Exception as e:
        print(f"分配内存失败: {e}")
        return 0


def _memory_free(process, address):
    """
    释放之前申请的内存

    参数:
        address: 分配内存返回的地址
    """
    try:
        process.free(_memory_to_address(address))
    except Exception as e:
        print(f"释放内存失败: {address}, 错误: {e}")


def _memory_to_address(value):
    """
    把地址转成整数, 兼容 0x10 这类十六进制文本

    参数:
        value: 地址, 可以是整数或 0x 开头的文本

    返回:
        int: 地址数值
    """
    if isinstance(value, int):
        return value
    return int(str(value).strip(), 0)


def _memory_read_long(process, address):
    """
    读取 8 字节长整数

    参数:
        address: 内存地址

    返回:
        int: 读到的长整数, 失败返回 None
    """
    try:
        return struct.unpack("<q", process.read_bytes(_memory_to_address(address), 8))[0]
    except Exception as e:
        print(f"读取长整数失败: {address}, 错误: {e}")
        return None


def _memory_read_double(process, address):
    """
    读取 8 字节双精度小数

    参数:
        address: 内存地址

    返回:
        float: 读到的小数, 失败返回 None
    """
    try:
        return struct.unpack("<d", process.read_bytes(_memory_to_address(address), 8))[0]
    except Exception as e:
        print(f"读取双精度失败: {address}, 错误: {e}")
        return None


def _memory_read_bytes(process, address, byte_count):
    """
    读取一段原始字节

    参数:
        address: 内存地址
        byte_count: 要读取的字节数

    返回:
        bytes: 读到的字节, 失败返回 None
    """
    try:
        return bytes(process.read_bytes(_memory_to_address(address), int(byte_count)))
    except Exception as e:
        print(f"读取字节失败: {address}, 错误: {e}")
        return None


def _memory_write_long(process, address, value):
    """
    把 8 字节长整数写入指定地址

    参数:
        address: 内存地址
        value: 要写入的长整数
    """
    target = _memory_to_address(address)
    raw = struct.pack("<q", int(value))
    old = _memory_unprotect(process, target, len(raw))
    try:
        process.write_bytes(target, raw)
    except Exception as e:
        print(f"写入长整数失败: {address}, 错误: {e}")
    finally:
        _memory_restore(process, target, len(raw), old)


def _memory_write_double(process, address, value):
    """
    把 8 字节双精度小数写入指定地址

    参数:
        address: 内存地址
        value: 要写入的小数
    """
    target = _memory_to_address(address)
    raw = struct.pack("<d", float(value))
    old = _memory_unprotect(process, target, len(raw))
    try:
        process.write_bytes(target, raw)
    except Exception as e:
        print(f"写入双精度失败: {address}, 错误: {e}")
    finally:
        _memory_restore(process, target, len(raw), old)


def _memory_write_bytes(process, address, data):
    """
    把一段原始字节写入指定地址

    参数:
        address: 内存地址
        data: 字节内容, 可以是 bytes, 整数列表或文本
    """
    if isinstance(data, str):
        raw = data.encode("utf-8")
    elif isinstance(data, (list, tuple)):
        raw = bytes(int(item) for item in data)  # type: ignore
    else:
        raw = bytes(data)
    target = _memory_to_address(address)
    old = _memory_unprotect(process, target, len(raw))
    try:
        process.write_bytes(target, raw)
    except Exception as e:
        print(f"写入字节失败: {address}, 错误: {e}")
    finally:
        _memory_restore(process, target, len(raw), old)


def _memory_module_size(process, module):
    """
    获取模块占用大小

    参数:
        module: 模块文件名, 如 game.exe

    返回:
        int: 模块大小, 单位字节, 找不到返回 None
    """
    name = str(module).strip().lower()
    for item in _memory_modules(process):
        if item["name"].lower() == name:
            return int(item["size"])
    return None


def _memory_open_target(process):
    """
    把进程名或进程对象统一成进程对象

    参数:
        process: 进程名, 进程编号或已有的进程对象

    返回:
        tuple: 进程对象和是否由本函数打开, 打开失败时进程对象为 None
    """
    if hasattr(process, "process_handle"):
        return process, False
    pm = _memory_attach(process)
    return pm, pm is not None


def _memory_read_uint(process, address, size):
    """
    读取指定长度的小端无符号整数

    参数:
        process: 进程对象
        address: 内存地址
        size: 字节数, 常用 1 2 4 8

    返回:
        int: 读到的整数
    """
    return int.from_bytes(process.read_bytes(int(address), int(size)), "little")


def _memory_read_cstring(process, address, limit=256):
    """
    读取以 0 结尾的文本

    参数:
        process: 进程对象
        address: 内存地址
        limit: 最多读取多少字节

    返回:
        str: 读到的文本
    """
    raw = process.read_bytes(int(address), int(limit))
    return raw.split(b"\x00", 1)[0].decode("ascii", errors="replace")


def _memory_regions(process):
    """
    枚举进程的全部内存区域

    参数:
        process: 进程名或进程对象

    返回:
        list: 每项是 {base, size, protect, state}, 失败返回空列表

    说明:
        base 是区域起始地址, size 是区域大小, protect 是保护标志,
        state 是状态标志, 例如 0x1000 表示已提交。
    """
    pm, opened = _memory_open_target(process)
    if pm is None:
        return []
    try:
        result = []
        address = 0
        info = _MEMORY_BASIC_INFORMATION()
        while address < 0x7FFFFFFF0000:
            written = _virtual_query_ex(
                wintypes.HANDLE(pm.process_handle),
                ctypes.c_void_p(address),
                ctypes.byref(info),
                ctypes.sizeof(info),
            )
            if not written:
                break
            base = int(info.BaseAddress or 0)
            size = int(info.RegionSize)
            result.append(
                {
                    "base": base,
                    "size": size,
                    "protect": int(info.Protect),
                    "state": int(info.State),
                },
            )
            if size <= 0:
                break
            address = base + size
        return result
    except Exception as e:
        print(f"枚举内存区域失败: {e}")
        return []
    finally:
        if opened:
            pm.close_process()


def _memory_pattern_bytes(pattern):
    """
    把 48 8B ?? ?? 89 这样的特征码转成正则字节串

    参数:
        pattern: 特征码文本, 用问号表示任意字节

    返回:
        bytes: 用于扫描的正则字节串
    """
    tokens = str(pattern).replace(",", " ").split()
    if not tokens:
        raise ValueError("特征码不能为空")
    parts = []
    for token in tokens:
        text = token.strip().upper()
        if text in ("??", "?", "**"):
            parts.append(b".")
        elif len(text) == 2:
            parts.append(b"\\x" + text.encode("ascii"))
        else:
            raise ValueError(f"无法识别的特征码片段: {token}")
    return b"".join(parts)


def _memory_scan_pattern(process, pattern, module=""):
    """
    按特征码在内存里搜索

    参数:
        process: 进程名或进程对象
        pattern: 特征码, 如 48 8B ?? ?? 89, 问号表示任意字节
        module: 只在某个模块里搜, 如 game.exe, 留空则搜整个进程

    返回:
        int: 第一个命中的地址, 没找到或失败返回 0
    """
    pm, opened = _memory_open_target(process)
    if pm is None:
        return 0
    try:
        regex = _memory_pattern_bytes(pattern)
        name = str(module or "").strip()
        if name:
            info = pymem.process.module_from_name(pm.process_handle, name)
            found = pymem.pattern.pattern_scan_module(pm.process_handle, info, regex)
        else:
            found = pymem.pattern.pattern_scan_all(pm.process_handle, regex)
        return int(found) if found else 0
    except Exception as e:
        print(f"特征码扫描失败: {pattern}, 错误: {e}")
        return 0
    finally:
        if opened:
            pm.close_process()


def _memory_protect(process, address, size, protection=0x40):
    """
    修改指定内存的保护属性

    参数:
        process: 进程名或进程对象
        address: 内存地址
        size: 要修改的字节数
        protection: 保护标志, 默认 0x40 即可读可写可执行

    返回:
        int: 修改前的保护标志, 失败返回 0
    """
    pm, opened = _memory_open_target(process)
    if pm is None:
        return 0
    try:
        old = wintypes.DWORD()
        ok = _virtual_protect(
            wintypes.HANDLE(pm.process_handle),
            ctypes.c_void_p(_memory_to_address(address)),
            ctypes.c_size_t(int(size)),
            wintypes.DWORD(int(protection)),
            ctypes.byref(old),
        )
        if not ok:
            print(f"修改内存保护失败, 错误码: {ctypes.get_last_error()}")
            return 0
        return int(old.value)
    except Exception as e:
        print(f"修改内存保护时发生错误: {e}")
        return 0
    finally:
        if opened:
            pm.close_process()


def _memory_threads(process):
    """
    列出进程里的全部线程

    参数:
        process: 进程名或进程对象

    返回:
        list: 每项是 {tid, pid, priority}, 失败返回空列表
    """
    pm, opened = _memory_open_target(process)
    if pm is None:
        return []
    snapshot = None
    try:
        pid = int(pm.process_id)
        snapshot = _create_snapshot(TH32CS_SNAPTHREAD, 0)
        if snapshot is None or snapshot == _INVALID_HANDLE_VALUE:
            print(f"创建线程快照失败, 错误码: {ctypes.get_last_error()}")
            return []
        entry = _THREADENTRY32()
        entry.dwSize = ctypes.sizeof(_THREADENTRY32)
        result = []
        ok = _thread32_first(snapshot, ctypes.byref(entry))
        while ok:
            if int(entry.th32OwnerProcessID) == pid:
                result.append(
                    {
                        "tid": int(entry.th32ThreadID),
                        "pid": int(entry.th32OwnerProcessID),
                        "priority": int(entry.tpBasePri),
                    },
                )
            ok = _thread32_next(snapshot, ctypes.byref(entry))
        return result
    except Exception as e:
        print(f"枚举线程失败: {e}")
        return []
    finally:
        if snapshot is not None and snapshot != _INVALID_HANDLE_VALUE:
            _close_handle(snapshot)
        if opened:
            pm.close_process()


def _memory_export(process, module, function):
    """
    解析模块导出表, 取导出函数的地址

    参数:
        process: 进程名或进程对象
        module: 模块名, 如 user32.dll
        function: 导出函数名, 如 MessageBoxW

    返回:
        int: 函数地址, 找不到或失败返回 0
    """
    pm, opened = _memory_open_target(process)
    if pm is None:
        return 0
    try:
        base = _memory_base(pm, module)
        if not base:
            print(f"找不到模块: {module}")
            return 0
        pe_offset = _memory_read_uint(pm, base + 0x3C, 4)
        pe_header = base + pe_offset
        if pm.read_bytes(pe_header, 4) != b"PE\x00\x00":
            print(f"模块 {module} 不是有效的 PE 文件")
            return 0
        optional = pe_header + 24
        magic = _memory_read_uint(pm, optional, 2)
        if magic == 0x20B:
            export_offset = 0x70
        elif magic == 0x10B:
            export_offset = 0x60
        else:
            print(f"无法识别的 PE 格式, magic: 0x{magic:X}")
            return 0
        export_rva = _memory_read_uint(pm, optional + export_offset, 4)
        export_size = _memory_read_uint(pm, optional + export_offset + 4, 4)
        if not export_rva:
            print(f"模块 {module} 没有导出表")
            return 0
        export_addr = base + export_rva
        number_of_functions = _memory_read_uint(pm, export_addr + 0x14, 4)
        number_of_names = _memory_read_uint(pm, export_addr + 0x18, 4)
        address_of_functions = _memory_read_uint(pm, export_addr + 0x1C, 4)
        address_of_names = _memory_read_uint(pm, export_addr + 0x20, 4)
        address_of_ordinals = _memory_read_uint(pm, export_addr + 0x24, 4)
        if number_of_names <= 0 or number_of_names > 65536:
            print(f"模块 {module} 没有可用的导出函数")
            return 0
        if not address_of_functions or not address_of_names or not address_of_ordinals:
            print(f"模块 {module} 的导出表不完整")
            return 0
        target = str(function).strip()
        for index in range(number_of_names):
            name_rva = _memory_read_uint(pm, base + address_of_names + index * 4, 4)
            if not name_rva:
                continue
            name = _memory_read_cstring(pm, base + name_rva)
            if name != target:
                continue
            ordinal = _memory_read_uint(pm, base + address_of_ordinals + index * 2, 2)
            if ordinal >= number_of_functions:
                print(f"导出函数 {target} 的序号 {ordinal} 越界")
                return 0
            func_rva = _memory_read_uint(pm, base + address_of_functions + ordinal * 4, 4)
            if not func_rva:
                print(f"导出函数 {target} 没有地址")
                return 0
            if export_size and export_rva <= func_rva < export_rva + export_size:
                print(f"导出函数 {target} 是转发导出, 暂不支持解析")
                return 0
            return int(base + func_rva)
        print(f"模块 {module} 中找不到导出函数 {function}")
        return 0
    except Exception as e:
        print(f"解析模块导出失败: {e}")
        return 0
    finally:
        if opened:
            pm.close_process()


def _memory_operations() -> dict:
    """
    返回本库的操作表

    返回:
        操作名到处理函数的映射
    """
    return {
        "打开进程": _memory_attach,
        "关闭进程": _memory_close,
        "进程编号": _memory_pid,
        "是否64位": _memory_is_64,
        "模块基址": _memory_base,
        "模块列表": _memory_modules,
        "读取整数": _memory_read_int,
        "读取小数": _memory_read_float,
        "读取长整数": _memory_read_long,
        "读取双精度": _memory_read_double,
        "读取字节": _memory_read_bytes,
        "读取文本": _memory_read_str,
        "读取指针": _memory_read_pointer,
        "多级偏移": _memory_offsets,
        "模块大小": _memory_module_size,
        "搜索地址": _memory_scan,
        "过滤地址": _memory_filter,
        "内存区域": _memory_regions,
        "特征码扫描": _memory_scan_pattern,
        "线程列表": _memory_threads,
        "模块导出": _memory_export,
        "修改保护": _memory_protect,
        "写入整数": _memory_write_int,
        "写入小数": _memory_write_float,
        "写入长整数": _memory_write_long,
        "写入双精度": _memory_write_double,
        "写入字节": _memory_write_bytes,
        "写入文本": _memory_write_str,
        "分配内存": _memory_alloc,
        "释放内存": _memory_free,
    }


def _memory_describe() -> list:
    """
    列出本库支持的操作

    Returns:
        操作名列表, 按注册顺序
    """
    return list(_memory_operations())


def memory_lib(operation, *args):
    """
    内存操作统一入口

    参数:
        operation: 操作名称
        args: 操作参数

    返回:
        操作结果, 未知操作或出错时返回 False
    """

    try:
        operation_func = _memory_operations().get(operation)
        if operation_func:
            return operation_func(*args)  # type: ignore
        else:
            print(f"错误: 未知的内存操作 '{operation}'")
            return False
    except Exception as e:
        print(f"执行内存操作 '{operation}' 时发生错误: {e}")
        return False
'''

network_lib = r'''import base64
import os
import smtplib
import socket
import ssl
import struct
import threading
import time
from email.header import Header
from email.mime.text import MIMEText
from urllib.parse import quote, unquote, urlparse
import requests
import uvicorn
from fastapi import APIRouter, FastAPI, HTTPException, Request


_network_app = FastAPI()


def _network_read_body(response):
    """
    读取响应体

    参数:
        response: requests 的响应对象

    返回:
        能解析成 JSON 就返回 dict/list, 否则返回文本, 空响应返回空字符串
    """
    try:
        return response.json()
    except ValueError:
        return response.text


def _network_handle_response(response):
    """
    统一处理响应, 2xx 返回解析后的数据, 否则返回状态码和文本

    参数:
        response: requests 的响应对象

    返回:
        dict/list/str 或 状态码和文本的元组
    """
    if 200 <= response.status_code < 300:
        return _network_read_body(response)
    return response.status_code, response.text


def _network_create_router(path, logic, method):
    """
    创建路由

    参数:
        path: 接口路径
        logic: 处理函数, 必须是异步函数
        method: 请求方法, POST 或 GET

    返回:
        APIRouter: 路由对象
    """
    router = APIRouter()

    async def _network_process_request(request):
        """
        按请求方法解析参数并调用业务逻辑

        参数:
            request: FastAPI 请求对象

        返回:
            业务逻辑返回的结果
        """
        response_data = { "url": str(request.url), "status": 200 }
        if request.method == "GET":
            query_params = request.query_params
            for key, value in query_params.items():
                response_data[key] = value
            return await logic(response_data)
        else:
            body = await request.json()
            body.update(response_data)
            data = await logic(body)
            return data

    if method.upper() == "POST":
        @router.post(path)
        async def _network_post(request: Request):  # type: ignore
            """
            POST 路由处理函数

            参数:
                request: FastAPI 请求对象

            返回:
                process_request 的处理结果
            """
            return await _network_process_request(request)
    elif method.upper() == "GET":
        @router.get(path)
        async def _network_get(request: Request):  # type: ignore
            """
            GET 路由处理函数

            参数:
                request: FastAPI 请求对象

            返回:
                process_request 的处理结果
            """
            return await _network_process_request(request)
    else:
        raise HTTPException(status_code=400, detail=f"不支持的请求方法: {method}")

    return router


def _network_register_router(url, logic, method):
    """
    注册路由到服务器

    参数:
        url: 接口路径
        logic: 处理函数, 必须是异步函数
        method: 请求方法, POST 或 GET
    """
    router = _network_create_router(url, logic, method)
    _network_app.include_router(router)


_network_server_state = { "server": None, "thread": None }


def _network_run_server(host, port):
    """
    启动 HTTP 服务器

    参数:
        host: 服务器地址
        port: 端口号
    """
    running = _network_server_state["server"]
    if running is not None and not running.should_exit:  # type: ignore
        print("服务器已在运行, 如需重启请先调用 网络*('停止')")
        return
    config = uvicorn.Config(_network_app, host=host, port=port, log_level="error")
    server = uvicorn.Server(config)

    def _network_runs():
        """在后台线程中运行 uvicorn 服务器"""
        server.run()

    thread = threading.Thread(target=_network_runs, daemon=True)
    _network_server_state["server"] = server  # type: ignore
    _network_server_state["thread"] = thread  # type: ignore
    thread.start()
    print(f"服务器已启动: http://{host}:{port}")


def _network_stop_server():
    """
    停止 HTTP 服务器
    """
    server = _network_server_state["server"]
    if server is None:
        print("服务器还没有启动")
        return

    server.should_exit = True  # type: ignore
    thread = _network_server_state["thread"]
    if thread is not None:
        thread.join(timeout=5)  # type: ignore
    _network_server_state["server"] = None
    _network_server_state["thread"] = None
    print("服务器已停止")


def _network_request(url, method="GET", data=None, headers=None, timeout=10):
    """
    发起任意方法的 HTTP 请求

    参数:
        url: 请求地址
        method: 请求方法, GET, POST, PUT, DELETE, PATCH, HEAD 等
        data: 请求数据, 字典类型, GET 时作为查询参数
        headers: 请求头, 可选
        timeout: 超时时间, 单位秒, 默认 10

    返回:
        dict/list/str: 2xx 返回响应体, 否则返回状态码和文本
    """
    try:
        name = str(method or "GET").upper()
        if name in ("GET", "HEAD", "DELETE", "OPTIONS"):
            response = requests.request(name, url, params=data, headers=headers, timeout=timeout)
        else:
            response = requests.request(name, url, json=data, headers=headers, timeout=timeout)
        return _network_handle_response(response)
    except Exception as e:
        print(f"发起 {method} 请求 {url} 时发生错误: {e}")
        return None


def _network_download_progress(url, save_path, headers=None, timeout=60):
    """
    下载文件并显示进度

    参数:
        url: 文件下载地址
        save_path: 保存路径
        headers: 请求头, 可选
        timeout: 超时时间, 单位秒, 默认 60
    """
    try:
        response = requests.get(url, headers=headers, timeout=timeout, stream=True)
        if not (200 <= response.status_code < 300):
            print(f"下载文件失败: {response.status_code}")
            return

        total = int(response.headers.get("content-length") or 0)
        save_dir = os.path.dirname(save_path)
        if save_dir:
            os.makedirs(save_dir, exist_ok=True)  # type: ignore

        done = 0
        with open(save_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if not chunk:
                    continue
                f.write(chunk)
                done += len(chunk)
                if total:
                    percent = done * 100 / total
                    print(f"\r下载中 {percent:5.1f}%  {done / 1048576:.2f}/{total / 1048576:.2f} MB", end="")
                else:
                    print(f"\r已下载 {done / 1048576:.2f} MB", end="")
        print()
        print(f"下载完成: {save_path}")
    except Exception as e:
        print(f"\n下载文件 {url} 时发生错误: {e}")


def _network_post(url, data, headers=None, timeout=10):
    """
    发起 POST 请求

    参数:
        url: 请求地址
        data: 请求数据, 字典类型
        headers: 请求头, 可选
        timeout: 超时时间, 单位秒, 默认 10

    返回:
        dict/tuple: 成功返回 JSON 数据, 失败返回状态码和错误信息
    """
    try:
        response = requests.post(url, json=data, headers=headers, timeout=timeout)
        return _network_handle_response(response)
    except requests.exceptions.Timeout:
        print(f"POST 请求 {url} 超时")
        return None
    except requests.exceptions.ConnectionError:
        print(f"POST 请求 {url} 连接失败")
        return None
    except Exception as e:
        print(f"发起 POST 请求 {url} 时发生错误: {e}")
        return None


def _network_get(url, params=None, headers=None, timeout=10):
    """
    发起 GET 请求

    参数:
        url: 请求地址
        params: 请求参数, 可选, 字典类型
        headers: 请求头, 可选
        timeout: 超时时间, 单位秒, 默认 10

    返回:
        dict/tuple: 成功返回 JSON 数据, 失败返回状态码和错误信息
    """
    try:
        response = requests.get(url, params=params, headers=headers, timeout=timeout)
        return _network_handle_response(response)
    except requests.exceptions.Timeout:
        print(f"GET 请求 {url} 超时")
        return None
    except requests.exceptions.ConnectionError:
        print(f"GET 请求 {url} 连接失败")
        return None
    except Exception as e:
        print(f"发起 GET 请求 {url} 时发生错误: {e}")
        return None


def _network_put(url, data, headers=None, timeout=10):
    """
    发起 PUT 请求

    参数:
        url: 请求地址
        data: 请求数据, 字典类型
        headers: 请求头, 可选
        timeout: 超时时间, 单位秒, 默认 10

    返回:
        dict/tuple: 成功返回 JSON 数据, 失败返回状态码和错误信息
    """
    try:
        response = requests.put(url, json=data, headers=headers, timeout=timeout)
        return _network_handle_response(response)
    except requests.exceptions.Timeout:
        print(f"PUT 请求 {url} 超时")
        return None
    except requests.exceptions.ConnectionError:
        print(f"PUT 请求 {url} 连接失败")
        return None
    except Exception as e:
        print(f"发起 PUT 请求 {url} 时发生错误: {e}")
        return None


def _network_delete(url, headers=None, timeout=10):
    """
    发起 DELETE 请求

    参数:
        url: 请求地址
        headers: 请求头, 可选
        timeout: 超时时间, 单位秒, 默认 10

    返回:
        dict/tuple: 成功返回 JSON 数据, 失败返回状态码和错误信息
    """
    try:
        response = requests.delete(url, headers=headers, timeout=timeout)
        return _network_handle_response(response)
    except requests.exceptions.Timeout:
        print(f"DELETE 请求 {url} 超时")
        return None
    except requests.exceptions.ConnectionError:
        print(f"DELETE 请求 {url} 连接失败")
        return None
    except Exception as e:
        print(f"发起 DELETE 请求 {url} 时发生错误: {e}")
        return None


def _network_download(url, save_path, headers=None, timeout=30):
    """
    下载文件

    参数:
        url: 文件下载地址
        save_path: 保存路径
        headers: 请求头, 可选
        timeout: 超时时间, 单位秒, 默认 30
    """
    try:
        response = requests.get(url, headers=headers, timeout=timeout, stream=True)
        if 200 <= response.status_code < 300:
            save_dir = os.path.dirname(save_path)
            if save_dir:
                os.makedirs(save_dir, exist_ok=True)  # type: ignore
            with open(save_path, "wb") as f:
                f.writelines(response.iter_content(chunk_size=8192))
            return
        print(f"下载文件失败: {response.status_code}")
    except Exception as e:
        print(f"下载文件 {url} 时发生错误: {e}")


def _network_upload(url, file_path, field_name="file", headers=None, timeout=30):
    """
    上传文件

    参数:
        url: 上传地址
        file_path: 文件路径
        field_name: 表单字段名, 默认 file
        headers: 请求头, 可选
        timeout: 超时时间, 单位秒, 默认 30

    返回:
        dict/tuple: 成功返回 JSON 数据, 失败返回状态码和错误信息
    """
    try:
        with open(file_path, "rb") as f:
            files = { field_name: f }
            response = requests.post(url, files=files, headers=headers, timeout=timeout)
        return _network_handle_response(response)
    except Exception as e:
        print(f"上传文件 {file_path} 时发生错误: {e}")
        return None


def _network_encode_url(text):
    """
    对文本做 URL 编码

    参数:
        text: 要编码的文本

    返回:
        str: 编码后的文本
    """
    return quote(str(text), safe="")


def _network_decode_url(text):
    """
    对文本做 URL 解码

    参数:
        text: 已编码的文本

    返回:
        str: 解码后的文本
    """
    return unquote(str(text))


def _network_post_form(url, data, headers=None, timeout=10):
    """
    以表单格式发起 POST 请求

    参数:
        url: 请求地址
        data: 表单数据, 字典类型
        headers: 请求头, 可选
        timeout: 超时时间, 单位秒, 默认 10

    返回:
        dict/tuple: 成功返回响应数据, 失败返回状态码和错误信息
    """
    try:
        response = requests.post(url, data=data, headers=headers, timeout=timeout)
        return _network_handle_response(response)
    except requests.exceptions.Timeout:
        print(f"表单请求 {url} 超时")
        return None
    except requests.exceptions.ConnectionError:
        print(f"表单请求 {url} 连接失败")
        return None
    except Exception as e:
        print(f"发起表单请求 {url} 时发生错误: {e}")
        return None


def _network_response(url, method="GET", data=None, headers=None, timeout=10):
    """
    发起请求并返回状态码 响应头与响应体

    参数:
        url: 请求地址
        method: 请求方法, 默认 GET
        data: 请求数据, GET 时作为查询参数, 其他方法按 JSON 发送
        headers: 请求头, 可选
        timeout: 超时时间, 单位秒, 默认 10

    返回:
        dict: 含 status headers body 三个字段, 失败返回 None
    """
    try:
        name = str(method or "GET").upper()
        if name in ("GET", "HEAD", "DELETE", "OPTIONS"):
            response = requests.request(name, url, params=data, headers=headers, timeout=timeout)
        else:
            response = requests.request(name, url, json=data, headers=headers, timeout=timeout)
        return { "status": response.status_code, "headers": dict(response.headers), "body": _network_read_body(response) }
    except requests.exceptions.Timeout:
        print(f"请求 {url} 超时")
        return None
    except requests.exceptions.ConnectionError:
        print(f"请求 {url} 连接失败")
        return None
    except Exception as e:
        print(f"请求 {url} 时发生错误: {e}")
        return None


def _network_resolve_dns(host):
    """
    解析域名对应的 IP 地址

    参数:
        host: 域名或主机名

    返回:
        list: 去重后的 IP 列表, 失败返回空列表
    """
    try:
        infos = socket.getaddrinfo(str(host), None)
        result = []
        for info in infos:
            ip = str(info[4][0])  # type: ignore
            if ip not in result:
                result.append(ip)
        return result
    except Exception as e:
        print(f"解析域名 {host} 失败: {e}")
        return []


def _network_tcp_send(host, port, data, timeout=5, encoding="utf-8"):
    """
    建立 TCP 连接发送文本并读取一次响应

    参数:
        host: 主机名或 IP 地址
        port: 端口号
        data: 要发送的文本
        timeout: 超时时间, 单位秒, 默认 5
        encoding: 文本编码, 默认 utf-8

    返回:
        str: 服务端响应文本, 失败返回空字符串
    """
    chunks = []
    try:
        with socket.create_connection((str(host), int(port)), timeout=float(timeout)) as sock:
            sock.settimeout(float(timeout))
            sock.sendall(str(data).encode(str(encoding)))
            total = 0
            try:
                while total < 65536:
                    part = sock.recv(min(65536 - total, 4096))
                    if not part:
                        break
                    chunks.append(part)
                    total += len(part)
            except socket.timeout:
                pass
        return b"".join(chunks).decode(str(encoding), errors="replace")
    except Exception as e:
        print(f"TCP 发送到 {host}:{port} 时发生错误: {e}")
        return ""


def _network_udp_send(host, port, data, timeout=5, encoding="utf-8"):
    """
    通过 UDP 发送文本并等待一次响应

    参数:
        host: 主机名或 IP 地址
        port: 端口号
        data: 要发送的文本
        timeout: 超时时间, 单位秒, 默认 5
        encoding: 文本编码, 默认 utf-8

    返回:
        str: 服务端响应文本, 失败返回空字符串
    """
    sock = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(float(timeout))
        sock.sendto(str(data).encode(str(encoding)), (str(host), int(port)))
        response, _ = sock.recvfrom(65536)
        return response.decode(str(encoding), errors="replace")
    except Exception as e:
        print(f"UDP 发送到 {host}:{port} 时发生错误: {e}")
        return ""
    finally:
        if sock is not None:
            try:
                sock.close()
            except Exception as e:
                print(f"关闭 UDP 套接字时发生错误: {e}")


def _network_ws_build_frame(data, opcode=0x1):
    """
    构造客户端 WebSocket 帧, 客户端发送的帧必须加掩码

    参数:
        data: 帧内容, 字节串
        opcode: 帧类型, 1 为文本, 10 为 pong

    返回:
        bytes: 可直接发送的帧数据
    """
    payload = data if isinstance(data, bytes) else bytes(data)
    header = bytearray()
    header.append(0x80 | (opcode & 0x0F))
    length = len(payload)
    if length < 126:
        header.append(0x80 | length)
    elif length <= 0xFFFF:
        header.append(0x80 | 126)
        header.extend(struct.pack(">H", length))
    else:
        header.append(0x80 | 127)
        header.extend(struct.pack(">Q", length))
    mask = os.urandom(4)
    header.extend(mask)
    masked = bytes(byte ^ mask[index % 4] for index, byte in enumerate(payload))
    return bytes(header) + masked


def _network_ws_read_exact(sock, size, buffer):
    """
    从缓冲区或套接字读取指定字节数

    参数:
        sock: 套接字
        size: 需要读取的字节数
        buffer: 已收到但未消费的字节缓冲

    返回:
        bytes: 读取到的字节串
    """
    while len(buffer) < size:
        chunk = sock.recv(4096)
        if not chunk:
            raise ConnectionError("连接已关闭")
        buffer.extend(chunk)
    data = bytes(buffer[:size])
    del buffer[:size]
    return data


def _network_ws_read_frame(sock, buffer):
    """
    读取一个 WebSocket 帧

    参数:
        sock: 套接字
        buffer: 已收到但未消费的字节缓冲

    返回:
        tuple: 是否结束帧, 帧类型, 帧内容
    """
    first, second = _network_ws_read_exact(sock, 2, buffer)
    fin = bool(first & 0x80)
    opcode = first & 0x0F
    masked = bool(second & 0x80)
    length = second & 0x7F
    if length == 126:
        length = struct.unpack(">H", _network_ws_read_exact(sock, 2, buffer))[0]
    elif length == 127:
        length = struct.unpack(">Q", _network_ws_read_exact(sock, 8, buffer))[0]
    mask = _network_ws_read_exact(sock, 4, buffer) if masked else b""
    payload = _network_ws_read_exact(sock, length, buffer) if length else b""
    if masked:
        payload = bytes(byte ^ mask[index % 4] for index, byte in enumerate(payload))
    return fin, opcode, payload


def _network_websocket_request(url, message, timeout=10):
    """
    发起一次 WebSocket 请求, 发送文本并读取一条文本响应

    参数:
        url: WebSocket 地址, 支持 ws:// 和 wss://
        message: 要发送的文本
        timeout: 超时时间, 单位秒, 默认 10

    返回:
        str: 服务端返回的文本, 失败返回空字符串
    """
    sock = None
    try:
        parsed = urlparse(str(url))
        secure = parsed.scheme.lower() == "wss"
        host = parsed.hostname
        if not host:
            print(f"WebSocket 地址无效: {url}")
            return ""
        port = parsed.port or (443 if secure else 80)
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query

        sock = socket.create_connection((host, port), timeout=float(timeout))
        sock.settimeout(float(timeout))
        if secure:
            sock = ssl.create_default_context().wrap_socket(sock, server_hostname=host)

        key = base64.b64encode(os.urandom(16)).decode()
        host_header = host if port in (80, 443) else f"{host}:{port}"
        handshake = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host_header}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        sock.sendall(handshake.encode("utf-8"))

        buffer = bytearray()
        while b"\r\n\r\n" not in buffer:
            chunk = sock.recv(4096)
            if not chunk:
                print("WebSocket 握手失败: 连接被关闭")
                return ""
            buffer.extend(chunk)
        head, _, rest = bytes(buffer).partition(b"\r\n\r\n")
        buffer = bytearray(rest)
        status_line = head.split(b"\r\n", 1)[0].decode("latin-1")
        if "101" not in status_line:
            print(f"WebSocket 握手失败: {status_line}")
            return ""

        sock.sendall(_network_ws_build_frame(str(message).encode("utf-8"), 0x1))
        parts = []
        total = 0
        while total < 65536:
            try:
                fin, opcode, payload = _network_ws_read_frame(sock, buffer)
            except (ConnectionError, OSError):
                break
            if opcode == 0x8:
                break
            if opcode == 0x9:
                try:
                    sock.sendall(_network_ws_build_frame(payload, 0xA))
                except OSError:
                    pass
                continue
            if opcode in (0x0, 0x1, 0x2):
                parts.append(payload)
                total += len(payload)
            if fin:
                break
        return b"".join(parts).decode("utf-8", errors="replace")
    except socket.timeout:
        print(f"WebSocket 请求 {url} 超时")
        return ""
    except Exception as e:
        print(f"WebSocket 请求 {url} 时发生错误: {e}")
        return ""
    finally:
        if sock is not None:
            try:
                sock.close()
            except Exception as e:
                print(f"关闭 WebSocket 套接字时发生错误: {e}")


def _network_send_email(smtp_server, port, username, password, sender, receiver, subject, content, use_ssl=True):
    """
    通过 SMTP 发送纯文本邮件

    参数:
        smtp_server: 邮件服务器地址, 如 smtp.qq.com
        port: 邮件服务器端口, 如 465 或 587
        username: 登录账号
        password: 登录密码或授权码
        sender: 发件人邮箱
        receiver: 收件人邮箱
        subject: 邮件主题
        content: 邮件正文
        use_ssl: 是否使用 SSL, 假时改用 starttls, 默认真
    """
    server = None
    try:
        message = MIMEText(str(content), "plain", "utf-8")
        message["Subject"] = Header(str(subject), "utf-8")  # type: ignore
        message["From"] = str(sender)
        message["To"] = str(receiver)
        if use_ssl:
            server = smtplib.SMTP_SSL(str(smtp_server), int(port), timeout=10)
        else:
            server = smtplib.SMTP(str(smtp_server), int(port), timeout=10)
            server.starttls()
        if username:
            server.login(str(username), str(password))
        server.sendmail(str(sender), [str(receiver)], message.as_string())
        print(f"邮件已发送: {receiver}")
    except Exception as e:
        print(f"发送邮件失败: {e}")
    finally:
        if server is not None:
            try:
                server.quit()
            except Exception as e:
                print(f"关闭 SMTP 服务器话时发生错误: {e}")


def _network_create_session():
    """
    创建可复用的 HTTP 会话

    返回:
        requests.Session: 会话对象, 交给会话请求和会话Cookie使用
    """
    try:
        return requests.Session()
    except Exception as e:
        print(f"创建会话失败: {e}")
        return None


def _network_session_request(session, method, url, data=None, headers=None, timeout=10):
    """
    使用会话发起请求

    参数:
        session: 创建会话返回的对象
        method: 请求方法, 如 GET 或 POST
        url: 请求地址
        data: 请求数据, GET 系列作为查询参数, 其他方法按 JSON 发送
        headers: 请求头, 可选
        timeout: 超时时间, 单位秒, 默认 10

    返回:
        str: 响应文本, 失败返回空字符串
    """
    try:
        if session is None:
            print("错误: 会话对象无效, 请先使用创建会话")
            return ""
        name = str(method or "GET").upper()
        if name in ("GET", "HEAD", "DELETE", "OPTIONS"):
            response = session.request(name, str(url), params=data, headers=headers, timeout=timeout)
        else:
            response = session.request(name, str(url), json=data, headers=headers, timeout=timeout)
        return response.text
    except requests.exceptions.Timeout:
        print(f"会话请求 {url} 超时")
        return ""
    except requests.exceptions.ConnectionError:
        print(f"会话请求 {url} 连接失败")
        return ""
    except Exception as e:
        print(f"会话请求 {url} 时发生错误: {e}")
        return ""


def _network_session_cookies(session):
    """
    读取会话里的 Cookie

    参数:
        session: 创建会话返回的对象

    返回:
        dict: Cookie 名到值的映射, 失败返回空字典
    """
    try:
        if session is None:
            print("错误: 会话对象无效, 请先使用创建会话")
            return { }
        return dict(session.cookies)
    except Exception as e:
        print(f"读取会话 Cookie 失败: {e}")
        return { }


def _network_retry_request(url, method="GET", times=3, interval=1, data=None, headers=None, timeout=10):
    """
    请求失败时按次数重试

    参数:
        url: 请求地址
        method: 请求方法, 默认 GET
        times: 最大尝试次数, 默认 3
        interval: 每次重试间隔, 单位秒, 默认 1
        data: 请求数据, GET 系列作为查询参数, 其他方法按 JSON 发送
        headers: 请求头, 可选
        timeout: 超时时间, 单位秒, 默认 10

    返回:
        str: 成功的响应文本, 全部失败返回空字符串
    """
    try:
        name = str(method or "GET").upper()
        attempts = max(1, int(times))
        for attempt in range(1, attempts + 1):
            try:
                if name in ("GET", "HEAD", "DELETE", "OPTIONS"):
                    response = requests.request(name, str(url), params=data, headers=headers, timeout=timeout)
                else:
                    response = requests.request(name, str(url), json=data, headers=headers, timeout=timeout)
                if 200 <= response.status_code < 300:
                    return response.text
                print(f"第 {attempt} 次请求 {url} 返回状态码 {response.status_code}")
            except Exception as e:
                print(f"第 {attempt} 次请求 {url} 失败: {e}")
            if attempt < attempts:
                time.sleep(max(0, float(interval)))
        print(f"请求 {url} 重试 {attempts} 次后仍然失败")
        return ""
    except Exception as e:
        print(f"重试请求 {url} 时发生错误: {e}")
        return ""


def _network_resume_download(url, save_path, chunk_size=8192, headers=None, timeout=60):
    """
    断点续传下载文件

    参数:
        url: 文件下载地址
        save_path: 保存路径, 已存在文件会从末尾继续下载
        chunk_size: 每次写入的字节数, 默认 8192
        headers: 请求头, 可选
        timeout: 超时时间, 单位秒, 默认 60

    返回:
        int: 下载完成后的文件字节数, 失败返回 0
    """
    try:
        save_dir = os.path.dirname(str(save_path))
        if save_dir:
            os.makedirs(save_dir, exist_ok=True)  # type: ignore
        existing = os.path.getsize(str(save_path)) if os.path.exists(str(save_path)) else 0
        request_headers = dict(headers or { })
        if existing:
            request_headers["Range"] = f"bytes={existing}-"
        response = requests.get(str(url), headers=request_headers, timeout=timeout, stream=True)
        if response.status_code == 416:
            print(f"文件已完整: {save_path}")
            return existing
        if not (200 <= response.status_code < 300):
            print(f"断点续传失败: {response.status_code}")
            return 0
        mode = "ab" if existing and response.status_code == 206 else "wb"
        done = existing if mode == "ab" else 0
        with open(str(save_path), mode) as f:
            for chunk in response.iter_content(chunk_size=int(chunk_size)):
                if not chunk:
                    continue
                f.write(chunk)
                done += len(chunk)
        print(f"下载完成: {save_path}, 共 {done} 字节")
        return done
    except requests.exceptions.Timeout:
        print(f"断点续传 {url} 超时")
        return 0
    except Exception as e:
        print(f"断点续传 {url} 时发生错误: {e}")
        return 0


def _network_public_ip():
    """
    查询当前公网 IP

    返回:
        str: 公网 IP 地址, 失败返回空字符串
    """
    try:
        response = requests.get("https://api.ipify.org?format=json", timeout=10)
        if not (200 <= response.status_code < 300):
            print(f"查询公网 IP 失败: {response.status_code}")
            return ""
        try:
            return str(response.json().get("ip", ""))
        except ValueError:
            return response.text.strip()
    except requests.exceptions.Timeout:
        print("查询公网 IP 超时")
        return ""
    except Exception as e:
        print(f"查询公网 IP 时发生错误: {e}")
        return ""


def _network_operations() -> dict:
    """
    返回本库的操作表

    返回:
        操作名到处理函数的映射
    """
    return {
        "创建路由": _network_create_router,
        "路由": _network_register_router,
        "启动": _network_run_server,
        "停止": _network_stop_server,
        "获取请求": _network_get,
        "发送请求": _network_post,
        "更新请求": _network_put,
        "删除请求": _network_delete,
        "通用请求": _network_request,
        "下载": _network_download,
        "下载进度": _network_download_progress,
        "上传": _network_upload,
        "编码URL": _network_encode_url,
        "解码URL": _network_decode_url,
        "发送表单": _network_post_form,
        "获取响应": _network_response,
        "DNS解析": _network_resolve_dns,
        "TCP发送": _network_tcp_send,
        "UDP发送": _network_udp_send,
        "WebSocket请求": _network_websocket_request,
        "发送邮件": _network_send_email,
        "创建会话": _network_create_session,
        "会话请求": _network_session_request,
        "会话Cookie": _network_session_cookies,
        "请求重试": _network_retry_request,
        "断点续传": _network_resume_download,
        "公网IP": _network_public_ip,
    }


def _network_describe() -> list:
    """
    列出本库支持的操作

    Returns:
        操作名列表, 按注册顺序
    """
    return list(_network_operations())


def network_lib(operation=None, *args):
    """
    网络操作统一入口

    参数:
        operation: 操作名称
        args: 操作参数

    返回:
        操作结果, 未知操作或出错时返回 False
    """
    try:
        operation_func = _network_operations().get(operation)
        if operation_func:
            return operation_func(*args)  # type: ignore
        else:
            print(f"错误: 未知的网络操作 '{operation}'")
            return False
    except Exception as e:
        print(f"执行网络操作 '{operation}' 时发生错误: {e}")
        return False
'''

random_lib = r'''import random
import secrets
import string
import uuid
from datetime import date, timedelta


def _random_int(minValue, maxValue):
    """
    生成随机整数

    参数:
        minValue: 最小值, 包含
        maxValue: 最大值, 包含

    返回:
        int: 随机整数, 失败返回 None
    """
    try:
        if minValue > maxValue:
            print(f"错误: 最小值 {minValue} 不能大于最大值 {maxValue}")
            return None
        return random.randint(minValue, maxValue)
    except Exception as e:
        print(f"生成随机整数时发生错误: {e}")
        return None


def _random_float(minValue, maxValue):
    """
    生成随机浮点数

    参数:
        minValue: 最小值
        maxValue: 最大值

    返回:
        float: 随机浮点数, 失败返回 None
    """
    try:
        if minValue > maxValue:
            print(f"错误: 最小值 {minValue} 不能大于最大值 {maxValue}")
            return None
        return random.uniform(minValue, maxValue)
    except Exception as e:
        print(f"生成随机浮点数时发生错误: {e}")
        return None


def _random_choice(*elements):
    """
    从多个元素中随机选择一个

    参数:
        *elements: 可变参数, 可以是任意数量的元素

    返回:
        任意类型: 随机选择的元素, 失败返回 None
    """
    try:
        if not elements:
            print("错误: 至少需要提供一个元素")
            return None
        return random.choice(elements)
    except Exception as e:
        print(f"随机选择元素时发生错误: {e}")
        return None


def _random_choice_list(lst):
    """
    从列表中随机选择一个元素

    参数:
        lst: 列表

    返回:
        任意类型: 随机选择的元素, 失败返回 None
    """
    try:
        if not lst:
            print("错误: 列表不能为空")
            return None
        return random.choice(lst)
    except Exception as e:
        print(f"从列表随机选择时发生错误: {e}")
        return None


def _random_shuffle(lst):
    """
    随机打乱列表, 返回新列表, 不修改原列表

    参数:
        lst: 要被打乱的列表

    返回:
        list: 打乱后的新列表, 失败返回 None
    """
    try:
        if not lst:
            print("错误: 列表不能为空")
            return None
        shuffled_list = lst.copy()
        random.shuffle(shuffled_list)
        return shuffled_list
    except Exception as e:
        print(f"打乱列表时发生错误: {e}")
        return None


def _random_sample(lst, k):
    """
    从列表中随机抽样, 不放回

    参数:
        lst: 源列表
        k: 抽样数量

    返回:
        list: 抽样结果列表, 失败返回 None
    """
    try:
        if not lst:
            print("错误: 列表不能为空")
            return None
        if k > len(lst):
            print(f"错误: 抽样数量 {k} 不能大于列表长度 {len(lst)}")
            return None
        return random.sample(lst, k)
    except Exception as e:
        print(f"随机抽样时发生错误: {e}")
        return None


def _random_choices(lst, k, weights=None):
    """
    从列表中随机抽样, 有放回

    参数:
        lst: 源列表
        k: 抽样数量
        weights: 权重列表, 可选

    返回:
        list: 抽样结果列表, 失败返回 None
    """
    try:
        if not lst:
            print("错误: 列表不能为空")
            return None
        return random.choices(lst, weights=weights, k=k)
    except Exception as e:
        print(f"有放回抽样时发生错误: {e}")
        return None


def _random_seed(seed):
    """
    设置随机数种子

    参数:
        seed: 种子值, 整数
    """
    try:
        random.seed(seed)
    except Exception as e:
        print(f"设置随机种子时发生错误: {e}")


def _random_bool():
    """
    生成随机布尔值

    返回:
        bool: 真或假, 各占一半概率
    """
    return random.choice([True, False])


def _random_captcha(length=4, char_type="数字"):
    """
    生成随机验证码

    参数:
        length: 验证码位数, 默认 4 位
        char_type: 字符类型, 可选数字, 字母, 混合, 默认数字

    返回:
        str: 验证码文本, 失败返回空字符串
    """
    digits = "0123456789"
    letters = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ"
    pools = { "数字": digits, "字母": letters, "混合": digits + letters }
    try:
        pool = pools.get(str(char_type), digits)
        count = int(length)
        if count <= 0:
            print(f"错误: 验证码位数必须大于0, 收到 {length}")
            return ""
        return "".join(random.choice(pool) for _ in range(count))
    except Exception as e:
        print(f"生成验证码时发生错误: {e}")
        return ""


def _random_weighted(lst, weights):
    """
    按权重随机选择

    参数:
        lst: 候选列表
        weights: 权重列表, 和候选一一对应, 数字越大越容易被选中

    返回:
        任意类型: 选中的元素, 失败返回 None
    """
    try:
        if not lst:
            print("错误: 列表不能为空")
            return None
        if weights is None or len(weights) != len(lst):
            print(f"错误: 权重个数 {0 if weights is None else len(weights)} 必须和列表长度 {len(lst)}一致")
            return None
        return random.choices(lst, weights=weights, k=1)[0]
    except Exception as e:
        print(f"按权重选择时发生错误: {e}")
        return None


def _random_color():
    """
    生成随机颜色

    返回:
        str: 形如 #3FA2C1 的颜色文本, 可直接填进界面的样式表
    """
    red = random.randint(0, 255)
    green = random.randint(0, 255)
    blue = random.randint(0, 255)
    return "#%02X%02X%02X" % (red, green, blue)


def _random_uuid():
    """
    生成随机唯一标识, 适合当文件名或编号

    返回:
        str: 形如 3f2a1c9e-... 的 36 位标识, 几乎不会重复
    """
    return str(uuid.uuid4())


def _random_password(length=12, symbols=True):
    """
    生成随机强密码

    参数:
        length: 密码长度, 默认 12
        symbols: 是否包含符号, 默认真

    返回:
        str: 随机密码
    """
    pools = string.ascii_letters + string.digits + ("!@#$%^&*" if symbols else "")
    count = max(1, int(length))
    return "".join(secrets.choice(pools) for _ in range(count))


def _random_date(start="2000-01-01", end=None):
    """
    生成随机日期

    参数:
        start: 起始日期, 格式 年-月-日, 默认 2000-01-01
        end: 结束日期, 不填时用今天

    返回:
        str: 年-月-日 格式的随机日期, 失败返回空字符串
    """
    try:
        begin = date.fromisoformat(str(start))
        finish = date.today() if end is None else date.fromisoformat(str(end))
        if begin > finish:
            begin, finish = finish, begin
        return (begin + timedelta(days=random.randint(0, (finish - begin).days))).isoformat()
    except Exception as e:
        print(f"生成随机日期时发生错误: {e}")
        return ""


def _random_normal(mean=0, stddev=1):
    """
    生成正态分布的随机小数

    参数:
        mean: 平均值, 默认 0
        stddev: 标准差, 默认 1

    返回:
        float: 随机小数
    """
    return random.gauss(float(mean), float(stddev))


def _random_string(length=8, charset="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"):
    """
    生成随机字符串

    参数:
        length: 字符串长度, 默认 8
        charset: 可选字符集, 默认大小写字母和数字

    返回:
        str: 随机字符串, 失败返回空字符串
    """
    try:
        count = int(length)
        pool = str(charset)
        if count <= 0:
            print(f"错误: 字符串长度必须大于0, 收到 {length}")
            return ""
        if not pool:
            print("错误: 字符集不能为空")
            return ""
        return "".join(random.choices(pool, k=count))
    except Exception as e:
        print(f"生成随机字符串时发生错误: {e}")
        return ""


def _random_ip():
    """
    生成随机 IP 地址

    返回:
        str: 形如 192.168.1.20 的 IPv4 地址, 每段取值 1 到 254
    """
    try:
        parts = [random.randint(1, 254) for _ in range(4)]
        return ".".join(str(item) for item in parts)
    except Exception as e:
        print(f"生成随机 IP 地址时发生错误: {e}")
        return ""


def _random_mac():
    """
    生成随机 MAC 地址, 首字节保证是单播地址

    返回:
        str: 形如 AA:BB:CC:DD:EE:FF 的文本
    """
    try:
        first = random.randint(0, 255) & 0xFE
        rest = [random.randint(0, 255) for _ in range(5)]
        return ":".join("%02X" % item for item in [first] + rest)
    except Exception as e:
        print(f"生成随机 MAC 地址时发生错误: {e}")
        return ""


def _random_interval(min_seconds=1, max_seconds=60):
    """
    生成随机时间间隔

    参数:
        min_seconds: 最小秒数, 默认 1
        max_seconds: 最大秒数, 默认 60

    返回:
        float: 区间内的随机秒数, 失败返回 None
    """
    try:
        low = float(min_seconds)
        high = float(max_seconds)
        if low > high:
            print(f"错误: 最小秒数 {min_seconds} 不能大于最大秒数 {max_seconds}")
            return None
        return random.uniform(low, high)
    except Exception as e:
        print(f"生成随机时间间隔时发生错误: {e}")
        return None


def _random_operations() -> dict:
    """
    返回本库的操作表

    返回:
        操作名到处理函数的映射
    """
    return {
        "整数": _random_int,
        "浮点数": _random_float,
        "元素": _random_choice,
        "从列表选择": _random_choice_list,
        "列表": _random_shuffle,
        "抽样": _random_sample,
        "有放回抽样": _random_choices,
        "设置种子": _random_seed,
        "布尔": _random_bool,
        "验证码": _random_captcha,
        "按权重选择": _random_weighted,
        "颜色": _random_color,
        "标识": _random_uuid,
        "强密码": _random_password,
        "随机日期": _random_date,
        "正态小数": _random_normal,
        "随机字符串": _random_string,
        "随机IP": _random_ip,
        "随机MAC": _random_mac,
        "随机时间间隔": _random_interval,
    }


def _random_describe() -> list:
    """
    列出本库支持的操作

    Returns:
        操作名列表, 按注册顺序
    """
    return list(_random_operations())


def random_lib(operation=None, *args):
    """
    随机操作统一入口

    参数:
        operation: 操作名称
        args: 操作参数

    返回:
        操作结果, 未知操作或出错时返回 False
    """
    try:
        operation_func = _random_operations().get(operation)
        if operation_func:
            return operation_func(*args)  # type: ignore
        else:
            print(f"错误: 不支持的随机操作 '{operation}'")
            return False
    except Exception as e:
        print(f"执行随机操作 '{operation}' 时发生错误: {e}")
        return False
'''

system_lib = r'''import ctypes
import getpass
import hashlib
import json
import os
import socket
import subprocess
import time
import webbrowser
import winreg
from ctypes import wintypes
import psutil
from pycaw.pycaw import AudioUtilities


def _system_run_powershell(script):
    """
    执行一段 PowerShell 脚本并取回标准输出

    参数:
        script: 要执行的脚本内容

    返回:
        str: 去掉首尾空白的输出, 失败返回空字符串
    """
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=20,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return (result.stdout or "").strip()
    except Exception as e:
        print(f"执行系统脚本失败: {e}")
        return ""


def _system_ps_quote(text):
    """
    把文本转成 PowerShell 单引号字面量

    参数:
        text: 原始文本

    返回:
        str: 转义后的字面量, 单引号写成两个单引号
    """
    return "'" + str(text).replace("'", "''") + "'"


def _system_run_json(script, timeout=30):
    """
    执行 PowerShell 脚本并把输出解析成 JSON

    参数:
        script: 脚本内容, 需要输出 JSON
        timeout: 最长等待秒数, 默认 30

    返回:
        解析后的数据, 失败返回 None
    """
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        text = (result.stdout or "").strip()
        if not text:
            if result.returncode != 0:
                print("系统命令执行失败, 可能需要管理员权限")
            return None
        return json.loads(text)
    except subprocess.TimeoutExpired:
        print("系统命令执行超时")
        return None
    except json.JSONDecodeError as e:
        print(f"解析系统命令输出失败: {e}")
        return None
    except Exception as e:
        print(f"执行系统命令失败: {e}")
        return None


def _system_run_silent(command, timeout=30):
    """
    静默执行一条命令, 不关心标准输出

    参数:
        command: 命令文本
        timeout: 最长等待秒数, 默认 30

    返回:
        bool: 命令返回码为 0 时返回真
    """
    try:
        result = subprocess.run(
            str(command),
            shell=True,
            capture_output=True,
            timeout=int(timeout),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        print(f"命令执行超时: {command}")
        return False
    except Exception as e:
        print(f"运行命令失败: {command}, 错误: {e}")
        return False


def _system_split_registry(path):
    """
    拆分注册表路径为根键与子键

    参数:
        path: 形如 HKCU\\Software 或 HKEY_LOCAL_MACHINE\\Software 的路径

    返回:
        tuple: 根键与子键, 无法识别时根键为 None
    """
    roots = {
        "HKCU": winreg.HKEY_CURRENT_USER,
        "HKEY_CURRENT_USER": winreg.HKEY_CURRENT_USER,
        "HKLM": winreg.HKEY_LOCAL_MACHINE,
        "HKEY_LOCAL_MACHINE": winreg.HKEY_LOCAL_MACHINE,
        "HKCR": winreg.HKEY_CLASSES_ROOT,
        "HKEY_CLASSES_ROOT": winreg.HKEY_CLASSES_ROOT,
        "HKU": winreg.HKEY_USERS,
        "HKEY_USERS": winreg.HKEY_USERS,
    }
    text = str(path or "").strip().replace("/", "\\")
    if not text:
        return None, ""
    head, _, tail = text.partition("\\")
    root = roots.get(head.upper())
    if root is None:
        return winreg.HKEY_CURRENT_USER, text
    return root, tail


def _system_reg_delete_tree(root, sub_key):
    """
    递归删除注册表键

    参数:
        root: 根键
        sub_key: 子键路径
    """
    try:
        with winreg.OpenKey(root, sub_key, 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
            while True:
                try:
                    child = winreg.EnumKey(key, 0)
                except OSError:
                    break
                _system_reg_delete_tree(root, sub_key + "\\" + child)
        winreg.DeleteKey(root, sub_key)
    except FileNotFoundError:
        print(f"注册表项不存在: {sub_key}")
    except PermissionError:
        print(f"删除注册表 {sub_key} 需要管理员权限")
    except Exception as e:
        print(f"删除注册表 {sub_key} 失败: {e}")


def _system_volume_control():
    """
    取系统主音量的控制接口

    返回:
        音量接口对象, 缺少依赖或没有音频设备时返回 None
    """
    try:
        return AudioUtilities.GetSpeakers().EndpointVolume
    except Exception as e:
        print(f"获取音量控制接口失败: {e}")
        return None


def _system_get_volume():
    """
    读取系统主音量

    返回:
        int: 0 到 100 的音量百分比, 失败返回 -1
    """
    volume = _system_volume_control()
    if volume is None:
        return -1
    try:
        return int(round(volume.GetMasterVolumeLevelScalar() * 100))  # type: ignore
    except Exception as e:
        print(f"读取音量失败: {e}")
        return -1


def _system_set_volume(percent=50):
    """
    设置系统主音量

    参数:
        percent: 音量百分比, 0 到 100, 超出范围按边界处理
    """
    volume = _system_volume_control()
    if volume is None:
        return
    try:
        value = max(0, min(100, int(percent)))
        volume.SetMasterVolumeLevelScalar(value / 100, None)  # type: ignore
        if volume.GetMute():  # type: ignore
            volume.SetMute(0, None)  # type: ignore
    except Exception as e:
        print(f"设置音量失败: {e}")


def _system_get_brightness():
    """
    读取当前屏幕亮度

    返回:
        int: 0 到 100 的亮度, 台式机外接显示器等不支持时返回 -1
    """
    script = (
        "$b = Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness -ErrorAction SilentlyContinue;"
        "if ($b) { @($b)[0].CurrentBrightness } else { 'NO' }"
    )
    output = _system_run_powershell(script)
    return int(output) if output.isdigit() else -1


def _system_set_brightness(percent=50):
    """
    设置屏幕亮度

    参数:
        percent: 亮度百分比, 0 到 100, 超出范围按边界处理
    """
    value = max(0, min(100, int(percent)))
    script = (
        "$m = Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods -ErrorAction SilentlyContinue;"
        f"if (-not $m) {{ 'NO' }} else {{ foreach ($i in $m) {{ $i.WmiSetBrightness(1, {value}) }}; 'OK' }}"
    )
    if _system_run_powershell(script) != "OK":
        print("当前显示器不支持调节亮度, 常见于台式机外接屏")


def _system_restart(timeout=5):
    """
    定时重启电脑

    参数:
        timeout: 重启前的等待秒数, 期间可以用取消关机撤销
    """
    try:
        subprocess.run(f"shutdown /r /t {int(timeout)}", shell=True)
    except Exception as e:
        print(f"重启失败: {e}")


def _system_sleep():
    """让电脑进入睡眠, 系统开启了休眠时会进入休眠"""
    try:
        subprocess.run("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", shell=True)
    except Exception as e:
        print(f"进入睡眠失败: {e}")


def _system_app_id(app_name):
    """
    按来源名取应用标识

    参数:
        app_name: 通知来源显示的应用名

    返回:
        str: 应用标识
    """
    if app_name == "熊猫编辑器":
        return "PandaEditor"
    digest = hashlib.md5(app_name.encode("utf-8")).hexdigest()[:8]
    return "PandaEditor" + "." + digest


def _system_notify(title="熊猫编辑器", message="", source="", icon=""):
    """
    弹出系统通知

    参数:
        title: 通知标题
        message: 通知内容
        source: 通知来源显示的应用名, 留空显示熊猫编辑器
        icon: 来源图标的图片路径, 留空不设置图标
    """
    app_name = str(source).strip() or "熊猫编辑器"
    app_id = _system_app_id(app_name)
    try:
        key_path = "Software\\Classes\\AppUserModelId\\" + app_id
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, app_name)
            icon_path = str(icon).strip()
            if not icon_path:
                try:
                    winreg.DeleteValue(key, "IconUri")
                except OSError:
                    pass
            elif os.path.isfile(icon_path):
                winreg.SetValueEx(key, "IconUri", 0, winreg.REG_SZ, icon_path)
            else:
                print(f"图标文件不存在, 跳过设置: {icon_path}")
    except Exception as e:
        print(f"注册通知标识失败: {e}")
    script = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime] | Out-Null;"
        "$t = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent("
        "[Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
        "$x = $t.GetElementsByTagName('text');"
        f"$x.Item(0).AppendChild($t.CreateTextNode({_system_ps_quote(title)})) | Out-Null;"
        f"$x.Item(1).AppendChild($t.CreateTextNode({_system_ps_quote(message)})) | Out-Null;"
        "$toast = [Windows.UI.Notifications.ToastNotification]::new($t);"
        f"[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{app_id}').Show($toast);"
        "'OK'"
    )
    if _system_run_powershell(script) != "OK":
        print("系统通知发送失败, 请检查系统通知权限")


def _system_open_url(url):
    """
    打开网页

    参数:
        url: 网页地址
    """
    try:
        webbrowser.open(url)
    except Exception as e:
        print(f"打开网页失败: {url}, 错误: {e}")


def _system_open_path(path):
    """
    用系统默认程序打开文件, 文件夹或网址

    参数:
        path: 文件或文件夹的完整路径, 也可以直接给网址
    """
    try:
        os.startfile(str(path))
    except Exception as e:
        print(f"打开失败: {path}, 错误: {e}")


def _system_run_command(command, timeout=30):
    """
    运行一条命令并取回输出

    参数:
        command: 命令文本, 如 dir 或 echo 你好
        timeout: 最长等待秒数, 默认 30

    返回:
        str: 命令的标准输出, 超时或失败返回空字符串
    """
    try:
        result = subprocess.run(
            str(command),
            shell=True,
            capture_output=True,
            timeout=int(timeout),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        output = result.stdout or b""
        if not output:
            return ""
        for encoding in ("utf-8", "gbk"):
            try:
                return output.decode(encoding).strip()
            except UnicodeDecodeError:
                continue
        return output.decode("utf-8", errors="replace").strip()
    except subprocess.TimeoutExpired:
        print(f"命令执行超时: {command}")
        return ""
    except Exception as e:
        print(f"运行命令失败: {command}, 错误: {e}")
        return ""


def _system_get_env(var_name):
    """
    读取环境变量

    参数:
        var_name: 变量名, 如 PATH

    返回:
        str: 变量值, 变量不存在时返回空字符串
    """
    try:
        return os.environ.get(str(var_name), "")
    except Exception as e:
        print(f"读取环境变量失败: {e}")
        return ""


def _system_set_env(var_name, value):
    """
    设置环境变量, 只对当前程序有效, 关掉程序就失效

    参数:
        var_name: 变量名
        value: 变量值
    """
    try:
        os.environ[str(var_name)] = str(value)
    except Exception as e:
        print(f"设置环境变量失败: {e}")


def _system_info():
    """
    获取系统资源占用

    返回:
        dict: cpu 是占用百分比, memory 是内存占用百分比, disk_free 与 disk_total 是磁盘剩余与总量, 单位为 GB
    """
    try:
        disk = psutil.disk_usage(os.path.abspath(os.sep))
        return {
            "cpu": psutil.cpu_percent(interval=0.2),
            "memory": psutil.virtual_memory().percent,
            "disk_free": round(disk.free / 1024 ** 3, 1),
            "disk_total": round(disk.total / 1024 ** 3, 1),
        }
    except Exception as e:
        print(f"获取系统信息失败: {e}")
        return None


def _system_local_ip():
    """
    获取本机在当前网络里的 IP 地址

    返回:
        str: 形如 192.168.1.10, 取不到时返回 127.0.0.1
    """
    sock = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except Exception:  # type: ignore
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception as e:
            print(f"获取本机 IP 失败: {e}")
            return "127.0.0.1"
    finally:
        if sock is not None:
            sock.close()


def _system_shutdown(timeout):
    """
    定时关机

    参数:
        timeout: 关机倒计时时间, 单位秒
    """
    try:
        subprocess.run(f"shutdown /s /f /t {int(timeout)}", shell=True)
    except Exception as e:
        print(f"定时关机失败: {timeout}, 错误: {e}")


def _system_cancel_shutdown():
    """取消定时关机"""
    try:
        result = subprocess.run("shutdown /a", shell=True, capture_output=True, text=True)
        if result.returncode != 0:
            print("没有正在等待的关机计划, 无需取消")
            return
        print("已取消定时关机")
    except Exception as e:
        print(f"取消关机失败: {e}")


def _system_toggle_desktop(enable):
    """
    控制桌面显示或隐藏

    参数:
        enable: True 显示桌面, False 隐藏桌面
    """
    try:
        if enable:
            subprocess.run("start explorer.exe", shell=True)
        else:
            subprocess.run("taskkill /f /im explorer.exe", shell=True)
    except Exception as e:
        print(f"操作桌面失败: {enable}, 错误: {e}")


def _system_toggle_task_manager(enable):
    """
    控制任务管理器启用或禁用

    参数:
        enable: True 启用任务管理器, False 禁用任务管理器
    """
    try:
        index = 0 if enable else 1
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Policies\System"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            winreg.SetValueEx(key, "DisableTaskMgr", 0, winreg.REG_DWORD, index)
    except Exception as e:
        print(f"控制任务管理器失败: {enable}, 错误: {e}")


def _system_process_list():
    """获取当前进程列表并打印"""
    try:
        print(f"{'PID'.ljust(10)} {'名称'.ljust(30)} {'用户名'.ljust(20)}")
        print("=" * 100)
        for proc in psutil.process_iter(["pid", "name", "username"]):
            try:
                pid = str(proc.info["pid"]).ljust(10)
                name = str(proc.info["name"]).ljust(30)
                username = str(proc.info["username"]).ljust(20)
                print(f"{pid} {name} {username}")
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
    except Exception as e:
        print(f"获取进程列表失败: {e}")


def _system_kill_process(name=None):
    """
    杀死指定名称的进程

    参数:
        name: 进程名称, 必须指定
    """
    try:
        if not name:
            print("错误: 请填写要结束的进程名, 如 系统*('杀死进程', 'notepad.exe')")
            return

        killed = 0
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                if proc.info["name"] == name:
                    proc.terminate()
                    proc.wait(timeout=3)
                    killed += 1
                    print(f"进程 {proc.info['name']} (PID: {proc.info['pid']}) 已被终止")
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        if not killed:
            print(f"未找到进程: {name}")
    except Exception as e:
        print(f"杀死进程失败: {e}")


def _system_now(timestamp=None):
    """
    获取当前时间字符串

    参数:
        timestamp: 时间戳, 可选, 默认当前时间

    返回:
        str: 格式化的时间字符串, 失败返回空字符串
    """
    try:
        if timestamp is None:
            timestamp = time.localtime()
        elif isinstance(timestamp, (int, float)):
            timestamp = time.localtime(timestamp)
        return time.strftime("%Y-%m-%d %H:%M:%S", timestamp)
    except Exception as e:
        print(f"获取时间字符串失败: {e}")
        return ""


def _system_shell_folder(folder="桌面"):
    """
    获取系统常用目录

    参数:
        folder: 目录名称, 支持 桌面 下载 文档 图片 音乐 视频, 默认 桌面

    返回:
        str: 目录完整路径
    """
    keys = {
        "桌面": "Desktop",
        "下载": "{374DE290-123F-4565-9164-39C4925E467B}",
        "文档": "Personal",
        "图片": "My Pictures",
        "音乐": "My Music",
        "视频": "My Video",
    }
    folders = { "桌面": "Desktop", "下载": "Downloads", "文档": "Documents", "图片": "Pictures", "音乐": "Music", "视频": "Videos" }
    text = str(folder or "桌面").strip()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as handle:
            value, _ = winreg.QueryValueEx(handle, keys.get(text, "Desktop"))
        return os.path.expandvars(value)
    except Exception as e:
        print(f"获取常用目录失败: {e}")
        return os.path.join(os.path.expanduser("~"), folders.get(text, "Desktop"))


def _system_battery():
    """
    获取电池状态

    返回:
        dict: percent 是电量百分比, plugged 表示是否在充电, seconds_left 是剩余秒数, 没有电池返回 None
    """
    try:
        battery = psutil.sensors_battery()
        if battery is None:
            return None
        return { "percent": round(battery.percent, 1), "plugged": bool(battery.power_plugged), "seconds_left": int(battery.secsleft) }
    except Exception as e:
        print(f"获取电池状态失败: {e}")
        return None


def _system_computer_name():
    """
    获取计算机名

    返回:
        str: 计算机名
    """
    return os.environ.get("COMPUTERNAME") or socket.gethostname()


def _system_user_name():
    """
    获取当前登录用户名

    返回:
        str: 用户名
    """
    try:
        return getpass.getuser()
    except Exception as e:
        print(f"获取用户名失败: {e}")
        return os.environ.get("USERNAME", "")


def _system_disks():
    """
    获取磁盘分区信息

    返回:
        list: 每项含 分区 挂载点 文件系统 总量 剩余 使用率, 单位为 GB
    """
    result = []
    try:
        for item in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(item.mountpoint)
            except OSError:
                continue
            result.append({ "device": item.device, "mountpoint": item.mountpoint, "fstype": item.fstype, "total": round(usage.total / 1024 ** 3, 1), "free": round(usage.free / 1024 ** 3, 1), "percent": usage.percent })
    except Exception as e:
        print(f"获取磁盘分区失败: {e}")
    return result


def _system_reg_read(path, name="", default=""):
    """
    读取注册表的值

    参数:
        path: 注册表路径, 省略根键时默认 HKCU
        name: 值名称, 留空读取默认值
        default: 读取失败时返回的默认值

    返回:
        str/int: 注册表的值, 失败返回 default
    """
    root, sub_key = _system_split_registry(path)
    if root is None:
        print(f"注册表路径不正确: {path}")
        return default
    try:
        with winreg.OpenKey(root, sub_key, 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, str(name or ""))
        return value
    except FileNotFoundError:
        print(f"注册表项或值不存在: {path}")
        return default
    except Exception as e:
        print(f"读取注册表 {path} 失败: {e}")
        return default


def _system_reg_write(path, name, value):
    """
    写入注册表的值, 自动创建键

    参数:
        path: 注册表路径, 省略根键时默认 HKCU
        name: 值名称
        value: 值内容, 整数写成 DWORD, 其余写成字符串
    """
    root, sub_key = _system_split_registry(path)
    if root is None:
        print(f"注册表路径不正确: {path}")
        return
    try:
        with winreg.CreateKeyEx(root, sub_key, 0, winreg.KEY_SET_VALUE) as key:
            if isinstance(value, bool):
                winreg.SetValueEx(key, str(name), 0, winreg.REG_DWORD, int(value))
            elif isinstance(value, int):
                winreg.SetValueEx(key, str(name), 0, winreg.REG_DWORD, int(value))
            else:
                winreg.SetValueEx(key, str(name), 0, winreg.REG_SZ, str(value))
    except PermissionError:
        print(f"写入注册表 {path} 需要管理员权限")
    except Exception as e:
        print(f"写入注册表 {path} 失败: {e}")


def _system_reg_delete(path, name=""):
    """
    删除注册表的值或整个键

    参数:
        path: 注册表路径, 省略根键时默认 HKCU
        name: 值名称, 留空时递归删除整个键
    """
    root, sub_key = _system_split_registry(path)
    if root is None:
        print(f"注册表路径不正确: {path}")
        return
    text = str(name or "").strip()
    try:
        if text:
            with winreg.OpenKey(root, sub_key, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, text)
        else:
            _system_reg_delete_tree(root, sub_key)
    except FileNotFoundError:
        print(f"注册表项或值不存在: {path}")
    except PermissionError:
        print(f"删除注册表 {path} 需要管理员权限")
    except Exception as e:
        print(f"删除注册表 {path} 失败: {e}")


def _system_reg_list(path):
    """
    列出注册表项下的子键和值

    参数:
        path: 注册表路径, 省略根键时默认 HKCU

    返回:
        dict: 键为 子键 与 值, 值为名称列表, 失败返回空列表
    """
    subkeys = []
    values = []
    root, sub_key = _system_split_registry(path)
    if root is None:
        print(f"注册表路径不正确: {path}")
        return { "子键": subkeys, "值": values }
    try:
        with winreg.OpenKey(root, sub_key, 0, winreg.KEY_READ) as key:
            index = 0
            while True:
                try:
                    subkeys.append(winreg.EnumKey(key, index))
                except OSError:
                    break
                index += 1
            index = 0
            while True:
                try:
                    values.append(winreg.EnumValue(key, index)[0])
                except OSError:
                    break
                index += 1
        return { "子键": subkeys, "值": values }
    except Exception as e:
        print(f"列出注册表 {path} 失败: {e}")
        return { "子键": subkeys, "值": values }


def _system_service_list():
    """
    列出系统服务

    返回:
        list: 每项含 Name DisplayName Status, 失败返回空列表
    """
    script = (
        "Get-Service | ForEach-Object { [PSCustomObject]@{ "
        "Name = $_.Name; DisplayName = $_.DisplayName; Status = $_.Status.ToString() } } "
        "| ConvertTo-Json -Compress"
    )
    data = _system_run_json(script, timeout=40)
    if isinstance(data, dict):
        return [data]
    return data or []


def _system_start_service(name):
    """
    启动系统服务

    参数:
        name: 服务名称
    """
    script = f"Start-Service -Name {_system_ps_quote(name)} -ErrorAction Stop; 'OK'"
    if _system_run_powershell(script) != "OK":
        print(f"启动服务 {name} 失败, 请确认服务名正确并具备管理员权限")


def _system_stop_service(name):
    """
    停止系统服务

    参数:
        name: 服务名称
    """
    script = f"Stop-Service -Name {_system_ps_quote(name)} -Force -ErrorAction Stop; 'OK'"
    if _system_run_powershell(script) != "OK":
        print(f"停止服务 {name} 失败, 请确认服务名正确并具备管理员权限")


def _system_startup_list():
    """
    列出开机启动项

    返回:
        list: 每项含 名称 命令 范围, 失败返回空列表
    """
    result = []
    targets = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", "当前用户"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", "所有用户"),
    ]
    for root, sub_key, scope in targets:
        try:
            with winreg.OpenKey(root, sub_key, 0, winreg.KEY_READ) as key:
                index = 0
                while True:
                    try:
                        name, command, _ = winreg.EnumValue(key, index)
                    except OSError:
                        break
                    index += 1
                    result.append({ "名称": str(name), "命令": str(command), "范围": scope })
        except FileNotFoundError:
            continue
        except PermissionError:
            print("读取启动项需要权限, 已跳过受保护的部分")
            continue
        except Exception as e:
            print(f"读取启动项失败: {e}")
    return result


def _system_startup_add(name, command):
    """
    添加开机启动项, 写入当前用户

    参数:
        name: 启动项名称
        command: 启动命令或程序路径
    """
    sub_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, sub_key, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, str(name), 0, winreg.REG_SZ, str(command))
    except PermissionError:
        print("添加启动项需要权限")
    except Exception as e:
        print(f"添加启动项 {name} 失败: {e}")


def _system_startup_delete(name):
    """
    删除开机启动项, 同时尝试当前用户和所有用户

    参数:
        name: 启动项名称
    """
    sub_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    deleted = False
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(root, sub_key, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, str(name))
                deleted = True
        except FileNotFoundError:
            continue
        except PermissionError:
            print(f"删除 {name} 需要管理员权限, 已跳过受保护的部分")
            continue
        except Exception as e:
            print(f"删除启动项 {name} 失败: {e}")
    if not deleted:
        print(f"未找到启动项: {name}")


def _system_lock_screen():
    """锁定当前屏幕"""
    if not _system_run_silent("rundll32.exe user32.dll,LockWorkStation", timeout=10):
        print("锁屏失败")


def _system_logoff():
    """注销当前用户"""
    if not _system_run_silent("shutdown /l", timeout=10):
        print("注销失败")


def _system_hibernate():
    """让电脑进入休眠"""
    if not _system_run_silent("shutdown /h", timeout=10):
        print("休眠失败, 系统可能未开启休眠功能")


def _system_monitor_off():
    """关闭显示器"""
    try:
        user32 = ctypes.windll.user32
        user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]  # type: ignore
        user32.SendMessageW.restype = ctypes.c_ssize_t
        user32.SendMessageW(wintypes.HWND(0xFFFF), 0x0112, 0xF170, 2)
    except Exception as e:
        print(f"关闭显示器失败: {e}")


def _system_process_detail(name_or_pid):
    """
    根据进程名或 PID 获取进程详情

    参数:
        name_or_pid: 进程名称或 PID

    返回:
        dict: 含 pid 名称 CPU 内存MB 路径 父进程 用户 状态 线程数 启动时间, 找不到返回 None
    """
    try:
        text = str(name_or_pid).strip()
        proc = None
        if text.isdigit():
            try:
                proc = psutil.Process(int(text))
            except psutil.NoSuchProcess:
                proc = None
        else:
            for item in psutil.process_iter(["pid", "name"]):
                try:
                    if (item.info["name"] or "").lower() == text.lower():
                        proc = item
                        break
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        if proc is None:
            print(f"未找到进程: {name_or_pid}")
            return None
        with proc.oneshot():  # type: ignore
            try:
                name = proc.name()  # type: ignore
            except Exception as e:
                print(f"获取进程名称失败: {e}")
                name = ""
            try:
                path = proc.exe()  # type: ignore
            except Exception as e:
                print(f"获取进程路径失败: {e}")
                path = ""
            try:
                parent = proc.ppid()  # type: ignore
            except Exception as e:
                print(f"获取进程父进程失败: {e}")
                parent = 0
            try:
                user = proc.username()  # type: ignore
            except Exception as e:
                print(f"获取进程用户失败: {e}")
                user = ""
            try:
                status = proc.status()  # type: ignore
            except Exception as e:
                print(f"获取进程状态失败: {e}")
                status = ""
            try:
                threads = proc.num_threads()  # type: ignore
            except Exception as e:
                print(f"获取进程线程数失败: {e}")
                threads = 0
            try:
                started = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(proc.create_time()))  # type: ignore
            except Exception as e:
                print(f"获取进程启动时间失败: {e}")
                started = ""
            try:
                memory = round(proc.memory_info().rss / 1024 ** 2, 1)  # type: ignore
            except Exception as e:
                print(f"获取进程内存失败: {e}")
                memory = 0
            try:
                cpu = proc.cpu_percent(interval=0.1)  # type: ignore
            except Exception as e:
                print(f"获取进程CPU失败: {e}")
                cpu = 0
        return {
            "pid": proc.pid,  # type: ignore
            "名称": name,
            "CPU": cpu,
            "内存MB": memory,
            "路径": path,
            "父进程": parent,
            "用户": user,
            "状态": status,
            "线程数": threads,
            "启动时间": started,
        }
    except Exception as e:
        print(f"获取进程详情 {name_or_pid} 失败: {e}")
        return None


def _system_kill_pid(pid):
    """
    按 PID 结束进程

    参数:
        pid: 进程 PID
    """
    try:
        proc = psutil.Process(int(pid))
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except psutil.TimeoutExpired:
            proc.kill()
    except psutil.NoSuchProcess:
        print(f"进程不存在: {pid}")
    except psutil.AccessDenied:
        print(f"结束进程 {pid} 需要管理员权限")
    except Exception as e:
        print(f"结束进程 {pid} 失败: {e}")


def _system_enum_windows():
    """
    枚举可见且有标题的顶层窗口

    返回:
        list: 每项含 标题 句柄 进程ID
    """
    result = []
    try:
        user32 = ctypes.windll.user32
        callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        user32.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
        user32.EnumWindows.restype = wintypes.BOOL
        user32.IsWindowVisible.argtypes = [wintypes.HWND]
        user32.IsWindowVisible.restype = wintypes.BOOL
        user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
        user32.GetWindowTextLengthW.restype = ctypes.c_int
        user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetWindowTextW.restype = ctypes.c_int
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD

        def callback(hwnd, _lparam):
            """收集单个窗口信息"""
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            buffer = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buffer, length + 1)
            title = buffer.value.strip()
            if not title:
                return True
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            result.append({ "标题": title, "句柄": int(hwnd), "进程ID": int(pid.value) })
            return True

        user32.EnumWindows(callback_type(callback), 0)
    except Exception as e:
        print(f"获取窗口列表失败: {e}")
    return result


def _system_find_window(title):
    """
    按标题查找窗口句柄

    参数:
        title: 窗口标题, 不区分大小写, 包含匹配

    返回:
        int: 窗口句柄, 找不到返回 0
    """
    target = str(title or "").strip().lower()
    if not target:
        return 0
    for item in _system_enum_windows():
        if target in item["标题"].lower():
            return item["句柄"]
    return 0


def _system_show_window(title, command):
    """
    按标题显示窗口并设置窗口状态

    参数:
        title: 窗口标题, 包含匹配
        command: ShowWindow 的状态值
    """
    hwnd = _system_find_window(title)
    if not hwnd:
        print(f"未找到窗口: {title}")
        return
    try:
        user32 = ctypes.windll.user32
        user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.ShowWindow.restype = wintypes.BOOL
        user32.ShowWindow(hwnd, int(command))
    except Exception as e:
        print(f"操作窗口 {title} 失败: {e}")


def _system_window_list():
    """
    列出当前可见且有标题的窗口

    返回:
        list: 每项含 标题 句柄 进程ID, 失败返回空列表
    """
    return _system_enum_windows()


def _system_activate_window(title):
    """
    激活指定标题的窗口, 不区分大小写包含匹配

    参数:
        title: 窗口标题
    """
    hwnd = _system_find_window(title)
    if not hwnd:
        print(f"未找到窗口: {title}")
        return
    try:
        user32 = ctypes.windll.user32
        user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.ShowWindow.restype = wintypes.BOOL
        user32.SetForegroundWindow.argtypes = [wintypes.HWND]
        user32.SetForegroundWindow.restype = wintypes.BOOL
        user32.ShowWindow(hwnd, 9)
        user32.SetForegroundWindow(hwnd)
    except Exception as e:
        print(f"激活窗口 {title} 失败: {e}")


def _system_close_window(title):
    """
    关闭指定标题的窗口

    参数:
        title: 窗口标题, 包含匹配
    """
    hwnd = _system_find_window(title)
    if not hwnd:
        print(f"未找到窗口: {title}")
        return
    try:
        user32 = ctypes.windll.user32
        user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        user32.PostMessageW.restype = wintypes.BOOL
        user32.PostMessageW(hwnd, 0x0010, 0, 0)
    except Exception as e:
        print(f"关闭窗口 {title} 失败: {e}")


def _system_minimize_window(title):
    """
    最小化指定标题的窗口

    参数:
        title: 窗口标题, 包含匹配
    """
    _system_show_window(title, 6)


def _system_maximize_window(title):
    """
    最大化指定标题的窗口

    参数:
        title: 窗口标题, 包含匹配
    """
    _system_show_window(title, 3)


def _system_window_rect(title):
    """
    获取窗口的位置与大小

    参数:
        title: 窗口标题, 包含匹配

    返回:
        dict: 键为 x y 宽 高, 找不到返回 None
    """
    hwnd = _system_find_window(title)
    if not hwnd:
        print(f"未找到窗口: {title}")
        return None
    try:
        user32 = ctypes.windll.user32
        user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        user32.GetWindowRect.restype = wintypes.BOOL
        rect = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            print(f"获取窗口位置失败: {title}")
            return None
        return {
            "x": int(rect.left),
            "y": int(rect.top),
            "宽": int(rect.right - rect.left),
            "高": int(rect.bottom - rect.top),
        }
    except Exception as e:
        print(f"获取窗口位置 {title} 失败: {e}")
        return None


def _system_ping(host, timeout=2):
    """
    检测主机是否可以连通

    参数:
        host: 主机名或 IP
        timeout: 最长等待秒数, 默认 2

    返回:
        bool: 能 ping 通返回真
    """
    try:
        wait = max(1, int(float(timeout) * 1000))
        result = subprocess.run(
            ["ping", "-n", "1", "-w", str(wait), str(host)],
            capture_output=True,
            timeout=float(timeout) + 2,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    except Exception as e:
        print(f"ping {host} 失败: {e}")
        return False


def _system_port_open(host, port, timeout=1):
    """
    检测目标端口是否开放

    参数:
        host: 主机名或 IP
        port: 端口号
        timeout: 连接超时秒数, 默认 1

    返回:
        bool: 端口开放返回真
    """
    sock = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(float(timeout))
        return sock.connect_ex((str(host), int(port))) == 0
    except Exception as e:
        print(f"检测端口 {host}:{port} 失败: {e}")
        return False
    finally:
        if sock is not None:
            sock.close()


def _system_network_cards():
    """
    列出网卡与 IP 地址

    返回:
        list: 每项含 名称 地址 状态 速度
    """
    result = []
    try:
        stats = psutil.net_if_stats()
        for name, addrs in psutil.net_if_addrs().items():
            addresses = []
            for item in addrs:
                if item.family in (socket.AF_INET, socket.AF_INET6):
                    addresses.append(item.address)
            stat = stats.get(name)
            result.append(
                {
                    "名称": name,
                    "地址": addresses,
                    "状态": "已连接" if stat and stat.isup else "未连接",
                    "速度": stat.speed if stat else 0,
                },
            )
    except Exception as e:
        print(f"获取网卡列表失败: {e}")
    return result


def _system_wifi_name():
    """
    获取当前连接的 WiFi 名称

    返回:
        str: SSID, 未连接返回空字符串
    """
    try:
        result = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"],
            capture_output=True,
            timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        output = result.stdout or b""
        text = ""
        for encoding in ("utf-8", "gbk"):
            try:
                text = output.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        if not text:
            text = output.decode("utf-8", errors="replace")
        for line in text.splitlines():
            key, sep, value = line.partition(":")
            if sep and key.strip().lower() in ("ssid", "ssid 名称"):
                return value.strip()
        return ""
    except subprocess.TimeoutExpired:
        print("获取 WiFi 名称超时")
        return ""
    except Exception as e:
        print(f"获取 WiFi 名称失败: {e}")
        return ""


def _system_hardware_info():
    """
    获取 CPU 内存 显卡等硬件信息

    返回:
        dict: 含 CPU名称 CPU核心 CPU线程 内存GB 显卡, 失败返回 None
    """
    script = (
        "$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1;"
        "$mem = (Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory;"
        "$gpu = @(Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name });"
        "[PSCustomObject]@{ Cpu = $cpu.Name; Cores = $cpu.NumberOfCores; "
        "Threads = $cpu.NumberOfLogicalProcessors; Memory = $mem; Gpu = $gpu } | ConvertTo-Json -Compress"
    )
    data = _system_run_json(script, timeout=40)
    if not isinstance(data, dict):
        print("获取硬件信息失败")
        return None
    try:
        memory = round(float(data.get("Memory") or 0) / 1024 ** 3, 1)
    except (TypeError, ValueError):
        memory = 0
    gpu = data.get("Gpu") or []
    if isinstance(gpu, str):
        gpu = [gpu]
    return {
        "CPU名称": str(data.get("Cpu") or "").strip(),
        "CPU核心": int(data.get("Cores") or 0),
        "CPU线程": int(data.get("Threads") or 0),
        "内存GB": memory,
        "显卡": [str(item) for item in gpu],
    }


def _system_installed_programs():
    """
    列出已安装的程序, 覆盖 32 位与 64 位视图

    返回:
        list: 每项含 名称 版本 发布者, 失败返回空列表
    """
    result = []
    locations = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", winreg.KEY_WOW64_64KEY),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", winreg.KEY_WOW64_32KEY),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", winreg.KEY_WOW64_64KEY),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", winreg.KEY_WOW64_32KEY),
    ]
    for root, sub_key, view in locations:
        try:
            with winreg.OpenKey(root, sub_key, 0, winreg.KEY_READ | view) as key:
                index = 0
                while True:
                    try:
                        child = winreg.EnumKey(key, index)
                    except OSError:
                        break
                    index += 1
                    try:
                        with winreg.OpenKey(key, child) as item:
                            try:
                                name = winreg.QueryValueEx(item, "DisplayName")[0]
                            except OSError:
                                continue
                            if not str(name).strip():
                                continue
                            version = ""
                            publisher = ""
                            try:
                                version = winreg.QueryValueEx(item, "DisplayVersion")[0]
                            except OSError:
                                pass
                            try:
                                publisher = winreg.QueryValueEx(item, "Publisher")[0]
                            except OSError:
                                pass
                            result.append({ "名称": str(name), "版本": str(version), "发布者": str(publisher) })
                    except OSError:
                        continue
        except FileNotFoundError:
            continue
        except PermissionError:
            print("读取已安装程序需要权限, 已跳过受保护的部分")
            continue
        except Exception as e:
            print(f"读取已安装程序失败: {e}")
    return result


def _system_proxy_read():
    """
    读取系统代理设置

    返回:
        dict: 含 启用 代理地址 例外, 失败返回 None
    """
    sub_key = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub_key) as key:
            try:
                enable = int(winreg.QueryValueEx(key, "ProxyEnable")[0])
            except OSError:
                enable = 0
            try:
                server = str(winreg.QueryValueEx(key, "ProxyServer")[0])
            except OSError:
                server = ""
            try:
                override = str(winreg.QueryValueEx(key, "ProxyOverride")[0])
            except OSError:
                override = ""
        return { "启用": bool(enable), "代理地址": server, "例外": override }
    except Exception as e:
        print(f"读取系统代理失败: {e}")
        return None


def _system_proxy_set(enable, server=""):
    """
    启用或关闭系统代理, 并刷新系统设置

    参数:
        enable: 真启用代理, 假关闭代理
        server: 代理地址, 如 127.0.0.1:7890
    """
    sub_key = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
    try:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, sub_key, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 1 if enable else 0)
            if server:
                winreg.SetValueEx(key, "ProxyServer", 0, winreg.REG_SZ, str(server))
    except PermissionError:
        print("设置系统代理需要权限")
        return
    except Exception as e:
        print(f"设置系统代理失败: {e}")
        return
    try:
        internet_set_option = ctypes.windll.wininet.InternetSetOptionW
        internet_set_option.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint]
        internet_set_option.restype = ctypes.c_bool
        internet_set_option(None, 39, None, 0)  # INTERNET_OPTION_SETTINGS_CHANGED
        internet_set_option(None, 37, None, 0)  # INTERNET_OPTION_REFRESH
    except Exception as e:
        print(f"刷新系统代理设置失败: {e}")


def _system_task_list():
    """
    列出计划任务

    返回:
        list: 每项含 TaskName State, 失败返回空列表
    """
    script = (
        "Get-ScheduledTask | ForEach-Object { [PSCustomObject]@{ "
        "TaskName = $_.TaskName; State = $_.State.ToString() } } | ConvertTo-Json -Compress"
    )
    data = _system_run_json(script, timeout=60)
    if isinstance(data, dict):
        return [data]
    return data or []


def _system_task_create(name, command, times="09:00"):
    """
    创建每天定时执行的计划任务

    参数:
        name: 任务名称
        command: 要执行的命令
        time: 执行时间, 格式为 时:分, 默认 09:00
    """
    try:
        result = subprocess.run(
            ["schtasks", "/create", "/sc", "daily", "/st", str(times), "/tn", str(name), "/tr", str(command), "/f"],
            capture_output=True,
            timeout=30,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode != 0:
            print(f"创建计划任务 {name} 失败, 请检查名称与时间格式并确认具备管理员权限")
    except subprocess.TimeoutExpired:
        print(f"创建计划任务 {name} 超时")
    except Exception as e:
        print(f"创建计划任务 {name} 失败: {e}")


def _system_task_delete(name):
    """
    删除计划任务

    参数:
        name: 任务名称
    """
    try:
        result = subprocess.run(
            ["schtasks", "/delete", "/tn", str(name), "/f"],
            capture_output=True,
            timeout=30,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode != 0:
            print(f"删除计划任务 {name} 失败, 请确认任务存在并具备管理员权限")
    except subprocess.TimeoutExpired:
        print(f"删除计划任务 {name} 超时")
    except Exception as e:
        print(f"删除计划任务 {name} 失败: {e}")


def _system_disk_usage_list():
    """
    获取各磁盘分区的用量

    返回:
        list: 每项含 盘符 总GB 已用GB 剩余GB 百分比
    """
    result = []
    try:
        for item in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(item.mountpoint)
            except OSError:
                continue
            result.append(
                {
                    "盘符": item.device,
                    "总GB": round(usage.total / 1024 ** 3, 1),
                    "已用GB": round(usage.used / 1024 ** 3, 1),
                    "剩余GB": round(usage.free / 1024 ** 3, 1),
                    "百分比": usage.percent,
                },
            )
    except Exception as e:
        print(f"获取磁盘用量失败: {e}")
    return result


def _system_reg_permissions(path):
    """
    读取注册表项的访问权限

    参数:
        path: 注册表路径, 省略根键时默认 HKCU

    返回:
        list: 每项含 身份 权限 允许/拒绝, 失败返回空列表
    """
    root, sub_key = _system_split_registry(path)
    if root == winreg.HKEY_CURRENT_USER:
        root_name = "HKEY_CURRENT_USER"
    elif root == winreg.HKEY_LOCAL_MACHINE:
        root_name = "HKEY_LOCAL_MACHINE"
    else:
        print(f"读取注册表权限仅支持 HKCU 或 HKLM: {path}")
        return []
    full_path = "Registry::" + root_name + "\\" + sub_key
    script = (
        f"$acl = Get-Acl -Path {_system_ps_quote(full_path)} -ErrorAction Stop;"
        "$acl.Access | ForEach-Object { [PSCustomObject]@{ "
        "Identity = $_.IdentityReference.ToString(); Rights = $_.RegistryRights.ToString(); "
        "Type = $_.AccessControlType.ToString() } } | ConvertTo-Json -Compress"
    )
    data = _system_run_json(script, timeout=30)
    if data is None:
        print(f"读取注册表权限 {path} 失败, 请确认路径存在")
        return []
    if isinstance(data, dict):
        data = [data]
    result = []
    for item in data:
        kind = str(item.get("Type", ""))
        if kind == "Allow":
            kind = "允许"
        elif kind == "Deny":
            kind = "拒绝"
        result.append(
            {
                "身份": str(item.get("Identity", "")),
                "权限": str(item.get("Rights", "")),
                "允许/拒绝": kind,
            },
        )
    return result


def _system_firewall_list():
    """
    列出防火墙规则, 最多 200 条

    返回:
        list: 每项含 DisplayName Enabled Direction Action, 失败返回空列表
    """
    script = (
        "Get-NetFirewallRule | Select-Object -First 200 | ForEach-Object { [PSCustomObject]@{ "
        "DisplayName = $_.DisplayName; Enabled = $_.Enabled.ToString(); "
        "Direction = $_.Direction.ToString(); Action = $_.Action.ToString() } } | ConvertTo-Json -Compress"
    )
    data = _system_run_json(script, timeout=60)
    if isinstance(data, dict):
        return [data]
    return data or []


def _system_firewall_add(name, port, protocol="TCP"):
    """
    添加允许入站的防火墙规则

    参数:
        name: 规则名称
        port: 端口号
        protocol: 协议, 默认 TCP
    """
    try:
        script = (
            f"New-NetFirewallRule -DisplayName {_system_ps_quote(name)} -Direction Inbound "
            f"-Protocol {_system_ps_quote(str(protocol).upper())} -LocalPort {int(port)} -Action Allow "
            "-ErrorAction Stop | Out-Null; 'OK'"
        )
    except (TypeError, ValueError):
        print(f"添加防火墙规则失败: 端口不是数字 {port}")
        return
    if _system_run_powershell(script) != "OK":
        print(f"添加防火墙规则 {name} 失败, 该操作需要管理员权限")


def _system_firewall_delete(name):
    """
    删除防火墙规则

    参数:
        name: 规则名称
    """
    script = f"Remove-NetFirewallRule -DisplayName {_system_ps_quote(name)} -ErrorAction Stop; 'OK'"
    if _system_run_powershell(script) != "OK":
        print(f"删除防火墙规则 {name} 失败, 请确认规则存在并具备管理员权限")


def _system_operations() -> dict:
    """
    返回本库的操作表

    返回:
        操作名到处理函数的映射
    """
    return {
        "打开网页": _system_open_url,
        "打开文件": _system_open_path,
        "运行命令": _system_run_command,
        "定时关机": _system_shutdown,
        "取消关机": _system_cancel_shutdown,
        "重启": _system_restart,
        "睡眠": _system_sleep,
        "控制桌面": _system_toggle_desktop,
        "任务管理器": _system_toggle_task_manager,
        "系统通知": _system_notify,
        "获取进程": _system_process_list,
        "杀死进程": _system_kill_process,
        "读取音量": _system_get_volume,
        "设置音量": _system_set_volume,
        "读取亮度": _system_get_brightness,
        "设置亮度": _system_set_brightness,
        "读取环境变量": _system_get_env,
        "设置环境变量": _system_set_env,
        "系统信息": _system_info,
        "本机IP": _system_local_ip,
        "格式化时间戳": _system_now,
        "常用目录": _system_shell_folder,
        "电池状态": _system_battery,
        "计算机名": _system_computer_name,
        "用户名": _system_user_name,
        "磁盘分区": _system_disks,
        "读取注册表": _system_reg_read,
        "写入注册表": _system_reg_write,
        "删除注册表": _system_reg_delete,
        "列出注册表": _system_reg_list,
        "读取注册表权限": _system_reg_permissions,
        "服务列表": _system_service_list,
        "启动服务": _system_start_service,
        "停止服务": _system_stop_service,
        "启动项列表": _system_startup_list,
        "添加启动项": _system_startup_add,
        "删除启动项": _system_startup_delete,
        "锁屏": _system_lock_screen,
        "注销": _system_logoff,
        "休眠": _system_hibernate,
        "关闭显示器": _system_monitor_off,
        "进程详情": _system_process_detail,
        "结束进程PID": _system_kill_pid,
        "窗口列表": _system_window_list,
        "激活窗口": _system_activate_window,
        "关闭窗口": _system_close_window,
        "最小化窗口": _system_minimize_window,
        "最大化窗口": _system_maximize_window,
        "窗口位置": _system_window_rect,
        "ping": _system_ping,
        "端口开放": _system_port_open,
        "网卡列表": _system_network_cards,
        "WiFi名称": _system_wifi_name,
        "读取系统代理": _system_proxy_read,
        "设置系统代理": _system_proxy_set,
        "硬件信息": _system_hardware_info,
        "已安装程序": _system_installed_programs,
        "磁盘用量": _system_disk_usage_list,
        "计划任务列表": _system_task_list,
        "创建计划任务": _system_task_create,
        "删除计划任务": _system_task_delete,
        "防火墙列表": _system_firewall_list,
        "添加防火墙规则": _system_firewall_add,
        "删除防火墙规则": _system_firewall_delete,
    }


def _system_describe() -> list:
    """
    列出本库支持的操作

    Returns:
        操作名列表, 按注册顺序
    """
    return list(_system_operations())


def system_lib(operation, *args):
    """
    系统操作统一入口

    参数:
        operation: 操作名称
        args: 操作参数

    返回:
        操作结果, 未知操作或出错时返回 False
    """
    try:
        operation_func = _system_operations().get(operation)
        if operation_func:
            return operation_func(*args)  # type: ignore
        else:
            print(f"未知的系统操作: {operation}")
            return False
    except Exception as e:
        print(f"执行系统操作 {operation} 时发生错误: {e}")
        return False
'''
