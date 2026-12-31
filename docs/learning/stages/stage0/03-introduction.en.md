# Stage 0 Python Learning · 03: 3. An Informal Introduction to Python

Official link: https://docs.python.org/3.15/tutorial/introduction.html (Python official tutorial 3.15, © Python Software Foundation, PSF License)

Companion code: `python-lab/03-introduction/main.py`

## Section Goals

- Be able to read the examples: ordinary lines are input code, lines starting with `# Output:` are the interpreter's output
- Be able to use Python as a calculator: the four arithmetic operations, `//`, `%`, `**`, variable assignment, and `_`
- Be able to work with text: quotes and escapes, raw strings, triple quotes, concatenation, indexing and slicing
- Be able to work with lists: indexing, slicing, concatenation, `append()`, aliasing and shallow copies, slice assignment
- Be able to read the first small program: multiple assignment, the `while` loop, indentation, `print()`

In the examples below, the interactive prompts have been removed: ordinary lines are input code, and lines starting with `# Output:` are the interpreter's output.

You can use the "Copy" button at the top right of a code block to copy the code into your interpreter and run it.

Many of the examples in this manual, even those entered at the interactive prompt, include comments. Comments in Python start with the hash character, `#`, and extend to the end of the physical line. A comment may appear at the start of a line or following whitespace or code, but not within a string literal. A hash character within a string literal is just a hash character. Since comments are to clarify code and are not interpreted by Python, they may be omitted when typing in examples.

Example:

```python
# this is the first comment
spam = 1  # and this is the second comment
          # ... and now a third!
text = "# 这不是注释因为它是在引号之内。"
```

## 3.1. Using Python as a Calculator

Let's try some simple Python commands. Start the interpreter and wait for the primary prompt, `>>>`. (It shouldn't take long.)

### 3.1.1. Numbers

The interpreter acts as a simple calculator: you can type an expression at it and it will write the value. Expression syntax is straightforward: the operators `+`, `-`, `*` and `/` work just like in most other languages (for example, Pascal or C); parentheses (`()`) can be used for grouping. For example:

```python
2 + 2
# Output: 4
50 - 5*6
# Output: 20
(50 - 5*6) / 4
# Output: 5.0
8 / 5  # division always returns a floating point number
# Output: 1.6
```

Integer numbers (e.g. `2`, `4`, `20`) have type [`int`](https://docs.python.org/3.15/library/functions.html#int), the ones with a fractional part (e.g. `5.0`, `1.6`) have type [`float`](https://docs.python.org/3.15/library/functions.html#float). We will see more about numeric types later in the tutorial.

Division (`/`) always returns a float. To do [floor division](https://docs.python.org/3.15/glossary.html#term-floor-division) and get an integer result you can use the `//` operator; to calculate the remainder you can use `%`:

```python
17 / 3  # classic division returns a float
# Output: 5.666666666666667

17 // 3  # floor division discards the fractional part
# Output: 5
17 % 3  # the % operator returns the remainder of the division
# Output: 2
5 * 3 + 2  # floored quotient * divisor + remainder
# Output: 17
```

With Python, it is possible to use the `**` operator to calculate powers [1]:

```python
5 ** 2  # 5 squared
# Output: 25
2 ** 7  # 2 to the power of 7
# Output: 128
```

The equal sign (`=`) is used to assign a value to a variable. Afterwards, no result is displayed before the next interactive prompt:

```python
width = 20
height = 5 * 9
width * height
# Output: 900
```

If a variable is not "defined" (assigned a value), trying to use it will give you an error:

```python
n  # try to access an undefined variable
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 1, in <module>
# Output: NameError: name 'n' is not defined
```

There is full support for floating point; operators with mixed type operands convert the integer operand to floating point:

```python
4 * 3.75 - 1
# Output: 14.0
```

In interactive mode, the last printed expression is assigned to the variable `_`. This means that when you are using Python as a desk calculator, it is somewhat easier to continue calculations, for example:

```python
tax = 12.5 / 100
price = 100.50
price * tax
# Output: 12.5625
price + _
# Output: 113.0625
round(_, 2)
# Output: 113.06
```

This variable should be treated as read-only by the user. Don't explicitly assign a value to it — you would create an independent local variable with the same name masking the built-in variable with its magic behavior.

In addition to [`int`](https://docs.python.org/3.15/library/functions.html#int) and [`float`](https://docs.python.org/3.15/library/functions.html#float), Python supports other types of numbers, such as [`Decimal`](https://docs.python.org/3.15/library/decimal.html#decimal.Decimal) or [`Fraction`](https://docs.python.org/3.15/library/fractions.html#fractions.Fraction). Python also has built-in support for [complex numbers](https://docs.python.org/3.15/library/stdtypes.html#typesnumeric), and uses the `j` or `J` suffix to indicate the imaginary part (e.g. `3+5j`).

### 3.1.2. Text

Besides numbers, Python can also manipulate text (represented by type [`str`](https://docs.python.org/3.15/library/stdtypes.html#text-sequence-type-str), so called "strings"). This includes characters like "`!`", words like "`rabbit`", names like "`Paris`", sentences like "`Got your back.`", etc. "`Yay! :)`". They can be enclosed in single quotes (`'...'`) or double quotes (`"..."`) with the same result [2].

```python
'spam eggs'  # single quotes
# Output: 'spam eggs'
"Paris rabbit got your back :)! Yay!"  # double quotes
# Output: 'Paris rabbit got your back :)! Yay!'
'1975'  # numbers enclosed in quotes are also strings
# Output: '1975'
```

To quote a quote, we need to "escape" it, by preceding it with `\`. Alternatively, we can use the other type of quotation marks:

```python
'doesn\'t'  # use \' to escape the single quote...
# Output: "doesn't"
"doesn't"  # ...or use double quotes instead
# Output: "doesn't"
'"Yes," they said.'
# Output: '"Yes," they said.'
"\"Yes,\" they said."
# Output: '"Yes," they said.'
'"Isn\'t," they said.'
# Output: '"Isn\'t," they said.'
```

In the Python shell, the string definition and output string may look different. The [`print()`](https://docs.python.org/3.15/library/functions.html#print) function produces a more readable output, by omitting the enclosing quotes and by printing escaped and special characters:

```python
s = 'First line.\nSecond line.'  # \n means newline
s  # without print(), special characters are included in the string
# Output: 'First line.\nSecond line.'
print(s)  # with print(), special characters are interpreted, so \n produces a new line
# Output: First line.
# Output: Second line.
```

If you don't want characters prefaced by `\` to be interpreted as special characters, you can use *raw strings* by adding an `r` before the first quote:

```python
print('C:\this\name')  # here \t means tab, \n means newline
# Output: C:      his
# Output: ame
print(r'C:\this\name')  # note the r before the quote
# Output: C:\this\name
```

Raw strings have a subtle limitation: a raw string cannot end with an odd number of `\` characters; see [this FAQ entry](https://docs.python.org/3.15/faq/programming.html#why-can-t-raw-strings-r-strings-end-with-a-backslash) for more information and workarounds.

String literals can span multiple lines. One way is using triple-quotes: `"""..."""` or `'''...'''`. End of lines are automatically included in the string, but it's possible to prevent this by adding a `\` at the end of the line. In the following example, the initial newline is not included:

```python
print("""\
Usage: thingy [OPTIONS]
     -h                        Display this usage message
     -H hostname               Hostname to connect to
""")
# Output: Usage: thingy [OPTIONS]
# Output:      -h                        Display this usage message
# Output:      -H hostname               Hostname to connect to

```

Strings can be concatenated (glued together) with the `+` operator, and repeated with `*`:

```python
# 3 times 'un', followed by 'ium'
3 * 'un' + 'ium'
# Output: 'unununium'
```

Two or more *string literals* (i.e. the ones enclosed between quotes) next to each other are automatically concatenated.

```python
'Py' 'thon'
# Output: 'Python'
```

This feature is particularly useful when you want to break long strings:

```python
text = ('Put several strings within parentheses '
        'to have them joined together.')
text
# Output: 'Put several strings within parentheses to have them joined together.'
```

This only works with two literals though, not with variables or expressions:

```python
prefix = 'Py'
prefix 'thon'  # can't concatenate a variable and a string literal
# Output:   File "<stdin>", line 1
# Output:     prefix 'thon'
# Output:            ^^^^^^
# Output: SyntaxError: invalid syntax
('un' * 3) 'ium'
# Output:   File "<stdin>", line 1
# Output:     ('un' * 3) 'ium'
# Output:                ^^^^^
# Output: SyntaxError: invalid syntax
```

If you want to concatenate variables or a variable and a literal, use `+`:

```python
prefix + 'thon'
# Output: 'Python'
```

Strings can be *indexed* (subscripted), with the first character having index 0. There is no separate character type; a character is simply a string of size one:

```python
word = 'Python'
word[0]  # character in position 0
# Output: 'P'
word[5]  # character in position 5
# Output: 'n'
```

Indices may also be negative numbers, to start counting from the right:

```python
word[-1]  # last character
# Output: 'n'
word[-2]  # second-last character
# Output: 'o'
word[-6]
# Output: 'P'
```

Note that since -0 is the same as 0, negative indices start from -1.

In addition to indexing, *slicing* is also supported. While indexing is used to obtain individual characters, *slicing* allows you to obtain substring:

```python
word[0:2]  # characters from position 0 (included) to 2 (excluded)
# Output: 'Py'
word[2:5]  # characters from position 2 (included) to 5 (excluded)
# Output: 'tho'
```

Slice indices have useful defaults; an omitted first index defaults to zero, an omitted second index defaults to the size of the string being sliced:

```python
word[:2]   # character from the beginning to position 2 (excluded)
# Output: 'Py'
word[4:]   # characters from position 4 (included) to the end
# Output: 'on'
word[-2:]  # characters from the second-last (included) to the end
# Output: 'on'
```

Note how the start is always included, and the end always excluded. This makes sure that `s[:i] + s[i:]` is always equal to `s`:

```python
word[:2] + word[2:]
# Output: 'Python'
word[:4] + word[4:]
# Output: 'Python'
```

One way to remember how slices work is to think of the indices as pointing *between* characters, with the left edge of the first character numbered 0. Then the right edge of the last character of a string of *n* characters has index *n*, for example:

```text
 +---+---+---+---+---+---+
 | P | y | t | h | o | n |
 +---+---+---+---+---+---+
 0   1   2   3   4   5   6
-6  -5  -4  -3  -2  -1
```

The first row of numbers gives the position of the indices 0...6 in the string; the second row gives the corresponding negative indices. The slice from *i* to *j* consists of all characters between the edges labeled *i* and *j*, respectively.

For non-negative indices, the length of a slice is the difference of the indices, if both are within bounds. For example, the length of `word[1:3]` is 2.

Attempting to use an index that is too large will result in an error:

```python
word[42]  # word only has 6 characters
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 1, in <module>
# Output: IndexError: string index out of range
```

However, out of range slice indexes are handled gracefully when used for slicing:

```python
word[4:42]
# Output: 'on'
word[42:]
# Output: ''
```

Python strings cannot be changed — they are [immutable](https://docs.python.org/3.15/glossary.html#term-immutable). Therefore, assigning to an indexed position in the string results in an error:

```python
word[0] = 'J'
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 1, in <module>
# Output: TypeError: 'str' object does not support item assignment
word[2:] = 'py'
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 1, in <module>
# Output: TypeError: 'str' object does not support item assignment
```

If you need a different string, you should create a new one:

```python
'J' + word[1:]
# Output: 'Jython'
word[:2] + 'py'
# Output: 'Pypy'
```

The built-in function [`len()`](https://docs.python.org/3.15/library/functions.html#len) returns the length of a string:

```python
s = 'supercalifragilisticexpialidocious'
len(s)
# Output: 34
```

### 3.1.3. Lists

Python knows a number of *compound* data types, used to group together other values. The most versatile is the *list*, which can be written as a list of comma-separated values (items) between square brackets. Lists might contain items of different types, but usually the items all have the same type.

```python
squares = [1, 4, 9, 16, 25]
squares
# Output: [1, 4, 9, 16, 25]
```

Like strings (and all other built-in [sequence](https://docs.python.org/3.15/glossary.html#term-sequence) types), lists can be indexed and sliced:

```python
squares[0]  # indexing returns the item
# Output: 1
squares[-1]
# Output: 25
squares[-3:]  # slicing returns a new list
# Output: [9, 16, 25]
```

Lists also support operations like concatenation:

```python
squares + [36, 49, 64, 81, 100]
# Output: [1, 4, 9, 16, 25, 36, 49, 64, 81, 100]
```

Unlike strings, which are [immutable](https://docs.python.org/3.15/glossary.html#term-immutable), lists are a [mutable](https://docs.python.org/3.15/glossary.html#term-mutable) type, i.e. it is possible to change their content:

```python
cubes = [1, 8, 27, 65, 125]  # something's wrong here
4 ** 3  # the cube of 4 is 64, not 65!
# Output: 64
cubes[3] = 64  # replace the wrong value
cubes
# Output: [1, 8, 27, 64, 125]
```

You can also add new items at the end of the list, by using the [`list.append()`](https://docs.python.org/3.15/library/stdtypes.html#list.append) *method* (we will see more about methods later):

```python
cubes.append(216)  # add the cube of 6
cubes.append(7 ** 3)  # and the cube of 7
cubes
# Output: [1, 8, 27, 64, 125, 216, 343]
```

Simple assignment in Python never copies data. When you assign a list to a variable, the variable refers to the *existing list*. Any changes you make to the list through one variable will be seen through all other variables that refer to it.:

```python
rgb = ["Red", "Green", "Blue"]
rgba = rgb
id(rgb) == id(rgba)  # they refer to the same object
# Output: True
rgba.append("Alph")
rgb
# Output: ['Red', 'Green', 'Blue', 'Alph']
```

All slice operations return a new list containing the requested elements. This means that the following slice returns a [shallow copy](https://docs.python.org/3.15/glossary.html#term-shallow-copy) of the list:

```python
correct_rgba = rgba[:]
correct_rgba[-1] = "Alpha"
correct_rgba
# Output: ['Red', 'Green', 'Blue', 'Alpha']
rgba
# Output: ['Red', 'Green', 'Blue', 'Alph']
```

Assignment to slices is also possible, and this can even change the size of the list or clear it entirely:

```python
letters = ['a', 'b', 'c', 'd', 'e', 'f', 'g']
letters
# Output: ['a', 'b', 'c', 'd', 'e', 'f', 'g']
# replace some values
letters[2:5] = ['C', 'D', 'E']
letters
# Output: ['a', 'b', 'C', 'D', 'E', 'f', 'g']
# now remove them
letters[2:5] = []
letters
# Output: ['a', 'b', 'f', 'g']
# clear the list by replacing all the elements with an empty list
letters[:] = []
letters
# Output: []
```

The built-in function [`len()`](https://docs.python.org/3.15/library/functions.html#len) also applies to lists:

```python
letters = ['a', 'b', 'c', 'd']
len(letters)
# Output: 4
```

It is possible to nest lists (create lists containing other lists), for example:

```python
a = ['a', 'b', 'c']
n = [1, 2, 3]
x = [a, n]
x
# Output: [['a', 'b', 'c'], [1, 2, 3]]
x[0]
# Output: ['a', 'b', 'c']
x[0][1]
# Output: 'b'
```

## 3.2. First Steps Towards Programming

Of course, we can use Python for more complicated tasks than adding two and two together. For instance, we can write an initial sub-sequence of the [Fibonacci series](https://en.wikipedia.org/wiki/Fibonacci_sequence) as follows:

```python
# Fibonacci series:
# the sum of two elements defines the next
a, b = 0, 1
while a < 10:
    print(a)
    a, b = b, a+b

# Output: 0
# Output: 1
# Output: 1
# Output: 2
# Output: 3
# Output: 5
# Output: 8
```

This example introduces several new features.

- The first line contains a *multiple assignment*: the variables `a` and `b` simultaneously get the new values 0 and 1. On the last line this is used again, demonstrating that the expressions on the right-hand side are all evaluated first before any of the assignments take place. The right-hand side expressions are evaluated from the left to the right.

- The [`while`](https://docs.python.org/3.15/reference/compound_stmts.html#while) loop executes as long as the condition (here: `a < 10`) remains true. In Python, like in C, any non-zero integer value is true; zero is false. The condition may also be a string or list value, in fact any sequence; anything with a non-zero length is true, empty sequences are false. The test used in the example is a simple comparison. The standard comparison operators are written the same as in C: `<` (less than), `>` (greater than), `==` (equal to), `<=` (less than or equal to), `>=` (greater than or equal to) and `!=` (not equal to).

- The *body* of the loop is *indented*: indentation is Python's way of grouping statements. At the interactive prompt, you have to type a tab or space(s) for each indented line. In practice you will prepare more complicated input for Python with a text editor; all decent text editors have an auto-indent facility. When a compound statement is entered interactively, it must be followed by a blank line to indicate completion (since the parser cannot guess when you have typed the last line). Note that each line within a basic block must be indented by the same amount.

- The [`print()`](https://docs.python.org/3.15/library/functions.html#print) function writes the value of the argument(s) it is given. It differs from just writing the expression you want to write (as we did earlier in the calculator examples) in the way it handles multiple arguments, floating point quantities, and strings. Strings are printed without quotes, and a space is inserted between items, so you can format things nicely, like this:

  ```python
  >>> i = 256*256
  >>> print('The value of i is', i)
  The value of i is 65536
  ```

  The keyword argument *end* can be used to avoid the newline after the output, or end the output with a different string:

  ```python
  >>> a, b = 0, 1
  >>> while a < 1000:
  ...     print(a, end=',')
  ...     a, b = b, a+b
  ...
  0,1,1,2,3,5,8,13,21,34,55,89,144,233,377,610,987,
  ```

## Notes

[1] Since `**` has higher precedence than `-`, `-3**2` will be interpreted as `-(3**2)` and thus result in `-9`. To avoid this and get `9`, you can use `(-3)**2`.

[2] Unlike other languages, special characters such as `\n` have the same meaning with both single (`'...'`) and double (`"..."`) quotes. The only difference between the two is that within single quotes you don't need to escape `"` (but you have to escape `'`) and vice versa.
