# 提示词：生成 Blockly 积木 XML

## 你的任务

根据用户描述，输出一份 Blockly 工作区 XML。保存成 `.xml` 后拖进编辑器即可还原成积木。

**输出要求**：只给 XML，不要解释。放在 ```xml 代码块里。

---

## 一、骨架

```xml
<xml xmlns="https://developers.google.com/blockly/xml">
    <block type="cn_print" x="40" y="40">
        <value name="VALUE1">
            <block type="cn_text">
                <field name="TEXT">你好，世界！</field>
            </block>
        </value>
    </block>
</xml>
```

- 根节点必须是 `<xml>`，并带 `xmlns` 命名空间
- 顶层积木用 `x` `y` 指定位置，多个顶层积木从左到右、从上到下排开，间距 300 左右
- 代码块顺序不重要，但位置重叠会让积木叠在一起

---

## 二、三种连接方式

| 连接         | 写法                                   | 用在                   |
|--------------|----------------------------------------|------------------------|
| 语句接下一句 | `<next>...</next>`                     | 语句积木往上叠         |
| 值塞进槽     | `<value name="槽名">...</value>`       | 椭圆积木填进方槽       |
| 代码块嵌入   | `<statement name="DO">...</statement>` | 循环体、判断体、函数体 |

示例：输出一句话后接着判断

```xml
<block type="cn_print">
    <mutation rows="1"></mutation>
    <value name="VALUE1">
        <block type="cn_text">
            <field name="TEXT">开始</field>
        </block>
    </value>
    <next>
        <block type="cn_if">
            <value name="IF0">
                <block type="cn_bool">
                    <field name="BOOL">TRUE</field>
                </block>
            </value>
            <statement name="DO0">
                <block type="cn_print">
                    <mutation rows="1"></mutation>
                    <value name="VALUE1">
                        <block type="cn_text">
                            <field name="TEXT">条件成立</field>
                        </block>
                    </value>
                </block>
            </statement>
        </block>
    </next>
</block>
```

---

## 三、字段（field）和槽（value）的区别

- **field**：积木上写死的输入框或下拉，值直接写在标签里
  ```xml
  <field name="TEXT">你好</field>
  <field name="OP">ADD</field>
  ```
- **value**：可以插入其他积木的插槽，必须包一层 `<value name="槽名">`
  ```xml
  <value name="VALUE1">
    <block type="cn_number"><field name="NUM">42</field></block>
  </value>
  ```

槽留空就不写，不要写空的 `<value>`。

---

## 四、三类积木

| 前缀      | 含义                                             | 名称规则                                               | 槽位名      |
|-----------|--------------------------------------------------|--------------------------------------------------------|-------------|
| `cn_`     | 基础积木（见下表）                               | 固定                                                   | 见下表      |
| `cn_lib_` | 内置函数与标准库                                 | `cn_lib_builtin_len`、`cn_lib_math_sqrt`               | `A1` `A2` … |
| `cn_op_`  | 内置扩展库操作（9 个库、405 个，完整表在第七节） | 值：`cn_op_random_int`；语句：`cn_op_stmt_memory_free` | `A1` `A2` … |

**扩展库积木的好用替代**：如果不确定具体类型名，用通用调用积木 `cn_call`，把函数名写成文本：

```xml
<block type="cn_call">
    <mutation rows="1"></mutation>
    <field name="NAME">长度*</field>
    <value name="ARG1">
        <block type="cn_get_var">
            <field name="VAR">列表</field>
        </block>
    </value>
</block>
```

`cn_call` 可以调用任何内置函数（`输出*`、`长度*`、`转文本*`、`区间*`…），比猜类型安全。

---

## 五、可变槽位（点 ＋ 能加的积木）

这 11 个积木的槽数量可变，**必须**写 `<mutation rows="N"></mutation>` 声明用了几个槽，且 `N` 要和实际写的槽数量一致，否则多出来的槽会被丢掉。

```xml
<block type="cn_print">
    <mutation rows="2"></mutation>
    <value name="VALUE1">
        <block type="cn_text">
            <field name="TEXT">姓名：</field>
        </block>
    </value>
    <value name="VALUE2">
        <block type="cn_get_var">
            <field name="VAR">名字</field>
        </block>
    </value>
</block>
```

| 类型                     | 外形 | 槽位                                      | 说明                                                               |
|--------------------------|------|-------------------------------------------|--------------------------------------------------------------------|
| `cn_print`               | 语句 | `VALUE1` … `VALUEN`                       | 向控制台输出内容, 多个值之间用空格隔开; 点 ＋ 可以一次输出多个     |
| `cn_print_raw`（不换行） | 语句 | `VALUE1` … `VALUEN`                       | 输出内容但不换行, 接着上一次输出继续往后写, 适合进度条             |
| `cn_input`               | 值   | `PROMPT1` … `PROMPTN`                     | 读取用户输入, 提示文字可以拼多段, 多段会自动连起来; 点 ＋ 增加一段 |
| `cn_join`（拼接）        | 值   | `PART1` … `PARTN`                         | 把多个值拼成一段文本, 数字会自动转成文本; 点 ＋ 增加一段           |
| `cn_list`                | 值   | `ITEM1` … `ITEMN`                         | 创建列表, 点右侧 ＋ 增加一项, － 减少一项, 空着的项会被忽略        |
| `cn_dict`                | 值   | `KEY1` … `KEYN`，值用 `VALUE1` … `VALUEN` | 创建字典, 点右侧 ＋ 增加一对, － 减少一对, 键空着的那对会被忽略    |
| `cn_call`                | 值   | `NAME`:文本 + `ARG1` … `ARGN`             | 调用内置或自定义函数, 例如 长度*、转文本*、区间*; 点 ＋ 增加参数   |
| `cn_func_call`           | 值   | `NAME`:下拉 + `ARG1` … `ARGN`             | 调用自己定义的函数, 选好函数后会自动铺出对应数量的参数槽           |
| `cn_method_any`          | 值   | `OBJ` + `METHOD`:文本 + `ARG1` … `ARGN`   | 调用对象上的任意方法, 方法名可直接输入, 例如 自身.打招呼（名字）   |
| `cn_def_func`            | 语句 | `NAME`:文本 + `PARAM1` … `PARAMN` + `DO`  | 定义函数, 点 ＋ 加一个形参, 形参积木可以选类型并给默认值           |
| `cn_async_def`           | 语句 | `NAME`:文本 + `PARAM1` … `PARAMN` + `DO`  | 定义异步函数, 形参用积木填, 可增减                                 |

扩展库里有 3 个操作同样是可变槽位：`cn_op_file_join_path`、`cn_op_stmt_auto_keyboard_hotkey`、`cn_op_random_choice`。它们默认只有
`A1`，写多个参数时必须补 `<mutation rows="N">`，最多 8 个。

```xml
<block type="cn_op_file_join_path">
    <mutation rows="3"></mutation>
    <value name="A1">
        <block type="cn_text">
            <field name="TEXT">D:/照片</field>
        </block>
    </value>
    <value name="A2">
        <block type="cn_text">
            <field name="TEXT">2024</field>
        </block>
    </value>
    <value name="A3">
        <block type="cn_text">
            <field name="TEXT">a.jpg</field>
        </block>
    </value>
</block>
```

---

## 六、基础积木速查表

「外形」列：**语句**表示能上下叠、占一行；**值**表示椭圆、只能插进槽里。

| 类型               | 外形 | 字段与槽                                                           | 说明                                                                                  |
|--------------------|------|--------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| `cn_set_var`       | 语句 | VAR:变量名 VALUE:槽                                                | 给变量赋值                                                                            |
| `cn_change_var`    | 语句 | VAR:变量名 OP:下拉(ADD/SUB/MUL/DIV/MOD) VALUE:槽                   | 在原值基础上做加减乘除, 结果存回同一个变量                                            |
| `cn_get_var`       | 值   | VAR:变量名                                                         | 读取变量的值                                                                          |
| `cn_none`          | 值   | —                                                                  | 空值, 对应 CnLang 的 空                                                               |
| `cn_global`        | 语句 | SCOPE:下拉 NAMES:文本                                              | 在函数内声明使用全局变量或外层变量, 多个名字用逗号分隔                                |
| `cn_if`            | 语句 | IF0:槽 DO0:代码块                                                  | 条件成立时执行内部积木                                                                |
| `cn_elif`          | 语句 | COND:槽 DO:代码块                                                  | 紧接在 如果 积木之后, 用于多条件判断                                                  |
| `cn_else`          | 语句 | DO:代码块                                                          | 紧接在 如果 或 另如 积木之后                                                          |
| `cn_if_else`       | 语句 | IF0:槽 DO0:代码块 ELSE:代码块                                      | 条件成立与不成立时分别执行不同的积木                                                  |
| `cn_bool`          | 值   | BOOL:下拉(TRUE/FALSE)                                              | 逻辑真值 真 或 假                                                                     |
| `cn_compare`       | 值   | A:槽 OP:下拉(EQ/NEQ/LT/LTE/GT/GTE/IS/IS_NOT) B:槽                  | 比较两个值的大小、是否相等或是否同一对象; 判断空值请用 是 / 不是                      |
| `cn_logic`         | 值   | A:槽 OP:下拉(AND/OR) B:槽                                          | 逻辑与 且 / 逻辑或 或                                                                 |
| `cn_not`           | 值   | A:槽                                                               | 逻辑取反                                                                              |
| `cn_ternary`       | 值   | COND:槽 THEN:槽 ELSE:槽                                            | 条件表达式, 条件成立取前一个值, 不成立取后一个值, 生成 甲 如果 条件 否则 乙           |
| `cn_in`            | 值   | A:槽 OP:下拉(IN/NOT_IN) B:槽                                       | 判断某个值是否包含在列表、字典或文本中                                                |
| `cn_match`         | 语句 | VALUE:槽 DO:代码块                                                 | 按值的形态逐条匹配, 内部放 分支 积木                                                  |
| `cn_case`          | 语句 | PATTERN:文本 GUARD:槽 DO:代码块                                    | 只能放在 匹配 积木内部, 模式可用 1、_ 或容器写法                                      |
| `cn_while`         | 语句 | COND:槽 DO:代码块                                                  | 条件一直成立时反复执行内部积木                                                        |
| `cn_repeat`        | 语句 | TIMES:槽 LOOPVAR:变量名 DO:代码块                                  | 按指定次数重复执行内部积木                                                            |
| `cn_for_each`      | 语句 | VAR:变量名 ITERABLE:槽 DO:代码块                                   | 逐个取出列表或区间中的元素并执行内部积木                                              |
| `cn_break`         | 语句 | —                                                                  | 立即结束当前循环                                                                      |
| `cn_continue`      | 语句 | —                                                                  | 跳过本次循环剩余的积木                                                                |
| `cn_index`         | 值   | OBJ:槽 INDEX:槽                                                    | 按下标或键取值, 生成 容器【下标】                                                     |
| `cn_slice`         | 值   | OBJ:槽 START:槽 STOP:槽 STEP:槽                                    | 切片, 生成 容器【开始 : 结束 : 步长】, 空着的端点会被省略                             |
| `cn_set_item`      | 语句 | OBJ:槽 INDEX:槽 VALUE:槽                                           | 修改容器中的某一项, 生成 容器【下标】 = 值; 字典把 第几项 换成键名                    |
| `cn_attr`          | 值   | OBJ:槽 ATTR:文本                                                   | 读取对象的属性, 例如 自身.名称                                                        |
| `cn_method`        | 值   | OBJ:槽 METHOD:下拉 A:槽 B:槽                                       | 调用对象方法, 空着的参数会被省略                                                      |
| `cn_list_comp`     | 值   | EXPR:槽 VAR:变量名 ITERABLE:槽 COND:槽                             | 列表推导式, 生成 【表达式 遍历 变量 在 容器 如果 条件】                               |
| `cn_math`          | 值   | A:槽 OP:下拉(ADD/MINUS/MULTIPLY/DIVIDE/FLOORDIV/MODULO/POWER) B:槽 | 加减乘除等算术运算                                                                    |
| `cn_neg`           | 值   | VALUE:槽                                                           | 取相反数, 生成 -值                                                                    |
| `cn_bit`           | 值   | A:槽 OP:下拉(AND/OR/XOR/LSHIFT/RSHIFT) B:槽                        | 二进制位运算, 生成 & ／ ^ << >>, 右移时右侧填位数                                     |
| `cn_number`        | 值   | NUM:数字                                                           | 数字常量                                                                              |
| `cn_text`          | 值   | TEXT:文本                                                          | 字符串常量                                                                            |
| `cn_path`          | 值   | PATH:文本（反斜杠不转义）                                          | 文件或文件夹路径, 反斜杠原样保留, 不需要写成双反斜杠                                  |
| `cn_lambda`        | 值   | PARAMS:文本 BODY:槽                                                | 匿名函数, 生成 匿名 x：表达式                                                         |
| `cn_await`         | 值   | VALUE:槽                                                           | 等待异步任务完成, 只能在异步函数内使用                                                |
| `cn_return`        | 语句 | VALUE:槽                                                           | 结束函数并返回结果                                                                    |
| `cn_yield`         | 语句 | VALUE:槽                                                           | 在生成器函数中逐个产出值                                                              |
| `cn_def_class`     | 语句 | NAME:文本 BASES:文本 DO:代码块                                     | 定义类, 继承留空表示不继承, 多个父类用逗号分隔                                        |
| `cn_set_attr`      | 语句 | OBJ:文本 ATTR:文本 VALUE:槽                                        | 给对象属性赋值, 类中常写作 设 自身.名字 为 名字                                       |
| `cn_decorator`     | 语句 | NAME:文本                                                          | 紧接在被装饰的函数定义之前, 可填 property、staticmethod、classmethod 或自定义装饰函数 |
| `cn_try`           | 语句 | DO:代码块 EXC:下拉 ALIAS:文本 HANDLE:代码块 FINALLY:代码块         | 捕获异常, 简称留空表示不接收异常对象; 生成的代码使用对应的 Python 异常类名            |
| `cn_raise`         | 语句 | EXC:下拉 MSG:槽                                                    | 主动抛出异常, 说明留空则不带提示文本; 生成的代码使用对应的 Python 异常类名            |
| `cn_assert`        | 语句 | COND:槽 MSG:槽                                                     | 条件不成立时中断程序, 说明留空则使用默认提示                                          |
| `cn_with`          | 语句 | EXPR:槽 ALIAS:文本 DO:代码块                                       | 自动释放资源的写法, 例如 使用 打开*（\"a.txt\", \"r\"） 简称 文件                     |
| `cn_import`        | 语句 | MODULE:下拉 ALIAS:文本                                             | 引入整个模块, 简称留空则用模块原名; 生成的代码使用真实模块名                          |
| `cn_from_import`   | 语句 | MODULE:下拉 NAMES:文本                                             | 引入模块中的指定成员, 多个名字用逗号分隔; 生成的代码使用真实模块名                    |
| `cn_import_custom` | 语句 | MODULE:文本 ALIAS:文本                                             | 引入自己写的模块文件, 例如同目录下的 工具.cn；简称留空则用模块原名                    |
| `cn_comment`       | 语句 | TEXT:文本                                                          | 生成一行中文注释                                                                      |
| `cn_pass`          | 语句 | —                                                                  | 什么都不做, 用于占住语句块                                                            |
| `cn_param_def`     | 值   | NAME:文本 TYPE:下拉(PLAIN/BOOL/NUMBER/TEXT/LIST/DICT/NONE)         | 函数形参, 类型不是普通的会带上对应默认值; 带默认值的形参请放在最后                    |
| `cn_param`         | 值   | NAME:下拉                                                          | 读取形参的值, 下拉里是各函数定义过的形参名                                            |
| `cn_expr`          | 语句 | VALUE:槽                                                           | 把有返回值的积木单独执行一遍, 返回值直接丢弃; 标准库的函数积木需要这样落到一行时用它  |

几个下拉的取值：

- `cn_compare` 的 OP：`EQ` `NEQ` `LT` `LTE` `GT` `GTE` `IS` `IS_NOT`
- `cn_bool` 的 BOOL：`TRUE` `FALSE`
- `cn_change_var` 的 OP：`ADD` `SUB` `MUL` `DIV` `MOD`
- `cn_math` 的 OP：`ADD` `MINUS` `MULTIPLY` `DIVIDE` `FLOORDIV` `MODULO` `POWER`
- `cn_try` 的 EXC：`ALL`（所有异常）或中文异常名 `除零错误` `值错误` `类型错误` 等
- `cn_import` 的 MODULE：中文标准库名，如 `数学库`、`时间库`、`随机库`…（不确定就用 `cn_import_custom` 直接写模块名）
- `cn_method` 的 METHOD：中文方法名，如 `追加` `排序` `替换` `分割`（不确定就改用 `cn_method_any`，方法名放文本字段）

---

## 七、扩展库与标准库积木速查表

扩展库积木把操作名固化在类型里，**XML 里不写操作名，只填参数槽**。标准库积木（`cn_lib_`）同样只填参数槽。

| 前缀                     | 外形                                            | 例子                          |
|--------------------------|-------------------------------------------------|-------------------------------|
| `cn_op_<库>_<函数>`      | 值（椭圆），插进 `<value>`                      | `cn_op_random_int`            |
| `cn_op_stmt_<库>_<函数>` | 语句（方块），接在 `<next>` 或 `<statement>` 里 | `cn_op_stmt_file_delete_file` |

四条硬规则：

- **槽位名固定是 `A1` `A2` … `An`**，按表格「槽位」列的顺序对应参数，不是参数名
- **必须从 `A1` 开始连续填**。生成器碰到第一个空槽就停，`A1` 空着只写 `A3`，后面全部被忽略
- 末尾可省的参数可以不写，中间不能跳
- 可变参数积木，例如拼接路径、键盘快捷键、随机元素，默认只有 `A1`，界面点 ＋ 最多加到 `A8`
- 库积木没有 `<field>`，库名和操作名由类型决定，`@库` 指令会按需自动补

```xml
<block type="cn_op_stmt_file_write_file">
    <value name="A1">
        <block type="cn_path">
            <field name="PATH">C:\Users\张三\笔记.txt</field>
        </block>
    </value>
    <value name="A2">
        <block type="cn_text">
            <field name="TEXT">第一行</field>
        </block>
    </value>
    <next>
        <block type="cn_print">
            <mutation rows="1"></mutation>
            <value name="VALUE1">
                <block type="cn_op_file_read_file">
                    <value name="A1">
                        <block type="cn_path">
                            <field name="PATH">C:\Users\张三\笔记.txt</field>
                        </block>
                    </value>
                </block>
            </value>
        </block>
    </next>
</block>
```

窗口与控件也是同样的写法，窗口返回值可以整体存进变量再传给控件：

```xml
<block type="cn_set_var">
    <field name="VAR">窗口</field>
    <value name="VALUE">
        <block type="cn_op_ui_create_window">
            <value name="A1">
                <block type="cn_text">
                    <field name="TEXT">问候</field>
                </block>
            </value>
            <value name="A2">
                <block type="cn_number">
                    <field name="NUM">200</field>
                </block>
            </value>
            <value name="A3">
                <block type="cn_number">
                    <field name="NUM">200</field>
                </block>
            </value>
            <value name="A4">
                <block type="cn_number">
                    <field name="NUM">360</field>
                </block>
            </value>
            <value name="A5">
                <block type="cn_number">
                    <field name="NUM">240</field>
                </block>
            </value>
        </block>
    </value>
    <next>
        <block type="cn_expr">
            <value name="VALUE">
                <block type="cn_op_ui_create_label">
                    <value name="A1">
                        <block type="cn_get_var">
                            <field name="VAR">窗口</field>
                        </block>
                    </value>
                    <value name="A2">
                        <block type="cn_text">
                            <field name="TEXT">你好</field>
                        </block>
                    </value>
                    <value name="A3">
                        <block type="cn_number">
                            <field name="NUM">20</field>
                        </block>
                    </value>
                    <value name="A4">
                        <block type="cn_number">
                            <field name="NUM">20</field>
                        </block>
                    </value>
                    <value name="A5">
                        <block type="cn_number">
                            <field name="NUM">300</field>
                        </block>
                    </value>
                    <value name="A6">
                        <block type="cn_number">
                            <field name="NUM">30</field>
                        </block>
                    </value>
                </block>
            </value>
            <next>
                <block type="cn_op_stmt_ui_run_app">
                    <value name="A1">
                        <block type="cn_get_var">
                            <field name="VAR">窗口</field>
                        </block>
                    </value>
                </block>
            </next>
        </block>
    </next>
</block>
```

**实在想不起类型名时的兜底**：用 `cn_call` 直接调库入口，第一个参数写操作名文本。

```xml
<block type="cn_call">
    <mutation rows="2"></mutation>
    <field name="NAME">文件*</field>
    <value name="ARG1">
        <block type="cn_text">
            <field name="TEXT">读取文件</field>
        </block>
    </value>
    <value name="ARG2">
        <block type="cn_path">
            <field name="PATH">C:\日志.txt</field>
        </block>
    </value>
</block>
```

### 文件库（61）

读写文件与目录, 处理 JSON 与表格, 压缩解压, 路径计算

| 积木类型 | 外形 | 槽位（按顺序） | 说明 |
|---|---|---|---|
| `cn_op_stmt_file_append_file` | 语句 | `A1`:文件名 `A2`:内容 `A3`:编码 | 追加文件内容 |
| `cn_op_stmt_file_delete_file` | 语句 | `A1`:文件名 | 删除文件 |
| `cn_op_stmt_file_write_file` | 语句 | `A1`:文件名 `A2`:内容 `A3`:编码 | 覆盖文件内容 |
| `cn_op_file_read_file` | 值 | `A1`:文件名 `A2`:编码 | 读取文件内容 |
| `cn_op_stmt_file_copy_file` | 语句 | `A1`:源路径 `A2`:目标路径 | 复制文件 |
| `cn_op_stmt_file_move_file` | 语句 | `A1`:源路径 `A2`:目标路径 | 移动文件 |
| `cn_op_stmt_file_rename_file` | 语句 | `A1`:源路径 `A2`:目标路径 | 重命名文件 |
| `cn_op_file_is_file` | 值 | `A1`:文件名 | 检查文件是否存在 |
| `cn_op_file_file_size` | 值 | `A1`:文件名 | 获取文件大小 |
| `cn_op_file_file_name` | 值 | `A1`:文件名 | 获取文件名 |
| `cn_op_file_file_ext` | 值 | `A1`:文件名 | 获取文件扩展名 |
| `cn_op_file_resource_path` | 值 | `A1`:相对路径 | 获取资源文件真实路径, 兼容打包前后 |
| `cn_op_file_read_lines` | 值 | `A1`:文件名 `A2`:编码 | 按行读取文件 |
| `cn_op_stmt_file_create_file` | 语句 | `A1`:文件名 `A2`:内容 `A3`:编码 | 创建文件, 不存在时写入初始内容 |
| `cn_op_stmt_file_append_line` | 语句 | `A1`:文件名 `A2`:行内容 `A3`:编码 | 在文件末尾追加一行 |
| `cn_op_file_read_line` | 值 | `A1`:文件名 `A2`:行号 `A3`:编码 | 读取文件的指定行 |
| `cn_op_file_created_time` | 值 | `A1`:文件名 | 获取文件创建时间 |
| `cn_op_file_dir_size` | 值 | `A1`:路径 | 递归统计目录下所有文件的总字节数 |
| `cn_op_file_disk_free` | 值 | `A1`:路径 | 获取指定路径所在磁盘的剩余空间 |
| `cn_op_file_wait_file_change` | 值 | `A1`:文件名 `A2`:超时秒数 | 等待文件修改时间发生变化 |
| `cn_op_stmt_file_atomic_write` | 语句 | `A1`:文件名 `A2`:内容 `A3`:编码 | 原子写入文件, 先写同目录临时文件再替换 |
| `cn_op_file_batch_rename` | 值 | `A1`:目录 `A2`:原文本 `A3`:新文本 | 批量替换目录下文件名中的文本 |
| `cn_op_file_file_locked` | 值 | `A1`:文件名 | 检查文件是否被其他程序占用 |
| `cn_op_file_join_path` | 值 | `A1`:路径片段 可变参数，点 ＋ 添加 | 拼接路径 |
| `cn_op_file_absolute_path` | 值 | `A1`:文件名 | 获取绝对路径 |
| `cn_op_file_modified_time` | 值 | `A1`:文件名 | 获取文件修改时间 |
| `cn_op_file_format_size` | 值 | `A1`:字节数 | 格式化文件大小 |
| `cn_op_file_zip` | 值 | `A1`:路径 `A2`:输出路径 | 把文件或文件夹压缩成 zip |
| `cn_op_file_unzip` | 值 | `A1`:压缩包路径 `A2`:解压目录 | 解压 zip 到指定目录 |
| `cn_op_stmt_file_create_dir` | 语句 | `A1`:路径 | 创建目录, 支持递归创建 |
| `cn_op_stmt_file_delete_dir` | 语句 | `A1`:路径 | 删除目录, 递归删除 |
| `cn_op_stmt_file_copy_dir` | 语句 | `A1`:源路径 `A2`:目标路径 | 复制目录 |
| `cn_op_stmt_file_move_dir` | 语句 | `A1`:源路径 `A2`:目标路径 | 移动目录 |
| `cn_op_stmt_file_rename_dir` | 语句 | `A1`:源路径 `A2`:目标路径 | 重命名目录 |
| `cn_op_file_list_dir` | 值 | `A1`:路径 | 列出目录下的文件和子目录 |
| `cn_op_file_is_dir` | 值 | `A1`:路径 | 检查目录是否存在 |
| `cn_op_file_current_dir` | 值 | — | 获取当前工作目录 |
| `cn_op_stmt_file_change_dir` | 语句 | `A1`:路径 | 切换当前工作目录 |
| `cn_op_file_list_files` | 值 | `A1`:路径 `A2`:扩展名 | 列出目录下的文件 |
| `cn_op_file_walk_files` | 值 | `A1`:路径 `A2`:扩展名 | 递归列出目录下的所有文件 |
| `cn_op_file_read_json` | 值 | `A1`:文件名 | 读取 JSON 文件 |
| `cn_op_stmt_file_write_json` | 语句 | `A1`:文件名 `A2`:数据 | 写入 JSON 文件 |
| `cn_op_file_read_table` | 值 | `A1`:文件名 | 读取 CSV 表格 |
| `cn_op_stmt_file_write_table` | 语句 | `A1`:文件名 `A2`:数据列表 | 写入 CSV 表格 |
| `cn_op_stmt_file_append_table_row` | 语句 | `A1`:文件名 `A2`:行数据 | 追加一行到 CSV 表格 |
| `cn_op_file_table_column` | 值 | `A1`:数据列表 `A2`:列号 | 取表格的一列 |
| `cn_op_file_table_sort` | 值 | `A1`:数据列表 `A2`:列号 `A3`:倒序 | 按指定列排序表格 |
| `cn_op_file_table_filter` | 值 | `A1`:数据列表 `A2`:列号 `A3`:值 | 筛选表格中某列等于指定值的行 |
| `cn_op_file_average` | 值 | `A1`:数值列表 | 求平均值 |
| `cn_op_file_median` | 值 | `A1`:数值列表 | 求中位数 |
| `cn_op_file_unique` | 值 | `A1`:数值列表 | 去重并保持原顺序 |
| `cn_op_file_count` | 值 | `A1`:数值列表 `A2`:值 | 统计列表长度或某个值出现的次数 |
| `cn_op_file_replace_text` | 值 | `A1`:文件名 `A2`:原文本 `A3`:新文本 | 在文本文件里查找并替换 |
| `cn_op_stmt_file_open_folder` | 语句 | `A1`:路径 | 在资源管理器中打开文件所在目录或指定目录 |
| `cn_op_file_dir_name` | 值 | `A1`:文件名 | 获取文件所在目录 |
| `cn_op_file_file_hash` | 值 | `A1`:文件名 `A2`:哈希算法 | 计算文件哈希值 |
| `cn_op_file_read_bytes` | 值 | `A1`:文件名 | 读取二进制文件 |
| `cn_op_stmt_file_write_bytes` | 语句 | `A1`:文件名 `A2`:数据 | 写入二进制文件 |
| `cn_op_file_temp_file` | 值 | `A1`:文件后缀 | 创建临时文件 |
| `cn_op_file_temp_dir` | 值 | — | 创建临时目录 |
| `cn_op_file_relative_path` | 值 | `A1`:路径 `A2`:起点 | 获取相对路径 |

### 系统库（64）

执行系统命令, 查看进程与系统信息, 管理环境变量, 电源 音量 亮度

| 积木类型 | 外形 | 槽位（按顺序） | 说明 |
|---|---|---|---|
| `cn_op_stmt_system_open_url` | 语句 | `A1`:网址 | 打开网页 |
| `cn_op_stmt_system_open_path` | 语句 | `A1`:路径 | 用系统默认程序打开文件, 文件夹或网址 |
| `cn_op_system_run_command` | 值 | `A1`:命令文本 `A2`:超时秒数 | 运行一条命令并取回输出 |
| `cn_op_stmt_system_shutdown` | 语句 | `A1`:超时秒数 | 定时关机 |
| `cn_op_stmt_system_cancel_shutdown` | 语句 | — | 取消定时关机 |
| `cn_op_stmt_system_restart` | 语句 | `A1`:超时秒数 | 定时重启电脑 |
| `cn_op_stmt_system_sleep` | 语句 | — | 让电脑进入睡眠, 系统开启了休眠时会进入休眠 |
| `cn_op_stmt_system_toggle_desktop` | 语句 | `A1`:启用 | 控制桌面显示或隐藏 |
| `cn_op_stmt_system_toggle_task_manager` | 语句 | `A1`:启用 | 控制任务管理器启用或禁用 |
| `cn_op_stmt_system_notify` | 语句 | `A1`:标题 `A2`:提示文本 `A3`:来源名 `A4`:图标路径 | 弹出系统通知 |
| `cn_op_stmt_system_process_list` | 语句 | — | 获取当前进程列表并打印 |
| `cn_op_stmt_system_kill_process` | 语句 | `A1`:名称 | 杀死指定名称的进程 |
| `cn_op_system_get_volume` | 值 | — | 读取系统主音量 |
| `cn_op_stmt_system_set_volume` | 语句 | `A1`:百分比 | 设置系统主音量 |
| `cn_op_system_get_brightness` | 值 | — | 读取当前屏幕亮度 |
| `cn_op_stmt_system_set_brightness` | 语句 | `A1`:百分比 | 设置屏幕亮度 |
| `cn_op_system_get_env` | 值 | `A1`:变量名 | 读取环境变量 |
| `cn_op_stmt_system_set_env` | 语句 | `A1`:变量名 `A2`:值 | 设置环境变量, 只对当前程序有效, 关掉程序就失效 |
| `cn_op_system_info` | 值 | — | 获取系统资源占用 |
| `cn_op_system_local_ip` | 值 | — | 获取本机在当前网络里的 IP 地址 |
| `cn_op_system_now` | 值 | `A1`:时间戳 | 获取当前时间字符串 |
| `cn_op_system_shell_folder` | 值 | `A1`:目录名 | 获取系统常用目录 |
| `cn_op_system_battery` | 值 | — | 获取电池状态 |
| `cn_op_system_computer_name` | 值 | — | 获取计算机名 |
| `cn_op_system_user_name` | 值 | — | 获取当前登录用户名 |
| `cn_op_system_disks` | 值 | — | 获取磁盘分区信息 |
| `cn_op_system_reg_read` | 值 | `A1`:路径 `A2`:名称 `A3`:默认内容 | 读取注册表的值 |
| `cn_op_stmt_system_reg_write` | 语句 | `A1`:路径 `A2`:名称 `A3`:值 | 写入注册表的值, 自动创建键 |
| `cn_op_stmt_system_reg_delete` | 语句 | `A1`:路径 `A2`:名称 | 删除注册表的值或整个键 |
| `cn_op_system_reg_list` | 值 | `A1`:路径 | 列出注册表项下的子键和值 |
| `cn_op_system_reg_permissions` | 值 | `A1`:路径 | 读取注册表项的访问权限 |
| `cn_op_system_service_list` | 值 | — | 列出系统服务 |
| `cn_op_stmt_system_start_service` | 语句 | `A1`:名称 | 启动系统服务 |
| `cn_op_stmt_system_stop_service` | 语句 | `A1`:名称 | 停止系统服务 |
| `cn_op_system_startup_list` | 值 | — | 列出开机启动项 |
| `cn_op_stmt_system_startup_add` | 语句 | `A1`:名称 `A2`:命令文本 | 添加开机启动项, 写入当前用户 |
| `cn_op_stmt_system_startup_delete` | 语句 | `A1`:名称 | 删除开机启动项, 同时尝试当前用户和所有用户 |
| `cn_op_stmt_system_lock_screen` | 语句 | — | 锁定当前屏幕 |
| `cn_op_stmt_system_logoff` | 语句 | — | 注销当前用户 |
| `cn_op_stmt_system_hibernate` | 语句 | — | 让电脑进入休眠 |
| `cn_op_stmt_system_monitor_off` | 语句 | — | 关闭显示器 |
| `cn_op_system_process_detail` | 值 | `A1`:进程名或PID | 根据进程名或 PID 获取进程详情 |
| `cn_op_stmt_system_kill_pid` | 语句 | `A1`:进程ID | 按 PID 结束进程 |
| `cn_op_system_window_list` | 值 | — | 列出当前可见且有标题的窗口 |
| `cn_op_stmt_system_activate_window` | 语句 | `A1`:标题 | 激活指定标题的窗口, 不区分大小写包含匹配 |
| `cn_op_stmt_system_close_window` | 语句 | `A1`:标题 | 关闭指定标题的窗口 |
| `cn_op_stmt_system_minimize_window` | 语句 | `A1`:标题 | 最小化指定标题的窗口 |
| `cn_op_stmt_system_maximize_window` | 语句 | `A1`:标题 | 最大化指定标题的窗口 |
| `cn_op_system_window_rect` | 值 | `A1`:标题 | 获取窗口的位置与大小 |
| `cn_op_system_ping` | 值 | `A1`:主机 `A2`:超时秒数 | 检测主机是否可以连通 |
| `cn_op_system_port_open` | 值 | `A1`:主机 `A2`:端口 `A3`:超时秒数 | 检测目标端口是否开放 |
| `cn_op_system_network_cards` | 值 | — | 列出网卡与 IP 地址 |
| `cn_op_system_wifi_name` | 值 | — | 获取当前连接的 WiFi 名称 |
| `cn_op_system_proxy_read` | 值 | — | 读取系统代理设置 |
| `cn_op_stmt_system_proxy_set` | 语句 | `A1`:启用 `A2`:服务器 | 启用或关闭系统代理, 并刷新系统设置 |
| `cn_op_system_hardware_info` | 值 | — | 获取 CPU 内存 显卡等硬件信息 |
| `cn_op_system_installed_programs` | 值 | — | 列出已安装的程序, 覆盖 32 位与 64 位视图 |
| `cn_op_system_disk_usage_list` | 值 | — | 获取各磁盘分区的用量 |
| `cn_op_system_task_list` | 值 | — | 列出计划任务 |
| `cn_op_stmt_system_task_create` | 语句 | `A1`:名称 `A2`:命令文本 `A3`:执行时间 | 创建每天定时执行的计划任务 |
| `cn_op_stmt_system_task_delete` | 语句 | `A1`:名称 | 删除计划任务 |
| `cn_op_system_firewall_list` | 值 | — | 列出防火墙规则, 最多 200 条 |
| `cn_op_stmt_system_firewall_add` | 语句 | `A1`:名称 `A2`:端口 `A3`:协议 | 添加允许入站的防火墙规则 |
| `cn_op_stmt_system_firewall_delete` | 语句 | `A1`:名称 | 删除防火墙规则 |

### 网络库（27）

发送 HTTP 请求, 下载上传文件, 搭建本地接口服务

| 积木类型 | 外形 | 槽位（按顺序） | 说明 |
|---|---|---|---|
| `cn_op_network_create_router` | 值 | `A1`:路径 `A2`:处理函数 `A3`:请求方法 | 创建路由 |
| `cn_op_stmt_network_register_router` | 语句 | `A1`:网址 `A2`:处理函数 `A3`:请求方法 | 注册路由到服务器 |
| `cn_op_stmt_network_run_server` | 语句 | `A1`:主机 `A2`:端口 | 启动 HTTP 服务器 |
| `cn_op_stmt_network_stop_server` | 语句 | — | 停止 HTTP 服务器 |
| `cn_op_network_get` | 值 | `A1`:网址 `A2`:请求参数 `A3`:请求头 `A4`:超时秒数 | 发起 GET 请求 |
| `cn_op_network_post` | 值 | `A1`:网址 `A2`:数据 `A3`:请求头 `A4`:超时秒数 | 发起 POST 请求 |
| `cn_op_network_put` | 值 | `A1`:网址 `A2`:数据 `A3`:请求头 `A4`:超时秒数 | 发起 PUT 请求 |
| `cn_op_network_delete` | 值 | `A1`:网址 `A2`:请求头 `A3`:超时秒数 | 发起 DELETE 请求 |
| `cn_op_network_request` | 值 | `A1`:网址 `A2`:请求方法 `A3`:数据 `A4`:请求头 `A5`:超时秒数 | 发起任意方法的 HTTP 请求 |
| `cn_op_stmt_network_download` | 语句 | `A1`:网址 `A2`:保存路径 `A3`:请求头 `A4`:超时秒数 | 下载文件 |
| `cn_op_stmt_network_download_progress` | 语句 | `A1`:网址 `A2`:保存路径 `A3`:请求头 `A4`:超时秒数 | 下载文件并显示进度 |
| `cn_op_network_upload` | 值 | `A1`:网址 `A2`:文件路径 `A3`:字段名 `A4`:请求头 `A5`:超时秒数 | 上传文件 |
| `cn_op_network_encode_url` | 值 | `A1`:文本 | 对文本做 URL 编码 |
| `cn_op_network_decode_url` | 值 | `A1`:文本 | 对文本做 URL 解码 |
| `cn_op_network_post_form` | 值 | `A1`:网址 `A2`:数据 `A3`:请求头 `A4`:超时秒数 | 以表单格式发起 POST 请求 |
| `cn_op_network_response` | 值 | `A1`:网址 `A2`:请求方法 `A3`:数据 `A4`:请求头 `A5`:超时秒数 | 发起请求并返回状态码 响应头与响应体 |
| `cn_op_network_resolve_dns` | 值 | `A1`:主机 | 解析域名对应的 IP 地址 |
| `cn_op_network_tcp_send` | 值 | `A1`:主机 `A2`:端口 `A3`:数据 `A4`:超时秒数 `A5`:编码 | 建立 TCP 连接发送文本并读取一次响应 |
| `cn_op_network_udp_send` | 值 | `A1`:主机 `A2`:端口 `A3`:数据 `A4`:超时秒数 `A5`:编码 | 通过 UDP 发送文本并等待一次响应 |
| `cn_op_network_websocket_request` | 值 | `A1`:网址 `A2`:提示文本 `A3`:超时秒数 | 发起一次 WebSocket 请求, 发送文本并读取一条文本响应 |
| `cn_op_stmt_network_send_email` | 语句 | `A1`:邮件服务器 `A2`:端口 `A3`:用户名 `A4`:密码 `A5`:发件人 `A6`:收件人 `A7`:主题 `A8`:内容 `A9`:使用SSL | 通过 SMTP 发送纯文本邮件 |
| `cn_op_network_create_session` | 值 | — | 创建可复用的 HTTP 会话 |
| `cn_op_network_session_request` | 值 | `A1`:会话 `A2`:请求方法 `A3`:网址 `A4`:数据 `A5`:请求头 `A6`:超时秒数 | 使用会话发起请求 |
| `cn_op_network_session_cookies` | 值 | `A1`:会话 | 读取会话里的 Cookie |
| `cn_op_network_retry_request` | 值 | `A1`:网址 `A2`:请求方法 `A3`:次数 `A4`:间隔秒数 `A5`:数据 `A6`:请求头 `A7`:超时秒数 | 请求失败时按次数重试 |
| `cn_op_network_resume_download` | 值 | `A1`:网址 `A2`:保存路径 `A3`:分块字节数 `A4`:请求头 `A5`:超时秒数 | 断点续传下载文件 |
| `cn_op_network_public_ip` | 值 | — | 查询当前公网 IP |

### 界面库（96）

创建窗口与各种控件, 做桌面图形界面程序

| 积木类型 | 外形 | 槽位（按顺序） | 说明 |
|---|---|---|---|
| `cn_op_ui_create_window` | 值 | `A1`:标题 `A2`:横坐标 `A3`:纵坐标 `A4`:宽度 `A5`:高度 `A6`:图标路径 `A7`:尺寸 `A8`:样式表 | 创建主窗口 |
| `cn_op_stmt_ui_close_window` | 语句 | `A1`:所属窗口 | 关闭窗口 |
| `cn_op_stmt_ui_set_window_title` | 语句 | `A1`:所属窗口 `A2`:标题 | 修改窗口标题 |
| `cn_op_ui_create_menubar` | 值 | `A1`:所属窗口 | 创建菜单栏 |
| `cn_op_stmt_ui_add_menu_item` | 语句 | `A1`:菜单栏 `A2`:菜单名 `A3`:菜单项名 `A4`:函数 | 在菜单栏上添加菜单项, 同名菜单会复用 |
| `cn_op_ui_create_container` | 值 | `A1`:所属窗口 `A2`:横坐标 `A3`:纵坐标 `A4`:宽度 `A5`:高度 `A6`:样式表 | 创建容器 |
| `cn_op_ui_create_groupbox` | 值 | `A1`:所属窗口 `A2`:标题 `A3`:横坐标 `A4`:纵坐标 `A5`:宽度 `A6`:高度 `A7`:样式表 | 创建分组框 |
| `cn_op_ui_create_label` | 值 | `A1`:所属窗口 `A2`:标题 `A3`:横坐标 `A4`:纵坐标 `A5`:宽度 `A6`:高度 `A7`:字号 `A8`:样式表 | 创建标签 |
| `cn_op_ui_create_input` | 值 | `A1`:所属窗口 `A2`:占位提示 `A3`:横坐标 `A4`:纵坐标 `A5`:宽度 `A6`:高度 `A7`:字号 `A8`:样式表 | 创建单行输入框 |
| `cn_op_ui_create_textbox` | 值 | `A1`:所属窗口 `A2`:横坐标 `A3`:纵坐标 `A4`:宽度 `A5`:高度 `A6`:字号 `A7`:样式表 | 创建多行文本框 |
| `cn_op_ui_create_combobox` | 值 | `A1`:所属窗口 `A2`:选项列表 `A3`:横坐标 `A4`:纵坐标 `A5`:宽度 `A6`:高度 `A7`:字号 `A8`:样式表 | 创建下拉框 |
| `cn_op_ui_create_button` | 值 | `A1`:所属窗口 `A2`:标题 `A3`:横坐标 `A4`:纵坐标 `A5`:宽度 `A6`:高度 `A7`:点击函数 `A8`:字号 `A9`:样式表 | 创建按钮 |
| `cn_op_ui_create_checkbox` | 值 | `A1`:所属窗口 `A2`:标题 `A3`:横坐标 `A4`:纵坐标 `A5`:宽度 `A6`:高度 `A7`:选中状态 `A8`:字号 `A9`:样式表 | 创建复选框 |
| `cn_op_ui_create_radiobutton` | 值 | `A1`:所属窗口 `A2`:标题 `A3`:横坐标 `A4`:纵坐标 `A5`:宽度 `A6`:高度 `A7`:选中状态 `A8`:字号 `A9`:样式表 | 创建单选框 |
| `cn_op_ui_create_progressbar` | 值 | `A1`:所属窗口 `A2`:横坐标 `A3`:纵坐标 `A4`:宽度 `A5`:高度 `A6`:值 `A7`:样式表 | 创建进度条 |
| `cn_op_ui_create_slider` | 值 | `A1`:所属窗口 `A2`:横坐标 `A3`:纵坐标 `A4`:宽度 `A5`:高度 `A6`:最小值 `A7`:最大值 `A8`:值 `A9`:样式表 | 创建滑块 |
| `cn_op_ui_create_spinbox` | 值 | `A1`:所属窗口 `A2`:横坐标 `A3`:纵坐标 `A4`:宽度 `A5`:高度 `A6`:最小值 `A7`:最大值 `A8`:值 `A9`:字号 `A10`:样式表 | 创建数字输入框 |
| `cn_op_ui_create_table` | 值 | `A1`:所属窗口 `A2`:表头列表 `A3`:数据列表 `A4`:横坐标 `A5`:纵坐标 `A6`:宽度 `A7`:高度 `A8`:样式表 | 创建表格 |
| `cn_op_ui_create_listbox` | 值 | `A1`:所属窗口 `A2`:选项列表 `A3`:横坐标 `A4`:纵坐标 `A5`:宽度 `A6`:高度 `A7`:字号 `A8`:样式表 | 创建列表组件 |
| `cn_op_ui_create_imagebox` | 值 | `A1`:所属窗口 `A2`:图片路径 `A3`:横坐标 `A4`:纵坐标 `A5`:宽度 `A6`:高度 `A7`:样式表 | 创建图片显示框 |
| `cn_op_ui_ask_text` | 值 | `A1`:标题 `A2`:提示文字 `A3`:默认内容 | 弹出输入对话框, 让用户填一行文字 |
| `cn_op_stmt_ui_show_alert` | 语句 | `A1`:标题 `A2`:提示文本 `A3`:按钮文本 `A4`:图标路径 | 创建信息弹窗 |
| `cn_op_ui_show_confirm` | 值 | `A1`:标题 `A2`:提示文本 `A3`:确定按钮 `A4`:取消按钮 `A5`:图标路径 | 创建确认弹窗 |
| `cn_op_stmt_ui_show_warning` | 语句 | `A1`:标题 `A2`:提示文本 `A3`:按钮文本 `A4`:图标路径 | 创建警告弹窗 |
| `cn_op_stmt_ui_show_error` | 语句 | `A1`:标题 `A2`:提示文本 `A3`:按钮文本 `A4`:图标路径 | 创建错误弹窗 |
| `cn_op_ui_select_file` | 值 | `A1`:标题 `A2`:文件类型 | 打开选择文件对话框 |
| `cn_op_ui_select_dir` | 值 | `A1`:标题 | 打开选择目录对话框 |
| `cn_op_ui_get_value` | 值 | `A1`:输入框 | 获取输入框, 下拉框, 数字框, 滑块或文本框的内容 |
| `cn_op_stmt_ui_set_value` | 语句 | `A1`:输入框 `A2`:文本 | 设置输入框或标签的内容 |
| `cn_op_stmt_ui_set_password_mode` | 语句 | `A1`:输入框 `A2`:启用状态 | 设置输入框是否隐藏输入内容 |
| `cn_op_ui_get_textbox` | 值 | `A1`:文本框 | 获取多行文本框的内容 |
| `cn_op_stmt_ui_set_textbox` | 语句 | `A1`:文本框 `A2`:文本 | 设置多行文本框的内容 |
| `cn_op_stmt_ui_set_progress` | 语句 | `A1`:进度条 `A2`:值 | 设置进度条的值 |
| `cn_op_ui_is_checked` | 值 | `A1`:复选框 | 获取复选框或单选框的选中状态 |
| `cn_op_stmt_ui_set_checked` | 语句 | `A1`:复选框 `A2`:选中状态 | 设置复选框或单选框的选中状态 |
| `cn_op_stmt_ui_set_enabled` | 语句 | `A1`:组件 `A2`:启用状态 | 设置组件的启用或禁用状态 |
| `cn_op_stmt_ui_set_visible` | 语句 | `A1`:组件 `A2`:显示状态 | 设置组件的显示或隐藏状态 |
| `cn_op_stmt_ui_set_table_data` | 语句 | `A1`:表格 `A2`:数据列表 | 更新表格的全部数据 |
| `cn_op_ui_get_table_data` | 值 | `A1`:表格 | 读取表格的全部数据 |
| `cn_op_ui_get_selected` | 值 | `A1`:列表组件 | 获取列表当前选中的项 |
| `cn_op_stmt_ui_set_text` | 语句 | `A1`:组件 `A2`:文本 | 设置组件的文字 |
| `cn_op_stmt_ui_set_position` | 语句 | `A1`:组件 `A2`:横坐标 `A3`:纵坐标 | 设置组件位置 |
| `cn_op_stmt_ui_set_size` | 语句 | `A1`:组件 `A2`:宽度 `A3`:高度 | 设置组件大小 |
| `cn_op_stmt_ui_set_window_size` | 语句 | `A1`:所属窗口 `A2`:宽度 `A3`:高度 | 设置窗口大小 |
| `cn_op_stmt_ui_center_window` | 语句 | `A1`:所属窗口 | 把窗口移到屏幕中央 |
| `cn_op_stmt_ui_set_fullscreen` | 语句 | `A1`:所属窗口 `A2`:全屏 | 设置窗口全屏或还原 |
| `cn_op_stmt_ui_set_always_on_top` | 语句 | `A1`:所属窗口 `A2`:置顶 | 设置窗口是否置顶 |
| `cn_op_stmt_ui_set_tooltip` | 语句 | `A1`:组件 `A2`:文本 | 设置组件提示文字 |
| `cn_op_stmt_ui_set_style` | 语句 | `A1`:组件 `A2`:样式表 | 设置组件样式表 |
| `cn_op_stmt_ui_set_font` | 语句 | `A1`:组件 `A2`:字体名 `A3`:尺寸 | 设置组件字体 |
| `cn_op_stmt_ui_set_color` | 语句 | `A1`:组件 `A2`:颜色 | 设置组件文字颜色 |
| `cn_op_stmt_ui_set_status` | 语句 | `A1`:所属窗口 `A2`:文本 | 设置窗口状态栏文字 |
| `cn_op_ui_get_position` | 值 | `A1`:组件 | 获取组件位置 |
| `cn_op_ui_get_size` | 值 | `A1`:组件 | 获取组件大小 |
| `cn_op_ui_table_add_row` | 值 | `A1`:表格 `A2`:行数据 | 给表格添加一行 |
| `cn_op_stmt_ui_table_delete_row` | 语句 | `A1`:表格 `A2`:位置 | 删除表格的一行 |
| `cn_op_ui_table_cell` | 值 | `A1`:表格 `A2`:行号 `A3`:列号 | 读取表格单元格 |
| `cn_op_stmt_ui_table_set_cell` | 语句 | `A1`:表格 `A2`:行号 `A3`:列号 `A4`:值 | 设置表格单元格 |
| `cn_op_ui_table_current_row` | 值 | `A1`:表格 | 获取表格当前选中行 |
| `cn_op_stmt_ui_list_add` | 语句 | `A1`:列表组件 `A2`:列表项 | 给列表添加一项 |
| `cn_op_stmt_ui_list_remove` | 语句 | `A1`:列表组件 `A2`:位置 | 删除列表的一项 |
| `cn_op_stmt_ui_list_clear` | 语句 | `A1`:列表组件 | 清空列表 |
| `cn_op_ui_list_count` | 值 | `A1`:列表组件 | 获取列表项数 |
| `cn_op_stmt_ui_set_image` | 语句 | `A1`:图片框 `A2`:图片路径 | 更换图片框里的图片 |
| `cn_op_stmt_ui_set_column_width` | 语句 | `A1`:表格 `A2`:列号 `A3`:宽度 | 设置表格列宽 |
| `cn_op_stmt_ui_set_table_sorting` | 语句 | `A1`:表格 `A2`:启用 | 设置表格是否允许点击表头排序 |
| `cn_op_ui_save_file` | 值 | `A1`:标题 `A2`:默认文件名 `A3`:文件类型 | 打开保存文件对话框 |
| `cn_op_ui_pick_color` | 值 | `A1`:标题 `A2`:默认内容 | 打开颜色选择对话框 |
| `cn_op_ui_create_tray` | 值 | `A1`:图标路径 `A2`:提示文字 | 创建系统托盘图标并显示 |
| `cn_op_stmt_ui_tray_message` | 语句 | `A1`:托盘 `A2`:标题 `A3`:提示文本 `A4`:超时秒数 | 弹出托盘消息 |
| `cn_op_ui_show_context_menu` | 值 | `A1`:组件 `A2`:选项列表 | 在控件上弹出右键菜单 |
| `cn_op_ui_create_tabs` | 值 | `A1`:所属窗口 | 在窗口中央创建标签页控件 |
| `cn_op_stmt_ui_add_tab` | 语句 | `A1`:标签页 `A2`:标题 `A3`:组件 | 给标签页控件添加一页 |
| `cn_op_stmt_ui_remove_tab` | 语句 | `A1`:标签页 `A2`:位置 | 移除标签页控件的一页 |
| `cn_op_ui_create_tree` | 值 | `A1`:父容器 | 创建树形控件 |
| `cn_op_stmt_ui_add_tree_node` | 语句 | `A1`:树控件 `A2`:文本 `A3`:父节点文本 | 给树形控件添加节点 |
| `cn_op_ui_tree_selected` | 值 | `A1`:树控件 | 获取树形控件当前选中的节点 |
| `cn_op_ui_create_date` | 值 | `A1`:父容器 | 创建日期选择控件 |
| `cn_op_stmt_ui_set_date` | 语句 | `A1`:日期或时间控件 `A2`:文本 | 设置日期选择控件的日期 |
| `cn_op_ui_get_date` | 值 | `A1`:日期或时间控件 | 读取日期选择控件的日期 |
| `cn_op_ui_create_time` | 值 | `A1`:父容器 | 创建时间选择控件 |
| `cn_op_stmt_ui_set_time` | 语句 | `A1`:日期或时间控件 `A2`:文本 | 设置时间选择控件的时间 |
| `cn_op_ui_get_time` | 值 | `A1`:日期或时间控件 | 读取时间选择控件的时间 |
| `cn_op_ui_create_canvas` | 值 | `A1`:父容器 `A2`:宽度 `A3`:高度 `A4`:背景色 | 创建画布 |
| `cn_op_stmt_ui_canvas_line` | 语句 | `A1`:画布控件 `A2`:起点横坐标 `A3`:起点纵坐标 `A4`:终点横坐标 `A5`:终点纵坐标 `A6`:颜色 `A7`:宽度 | 在画布上画直线 |
| `cn_op_stmt_ui_canvas_rect` | 语句 | `A1`:画布控件 `A2`:横坐标 `A3`:纵坐标 `A4`:宽度 `A5`:高度 `A6`:颜色 `A7`:是否填充 | 在画布上画矩形 |
| `cn_op_stmt_ui_canvas_circle` | 语句 | `A1`:画布控件 `A2`:横坐标 `A3`:纵坐标 `A4`:半径 `A5`:颜色 `A6`:是否填充 | 在画布上画圆 |
| `cn_op_stmt_ui_canvas_text` | 语句 | `A1`:画布控件 `A2`:横坐标 `A3`:纵坐标 `A4`:文本 `A5`:颜色 `A6`:尺寸 | 在画布上写字 |
| `cn_op_stmt_ui_canvas_clear` | 语句 | `A1`:画布控件 | 用背景色清空画布 |
| `cn_op_ui_canvas_save` | 值 | `A1`:画布控件 `A2`:文件名 | 把画布保存成图片 |
| `cn_op_stmt_ui_set_window_icon` | 语句 | `A1`:所属窗口 `A2`:图标路径 | 设置窗口图标 |
| `cn_op_stmt_ui_set_window_opacity` | 语句 | `A1`:所属窗口 `A2`:透明度 | 设置窗口透明度 |
| `cn_op_stmt_ui_run_app` | 语句 | `A1`:窗口 | 启动程序, 显示窗口 |
| `cn_op_ui_start_gui_timer` | 值 | `A1`:毫秒数 `A2`:函数 `A3`:重复次数 | 创建界面定时器 |
| `cn_op_stmt_ui_stop_gui_timer` | 语句 | `A1`:定时器 | 停止界面定时器 |
| `cn_op_stmt_ui_set_layout` | 语句 | `A1`:容器或窗口 `A2`:排列方向 `A3`:边距 `A4`:间距 | 给容器或窗口设置布局 |

### 自动化库（29）

模拟鼠标键盘操作, 截图找图, 读写剪贴板

| 积木类型 | 外形 | 槽位（按顺序） | 说明 |
|---|---|---|---|
| `cn_op_stmt_auto_mouse_click` | 语句 | `A1`:点击次数 `A2`:间隔秒数 `A3`:横坐标 `A4`:纵坐标 `A5`:鼠标按键 | 鼠标单击操作 |
| `cn_op_stmt_auto_mouse_move` | 语句 | `A1`:横坐标 `A2`:纵坐标 `A3`:移动方式 | 鼠标移动操作 |
| `cn_op_stmt_auto_mouse_scroll` | 语句 | `A1`:点击次数 | 鼠标滚轮滚动操作 |
| `cn_op_stmt_auto_mouse_press` | 语句 | `A1`:动作 `A2`:鼠标按键 | 鼠标按下/松开操作 |
| `cn_op_stmt_auto_mouse_drag` | 语句 | `A1`:横坐标 `A2`:纵坐标 `A3`:持续秒数 `A4`:鼠标按键 | 鼠标拖拽操作 |
| `cn_op_auto_mouse_position` | 值 | — | 获取当前鼠标位置 |
| `cn_op_stmt_auto_keyboard_hotkey` | 语句 | `A1`:按键 可变参数，点 ＋ 添加 | 键盘快捷键操作 |
| `cn_op_stmt_auto_keyboard_write` | 语句 | `A1`:文本 `A2`:位置 `A3`:间隔秒数 | 键盘输入操作 |
| `cn_op_stmt_auto_keyboard_type` | 语句 | `A1`:文本 `A2`:间隔秒数 | 模拟键盘逐字输入 |
| `cn_op_stmt_auto_keyboard_press` | 语句 | `A1`:按键 `A2`:按压次数 `A3`:间隔秒数 | 按下指定按键 |
| `cn_op_stmt_auto_screenshot` | 语句 | `A1`:文件名 `A2`:区域 | 屏幕截图 |
| `cn_op_auto_screen_size` | 值 | — | 获取屏幕宽高 |
| `cn_op_auto_locate_image` | 值 | `A1`:图片路径 `A2`:置信度 | 在屏幕上查找图片位置 |
| `cn_op_stmt_auto_click_image` | 语句 | `A1`:图片路径 `A2`:点击次数 `A3`:置信度 | 查找并点击图片 |
| `cn_op_auto_wait_image` | 值 | `A1`:图片路径 `A2`:超时秒数 `A3`:间隔秒数 `A4`:置信度 | 等待图片出现在屏幕上 |
| `cn_op_auto_pixel_color` | 值 | `A1`:横坐标 `A2`:纵坐标 | 读取屏幕上某一点的颜色 |
| `cn_op_auto_pixel_matches` | 值 | `A1`:横坐标 `A2`:纵坐标 `A3`:颜色 `A4`:容差 | 判断某一点的颜色是否与目标颜色接近 |
| `cn_op_auto_find_color` | 值 | `A1`:横坐标 `A2`:纵坐标 `A3`:宽度 `A4`:高度 `A5`:颜色 `A6`:容差 | 在屏幕区域内查找颜色 |
| `cn_op_auto_wait_color` | 值 | `A1`:横坐标 `A2`:纵坐标 `A3`:宽度 `A4`:高度 `A5`:颜色 `A6`:容差 `A7`:超时秒数 `A8`:间隔秒数 | 等待屏幕区域里出现指定颜色 |
| `cn_op_stmt_auto_key_down` | 语句 | `A1`:按键 | 按住指定按键不放 |
| `cn_op_stmt_auto_key_up` | 语句 | `A1`:按键 | 松开指定按键 |
| `cn_op_stmt_auto_wait` | 语句 | `A1`:秒数 | 等待一段时间 |
| `cn_op_auto_get_clipboard` | 值 | — | 读取剪贴板里的文本 |
| `cn_op_stmt_auto_set_clipboard` | 语句 | `A1`:文本 | 把文本写入剪贴板 |
| `cn_op_auto_ocr` | 值 | `A1`:来源名 `A2`:语言 | 识别图片中的文字, 使用 Windows 自带 OCR |
| `cn_op_auto_window_screenshot` | 值 | `A1`:标题 `A2`:文件名 | 截取指定窗口的画面并保存 |
| `cn_op_auto_wait_hotkey` | 值 | `A1`:按键 `A2`:超时秒数 | 等待组合热键被按下 |
| `cn_op_auto_monitor_list` | 值 | — | 列出所有显示器的位置与尺寸 |
| `cn_op_stmt_auto_mouse_trail` | 语句 | `A1`:横坐标 `A2`:纵坐标 `A3`:持续秒数 | 按平滑轨迹把鼠标移动到目标位置 |

### 并发库（33）

创建线程 锁 队列 定时器, 让任务并行或延后执行

| 积木类型 | 外形 | 槽位（按顺序） | 说明 |
|---|---|---|---|
| `cn_op_concurrent_run_thread` | 值 | `A1`:函数 `A2`:参数 | 创建并启动单个线程 |
| `cn_op_concurrent_run_threads` | 值 | `A1`:函数列表 `A2`:参数列表 | 运行多个线程 |
| `cn_op_concurrent_run_thread_result` | 值 | `A1`:函数 `A2`:参数 | 运行线程并获取返回值 |
| `cn_op_stmt_concurrent_sleep_thread` | 语句 | `A1`:秒数 | 线程休眠 |
| `cn_op_concurrent_start_timer` | 值 | `A1`:间隔秒数 `A2`:函数 `A3`:参数 `A4`:重复次数 | 创建定时器 |
| `cn_op_concurrent_start_repeat_timer` | 值 | `A1`:间隔秒数 `A2`:函数 `A3`:参数 `A4`:重复次数 | 创建重复定时器 |
| `cn_op_stmt_concurrent_stop_timer` | 语句 | `A1`:定时器 | 取消定时器 |
| `cn_op_stmt_concurrent_run_async` | 语句 | `A1`:函数列表 | 运行多个异步函数 |
| `cn_op_concurrent_run_async_result` | 值 | `A1`:函数列表 | 运行异步函数并获取返回值 |
| `cn_op_stmt_concurrent_sleep_async` | 语句 | `A1`:秒数 | 异步休眠 |
| `cn_op_concurrent_create_lock` | 值 | — | 创建线程锁, 多个线程修改同一个变量时用它避免冲突 |
| `cn_op_concurrent_lock_acquire` | 值 | `A1`:锁 `A2`:超时秒数 | 加锁, 锁被别人占着时会在这里等待 |
| `cn_op_stmt_concurrent_lock_release` | 语句 | `A1`:锁 | 解锁, 交还给其他线程 |
| `cn_op_concurrent_join_thread` | 值 | `A1`:线程 `A2`:超时秒数 | 等待线程结束 |
| `cn_op_concurrent_thread_alive` | 值 | `A1`:线程 | 判断线程是否还在运行 |
| `cn_op_concurrent_create_queue` | 值 | `A1`:队列上限 | 创建线程队列 |
| `cn_op_stmt_concurrent_queue_put` | 语句 | `A1`:队列 `A2`:列表项 | 把数据放进队列 |
| `cn_op_concurrent_queue_get` | 值 | `A1`:队列 `A2`:超时秒数 | 从队列取出数据, 队列为空时会等待 |
| `cn_op_concurrent_queue_size` | 值 | `A1`:队列 | 获取队列里的数据数量 |
| `cn_op_concurrent_create_event` | 值 | — | 创建线程事件 |
| `cn_op_concurrent_wait_event` | 值 | `A1`:事件 `A2`:超时秒数 | 等待事件被触发 |
| `cn_op_stmt_concurrent_set_event` | 语句 | `A1`:事件 | 触发事件, 唤醒所有等待它的线程 |
| `cn_op_concurrent_create_thread_pool` | 值 | `A1`:最大并发数 | 创建线程池, 适合一次提交多个小任务 |
| `cn_op_concurrent_submit_thread_task` | 值 | `A1`:线程池或进程池 `A2`:函数 `A3`:参数 | 提交一个任务到线程池 |
| `cn_op_concurrent_wait_thread_task` | 值 | `A1`:任务对象 `A2`:超时秒数 | 等待线程池任务结束并取回结果 |
| `cn_op_concurrent_cancel_thread_task` | 值 | `A1`:任务对象 | 取消还没开始执行的线程池任务 |
| `cn_op_stmt_concurrent_shutdown_thread_pool` | 语句 | `A1`:线程池或进程池 `A2`:等待结束 | 关闭线程池, 关闭后不能再提交任务 |
| `cn_op_concurrent_create_semaphore` | 值 | `A1`:值 | 创建信号量, 用来限制同时访问某个资源的线程数量 |
| `cn_op_concurrent_semaphore_acquire` | 值 | `A1`:信号量 `A2`:超时秒数 | 获取一个信号量许可, 没有许可时会等待 |
| `cn_op_stmt_concurrent_semaphore_release` | 语句 | `A1`:信号量 | 释放一个信号量许可 |
| `cn_op_concurrent_create_condition` | 值 | — | 创建条件变量, 用来让线程等待某个条件成立 |
| `cn_op_concurrent_condition_wait` | 值 | `A1`:条件变量 `A2`:超时秒数 | 等待条件成立, 等待前要先用加锁锁住条件变量 |
| `cn_op_stmt_concurrent_condition_notify` | 语句 | `A1`:条件变量 `A2`:全部通知 | 通知等待中的线程 |

### 随机库（20）

生成随机数, 抽样, 验证码, 密码, 随机日期

| 积木类型 | 外形 | 槽位（按顺序） | 说明 |
|---|---|---|---|
| `cn_op_random_int` | 值 | `A1`:最小值 `A2`:最大值 | 生成随机整数 |
| `cn_op_random_float` | 值 | `A1`:最小值 `A2`:最大值 | 生成随机浮点数 |
| `cn_op_random_choice` | 值 | `A1`:元素 可变参数，点 ＋ 添加 | 从多个元素中随机选择一个 |
| `cn_op_random_choice_list` | 值 | `A1`:列表 | 从列表中随机选择一个元素 |
| `cn_op_random_shuffle` | 值 | `A1`:列表 | 随机打乱列表, 返回新列表, 不修改原列表 |
| `cn_op_random_sample` | 值 | `A1`:列表 `A2`:抽样个数 | 从列表中随机抽样, 不放回 |
| `cn_op_random_choices` | 值 | `A1`:列表 `A2`:抽样个数 `A3`:权重列表 | 从列表中随机抽样, 有放回 |
| `cn_op_stmt_random_seed` | 语句 | `A1`:种子 | 设置随机数种子 |
| `cn_op_random_bool` | 值 | — | 生成随机布尔值 |
| `cn_op_random_captcha` | 值 | `A1`:位数 `A2`:字符类型 | 生成随机验证码 |
| `cn_op_random_weighted` | 值 | `A1`:列表 `A2`:权重列表 | 按权重随机选择 |
| `cn_op_random_color` | 值 | — | 生成随机颜色 |
| `cn_op_random_uuid` | 值 | — | 生成随机唯一标识, 适合当文件名或编号 |
| `cn_op_random_password` | 值 | `A1`:位数 `A2`:含符号 | 生成随机强密码 |
| `cn_op_random_date` | 值 | `A1`:起点 `A2`:终点 | 生成随机日期 |
| `cn_op_random_normal` | 值 | `A1`:平均值 `A2`:标准差 | 生成正态分布的随机小数 |
| `cn_op_random_string` | 值 | `A1`:位数 `A2`:字符集 | 生成随机字符串 |
| `cn_op_random_ip` | 值 | — | 生成随机 IP 地址 |
| `cn_op_random_mac` | 值 | — | 生成随机 MAC 地址, 首字节保证是单播地址 |
| `cn_op_random_interval` | 值 | `A1`:最小秒数 `A2`:最大秒数 | 生成随机时间间隔 |

### 内存库（30）

读取和修改其他进程的内存, 适合调试与内存分析

| 积木类型 | 外形 | 槽位（按顺序） | 说明 |
|---|---|---|---|
| `cn_op_memory_attach` | 值 | `A1`:进程名 | 打开一个正在运行的进程 |
| `cn_op_stmt_memory_close` | 语句 | `A1`:进程 | 关闭进程句柄, 读写结束后调用 |
| `cn_op_memory_pid` | 值 | `A1`:进程 | 获取进程编号 |
| `cn_op_memory_is_64` | 值 | `A1`:进程 | 判断目标进程是不是 64 位 |
| `cn_op_memory_base` | 值 | `A1`:进程 `A2`:模块名 | 获取模块加载到内存后的起始地址 |
| `cn_op_memory_modules` | 值 | `A1`:进程 | 列出进程加载的所有模块 |
| `cn_op_memory_read_int` | 值 | `A1`:进程 `A2`:内存地址 | 读取 4 字节整数 |
| `cn_op_memory_read_float` | 值 | `A1`:进程 `A2`:内存地址 | 读取 4 字节小数 |
| `cn_op_memory_read_long` | 值 | `A1`:进程 `A2`:内存地址 | 读取 8 字节长整数 |
| `cn_op_memory_read_double` | 值 | `A1`:进程 `A2`:内存地址 | 读取 8 字节双精度小数 |
| `cn_op_memory_read_bytes` | 值 | `A1`:进程 `A2`:内存地址 `A3`:字节数 | 读取一段原始字节 |
| `cn_op_memory_read_str` | 值 | `A1`:进程 `A2`:内存地址 `A3`:最大字节数 | 从指定地址读取一段文本 |
| `cn_op_memory_read_pointer` | 值 | `A1`:进程 `A2`:内存地址 | 读取某个地址里存着的指针值 |
| `cn_op_memory_offsets` | 值 | `A1`:进程 `A2`:内存地址 `A3`:偏移列表 | 按多级偏移一层层找到最终地址 |
| `cn_op_memory_module_size` | 值 | `A1`:进程 `A2`:模块名 | 获取模块占用大小 |
| `cn_op_memory_scan` | 值 | `A1`:进程 `A2`:值 `A3`:数据类型 `A4`:模块名 `A5`:最多返回 | 在内存里搜索指定的值, 返回命中的地址列表 |
| `cn_op_memory_filter` | 值 | `A1`:进程 `A2`:地址列表 `A3`:值 `A4`:数据类型 | 从一批地址里筛出当前值仍然等于给定值的那些 |
| `cn_op_memory_regions` | 值 | `A1`:进程 | 枚举进程的全部内存区域 |
| `cn_op_memory_scan_pattern` | 值 | `A1`:进程 `A2`:特征码 `A3`:模块名 | 按特征码在内存里搜索 |
| `cn_op_memory_threads` | 值 | `A1`:进程 | 列出进程里的全部线程 |
| `cn_op_memory_export` | 值 | `A1`:进程 `A2`:模块名 `A3`:函数 | 解析模块导出表, 取导出函数的地址 |
| `cn_op_memory_protect` | 值 | `A1`:进程 `A2`:内存地址 `A3`:字节数 `A4`:保护属性 | 修改指定内存的保护属性 |
| `cn_op_stmt_memory_write_int` | 语句 | `A1`:进程 `A2`:内存地址 `A3`:值 | 把整数写入指定地址, 只读页会自动解除保护 |
| `cn_op_stmt_memory_write_float` | 语句 | `A1`:进程 `A2`:内存地址 `A3`:值 | 把小数写入指定地址, 只读页会自动解除保护 |
| `cn_op_stmt_memory_write_long` | 语句 | `A1`:进程 `A2`:内存地址 `A3`:值 | 把 8 字节长整数写入指定地址 |
| `cn_op_stmt_memory_write_double` | 语句 | `A1`:进程 `A2`:内存地址 `A3`:值 | 把 8 字节双精度小数写入指定地址 |
| `cn_op_stmt_memory_write_bytes` | 语句 | `A1`:进程 `A2`:内存地址 `A3`:数据 | 把一段原始字节写入指定地址 |
| `cn_op_stmt_memory_write_str` | 语句 | `A1`:进程 `A2`:内存地址 `A3`:文本 | 把文本写入指定地址, 以 0 结尾, 只读页会自动解除保护 |
| `cn_op_memory_alloc` | 值 | `A1`:进程 `A2`:字节数 | 在目标进程里申请一块内存 |
| `cn_op_stmt_memory_free` | 语句 | `A1`:进程 `A2`:内存地址 | 释放之前申请的内存 |

### 图像库（45）

读取 保存 缩放 裁剪图片, 调色滤镜, 像素与绘制操作

| 积木类型 | 外形 | 槽位（按顺序） | 说明 |
|---|---|---|---|
| `cn_op_image_open` | 值 | `A1`:文件名 | 打开图片 |
| `cn_op_stmt_image_save` | 语句 | `A1`:图片 `A2`:文件名 `A3`:质量 | 保存图片 |
| `cn_op_image_new` | 值 | `A1`:宽度 `A2`:高度 `A3`:颜色 | 新建一块纯色画布 |
| `cn_op_image_copy` | 值 | `A1`:图片 | 复制一份图片, 后续修改不会影响原图 |
| `cn_op_image_width` | 值 | `A1`:图片 | 获取图片宽度 |
| `cn_op_image_height` | 值 | `A1`:图片 | 获取图片高度 |
| `cn_op_image_size` | 值 | `A1`:图片 | 获取图片尺寸 |
| `cn_op_image_format` | 值 | `A1`:图片 | 获取图片格式 |
| `cn_op_image_mode` | 值 | `A1`:图片 | 获取图片颜色模式 |
| `cn_op_image_info` | 值 | `A1`:文件名 | 读取图片基本信息 |
| `cn_op_image_grayscale` | 值 | `A1`:图片 | 转成灰度图 |
| `cn_op_image_convert` | 值 | `A1`:图片 `A2`:模式 | 转换颜色模式 |
| `cn_op_image_resize` | 值 | `A1`:图片 `A2`:宽度 `A3`:高度 | 缩放到指定宽高 |
| `cn_op_image_scale` | 值 | `A1`:图片 `A2`:宽度 | 按宽度等比例缩放 |
| `cn_op_image_crop` | 值 | `A1`:图片 `A2`:左边界 `A3`:上边界 `A4`:右边界 `A5`:下边界 | 裁剪出一块矩形区域 |
| `cn_op_image_rotate` | 值 | `A1`:图片 `A2`:角度 `A3`:扩大画布 | 旋转图片 |
| `cn_op_image_flip` | 值 | `A1`:图片 `A2`:翻转方向 | 翻转图片 |
| `cn_op_image_blur` | 值 | `A1`:图片 `A2`:半径 | 高斯模糊 |
| `cn_op_image_sharpen` | 值 | `A1`:图片 | 锐化图片 |
| `cn_op_image_edges` | 值 | `A1`:图片 | 提取边缘轮廓 |
| `cn_op_image_emboss` | 值 | `A1`:图片 | 生成浮雕效果 |
| `cn_op_image_pixelate` | 值 | `A1`:图片 `A2`:马赛克块 | 生成马赛克 |
| `cn_op_image_brightness` | 值 | `A1`:图片 `A2`:倍数 | 调整亮度 |
| `cn_op_image_contrast` | 值 | `A1`:图片 `A2`:倍数 | 调整对比度 |
| `cn_op_image_saturation` | 值 | `A1`:图片 `A2`:倍数 | 调整饱和度 |
| `cn_op_image_invert` | 值 | `A1`:图片 | 反色处理 |
| `cn_op_image_border` | 值 | `A1`:图片 `A2`:宽度 `A3`:颜色 | 给图片加一圈纯色边框 |
| `cn_op_image_round_corner` | 值 | `A1`:图片 `A2`:半径 | 生成圆角图片 |
| `cn_op_image_average_color` | 值 | `A1`:图片 | 取图片的平均颜色 |
| `cn_op_image_get_pixel` | 值 | `A1`:图片 `A2`:横坐标 `A3`:纵坐标 | 读取一个像素的颜色 |
| `cn_op_stmt_image_set_pixel` | 语句 | `A1`:图片 `A2`:横坐标 `A3`:纵坐标 `A4`:颜色 | 修改一个像素的颜色 |
| `cn_op_stmt_image_paste` | 语句 | `A1`:图片 `A2`:上层图片 `A3`:横坐标 `A4`:纵坐标 | 把一张图片贴到另一张图片上 |
| `cn_op_stmt_image_line` | 语句 | `A1`:图片 `A2`:起点横坐标 `A3`:起点纵坐标 `A4`:终点横坐标 `A5`:终点纵坐标 `A6`:颜色 `A7`:宽度 | 画一条直线 |
| `cn_op_stmt_image_rectangle` | 语句 | `A1`:图片 `A2`:左边界 `A3`:上边界 `A4`:右边界 `A5`:下边界 `A6`:颜色 `A7`:宽度 | 画一个矩形 |
| `cn_op_stmt_image_ellipse` | 语句 | `A1`:图片 `A2`:左边界 `A3`:上边界 `A4`:右边界 `A5`:下边界 `A6`:颜色 `A7`:宽度 | 画一个椭圆 |
| `cn_op_stmt_image_text` | 语句 | `A1`:图片 `A2`:文本 `A3`:横坐标 `A4`:纵坐标 `A5`:字号 `A6`:颜色 | 在图片上写文字 |
| `cn_op_image_read_exif` | 值 | `A1`:文件名 | 读取图片的 EXIF 信息 |
| `cn_op_stmt_image_write_exif` | 语句 | `A1`:文件名 `A2`:标签 `A3`:值 | 写入图片的 EXIF 信息 |
| `cn_op_image_add_watermark` | 值 | `A1`:图片 `A2`:文本 `A3`:位置 `A4`:透明度 `A5`:字号 `A6`:颜色 | 给图片加上半透明文字水印 |
| `cn_op_image_batch` | 值 | `A1`:目录 `A2`:函数 `A3`:输出目录 `A4`:文件后缀 | 批量处理目录中的图片 |
| `cn_op_image_read_gif` | 值 | `A1`:文件名 | 读取 GIF 的所有帧 |
| `cn_op_stmt_image_save_gif` | 语句 | `A1`:帧列表 `A2`:文件名 `A3`:持续秒数 `A4`:循环次数 | 把多张图片保存成 GIF |
| `cn_op_image_histogram` | 值 | `A1`:图片 | 统计图片的直方图 |
| `cn_op_image_split_channels` | 值 | `A1`:图片 | 分离图片的颜色通道 |
| `cn_op_image_merge_channels` | 值 | `A1`:红色通道 `A2`:绿色通道 `A3`:蓝色通道 | 合并红绿蓝三张通道图为彩色图 |

## 八、常用组合模板

### 输出多个值

```xml
<block type="cn_print">
    <mutation rows="2"></mutation>
    <value name="VALUE1">
        <block type="cn_text">
            <field name="TEXT">姓名：</field>
        </block>
    </value>
    <value name="VALUE2">
        <block type="cn_get_var">
            <field name="VAR">名字</field>
        </block>
    </value>
</block>
```

### 变量赋值与自增

```xml
<block type="cn_set_var">
    <field name="VAR">计数</field>
    <value name="VALUE">
        <block type="cn_number">
            <field name="NUM">0</field>
        </block>
    </value>
    <next>
        <block type="cn_change_var">
            <field name="VAR">计数</field>
            <field name="OP">ADD</field>
            <value name="VALUE">
                <block type="cn_number">
                    <field name="NUM">1</field>
                </block>
            </value>
        </block>
    </next>
</block>
```

### 遍历区间

```xml
<block type="cn_for_each">
    <field name="VAR">我</field>
    <value name="ITERABLE">
        <block type="cn_call">
            <mutation rows="1"></mutation>
            <field name="NAME">区间*</field>
            <value name="ARG1">
                <block type="cn_number">
                    <field name="NUM">5</field>
                </block>
            </value>
        </block>
    </value>
    <statement name="DO">
        <block type="cn_print">
            <mutation rows="1"></mutation>
            <value name="VALUE1">
                <block type="cn_get_var">
                    <field name="VAR">我</field>
                </block>
            </value>
        </block>
    </statement>
</block>
```

### 如果…否则

```xml
<block type="cn_if_else">
    <value name="IF0">
        <block type="cn_compare">
            <value name="A">
                <block type="cn_get_var">
                    <field name="VAR">年龄</field>
                </block>
            </value>
            <field name="OP">GTE</field>
            <value name="B">
                <block type="cn_number">
                    <field name="NUM">18</field>
                </block>
            </value>
        </block>
    </value>
    <statement name="DO0">
        <block type="cn_print">
            <mutation rows="1"></mutation>
            <value name="VALUE1">
                <block type="cn_text">
                    <field name="TEXT">成年</field>
                </block>
            </value>
        </block>
    </statement>
    <statement name="ELSE">
        <block type="cn_print">
            <mutation rows="1"></mutation>
            <value name="VALUE1">
                <block type="cn_text">
                    <field name="TEXT">未成年</field>
                </block>
            </value>
        </block>
    </statement>
</block>
```

### 列表字面量

```xml
<block type="cn_list">
    <mutation rows="3"></mutation>
    <value name="ITEM1">
        <block type="cn_number">
            <field name="NUM">1</field>
        </block>
    </value>
    <value name="ITEM2">
        <block type="cn_number">
            <field name="NUM">2</field>
        </block>
    </value>
    <value name="ITEM3">
        <block type="cn_number">
            <field name="NUM">3</field>
        </block>
    </value>
</block>
```

### 字典字面量

```xml
<block type="cn_dict">
    <mutation rows="2"></mutation>
    <value name="KEY1">
        <block type="cn_text">
            <field name="TEXT">姓名</field>
        </block>
    </value>
    <value name="VALUE1">
        <block type="cn_text">
            <field name="TEXT">张三</field>
        </block>
    </value>
    <value name="KEY2">
        <block type="cn_text">
            <field name="TEXT">年龄</field>
        </block>
    </value>
    <value name="VALUE2">
        <block type="cn_number">
            <field name="NUM">20</field>
        </block>
    </value>
</block>
```

键和值必须成对出现：`KEY1` 配 `VALUE1`，`KEY2` 配 `VALUE2`，`mutation rows` 填对数。

### 定义函数

```xml
<block type="cn_def_func">
    <mutation rows="2"></mutation>
    <field name="NAME">求和</field>
    <value name="PARAM1">
        <block type="cn_param_def">
            <field name="NAME">甲</field>
            <field name="TYPE">PLAIN</field>
        </block>
    </value>
    <value name="PARAM2">
        <block type="cn_param_def">
            <field name="NAME">乙</field>
            <field name="TYPE">PLAIN</field>
        </block>
    </value>
    <statement name="DO">
        <block type="cn_return">
            <value name="VALUE">
                <block type="cn_math">
                    <value name="A">
                        <block type="cn_get_var">
                            <field name="VAR">甲</field>
                        </block>
                    </value>
                    <field name="OP">ADD</field>
                    <value name="B">
                        <block type="cn_get_var">
                            <field name="VAR">乙</field>
                        </block>
                    </value>
                </block>
            </value>
        </block>
    </statement>
</block>
```

形参积木 `cn_param_def` 有两个字段：`NAME`（形参名）和 `TYPE`（类型，`PLAIN` 无默认值 / `TEXT` / `NUMBER` / `BOOL` / `LIST` /
`DICT`）。

### 调用扩展库操作

```xml
<block type="cn_op_random_int">
    <value name="A1">
        <block type="cn_number">
            <field name="NUM">1</field>
        </block>
    </value>
    <value name="A2">
        <block type="cn_number">
            <field name="NUM">100</field>
        </block>
    </value>
</block>
```

### 做一个窗口（可直接运行）

窗口本身是「值」积木，先存进变量；控件也是「值」积木，单独成行时要用 `cn_expr` 包一层，否则不会执行。

```xml
<block type="cn_set_var">
    <field name="VAR">窗口</field>
    <value name="VALUE">
        <block type="cn_op_ui_create_window">
            <value name="A1">
                <block type="cn_text">
                    <field name="TEXT">问候</field>
                </block>
            </value>
            <value name="A2">
                <block type="cn_number">
                    <field name="NUM">200</field>
                </block>
            </value>
            <value name="A3">
                <block type="cn_number">
                    <field name="NUM">200</field>
                </block>
            </value>
            <value name="A4">
                <block type="cn_number">
                    <field name="NUM">420</field>
                </block>
            </value>
            <value name="A5">
                <block type="cn_number">
                    <field name="NUM">260</field>
                </block>
            </value>
        </block>
    </value>
    <next>
        <block type="cn_expr">
            <value name="VALUE">
                <block type="cn_op_ui_create_label">
                    <value name="A1">
                        <block type="cn_get_var">
                            <field name="VAR">窗口</field>
                        </block>
                    </value>
                    <value name="A2">
                        <block type="cn_text">
                            <field name="TEXT">请输入姓名：</field>
                        </block>
                    </value>
                    <value name="A3">
                        <block type="cn_number">
                            <field name="NUM">30</field>
                        </block>
                    </value>
                    <value name="A4">
                        <block type="cn_number">
                            <field name="NUM">30</field>
                        </block>
                    </value>
                    <value name="A5">
                        <block type="cn_number">
                            <field name="NUM">240</field>
                        </block>
                    </value>
                    <value name="A6">
                        <block type="cn_number">
                            <field name="NUM">30</field>
                        </block>
                    </value>
                </block>
            </value>
            <next>
                <block type="cn_expr">
                    <value name="VALUE">
                        <block type="cn_op_ui_create_input">
                            <value name="A1">
                                <block type="cn_get_var">
                                    <field name="VAR">窗口</field>
                                </block>
                            </value>
                            <value name="A2">
                                <block type="cn_text">
                                    <field name="TEXT">在这里输入</field>
                                </block>
                            </value>
                            <value name="A3">
                                <block type="cn_number">
                                    <field name="NUM">30</field>
                                </block>
                            </value>
                            <value name="A4">
                                <block type="cn_number">
                                    <field name="NUM">70</field>
                                </block>
                            </value>
                            <value name="A5">
                                <block type="cn_number">
                                    <field name="NUM">240</field>
                                </block>
                            </value>
                            <value name="A6">
                                <block type="cn_number">
                                    <field name="NUM">32</field>
                                </block>
                            </value>
                        </block>
                    </value>
                    <next>
                        <block type="cn_expr">
                            <value name="VALUE">
                                <block type="cn_op_ui_create_button">
                                    <value name="A1">
                                        <block type="cn_get_var">
                                            <field name="VAR">窗口</field>
                                        </block>
                                    </value>
                                    <value name="A2">
                                        <block type="cn_text">
                                            <field name="TEXT">确定</field>
                                        </block>
                                    </value>
                                    <value name="A3">
                                        <block type="cn_number">
                                            <field name="NUM">30</field>
                                        </block>
                                    </value>
                                    <value name="A4">
                                        <block type="cn_number">
                                            <field name="NUM">120</field>
                                        </block>
                                    </value>
                                    <value name="A5">
                                        <block type="cn_number">
                                            <field name="NUM">120</field>
                                        </block>
                                    </value>
                                    <value name="A6">
                                        <block type="cn_number">
                                            <field name="NUM">36</field>
                                        </block>
                                    </value>
                                </block>
                            </value>
                            <next>
                                <block type="cn_op_stmt_ui_run_app">
                                    <value name="A1">
                                        <block type="cn_get_var">
                                            <field name="VAR">窗口</field>
                                        </block>
                                    </value>
                                </block>
                            </next>
                        </block>
                    </next>
                </block>
            </next>
        </block>
    </next>
</block>
```

按钮要响应点击，把函数积木 `cn_def_func` 画在工作区另一处，然后在 `A7` 填 `cn_get_var`，变量名写成函数名即可。


---

## 九、完整示例：求和并输出

```xml
<xml xmlns="https://developers.google.com/blockly/xml">
    <block type="cn_set_var" x="40" y="40">
        <field name="VAR">总分</field>
        <value name="VALUE">
            <block type="cn_number">
                <field name="NUM">0</field>
            </block>
        </value>
        <next>
            <block type="cn_for_each">
                <field name="VAR">分</field>
                <value name="ITERABLE">
                    <block type="cn_list">
                        <mutation rows="3"></mutation>
                        <value name="ITEM1">
                            <block type="cn_number">
                                <field name="NUM">90</field>
                            </block>
                        </value>
                        <value name="ITEM2">
                            <block type="cn_number">
                                <field name="NUM">85</field>
                            </block>
                        </value>
                        <value name="ITEM3">
                            <block type="cn_number">
                                <field name="NUM">78</field>
                            </block>
                        </value>
                    </block>
                </value>
                <statement name="DO">
                    <block type="cn_change_var">
                        <field name="VAR">总分</field>
                        <field name="OP">ADD</field>
                        <value name="VALUE">
                            <block type="cn_get_var">
                                <field name="VAR">分</field>
                            </block>
                        </value>
                    </block>
                </statement>
                <next>
                    <block type="cn_print">
                        <mutation rows="2"></mutation>
                        <value name="VALUE1">
                            <block type="cn_text">
                                <field name="TEXT">总分：</field>
                            </block>
                        </value>
                        <value name="VALUE2">
                            <block type="cn_get_var">
                                <field name="VAR">总分</field>
                            </block>
                        </value>
                    </block>
                </next>
            </block>
        </next>
    </block>
</xml>
```

---

## 十、提交前自检

- [ ] 根节点是 `<xml xmlns="https://developers.google.com/blockly/xml">`
- [ ] 每个 `<value name="X">` 里的积木类型是**值**形（椭圆），不是语句
- [ ] 每个 `<statement name="X">` 里放的是**语句**形积木
- [ ] 语句积木串联用 `<next>`，不是并列
- [ ] 可变槽位积木都写了 `<mutation rows="N">`，且 N 与实际槽数一致
- [ ] `cn_dict` 的键和值要成对（`KEY1` 配 `VALUE1`）
- [ ] 字段值用中文/英文原文，不要写成标签文本（`OP` 写 `ADD`，不是 `+`）
- [ ] 变量名直接写字符串，Blockly 会自动创建同名变量
- [ ] 扩展库积木类型名照抄第七节的表，不要自己拼（拼错整块积木都会被丢掉）
- [ ] 扩展库积木的参数槽从 `A1` 起连续填，中间不能空
- [ ] 语句形的库积木（`cn_op_stmt_`）接在 `<next>` 或 `<statement>` 里，不能放进 `<value>`
- [ ] 返回值的库积木单独成行时，用 `cn_expr` 包一层
- [ ] 不确定积木类型时用 `cn_call` 兜底
