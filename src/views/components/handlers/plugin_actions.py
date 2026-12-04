import ast
import json
import os
from PySide6.QtWidgets import QFileDialog
from src.utils import plugin_loader
from src.utils.app_dialog import get_text, select_items
from src.utils.config_service import get_config_service
from src.utils.dialog_utils import DialogUtils
from src.utils.exceptions import safe_log
from src.utils.plugin_bundle import collect_local_modules, stage_plugin_project
from src.utils.plugin_common import API_VERSION, MANIFEST_NAME, _as_bool  # type: ignore
from src.utils.plugin_zip import export_zip, import_zip, remove_plugin, zip_plugin_directory, zip_plugin_info
from src.utils.text_io import read_text_file_with_encoding
from src.views.components.handlers.base import HandlerBase


class PluginActions(HandlerBase):
    """插件导入 导出 与重载"""

    def on_new_plugin_project(self):
        """
        在当前打开的目录下新建插件项目并生成默认文件, 不切换文件窗口

        Args:
            self: 类实例自身
        """
        parent = self.ui.main_window

        # 新插件固定放在当前打开的目录下, 不额外弹目录选择
        current = get_config_service().get_file_config("source_code_path") or ""
        if not current or not os.path.isdir(current):
            DialogUtils.show_warning(parent, "没有打开目录", "请先打开一个目录, 再新建插件项目。")
            return
        base_dir = os.path.normpath(current)

        # 标识决定代码里的入口名, 显示名只影响积木分类和界面
        plugin_id = self._ask_plugin_id(parent)
        if not plugin_id:
            return

        name = get_text(parent, "新建插件项目", "插件显示名称", plugin_id, DialogUtils.dark_mode())
        if name is None:
            return
        name = name.strip() or plugin_id

        # 同名目录直接拒绝, 不覆盖用户已有内容
        project_dir = os.path.join(base_dir, plugin_id)
        if os.path.exists(project_dir):
            DialogUtils.show_warning(parent, "目录已存在", f'当前目录下已存在同名插件目录：\n{project_dir}\n\n请换一个插件标识。')
            return

        try:
            # 先把默认文件完整写进去, 再刷新界面
            os.makedirs(project_dir)
            self._write_plugin_project(project_dir, plugin_id, name)
        except Exception as e:
            safe_log(f"新建插件项目失败: {e}")
            DialogUtils.show_error(parent, "新建失败", f'无法创建插件项目：\n{project_dir}\n\n{e}')
            return

        # 刷新文件树但保持原根目录, 再把入口文件打开到编辑器
        self.ui.file_tree.set_root_path(base_dir)

        # 项目已经创建, 这里只负责把入口文件打开到标签页
        main_py = os.path.join(project_dir, "main.py")
        try:
            content, encoding = read_text_file_with_encoding(main_py)
        except Exception as e:
            safe_log(f"打开插件入口文件失败: {e}")
            DialogUtils.show_warning(parent, "项目已创建", f'项目已创建：\n{project_dir}')
            return

        # 直接建标签页, 不走 open_file, 避免把工作区切到插件目录
        self.ui.tab_manager.create_new_tab(file_path=main_py, content=content, encoding=encoding)
        DialogUtils.show_info(parent, "插件项目已创建", f'已创建：\n{project_dir}\n\n已生成 plugin.json、main.py、blocks.json、main.cn。')

    @staticmethod
    def _ask_plugin_id(parent) -> str:
        """
        让用户输入合法的插件标识

        Args:
            parent: 父窗口

        Returns:
            合法的插件标识, 取消时返回空字符串
        """
        while True:
            value = get_text(parent, "新建插件项目", "插件标识（字母、数字、下划线）", "my_plugin", DialogUtils.dark_mode())

            # 取消输入直接结束
            if value is None:
                return ""
            value = value.strip()

            # 只接受 ASCII 标识符, 避免目录名和导入名出现意外字符
            if value.isascii() and value.isidentifier():
                return value
            DialogUtils.show_warning(parent, "标识不合法", "插件标识只能使用字母、数字、下划线, 且不能以数字开头。")

    @staticmethod
    def _write_plugin_project(project_dir: str, plugin_id: str, name: str) -> None:
        """
        写入插件项目的默认清单 入口 积木与调用示例文件

        Args:
            project_dir: 插件项目目录
            plugin_id: 插件标识
            name: 插件显示名称
        """

        # 默认项目同时演示 blocks.json 和函数推导两种方式
        manifest = { "id": plugin_id, "name": name, "version": "0.1.0", "api_version": API_VERSION, "entry": "main.py", "use_blocks": True, "blocks": "blocks.json", "colour": 200 }

        # blocks.json 显式列出示例积木, 用户也可以关掉 use_blocks 改成自动推导
        blocks = [{ "op": "打招呼", "func": "打招呼", "label": "打招呼", "params": ["名字"], "shape": "output", "colour": 200 }, { "op": "显示消息", "func": "显示消息", "label": "显示消息", "params": ["内容"], "shape": "statement", "colour": 200 }]

        # 示例函数都写多行 docstring, 第一行会作为积木提示
        main_content = '''"""插件入口文件。

在这里定义的公开函数会自动注册为中文操作和积木。
函数名就是积木上显示的操作名。
"""

# plugin.json 的 use_blocks 控制是否使用 blocks.json。
# 关闭后会按函数签名自动生成积木, docstring 第一行作为提示。


def 打招呼(名字):
    """
    这是个打招呼的注释[圆形]
    """
    return "你好，" + 名字


def 显示消息(内容):
    """
    在终端输出内容[方块]
    """
    print(内容)
'''

        # main.cn 是 main.py 的中文写法, 只替换函数定义 返回 输出这些关键字
        cn_content = main_content.replace("def ", "定义 ").replace("return ", "返回 ").replace("print(", "输出*(")

        # 清单和积木用 JSON 写, 入口和中文示例按普通文本写
        with open(os.path.join(project_dir, MANIFEST_NAME), "w", encoding="utf-8") as handle:
            json.dump(manifest, handle, ensure_ascii=False, indent=4)
        with open(os.path.join(project_dir, "main.py"), "w", encoding="utf-8") as handle:
            handle.write(main_content)
        with open(os.path.join(project_dir, "blocks.json"), "w", encoding="utf-8") as handle:
            json.dump(blocks, handle, ensure_ascii=False, indent=4)
        with open(os.path.join(project_dir, "main.cn"), "w", encoding="utf-8") as handle:
            handle.write(cn_content)

    def on_build_plugin_project(self):
        """
        手动选择插件项目目录, 校验后打包成可导入的 zip

        Args:
            self: 类实例自身
        """
        parent = self.ui.main_window

        # 默认从当前工作目录开始选, 没有就退到用户目录
        current = get_config_service().get_file_config("source_code_path") or ""
        start_dir = current if os.path.isdir(current) else os.path.expanduser("~")
        project_dir = QFileDialog.getExistingDirectory(parent, "选择要编译的插件项目", start_dir)
        if not project_dir:
            return
        project_dir = os.path.normpath(project_dir)

        # 先确认选中的确实是插件项目根目录
        if not os.path.isfile(os.path.join(project_dir, MANIFEST_NAME)):
            DialogUtils.show_warning(parent, "不是插件项目", "所选目录里没有 plugin.json, 请选择插件项目根目录。")
            return

        try:
            info = self._build_plugin_project(project_dir)
        except ValueError as e:
            # 校验类错误直接给用户看具体原因
            safe_log(f"插件项目校验失败: {e}", "warning")
            DialogUtils.show_warning(parent, "编译失败", str(e))
            return
        except Exception as e:
            # 文件写入 zip 等系统错误带上路径, 方便排查
            safe_log(f"编译插件项目失败: {e}")
            DialogUtils.show_error(parent, "编译失败", f'无法打包插件项目：\n{project_dir}\n\n{e}')
            return

        module_hint = f", 本地模块：{info['modules']} 个" if info.get("modules") else ""
        safe_log(f"插件项目编译成功: {info['id']}, 积木 {info['blocks']} 块, 输出 {info['zip_path']}", "info")
        DialogUtils.show_info(parent, "编译成功", f"插件：{info["name"]}（{info["id"]}）\n可用函数：{info["functions"]} 个, 积木：{info["blocks"]} 块{module_hint}\n\n已生成：\n{info["zip_path"]}")

    @staticmethod
    def _build_plugin_project(project_dir: str) -> dict:
        """
        校验插件清单 入口与积木定义, 然后打包到 dist 目录

        Args:
            project_dir: 插件项目目录

        Returns:
            含 id name functions blocks zip_path 的结果字典

        Raises:
            ValueError: 清单 入口或积木不合法时抛出
        """

        # 清单是编译入口, 先校验 id 和接口版本
        manifest_path = os.path.join(project_dir, MANIFEST_NAME)
        try:
            with open(manifest_path, encoding="utf-8") as handle:
                manifest = json.load(handle)
        except (OSError, json.JSONDecodeError) as e:
            raise ValueError(f"plugin.json 读取失败：{e}") from e
        if not isinstance(manifest, dict):
            raise ValueError("plugin.json 的内容必须是对象")

        plugin_id = str(manifest.get("id") or "").strip()
        if not plugin_id.isidentifier():
            raise ValueError("plugin.json 里的 id 不合法, 只能使用字母 数字 下划线")

        try:
            api_version = int(manifest.get("api_version", 0))
        except (TypeError, ValueError) as e:
            safe_log(f"插件 {plugin_id} 的 api_version 非法, 按 0 处理: {e}", "warning")
            api_version = 0
        if api_version != API_VERSION:
            raise ValueError(f"plugin.json 的 api_version 必须是 {API_VERSION}")

        # 入口文件必须存在, 后面的 AST 分析都基于它
        entry_name = str(manifest.get("entry") or "main.py").strip()
        entry_path = os.path.join(project_dir, entry_name)
        if not os.path.isfile(entry_path):
            raise ValueError(f"缺少入口文件：{entry_name}")
        try:
            with open(entry_path, encoding="utf-8") as handle:
                source = handle.read()
        except OSError as e:
            raise ValueError(f"读取入口文件失败：{e}") from e

        try:
            tree = ast.parse(source)
        except SyntaxError as e:
            raise ValueError(f"{entry_name} 第 {e.lineno} 行语法错误：{e.msg}") from e

        # 顶层函数用于自动推导, 也会参与 blocks.json 校验
        functions = { node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and (not node.name.startswith("_")) }

        # 本地模块名用于判断 import 是本地依赖还是第三方库
        local_sources, local_packages, _local_count = collect_local_modules(project_dir, entry_path)
        local_modules = set(local_sources)
        local_functions = set()
        for module_name, module_source in local_sources.items():
            if not module_source.strip():
                continue
            try:
                module_tree = ast.parse(module_source)
            except SyntaxError as e:
                safe_log(f"本地模块 {module_name} 语法错误, 跳过: {e}", "debug")
                continue
            for node in module_tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and (not node.name.startswith("_")):
                    local_functions.add(f"{module_name}.{node.name}")

        # 记录从本地模块导入的函数名, 它们也能参与自动推导
        imported = set()
        local_imported = set()
        for node in tree.body:
            if isinstance(node, ast.ImportFrom):
                module = node.module or ""
                is_local = module in local_modules or module in local_packages
                for alias in node.names:
                    name = alias.asname or alias.name
                    imported.add(name)
                    if not is_local:
                        continue
                    if alias.name == "*":
                        prefix = f"{module}." if module else ""
                        for full_name in local_functions:
                            if full_name.startswith(prefix) and "." not in full_name[len(prefix):]:
                                function_name = full_name[len(prefix):]
                                imported.add(function_name)
                                local_imported.add(function_name)
                    else:
                        full_name = f"{module}.{alias.name}" if module else alias.name
                        if full_name in local_functions:
                            local_imported.add(name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.asname or alias.name.split(".")[0])

        available = functions | local_imported

        # use_blocks 为 false 时完全忽略 blocks.json
        use_blocks = _as_bool(manifest.get("use_blocks"), True)
        declared = manifest.get("blocks", "blocks.json") if use_blocks else ""
        declared = str(declared or "").strip()
        blocks_path = os.path.join(project_dir, declared) if declared else ""
        blocks = []
        if blocks_path and os.path.isfile(blocks_path):
            try:
                with open(blocks_path, encoding="utf-8") as handle:
                    data = json.load(handle)
            except (OSError, json.JSONDecodeError) as e:
                raise ValueError(f"blocks.json 读取失败：{e}") from e
            if not isinstance(data, list):
                raise ValueError("blocks.json 的内容必须是列表")
            seen_ops = set()
            for item in data:
                if not isinstance(item, dict):
                    continue
                op = str(item.get("op") or "").strip()
                func = str(item.get("func") or op).strip()

                # 同名 op 只保留第一个, 避免分发函数里的操作表互相覆盖
                if not op or op in seen_ops:
                    continue

                # blocks.json 里的 func 必须能在入口或本地导入中找到
                if func not in functions and func not in imported:
                    raise ValueError(f"积木「{op}」引用的函数「{func}」未定义")
                seen_ops.add(op)
                blocks.append(item)
            if not blocks:
                raise ValueError("blocks.json 里没有可用的积木定义")
        else:
            # 没有 blocks.json 时按可用函数自动生成
            if not available:
                raise ValueError(f"{entry_name} 里没有公开函数, 插件不会有任何操作")
            blocks = [{ "op": name } for name in sorted(available)]

        # 只有真正使用 blocks.json 时才需要重写它
        blocks_to_write = blocks if use_blocks and blocks_path and os.path.isfile(blocks_path) else None
        dist_dir = os.path.join(project_dir, "dist")

        # 构建目录里会把入口和模块都改写成带前缀的版本
        stage_dir = os.path.join(dist_dir, plugin_id)
        modules = stage_plugin_project(project_dir, stage_dir, source, plugin_id, entry_path, blocks_to_write)

        # zip 直接从构建目录打, 避免把源文件里的未加前缀模块带进去
        zip_path = os.path.join(dist_dir, f"{plugin_id}.zip")
        zip_plugin_directory(stage_dir, zip_path, plugin_id)
        return { "id": plugin_id, "name": str(manifest.get("name") or plugin_id), "functions": len(available), "blocks": len(blocks), "modules": modules, "zip_path": zip_path }

    def import_plugin(self):
        """
        选择插件压缩包导入, 可一次选多个, 导入后立即刷新积木

        Args:
            self: 类实例自身
        """
        parent = self.ui.main_window
        paths, _ = QFileDialog.getOpenFileNames(parent, "导入插件", "", "插件包 (*.zip)")
        if not paths:
            return

        root = plugin_loader.plugins_root()

        # 显示名和安装目录都取自包里的 plugin.json, 与压缩包文件名无关, 先摊开说清
        packages = []
        for path in paths:
            meta = zip_plugin_info(path)
            plugin_id = str(meta.get("id") or "")
            packages.append({ "path": path, "file": os.path.basename(path), "id": plugin_id, "name": str(meta.get("name") or plugin_id), "installed": bool(plugin_id and root and os.path.isdir(os.path.join(root, plugin_id))) })

        # 文件名与包内 id 对不上时点明, 免得以为装的是别的插件
        mixed = [item for item in packages if item["id"] and os.path.splitext(item["file"])[0] != item["id"]]
        covers = [item for item in packages if item["installed"]]
        if covers:
            text = ""
            if mixed:
                text += "压缩包里的插件：" + "、".join((f"{item["file"]} → {item["name"]}（{item["id"]}）" for item in mixed)) + "\n\n"
            names = "、".join(f"{item['name']}（{item['id']}）" for item in covers)
            text += f"这些插件已经装过：{names}。\n\n覆盖安装吗？旧目录会被整个替换。"
            if not DialogUtils.ask_question(parent, "插件已存在", text):
                return

        # 单个包失败不影响其他包, 最后统一汇总
        failed: dict[str, str] = { }
        for item in packages:
            try:
                import_zip(item["path"])
            except Exception as e:
                safe_log(f"导入插件 {item['file']} 失败: {e}")
                failed[item["path"]] = str(e)

        def finish(added: int):
            """
            积木同步完成后汇总导入结果

            Args:
                added: 本次新增的积木数量
            """

            # 以重新扫描后的加载结果为准, 不要只看解压是否成功
            loaded = { item["id"]: item for item in plugin_loader.loaded_plugins() }

            # 分成成功和失败两组, 弹窗里分开显示
            imported, broken = [], []
            for item in packages:
                # 同名不同包时只报文件名会分不清, 把包里的 id 一起带上
                label = item["file"]
                if item["id"] and os.path.splitext(item["file"])[0] != item["id"]:
                    label = f"{item['file']}（{item['id']}）"
                if item["path"] in failed:
                    broken.append((label, failed[item["path"]]))
                    continue
                info = loaded.get(item["id"])
                if info is None:
                    broken.append((label, "已解压到插件目录, 但这次扫描没读到它, 请点「重新加载插件」再试"))
                elif not info["ok"]:  # type: ignore
                    broken.append((label, info["reason"]))  # type: ignore
                else:
                    imported.append(info)

            lines = []
            if imported:
                head = f'已导入 {len(imported)} 个插件, 新增积木 {added} 块。' if added else f'已导入 {len(imported)} 个插件, 积木定义已刷新。'
                lines.append(head)
                lines.append("、".join((f"{info["name"]}（{info["id"]}）" for info in imported)))
            for file_name, reason in broken:
                lines.append(f"{file_name} 没能导入：{reason}")
            if covers and imported:
                lines.append("这次是覆盖安装, 同名插件目录已被替换。")
            if len(packages) == 1 and mixed:
                lines.append(f"压缩包文件名是 {mixed[0]["file"]}, 但包里 plugin.json 写的是 {mixed[0]["name"]}（{mixed[0]["id"]}）。插件名和安装目录都取自 plugin.json。")
            texts = "\n\n".join(lines)
            safe_log(f"插件导入完成: 成功 {len(imported)} 个, 失败 {len(broken)} 个", "info")

            if broken and not imported:
                DialogUtils.show_error(parent, "导入失败", texts)
            elif broken:
                DialogUtils.show_error(parent, "部分导入失败", texts)
            else:
                DialogUtils.show_info(parent, "导入成功", texts)

        self.ui.blockly_panel.reload_plugins(finish)

    def export_plugin(self):
        """
        勾选插件打包成压缩包, 支持一次导出多个或全部

        Args:
            self: 类实例自身
        """
        parent = self.ui.main_window

        # 只导出真正加载成功的插件, 加载失败的数据不完整
        infos = [item for item in plugin_loader.loaded_plugins() if item["ok"]]
        if not infos:
            DialogUtils.show_warning(parent, "没有插件", "当前没有可导出的插件。")
            return

        labels = [f"{item['name']}  ({item['id']})" for item in infos]

        # bulk 为 True 时代表导出全部, 忽略逐行勾选
        rows, bulk = select_items(parent, "导出插件", labels, "勾选要导出的插件, 也可以直接点「导出全部」:", DialogUtils.dark_mode(), "导出全部")
        targets = infos if bulk else [infos[row] for row in rows]
        if not targets:
            return

        # 导出目录由用户选择, 默认从用户目录开始
        directory = QFileDialog.getExistingDirectory(parent, "选择导出位置", os.path.expanduser("~"))
        if not directory:
            return

        # 单个插件导出失败不影响其他插件
        done, failed = [], []
        for item in targets:
            try:
                export_zip(item["id"], os.path.join(directory, f"{item['id']}.zip"))
                done.append(item)
            except Exception as e:
                safe_log(f"导出插件 {item['id']} 失败: {e}")
                failed.append((item, str(e)))

        lines = []
        if done:
            lines.append(f"已导出 {len(done)} 个插件到：\n{directory}")
            lines.append("、".join(f"{item['id']}.zip" for item in done))
        for item, reason in failed:
            lines.append(f"{item['name']}（{item['id']}）导出失败：{reason}")
        text = "\n\n".join(lines)
        safe_log(f"插件导出完成: 成功 {len(done)} 个, 失败 {len(failed)} 个", "info")
        if failed:
            DialogUtils.show_error(parent, "部分导出失败" if done else "导出失败", text)
        else:
            DialogUtils.show_info(parent, "导出成功", text)

    def delete_plugin(self):
        """
        勾选插件删除, 目录移入回收站并同步积木面板

        Args:
            self: 类实例自身
        """
        parent = self.ui.main_window

        # 只列出当前加载成功的插件
        infos = [item for item in plugin_loader.loaded_plugins() if item["ok"]]
        if not infos:
            DialogUtils.show_warning(parent, "没有插件", "当前没有可删除的插件。")
            return

        labels = [f"{item['name']}  ({item['id']})" for item in infos]

        # bulk 为 True 时删除全部, 否则只删除勾选项
        rows, bulk = select_items(parent, "删除插件", labels, "勾选要删除的插件, 插件目录会移入回收站:", DialogUtils.dark_mode(), "删除全部")
        targets = infos if bulk else [infos[row] for row in rows]
        if not targets:
            return

        # 删除不可撤销, 先明确提示会移入回收站
        if len(targets) == 1:
            question = f"确定要删除插件 {targets[0]['name']} 吗？\n\n目录会移入回收站, 积木面板同步移除。"
        else:
            listing = "\n".join(f"· {item['name']}（{item['id']}）" for item in targets)
            question = f"确定要删除这 {len(targets)} 个插件吗？\n\n{listing}\n\n目录会移入回收站, 积木面板同步移除。"
        if not DialogUtils.ask_question(parent, "确认删除", question):
            return

        # 单个删除失败不影响其他项
        done, failed = [], []
        for item in targets:
            try:
                remove_plugin(item["id"])
                done.append(item)
            except Exception as e:
                safe_log(f"删除插件 {item['id']} 失败: {e}")
                failed.append((item, str(e)))

        def finish():
            """积木同步完成后汇总删除结果"""
            sync = getattr(self.ui.blockly_panel, "_plugin_sync", { })
            lines = []
            if done:
                lines.append(f"已删除 {len(done)} 个插件, 目录已移入回收站。")
                lines.append("、".join((f"{item["name"]}（{item["id"]}）" for item in done)))
            for item, reason in failed:
                lines.append(f"{item['name']}（{item['id']}）删除失败：{reason}")
            if sync.get("removed"):
                lines.append(f"已从积木面板移除 {sync['removed']} 块积木。")
            if sync.get("orphans"):
                lines.append(f"当前工作区还有 {sync["orphans"]} 块来自这些插件, 运行前请先删掉。")
            text = "\n\n".join(lines)
            safe_log(f"插件删除完成: 成功 {len(done)} 个, 失败 {len(failed)} 个", "info")
            if failed:
                DialogUtils.show_error(parent, "部分删除失败" if done else "删除失败", text)
            else:
                DialogUtils.show_info(parent, "已删除", text)

        self.ui.blockly_panel.reload_plugins(lambda _added: finish())

    def on_disable_plugins(self):
        """
        勾选已启用的插件并禁用

        Args:
            self: 类实例自身
        """
        parent = self.ui.main_window

        # 只能禁用当前已经加载成功的插件
        infos = [item for item in plugin_loader.loaded_plugins() if item["ok"]]
        if not infos:
            DialogUtils.show_warning(parent, "没有插件", "当前没有可禁用的插件。")
            return

        labels = [f"{item['name']}  ({item['id']})" for item in infos]
        rows, bulk = select_items(parent, "禁用插件", labels, "勾选要禁用的插件, 禁用后不再加载:", DialogUtils.dark_mode(), "全部禁用")
        targets = infos if bulk else [infos[row] for row in rows]
        if not targets:
            return

        # 合并已有禁用列表, 避免把之前禁用的插件重新启用
        disabled = set(plugin_loader.disabled_plugin_ids()) | { item["id"] for item in targets }
        plugin_loader.set_disabled_plugin_ids(sorted(disabled))
        names = "、".join(f"{item['name']}（{item['id']}）" for item in targets)

        def finish(_added: int):
            """
            重新加载完成后提示禁用结果

            Args:
                _added: 本次新增积木数量, 这里不使用
            """
            DialogUtils.show_info(parent, "已禁用插件", f'已禁用 {len(targets)} 个插件：\n{names}')

        self.ui.blockly_panel.reload_plugins(finish)

    def on_enable_plugins(self):
        """
        勾选已禁用的插件并重新启用

        Args:
            self: 类实例自身
        """
        parent = self.ui.main_window

        # 只列出当前被禁用的插件
        candidates = [item for item in plugin_loader.installed_plugins() if not item["enabled"]]
        if not candidates:
            DialogUtils.show_warning(parent, "没有禁用的插件", "当前没有已禁用的插件。")
            return

        labels = [f"{item['name']}  ({item['id']})" for item in candidates]
        rows, bulk = select_items(parent, "启用插件", labels, "勾选要重新启用的插件:", DialogUtils.dark_mode(), "全部启用")
        targets = candidates if bulk else [candidates[row] for row in rows]
        if not targets:
            return

        # 从禁用列表里移除本次勾选的插件, 其他禁用项保持不变
        disabled = set(plugin_loader.disabled_plugin_ids()) - { item["id"] for item in targets }
        plugin_loader.set_disabled_plugin_ids(sorted(disabled))
        names = "、".join(f"{item['name']}（{item['id']}）" for item in targets)

        def finish(_added: int):
            """
            重新加载完成后提示启用结果

            Args:
                _added: 本次新增积木数量, 这里不使用
            """
            DialogUtils.show_info(parent, "已启用插件", f'已启用 {len(targets)} 个插件：\n{names}')

        self.ui.blockly_panel.reload_plugins(finish)

    def reload_plugins(self):
        """
        重新扫描插件目录并刷新积木

        Args:
            self: 类实例自身
        """

        def finish(_added: int):
            """
            积木同步完成后汇总插件状态

            Args:
                _added: 本次新增积木数量, 这里以 _plugin_sync 为准
            """

            # 以积木面板的同步结果为准, 页面回传的新增/移除数量更准确
            sync = getattr(self.ui.blockly_panel, "_plugin_sync", { })
            infos = plugin_loader.loaded_plugins()
            total = sum(1 for item in infos if item["ok"])
            parts = [f"共 {total} 个插件"]
            if sync.get("added"):
                parts.append(f"新增积木 {sync['added']} 块")
            if sync.get("removed"):
                parts.append(f"移除积木 {sync['removed']} 块")
            detail = "，".join(parts) + "。"

            # 加载失败的插件单独列出来, 避免只看到成功数量
            failed = [item for item in infos if not item["ok"]]
            if failed:
                names = "、".join(f"{item['id']} ({item['reason']})" for item in failed)
                detail += f"\n\n未能加载：{names}"
            DialogUtils.show_info(self.ui.main_window, "插件已重新加载", detail)

        self.ui.blockly_panel.reload_plugins(finish)
