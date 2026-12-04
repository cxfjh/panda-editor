import ast


def prefix_name(name: str, plugin_id: str) -> str:
    """
    给名字加上插件 id 前缀, 已带前缀时不重复添加

    Args:
        name: 原始名字
        plugin_id: 插件标识

    Returns:
        带前缀的名字
    """
    prefix = f"{plugin_id}_"

    # 已经带前缀的名字不再重复加, 避免二次编译变成 a_a_name
    return name if name.startswith(prefix) else prefix + name


def _is_local(module: str, local_modules: set[str], local_packages: set[str]) -> bool:
    """
    判断导入的模块是否属于插件项目

    Args:
        module: 模块名
        local_modules: 本地模块名集合
        local_packages: 本地包名集合

    Returns:
        True 表示本地模块
    """
    return bool(module) and (module in local_modules or module in local_packages)


def _bound_name(alias: ast.alias) -> str:
    """
    取 import 语句绑定的名字

    Args:
        alias: import 别名节点

    Returns:
        绑定的名字
    """
    return alias.asname or alias.name.split(".")[0]


def _build_rename_map(tree: ast.Module, plugin_id: str, local_modules: set[str], local_packages: set[str]) -> dict[str, str]:
    """
    收集入口文件中需要加前缀的顶层名字

    Args:
        tree: 入口文件 AST
        plugin_id: 插件标识
        local_modules: 本地模块名集合
        local_packages: 本地包名集合

    Returns:
        原始名到前缀名的映射

    Raises:
        ValueError: 出现不支持的导入写法时抛出
    """
    rename: dict[str, str] = { }

    def add(name: str) -> None:
        """
        登记一个需要加前缀的顶层名字

        Args:
            name: 原始名字
        """

        # 双下划线名字通常是 Python 特殊协议, 不参与前缀
        if name.startswith("__") and name.endswith("__"):
            return
        rename[name] = prefix_name(name, plugin_id)

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            # 顶层函数和类直接改名, 方法名留在类作用域里不动
            add(node.name)
        elif isinstance(node, ast.Assign):
            # 顶层常量也改名, 函数体里的引用会由 AST 转换器同步替换
            for target in node.targets:
                if isinstance(target, ast.Name):
                    add(target.id)
        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name):
                add(target.id)  # type: ignore
        elif isinstance(node, ast.Import):
            # 本地模块导入绑定到入口的名字也要改名, 外部库保持原样
            for alias in node.names:
                if _is_local(alias.name, local_modules, local_packages):
                    add(_bound_name(alias))
        elif isinstance(node, ast.ImportFrom):
            # 入口文件不是包, 相对导入没有可靠的父包上下文
            if node.level:
                raise ValueError("入口文件不支持相对导入, 请改成 from 模块 import 函数")
            if node.module and _is_local(node.module, local_modules, local_packages):
                for alias in node.names:
                    # 星号导入无法提前知道会绑定哪些名字, 直接拒绝
                    if alias.name == "*":
                        raise ValueError("入口文件暂不支持 from ... import *, 请改成显式导入")
                    add(alias.asname or alias.name)

    return rename


def _function_bindings(node) -> tuple[set[str], set[str]]:
    """
    收集函数作用域里的局部名字与非 local 名字

    Args:
        node: 函数或 lambda 节点

    Returns:
        局部名字集合与非 local 名字集合
    """
    names: set[str] = set()
    globals_: set[str] = set()
    nonlocals: set[str] = set()

    args = node.args

    # 形参一定属于当前函数作用域, 不可能是对顶层名字的引用
    for arg in list(args.posonlyargs) + list(args.args) + list(args.kwonlyargs):
        names.add(arg.arg)
    if args.vararg:
        names.add(args.vararg.arg)
    if args.kwarg:
        names.add(args.kwarg.arg)

    def walk(child) -> None:
        """
        扫描当前作用域里的名字绑定

        Args:
            child: 当前遍历到的 AST 节点
        """

        # 嵌套函数和类只记录名字, 它们自己的局部变量留给下一层检查
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(child.name)
            return

        # lambda 的局部作用域不向外扩散
        if isinstance(child, ast.Lambda):
            return

        # global 声明说明这个名字不是局部变量
        if isinstance(child, ast.Global):
            globals_.update(child.names)
            return

        # nonlocal 指向外层函数, 不能按普通全局名改写
        if isinstance(child, ast.Nonlocal):
            nonlocals.update(child.names)
            return

        # 赋值 循环变量 with-as 异常变量都会产生局部名字
        if isinstance(child, ast.Name) and isinstance(child.ctx, (ast.Store, ast.Del)):
            names.add(child.id)
        elif isinstance(child, ast.ExceptHandler) and child.name:
            names.add(child.name)

        # 函数内部 import 也绑定局部名字
        elif isinstance(child, ast.Import):
            for alias in child.names:
                names.add(_bound_name(alias))
        elif isinstance(child, ast.ImportFrom):
            for alias in child.names:
                if alias.name != "*":
                    names.add(alias.asname or alias.name)
        for sub in ast.iter_child_nodes(child):
            walk(sub)  # type: ignore

    if isinstance(node, ast.Lambda):
        walk(node.body)  # type: ignore
    else:
        for stmt in node.body:
            walk(stmt)

    # global 名字从局部集合里移除, 后面按全局引用处理
    names -= globals_
    return names, nonlocals


def _check_shadowing(tree: ast.Module, rename: dict[str, str]) -> None:
    """
    检查顶层名字是否被函数局部变量遮蔽

    Args:
        tree: 入口文件 AST
        rename: 需要加前缀的名字映射

    Raises:
        ValueError: 存在遮蔽时抛出
    """

    # 逐个函数检查, 只要局部变量和待改名的顶层名字撞上, 就无法安全替换
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        locals_, nonlocals = _function_bindings(node)
        for name in locals_:
            if name in rename:
                raise ValueError(f'入口文件里的 {name} 与函数局部变量重名, 无法自动加前缀')
        for name in nonlocals:
            if name in rename:
                raise ValueError(f'入口文件里的 {name} 被 nonlocal 引用, 无法自动加前缀')


class _EntryTransformer(ast.NodeTransformer):
    """给入口文件顶层名字与本地导入加前缀"""

    def __init__(self, plugin_id: str, rename: dict[str, str], local_modules: set[str], local_packages: set[str]):
        """
        初始化入口文件转换器

        Args:
            plugin_id: 插件标识
            rename: 原始名到前缀名的映射
            local_modules: 本地模块名集合
            local_packages: 本地包名集合
        """
        self.plugin_id = plugin_id
        self.rename = rename
        self.local_modules = local_modules
        self.local_packages = local_packages
        self.at_module = True

    def _visit_scope(self, node):
        """
        进入函数或类作用域并恢复模块级标记

        Args:
            node: 函数或类节点

        Returns:
            处理后的节点
        """

        # 进入函数或类作用域后关闭顶层标记, 避免把局部赋值当成顶层定义
        old = self.at_module
        self.at_module = False
        self.generic_visit(node)
        self.at_module = old
        return node

    def visit_FunctionDef(self, node):
        """
        处理顶层函数定义并进入函数作用域

        Args:
            node: 函数定义节点

        Returns:
            处理后的函数定义节点
        """

        # 顶层函数名加前缀, 类里的方法名保持原样
        if self.at_module and node.name in self.rename:
            node.name = self.rename[node.name]
        return self._visit_scope(node)

    def visit_AsyncFunctionDef(self, node):
        """
        处理顶层异步函数定义并进入函数作用域

        Args:
            node: 异步函数定义节点

        Returns:
            处理后的异步函数定义节点
        """
        if self.at_module and node.name in self.rename:
            node.name = self.rename[node.name]
        return self._visit_scope(node)

    def visit_ClassDef(self, node):
        """
        处理顶层类定义并进入类作用域

        Args:
            node: 类定义节点

        Returns:
            处理后的类定义节点
        """
        if self.at_module and node.name in self.rename:
            node.name = self.rename[node.name]
        return self._visit_scope(node)

    def visit_Lambda(self, node):
        """
        进入 lambda 的局部作用域

        Args:
            node: lambda 节点

        Returns:
            处理后的 lambda 节点
        """
        return self._visit_scope(node)

    def visit_Name(self, node):
        """
        给读取到的顶层名字加前缀

        Args:
            node: 名字节点

        Returns:
            处理后的名字节点
        """

        # 只改读取引用, 赋值目标由 Assign 等节点单独处理
        if isinstance(node.ctx, ast.Load) and node.id in self.rename:
            node.id = self.rename[node.id]
        return node

    def visit_Global(self, node):
        """
        同步 global 声明里的名字

        Args:
            node: global 节点

        Returns:
            处理后的 global 节点
        """

        # global 声明里的名字要和顶层定义保持一致
        node.names = [self.rename.get(name, name) for name in node.names]
        return node

    def visit_Assign(self, node):
        """
        处理模块级赋值目标

        Args:
            node: 赋值节点

        Returns:
            处理后的赋值节点
        """

        # 模块级常量改名, 函数内部局部赋值不动
        if self.at_module:
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in self.rename:
                    target.id = self.rename[target.id]
        return self.generic_visit(node)

    def visit_AnnAssign(self, node):
        """
        处理模块级注解赋值目标

        Args:
            node: 注解赋值节点

        Returns:
            处理后的注解赋值节点
        """
        if self.at_module and isinstance(node.target, ast.Name) and (node.target.id in self.rename):
            node.target.id = self.rename[node.target.id]
        return self.generic_visit(node)

    def visit_AugAssign(self, node):
        """
        处理模块级增量赋值目标

        Args:
            node: 增量赋值节点

        Returns:
            处理后的增量赋值节点
        """
        if self.at_module and isinstance(node.target, ast.Name) and (node.target.id in self.rename):
            node.target.id = self.rename[node.target.id]
        return self.generic_visit(node)

    def visit_Import(self, node):
        """
        改写本地模块导入并给绑定名加前缀

        Args:
            node: import 节点

        Returns:
            改写后的节点或节点列表
        """
        nodes = []
        changed = False
        for alias in node.names:
            # 外部库保持原样, 只有本地模块要挪到前缀包下面
            if not _is_local(alias.name, self.local_modules, self.local_packages):
                nodes.append(ast.Import(names=[alias]))
                continue

            changed = True
            if "." in alias.name:
                if alias.asname:
                    # import pkg.mod as m 改成 from 前缀.pkg import mod as m
                    parent, _, child = alias.name.rpartition(".")
                    asname = self.rename.get(alias.asname, alias.asname) if self.at_module else alias.asname
                    nodes.append(ast.ImportFrom(module=f'{self.plugin_id}.{parent}', names=[ast.alias(name=child, asname=asname)], level=0))
                else:
                    # import pkg.mod 需要同时保留 pkg 绑定和子模块加载
                    root = alias.name.split(".")[0]
                    bound = self.rename.get(root, root) if self.at_module else root
                    nodes.append(ast.ImportFrom(module=self.plugin_id, names=[ast.alias(name=root, asname=bound if bound != root else None)], level=0))
                    nodes.append(ast.Import(names=[ast.alias(name=f'{self.plugin_id}.{alias.name}', asname=None)]))
            else:
                # 普通顶层模块直接 alias 成带前缀的名字
                bound = alias.asname or alias.name
                if self.at_module:
                    bound = self.rename.get(bound, bound)
                nodes.append(ast.Import(names=[ast.alias(name=f'{self.plugin_id}.{alias.name}', asname=bound)]))

        return nodes if changed else node

    def visit_ImportFrom(self, node):
        """
        改写本地模块的 from 导入

        Args:
            node: from 导入节点

        Returns:
            改写后的导入节点
        """

        # 相对导入和外部模块不在这里处理
        if node.level or not node.module or (not _is_local(node.module, self.local_modules, self.local_packages)):
            return node

        names = []
        for alias in node.names:
            if alias.name == "*":
                raise ValueError("入口文件暂不支持 from ... import *, 请改成显式导入")

            # 本地模块路径改到前缀包, 模块级绑定名也加前缀
            bound = alias.asname or alias.name
            asname = self.rename.get(bound, bound) if self.at_module else alias.asname
            names.append(ast.alias(name=alias.name, asname=asname))

        return ast.ImportFrom(module=f'{self.plugin_id}.{node.module}', names=names, level=0)


class _LocalModuleTransformer(ast.NodeTransformer):
    """把本地模块里的绝对导入改到插件前缀包下面"""

    def __init__(self, plugin_id: str, local_modules: set[str], local_packages: set[str]):
        """
        初始化本地模块转换器

        Args:
            plugin_id: 插件标识
            local_modules: 本地模块名集合
            local_packages: 本地包名集合
        """
        self.plugin_id = plugin_id
        self.local_modules = local_modules
        self.local_packages = local_packages

    def visit_Import(self, node):
        """
        把本地模块里的绝对导入改到前缀包

        Args:
            node: import 节点

        Returns:
            改写后的节点或节点列表
        """
        nodes = []
        changed = False
        for alias in node.names:
            # 第三方库不动, 只把本地模块挪到前缀包下面
            if not _is_local(alias.name, self.local_modules, self.local_packages):
                nodes.append(ast.Import(names=[alias]))
                continue

            changed = True
            if "." in alias.name:
                if alias.asname:
                    # import pkg.mod as m 直接绑定到子模块
                    parent, _, child = alias.name.rpartition(".")
                    nodes.append(ast.ImportFrom(module=f'{self.plugin_id}.{parent}', names=[ast.alias(name=child, asname=alias.asname)], level=0))
                else:
                    # import pkg.mod 要保留 pkg 这个名字, 同时触发子模块加载
                    root = alias.name.split(".")[0]
                    nodes.append(ast.ImportFrom(module=self.plugin_id, names=[ast.alias(name=root, asname=None)], level=0))
                    nodes.append(ast.Import(names=[ast.alias(name=f'{self.plugin_id}.{alias.name}', asname=None)]))
            else:
                # 普通模块导入保留原来的绑定名
                nodes.append(ast.Import(names=[ast.alias(name=f'{self.plugin_id}.{alias.name}', asname=alias.asname or alias.name)]))

        return nodes if changed else node

    def visit_ImportFrom(self, node):
        """
        改写本地模块的 from 导入路径

        Args:
            node: from 导入节点

        Returns:
            改写后的导入节点
        """

        # 相对导入留在当前前缀包内, 外部模块也不改写
        if node.level or not node.module or (not _is_local(node.module, self.local_modules, self.local_packages)):
            return node
        return ast.ImportFrom(module=f'{self.plugin_id}.{node.module}', names=node.names, level=0)


def prefix_entry_source(source: str, plugin_id: str, local_modules: set[str], local_packages: set[str]) -> str:
    """
    给入口文件顶层名字和本地导入加插件前缀

    Args:
        source: 原始入口文件源码
        plugin_id: 插件标识
        local_modules: 本地模块名集合
        local_packages: 本地包名集合

    Returns:
        加过前缀的源码

    Raises:
        ValueError: 存在不支持的导入或名字遮蔽时抛出
    """
    tree = ast.parse(source)

    # 先收集所有要改名的顶层名字, 再确认它们没有被函数局部变量遮蔽
    rename = _build_rename_map(tree, plugin_id, local_modules, local_packages)
    _check_shadowing(tree, rename)

    # 用 AST 重写而不是字符串替换, 避免误伤字符串和注释里的同名文本
    tree = _EntryTransformer(plugin_id, rename, local_modules, local_packages).visit(tree)
    ast.fix_missing_locations(tree)
    return ast.unparse(tree).rstrip() + "\n"


def prefix_local_module_source(source: str, plugin_id: str, local_modules: set[str], local_packages: set[str]) -> str:
    """
    给本地模块里的绝对导入加上插件前缀包

    Args:
        source: 原始模块源码
        plugin_id: 插件标识
        local_modules: 本地模块名集合
        local_packages: 本地包名集合

    Returns:
        改写导入后的源码
    """

    # 空的 __init__.py 不需要解析和重写
    if not source.strip():
        return source
    tree = ast.parse(source)
    tree = _LocalModuleTransformer(plugin_id, local_modules, local_packages).visit(tree)
    ast.fix_missing_locations(tree)
    return ast.unparse(tree).rstrip() + "\n"


def prefix_blocks(blocks: list, plugin_id: str) -> list[dict]:
    """
    给 blocks.json 的操作名 函数名与显示名加插件前缀

    Args:
        blocks: 原始积木定义列表
        plugin_id: 插件标识

    Returns:
        加过前缀的积木定义列表
    """
    result = []
    for item in blocks:
        if not isinstance(item, dict):
            continue

        # 复制一份再改, 不修改调用方传入的原始积木定义
        copy = dict(item)

        # op/func 决定生成代码和分发, label 决定积木面板上显示的名字
        op = str(copy.get("op") or "").strip()
        func = str(copy.get("func") or op).strip()
        label = str(copy.get("label") or op).strip()
        if op:
            copy["op"] = prefix_name(op, plugin_id)
        if func:
            copy["func"] = prefix_name(func, plugin_id)
        if label:
            copy["label"] = prefix_name(label, plugin_id)
        result.append(copy)
    return result
