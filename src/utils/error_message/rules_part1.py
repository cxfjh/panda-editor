import re


# 规则从上到下匹配, 命中即停, 越具体的写法要放在越前面
_MESSAGE_RULES_A: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(
            r"^name '(?P<name>.+)' is not defined\. Did you mean: '(?P<fix>.+)'\?$",
        ),
        "名称 {name} 没有定义, 是想写 {fix} 吗",
    ),
    (
        re.compile(r"^name '(?P<name>.+)' is not defined$"),
        "名称 {name} 没有定义, 检查是否拼错, 或者忘了先赋值",
    ),
    (
        re.compile(
            r"^unsupported operand type\(s\) for (?P<op>.+): '(?P<t1>.+)' and '(?P<t2>.+)'$",
        ),
        "运算符 {op} 两边的类型对不上, 不能把 {t1} 和 {t2} 一起运算",
    ),
    (
        re.compile(
            r"^can only concatenate (?P<t1>.+) \(not \"(?P<t2>.+)\"\) to (?P<t3>.+)$",
        ),
        "拼接时两边类型要一致, 不能把 {t2} 拼到 {t3} 后面",
    ),
    (
        re.compile(r"^'(?P<t1>.+)' object is not subscriptable$"),
        "{t1} 不能用方括号取下标",
    ),
    (
        re.compile(r"^'(?P<t1>.+)' object is not callable$"),
        "{t1} 不是函数, 不能在后面加括号调用",
    ),
    (
        re.compile(r"^'(?P<t1>.+)' object is not iterable$"),
        "{t1} 不能遍历, 需要换成列表或元组这类能遍历的类型",
    ),
    (
        re.compile(r"^'(?P<t1>.+)' object has no attribute '(?P<attr>.+)'$"),
        "{t1} 没有 {attr} 这个属性或方法, 检查名字是否拼错",
    ),
    (
        re.compile(r"^object of type '(?P<t1>.+)' has no len\(\)$"),
        "{t1} 没有长度, 不能用 长度 去取",
    ),
    (
        re.compile(r"^list assignment index out of range$"),
        "给列表赋值时下标越界",
    ),
    (
        re.compile(r"^list index out of range$"),
        "列表下标越界, 检查下标是否超过了列表长度",
    ),
    (
        re.compile(r"^(?P<t1>.+) index out of range$"),
        "{t1} 的下标越界",
    ),
    (
        re.compile(r"^list\.remove\(x\): x not in list$"),
        "要删除的元素不在列表里",
    ),
    (
        re.compile(r"^pop from empty list$"),
        "列表是空的, 取不出元素",
    ),
    (
        re.compile(r"^pop from empty (?:dict|set)$"),
        "字典或集合是空的, 取不出元素",
    ),
    (
        re.compile(
            r"^'(?P<op>.+)' not supported between instances of '(?P<t1>.+)' and '(?P<t2>.+)'$",
        ),
        "不能用 {op} 比较 {t1} 和 {t2}, 两边的类型要一致",
    ),
    (
        re.compile(
            r"^(?:(?:integer|float) )?(?:division(?: or modulo)?|modulo) by zero$",
        ),
        "除数不能是 0",
    ),
    (
        re.compile(r"^invalid literal for int\(\) with base 10: '(?P<text>.*)'$"),
        "'{text}' 不能转成整数, 里面可能有非数字字符",
    ),
    (
        re.compile(r"^could not convert string to float: '(?P<text>.*)'$"),
        "'{text}' 不能转成小数",
    ),
    (
        re.compile(
            r"^(?P<name>[\w.]+)\(\) takes exactly one argument \((?P<got>\d+) given\)$",
        ),
        "函数 {name} 只能有 1 个参数, 实际给了 {got} 个",
    ),
    (
        re.compile(
            r"^(?P<name>[\w.]+)\(\) takes (?P<need>\d+) positional arguments? but (?P<got>\d+) were given$",
        ),
        "函数 {name} 需要 {need} 个参数, 实际给了 {got} 个",
    ),
    (
        re.compile(
            r"^(?P<name>[\w.]+)\(\) missing (?P<need>\d+) required positional arguments?: (?P<names>.+)$",
        ),
        "函数 {name} 少了 {need} 个必填参数: {names}",
    ),
    (
        re.compile(
            r"^(?P<name>\w+) expected at least (?P<need>\d+) arguments?, got (?P<got>\d+)$",
        ),
        "函数 {name} 至少要 {need} 个参数, 实际只给了 {got} 个",
    ),
    (
        re.compile(
            r"^(?P<name>\w+) expected at most (?P<need>\d+) arguments?, got (?P<got>\d+)$",
        ),
        "函数 {name} 最多只能有 {need} 个参数, 实际给了 {got} 个",
    ),
    (
        re.compile(r"^(?P<name>[\w.]+)\(\) takes no arguments \((?P<got>\d+) given\)$"),
        "函数 {name} 不接受参数, 实际给了 {got} 个",
    ),
    (
        re.compile(
            r"^(?P<name>[\w.]+)\(\) takes exactly (?P<need>\d+) arguments? \((?P<got>\d+) given\)$",
        ),
        "函数 {name} 需要 {need} 个参数, 实际给了 {got} 个",
    ),
    (
        re.compile(
            r"^(?P<name>\w+) expected (?P<need>\d+) arguments?, got (?P<got>\d+)$",
        ),
        "函数 {name} 需要 {need} 个参数, 实际只给了 {got} 个",
    ),
    (
        re.compile(
            r"^takes (?P<need>\d+) positional arguments? but (?P<got>\d+) were given$",
        ),
        "参数个数不对, 需要 {need} 个, 实际给了 {got} 个",
    ),
    (
        re.compile(
            r"^missing (?P<need>\d+) required positional arguments?: (?P<names>.+)$",
        ),
        "{names} 这几项没有传, 是必填参数",
    ),
    (
        re.compile(r"^got an unexpected keyword argument '(?P<name>.+)'$"),
        "多传了一个用不到的参数 {name}",
    ),
    (
        re.compile(r"^maximum recursion depth exceeded.*$"),
        "递归太深了, 检查函数有没有写结束条件",
    ),
    (
        re.compile(
            r"^(?:max|min)\(\) (?:iterable argument is empty|arg is an empty sequence)$",
        ),
        "不能在空序列上求最大值或最小值",
    ),
    (
        re.compile(r"^'(?P<t1>.+)' object does not support item assignment$"),
        "{t1} 不支持按位置赋值, 它是不可变的, 先转成列表再改",
    ),
    (
        re.compile(r"^cannot unpack non-iterable (?P<t1>.+) object$"),
        "{t1} 不能解包, 只有列表或元组这类能遍历的值可以拆开赋值",
    ),
    (
        re.compile(r"^can't multiply sequence by non-int of type '(?P<t1>.+)'$"),
        "序列只能乘整数, 不能乘 {t1}",
    ),
    (
        re.compile(r"^range\(\) arg 3 must not be zero$"),
        "range 的步长不能是 0",
    ),
    (
        re.compile(
            r"^Replacement index (?P<index>\d+) out of range for positional args tuple$",
        ),
        "格式化时第 {index} 个占位符没有对应的参数",
    ),
    (
        re.compile(
            r"^(?P<name>[\w.]+)\(\) takes at most (?P<need>\d+) arguments? \((?P<got>\d+) given\)$",
        ),
        "函数 {name} 最多只能有 {need} 个参数, 实际给了 {got} 个",
    ),
    (
        re.compile(
            r"^(?P<name>[\w.]+)\(\) takes at least (?P<need>\d+) arguments? \((?P<got>\d+) given\)$",
        ),
        "函数 {name} 至少要 {need} 个参数, 实际只给了 {got} 个",
    ),
    (
        re.compile(
            r"^(?P<name>[\w.]+)\(\) missing required argument '(?P<arg>.+)' \(pos (?P<pos>\d+)\)$",
        ),
        "函数 {name} 少了必填参数 {arg}",
    ),
    (
        re.compile(
            r"^(?P<name>[\w.]+)\(\) takes (?P<need>\d+) or (?P<other>\d+) arguments$",
        ),
        "函数 {name} 只能接受 {need} 个或 {other} 个参数",
    ),
    (
        re.compile(r"^(?P<name>[\w.]+)\(\) must have at least two arguments\.$"),
        "函数 {name} 至少要两个参数",
    ),
]
