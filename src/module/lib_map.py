from src.module.lib_sources import automation_lib, concurrent_lib, document_lib, image_lib, interface_lib, memory_lib, network_lib, random_lib, system_lib
from src.utils.extend import extend_library

# 内置库映射表
lib = {}

all_library = network_lib + system_lib + interface_lib + automation_lib + concurrent_lib + random_lib + document_lib + memory_lib + image_lib

lib.update(
    {
        "@库": all_library,
        "@文件库": document_lib,
        "@系统库": system_lib,
        "@网络库": network_lib,
        "@界面库": interface_lib,
        "@自动化库": automation_lib,
        "@并发库": concurrent_lib,
        "@随机库": random_lib,
        "@内存库": memory_lib,
        "@图像库": image_lib,
        "@外部依赖": "import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))",
    },
)

lib.update(
    {
        "数学库": "math",
        "随机库": "random",
        "系统库": "os",
        "路径库": "pathlib",
        "时间库": "time",
        "日期库": "datetime",
        "画笔库": "turtle",
    },
)

extend_library(lib)
