# 阶段 0 Python 学习 · 07：7. 输入与输出

> 参考：[Python 官方教程 3.15 中文版 · 7. 输入与输出](https://docs.python.org/zh-cn/3.15/tutorial/inputoutput.html)，Python Software Foundation（PSF 许可）出品，下文为官方正文原文。配套代码：`python-lab/07-inputoutput/main.py`。

## 本节目标

- 能用格式化字符串字面值（f-字符串）、`str.format()`、手动格式化与旧式 `%` 格式化控制输出；
- 理解 `str()` 与 `repr()` 的区别；
- 能用 `open()` 与 `with` 读写文本/二进制文件，熟悉文件对象的方法；
- 能用 `json` 模块保存与读取结构化数据。

程序输出有几种显示方式；数据既可以输出供人阅读的形式，也可以写入文件备用。本章探讨一些可用的方式。

## 7.1. 更复杂的输出格式

到目前为止我们已遇到过两种写入值的方式: *表达式语句* 和 [`print()`](https://docs.python.org/zh-cn/3.15/library/functions.html#print) 函数。 （第三种方式是使用文件对象的 [`write()`](https://docs.python.org/zh-cn/3.15/library/io.html#io.IOBase.write) 方法；标准输出文件可以被引用为 `sys.stdout`。 更多相关信息请参阅标准库参考）。

对输出格式的控制不只是打印空格分隔的值，还需要更多方式。格式化输出包括以下几种方法。

- 使用 格式化字符串字面值 ，要在字符串开头的引号/三引号前添加 `f` 或 `F` 。在这种字符串中，可以在 `{` 和 `}` 字符之间输入引用的变量，或字面值的 Python 表达式。

  ```python
  >>> year = 2016
  >>> event = 'Referendum'
  >>> f'Results of the {year} {event}'
  'Results of the 2016 Referendum'
  ```

- 字符串的 [`str.format()`](https://docs.python.org/zh-cn/3.15/library/stdtypes.html#str.format) 方法需要更多手动操作。 你仍将使用 `{` 和 `}` 来标记变量将被替换的位置并且可以提供详细的格式化指令，但你还需要提供待格式化的信息。 下面的代码块中有两个格式化变量的例子：

  ```python
  >>> yes_votes = 42_572_654
  >>> total_votes = 85_705_149
  >>> percentage = yes_votes / total_votes
  >>> '{:-9} YES votes  {:2.2%}'.format(yes_votes, percentage)
  ' 42572654 YES votes  49.67%'
  ```

  请注意 `yes_votes` 填充了空格并且只为负数添加了负号。 这个例子还打印了 `percentage` 乘以 100 的结果，保留 2 位小数并带有一个百分号 (请参阅 [格式规格迷你语言](https://docs.python.org/zh-cn/3.15/library/string.html#format-specification-mini-language) 了解详情)。

- 最后，还可以用字符串切片和合并操作完成字符串处理操作，创建任何排版布局。字符串类型还支持将字符串按给定列宽进行填充，这些方法也很有用。

如果不需要花哨的输出，只想快速显示变量进行调试，可以用 [`repr()`](https://docs.python.org/zh-cn/3.15/library/functions.html#repr) 或 [`str()`](https://docs.python.org/zh-cn/3.15/library/functions.html#func-str) 函数把值转化为字符串。

[`str()`](https://docs.python.org/zh-cn/3.15/library/functions.html#func-str) 函数返回供人阅读的值，[`repr()`](https://docs.python.org/zh-cn/3.15/library/functions.html#repr) 则生成适于解释器读取的值 (如果没有等效的语法，则强制引发 [`SyntaxError`](https://docs.python.org/zh-cn/3.15/library/exceptions.html#SyntaxError))。对于没有支持供人阅读展示结果的对象， `str()` 返回与 `repr()` 相同的值。 一般情况下，数字、列表或字典等结构的值，使用这两个函数输出的表现形式是一样的。 字符串有两种不同的表现形式。

示例如下：

```python
s = 'Hello, world.'
str(s)
# 输出: 'Hello, world.'
repr(s)
# 输出: "'Hello, world.'"
str(1/7)
# 输出: '0.14285714285714285'
x = 10 * 3.25
y = 200 * 200
s = 'The value of x is ' + repr(x) + ', and y is ' + repr(y) + '...'
print(s)
# 输出: The value of x is 32.5, and y is 40000...
# 字符串的 repr() 会添加引号和反斜杠：
hello = 'hello, world\n'
hellos = repr(hello)
print(hellos)
# 输出: 'hello, world\n'
# repr() 的参数可以是任何 Python 对象：
repr((x, y, ('spam', 'eggs')))
# 输出: "(32.5, 40000, ('spam', 'eggs'))"
```

[`string`](https://docs.python.org/zh-cn/3.15/library/string.html#module-string) 模块通过 [`string.Template`](https://docs.python.org/zh-cn/3.15/library/string.html#string.Template) 提供了一种基于正则表达式的简单模板方法支持。这种方式为字符串中的值替换提供了另一种途径：使用类似 `$x` 的占位符，并将其替换为字典中的对应值。该语法使用简便，但在格式控制方面提供的功能较为有限。

### 7.1.1. 格式字符串字面值

[格式化字符串字面值](https://docs.python.org/zh-cn/3.15/reference/lexical_analysis.html#f-strings) （简称为 f-字符串）在字符串前加前缀 `f` 或 `F`，通过 `{expression}` 表达式，把 Python 表达式的值添加到字符串内。

格式说明符是可选的，写在表达式后面，可以更好地控制格式化值的方式。下例将 pi 舍入到小数点后三位：

```python
import math
print(f'The value of pi is approximately {math.pi:.3f}.')
# 输出: The value of pi is approximately 3.142.
```

在 `':'` 后传递整数，为该字段设置最小字符宽度，常用于列对齐：

```python
table = {'Sjoerd': 4127, 'Jack': 4098, 'Dcab': 7678}
for name, phone in table.items():
    print(f'{name:10} ==> {phone:10d}')

# 输出: Sjoerd     ==>       4127
# 输出: Jack       ==>       4098
# 输出: Dcab       ==>       7678
```

还有一些修饰符可以在格式化前转换值。 `'!a'` 应用 [`ascii()`](https://docs.python.org/zh-cn/3.15/library/functions.html#ascii) ，`'!s'` 应用 [`str()`](https://docs.python.org/zh-cn/3.15/library/functions.html#func-str)，`'!r'` 应用 [`repr()`](https://docs.python.org/zh-cn/3.15/library/functions.html#repr):

```python
animals = 'eels'
print(f'My hovercraft is full of {animals}.')
# 输出: My hovercraft is full of eels.
print(f'My hovercraft is full of {animals!r}.')
# 输出: My hovercraft is full of 'eels'.
```

`=` 说明符可被用于将一个表达式扩展为表达式文本、等号再加表达式求值结果的形式。

```python
bugs = 'roaches'
count = 13
area = 'living room'
print(f'Debugging {bugs=} {count=} {area=}')
# 输出: Debugging bugs='roaches' count=13 area='living room'
```

请参阅 [自说明型表达式](https://docs.python.org/zh-cn/3.15/reference/lexical_analysis.html#self-documenting-expressions) 以了解 `=` 说明符的更多信息。 有关这些格式说明的详情，请查看针对 [格式规格迷你语言](https://docs.python.org/zh-cn/3.15/library/string.html#format-specification-mini-language) 的参考指南。

### 7.1.2. 字符串的 format() 方法

[`str.format()`](https://docs.python.org/zh-cn/3.15/library/stdtypes.html#str.format) 方法的基本用法如下所示：

```python
print('We are the {} who say "{}!"'.format('knights', 'Ni'))
# 输出: We are the knights who say "Ni!"
```

花括号及之内的字符（称为格式字段）被替换为传递给 [`str.format()`](https://docs.python.org/zh-cn/3.15/library/stdtypes.html#str.format) 方法的对象。花括号中的数字表示传递给 `str.format()` 方法的对象所在的位置。

```python
print('{0} and {1}'.format('spam', 'eggs'))
# 输出: spam and eggs
print('{1} and {0}'.format('spam', 'eggs'))
# 输出: eggs and spam
```

[`str.format()`](https://docs.python.org/zh-cn/3.15/library/stdtypes.html#str.format) 方法中使用关键字参数名引用值。

```python
print('This {food} is {adjective}.'.format(
      food='spam', adjective='absolutely horrible'))
# 输出: This spam is absolutely horrible.
```

位置参数和关键字参数可以任意组合：

```python
print('The story of {0}, {1}, and {other}.'.format('Bill', 'Manfred',
                                                   other='Georg'))
# 输出: The story of Bill, Manfred, and Georg.
```

如果不想分拆较长的格式字符串，最好按名称引用变量进行格式化，不要按位置。这项操作可以通过传递字典，并用方括号 `'[]'` 访问键来完成。

```python
table = {'Sjoerd': 4127, 'Jack': 4098, 'Dcab': 8637678}
print('Jack: {0[Jack]:d}; Sjoerd: {0[Sjoerd]:d}; '
      'Dcab: {0[Dcab]:d}'.format(table))
# 输出: Jack: 4098; Sjoerd: 4127; Dcab: 8637678
```

这也可以通过将 `table` 字典作为采用 `**` 标记的关键字参数传入来实现。

```python
table = {'Sjoerd': 4127, 'Jack': 4098, 'Dcab': 8637678}
print('Jack: {Jack:d}; Sjoerd: {Sjoerd:d}; Dcab: {Dcab:d}'.format(**table))
# 输出: Jack: 4098; Sjoerd: 4127; Dcab: 8637678
```

与内置函数 [`vars()`](https://docs.python.org/zh-cn/3.15/library/functions.html#vars) 一同使用时这种方式非常实用，它将返回一个包含所有局部变量的字典:

```python
table = {k: str(v) for k, v in vars().items()}
message = " ".join([f'{k}: ' + '{' + k +'};' for k in table.keys()])
print(message.format(**table))
# 输出: __name__: __main__; __doc__: None; __package__: None; __loader__: ...
```

举个例子，以下几行代码将产生一组整齐的数据列，包含给定的整数及其平方与立方:

```python
for x in range(1, 11):
    print('{0:2d} {1:3d} {2:4d}'.format(x, x*x, x*x*x))

# 输出:  1   1    1
# 输出:  2   4    8
# 输出:  3   9   27
# 输出:  4  16   64
# 输出:  5  25  125
# 输出:  6  36  216
# 输出:  7  49  343
# 输出:  8  64  512
# 输出:  9  81  729
# 输出: 10 100 1000
```

[`str.format()`](https://docs.python.org/zh-cn/3.15/library/stdtypes.html#str.format) 进行字符串格式化的完整概述详见 [格式字符串语法](https://docs.python.org/zh-cn/3.15/library/string.html#format-string-syntax) 。

### 7.1.3. 手动格式化字符串

下面是使用手动格式化方式实现的同一个平方和立方的表：

```python
for x in range(1, 11):
    print(repr(x).rjust(2), repr(x*x).rjust(3), end=' ')
    # 请注意上一行中 'end' 的使用
    print(repr(x*x*x).rjust(4))

# 输出:  1   1    1
# 输出:  2   4    8
# 输出:  3   9   27
# 输出:  4  16   64
# 输出:  5  25  125
# 输出:  6  36  216
# 输出:  7  49  343
# 输出:  8  64  512
# 输出:  9  81  729
# 输出: 10 100 1000
```

（注意，每列之间的空格是通过使用 [`print()`](https://docs.python.org/zh-cn/3.15/library/functions.html#print) 添加的：它总在其参数间添加空格。）

字符串对象的 [`str.rjust()`](https://docs.python.org/zh-cn/3.15/library/stdtypes.html#str.rjust) 方法通过在左侧填充空格，对给定宽度字段中的字符串进行右对齐。同类方法还有 [`str.ljust()`](https://docs.python.org/zh-cn/3.15/library/stdtypes.html#str.ljust) 和 [`str.center()`](https://docs.python.org/zh-cn/3.15/library/stdtypes.html#str.center) 。这些方法不写入任何内容，只返回一个新字符串，如果输入的字符串太长，它们不会截断字符串，而是原样返回；虽然这种方式会弄乱列布局，但也比另一种方法好，后者在显示值时可能不准确（如果真的想截断字符串，可以使用 `x.ljust(n)[:n]` 这样的切片操作 。）

另一种方法是 [`str.zfill()`](https://docs.python.org/zh-cn/3.15/library/stdtypes.html#str.zfill) ，该方法在数字字符串左边填充零，且能识别正负号：

```python
'12'.zfill(5)
# 输出: '00012'
'-3.14'.zfill(7)
# 输出: '-003.14'
'3.14159265359'.zfill(5)
# 输出: '3.14159265359'
```

### 7.1.4. 旧式字符串格式化方法

% 运算符 (求余) 也可被用于字符串格式化。 给定 `format % values` (其中 *format* 是一个字符串)，则 *format* 中的 `%` 转换占位符将以 *values* 中的零个或多个元素来替换。 此操作通常称为字符串插值。 例如:

```python
import math
print('The value of pi is approximately %5.3f.' % math.pi)
# 输出: The value of pi is approximately 3.142.
```

[printf 风格的字符串格式化](https://docs.python.org/zh-cn/3.15/library/stdtypes.html#printf-style-string-formatting) 小节介绍更多相关内容。

## 7.2. 读写文件

[`open()`](https://docs.python.org/zh-cn/3.15/library/functions.html#open) 返回一个 [file object](https://docs.python.org/zh-cn/3.15/glossary.html#term-file-object)，最常见的用法是传入两个位置参数: `open(filename, mode)`

```python
f = open('workfile', 'w')
```

第一个实参是文件名字符串。第二个实参是包含描述文件使用方式字符的字符串。*mode* 的值包括 `'r'` ，表示文件只能读取；`'w'` 表示只能写入（现有同名文件会被覆盖）；`'a'` 表示打开文件并追加内容，任何写入的数据会自动添加到文件末尾。`'r+'` 表示打开文件进行读写。*mode* 实参是可选的，省略时的默认值为 `'r'`。

通常，文件会以 *文本模式* 打开，也就是说，你可以对文件执行字符串的读写，其中的字符串使用特定的 *encoding* 进行编码。 如果未指定 *encoding*，则默认使用 UTF-8 (参见 [`open()`](https://docs.python.org/zh-cn/3.15/library/functions.html#open))。 为mode 附加 `'b'` 将以 *二进制模式* 打开文件。 二进制模式的数据将作为 [`bytes`](https://docs.python.org/zh-cn/3.15/library/stdtypes.html#bytes) 对象来读写。 在以二进制模式打开文件时你不能指定 *encoding*。

在文本模式下读取文件时，默认把平台特定的行结束符 (Unix 上为 `\n`, Windows 上为 `\r\n`) 转换为 `\n`。 在文本模式下写入数据时，默认把 `\n` 转换回平台特定结束符。 这种操作方式在后台修改文件数据对文本文件来说没有问题，但会破坏 `JPEG` 或 `EXE` 等二进制文件中的数据。 注意，在读写此类文件时，一定要使用二进制模式。

在处理文件对象时，最好使用 [`with`](https://docs.python.org/zh-cn/3.15/reference/compound_stmts.html#with) 关键字。优点是，子句体结束后，文件会正确关闭，即便触发异常也可以。而且，使用 `with` 相比等效的 [`try`](https://docs.python.org/zh-cn/3.15/reference/compound_stmts.html#try)-[`finally`](https://docs.python.org/zh-cn/3.15/reference/compound_stmts.html#finally) 代码块要简短得多：

```python
with open('workfile') as f:
    read_data = f.read()
# 我们可以检测文件是否已被自动关闭。
f.closed
# 输出: True
```

如果没有使用 [`with`](https://docs.python.org/zh-cn/3.15/reference/compound_stmts.html#with) 关键字，则应调用 `f.close()` 关闭文件，即可释放文件占用的系统资源。

> **警告**：调用 `f.write()` 时，未使用 `with` 关键字，或未调用 `f.close()`，即使程序正常退出，也**可能** 导致 `f.write()` 的参数没有完全写入磁盘。

通过 [`with`](https://docs.python.org/zh-cn/3.15/reference/compound_stmts.html#with) 语句，或调用 `f.close()` 关闭文件对象后，再次使用该文件对象将会失败。

```python
f.close()
f.read()
# 输出: Traceback (most recent call last):
# 输出:   File "<stdin>", line 1, in <module>
# 输出: ValueError: I/O operation on closed file.
```

### 7.2.1. 文件对象的方法

本节下文中的例子假定已创建 `f` 文件对象。

`f.read(size)` 可用于读取文件内容，它会读取一些数据，并返回字符串（文本模式），或字节串对象（在二进制模式下）。 *size* 是可选的数值参数。省略 *size* 或 *size* 为负数时，读取并返回整个文件的内容；文件大小是内存的两倍时，会出现问题。*size* 取其他值时，读取并返回最多 *size* 个字符（文本模式）或 *size* 个字节（二进制模式）。如已到达文件末尾，`f.read()` 返回空字符串 (`''`)。

```python
f.read()
# 输出: 'This is the entire file.\n'
f.read()
# 输出: ''
```

`f.readline()` 从文件中读取单行数据；字符串末尾保留换行符 (`\n`)，只有在文件不以换行符结尾时，文件的最后一行才会省略换行符。 这种方式让返回值清晰明确；只要 `f.readline()` 返回空字符串，就表示已经到达了文件末尾，空行使用 `'\n'` 表示，该字符串只包含一个换行符。

```python
f.readline()
# 输出: 'This is the first line of the file.\n'
f.readline()
# 输出: 'Second line of the file\n'
f.readline()
# 输出: ''
```

从文件中读取多行时，可以用循环遍历整个文件对象。这种操作能高效利用内存，快速，且代码简单：

```python
for line in f:
    print(line, end='')

# 输出: This is the first line of the file.
# 输出: Second line of the file
```

如需以列表形式读取文件中的所有行，可以用 `list(f)` 或 `f.readlines()`。

`f.write(string)` 把 *string* 的内容写入文件，并返回写入的字符数。

```python
f.write('This is a test\n')
# 输出: 15
```

写入其他类型的对象前，要先把它们转化为字符串（文本模式）或字节对象（二进制模式）：

```python
value = ('the answer', 42)
s = str(value)  # 将元组转换为字符串
f.write(s)
# 输出: 18
```

`f.tell()` 返回整数，给出文件对象在文件中的当前位置，表示为二进制模式下时从文件开始的字节数，以及文本模式下的意义不明的数字。

`f.seek(offset, whence)` 可以改变文件对象的位置。通过向参考点添加 *offset* 计算位置；参考点由 *whence* 参数指定。 *whence* 值为 0 时，表示从文件开头计算，1 表示使用当前文件位置，2 表示使用文件末尾作为参考点。省略 *whence* 时，其默认值为 0，即使用文件开头作为参考点。

```python
f = open('workfile', 'rb+')
f.write(b'0123456789abcdef')
# 输出: 16
f.seek(5)      # 定位到文件中的第 6 个字节
# 输出: 5
f.read(1)
# 输出: b'5'
f.seek(-3, 2)  # 定位到倒数第 3 个字节
# 输出: 13
f.read(1)
# 输出: b'd'
```

在文本文件（模式字符串未使用 `b` 时打开的文件）中，只允许相对于文件开头搜索（使用 `seek(0, 2)` 搜索到文件末尾是个例外），唯一有效的 *offset* 值是能从 `f.tell()` 中返回的，或 0。其他 *offset* 值都会产生未定义的行为。

文件对象还有一些额外的方法，如使用频率较低的 [`isatty()`](https://docs.python.org/zh-cn/3.15/library/io.html#io.IOBase.isatty) 和 [`truncate()`](https://docs.python.org/zh-cn/3.15/library/io.html#io.IOBase.truncate) 等；有关文件对象的完整指南请查阅标准库参考。

### 7.2.2. 使用 [`json`](https://docs.python.org/zh-cn/3.15/library/json.html#module-json) 保存结构化数据

字符串可以很容易地写入文件或从文件中读取。 数字则更麻烦一些，因为 [`read()`](https://docs.python.org/zh-cn/3.15/library/io.html#io.TextIOBase.read) 方法只返回字符串，而字符串必须传给 [`int()`](https://docs.python.org/zh-cn/3.15/library/functions.html#int) 这样的函数，它接受 `'123'` 这样的字符串并返回其数值 123。 当你想要保存嵌套列表和字典等更复杂的数据类型时，手动执行解析和序列化操作将会变得非常复杂。

Python 允许你使用流行的数据交换格式 [JSON (JavaScript Object Notation)](https://json.org/)，而不是让用户持续编写和调试代码来将复杂的数据类型存入文件中。 标准库模块 [`json`](https://docs.python.org/zh-cn/3.15/library/json.html#module-json) 可以接受带有层级结构的 Python 数据，并将其转换为字符串表示形式；这个过程称为 *serializing*。 根据字符串表示形式重建数据则称为 *deserializing*。 在序列化和反序列化之间，用于代表对象的字符串可以存储在文件或数据库中，或者通过网络连接发送到远端主机。

> **备注**：JSON 格式通常用于现代应用程序的数据交换。程序员早已对它耳熟能详，可谓是交互操作的不二之选。

只需一行简单的代码即可查看某个对象的 JSON 字符串表现形式：

```python
import json
x = [1, 'simple', 'list']
json.dumps(x)
# 输出: '[1, "simple", "list"]'
```

[`dumps()`](https://docs.python.org/zh-cn/3.15/library/json.html#json.dumps) 函数还有一个变体， [`dump()`](https://docs.python.org/zh-cn/3.15/library/json.html#json.dump) ，它只将对象序列化为 [text file](https://docs.python.org/zh-cn/3.15/glossary.html#term-text-file) 。因此，如果 `f` 是 text file 对象，可以这样做：

```python
json.dump(x, f)
```

要再次解码对象，如果 `f` 是已打开、供读取的 [binary file](https://docs.python.org/zh-cn/3.15/glossary.html#term-binary-file) 或 [text file](https://docs.python.org/zh-cn/3.15/glossary.html#term-text-file) 对象：

```python
x = json.load(f)
```

> **备注**：JSON 文件必须以 UTF-8 进行编码，这是 [文本文件](https://docs.python.org/zh-cn/3.15/glossary.html#term-text-file) 的默认编码格式。

这种简单的序列化技术可以处理列表和字典，但在 JSON 中序列化任意类的实例，则需要付出额外努力。[`json`](https://docs.python.org/zh-cn/3.15/library/json.html#module-json) 模块的参考包含对此的解释。

> **参见**：[`pickle`](https://docs.python.org/zh-cn/3.15/library/pickle.html#module-pickle) - 封存模块
>
> 与 JSON 不同，*pickle* 是一种允许对复杂 Python 对象进行序列化的协议。因此，它为 Python 所特有，不能用于与其他语言编写的应用程序通信。默认情况下它也是不安全的：如果反序列化的数据是由手段高明的攻击者精心设计的，这种不受信任来源的 pickle 数据可以执行任意代码。
