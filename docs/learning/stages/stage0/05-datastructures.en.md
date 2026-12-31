# Stage 0 Python Learning · 05: 5. Data Structures

> Reference: [Python official tutorial 3.15 · 5. Data Structures](https://docs.python.org/3.15/tutorial/datastructures.html), produced by the Python Software Foundation (PSF License); the following is the official body text verbatim. Companion code: `python-lab/05-datastructures/main.py`.

## Section Goals

- Use the common list methods proficiently, and be able to implement a stack with a list and a queue with `collections.deque`;
- Be able to write list comprehensions and nested list comprehensions, and understand unpacking in lists and comprehensions;
- Understand the uses and suitable scenarios of the `del` statement, tuples and sequences, sets, and dictionaries;
- Master looping techniques such as `items()`, `enumerate()`, `zip()`, `reversed()`, and `sorted()`;
- Understand more on conditions (short-circuit evaluation, chained comparisons) and lexicographical comparison of sequences.

This chapter describes some things you've learned about already in more detail, and adds some new things as well.

## 5.1. More on Lists

The [list](https://docs.python.org/3.15/library/stdtypes.html#list) data type has some more methods. Here are all of the methods of list objects:

`list.append(value, /)`

Add an item to the end of the list. Similar to `a[len(a):] = [x]`.

`list.extend(iterable, /)`

Extend the list by appending all the items from the iterable. Similar to `a[len(a):] = iterable`.

`list.insert(index, value, /)`

Insert an item at a given position. The first argument is the index of the element before which to insert, so `a.insert(0, x)` inserts at the front of the list, and `a.insert(len(a), x)` is equivalent to `a.append(x)`.

`list.remove(value, /)`

Remove the first item from the list whose value is equal to *value*. It raises a [`ValueError`](https://docs.python.org/3.15/library/exceptions.html#ValueError) if there is no such item.

`list.pop(index=-1, /)`

Remove the item at the given position in the list, and return it. If no index is specified, `a.pop()` removes and returns the last item in the list. It raises an [`IndexError`](https://docs.python.org/3.15/library/exceptions.html#IndexError) if the list is empty or the index is outside the list range.

`list.clear()`

Remove all items from the list. Similar to `del a[:]`.

`list.index(value[, start[, stop]])`

Return zero-based index in the list of the first item whose value is equal to *value*. Raises a [`ValueError`](https://docs.python.org/3.15/library/exceptions.html#ValueError) if there is no such item.

The optional arguments *start* and *end* are interpreted as in the slice notation and are used to limit the search to a particular subsequence of the list. The returned index is computed relative to the beginning of the full sequence rather than the *start* argument.

`list.count(value, /)`

Return the number of times *value* appears in the list.

`list.sort(*, key=None, reverse=False)`

Sort the items of the list in place (the arguments can be used for sort customization, see [`sorted()`](https://docs.python.org/3.15/library/functions.html#sorted) for their explanation).

`list.reverse()`

Reverse the elements of the list in place.

`list.copy()`

Return a shallow copy of the list. Similar to `a[:]`.

An example that uses most of the list methods:

```python
fruits = ['orange', 'apple', 'pear', 'banana', 'kiwi', 'apple', 'banana']
fruits.count('apple')
# Output: 2
fruits.count('tangerine')
# Output: 0
fruits.index('banana')
# Output: 3
fruits.index('banana', 4)  # Find next banana starting a position 4
# Output: 6
fruits.reverse()
fruits
# Output: ['banana', 'apple', 'kiwi', 'banana', 'pear', 'apple', 'orange']
fruits.append('grape')
fruits
# Output: ['banana', 'apple', 'kiwi', 'banana', 'pear', 'apple', 'orange', 'grape']
fruits.sort()
fruits
# Output: ['apple', 'apple', 'banana', 'banana', 'grape', 'kiwi', 'orange', 'pear']
fruits.pop()
# Output: 'pear'
```

You might have noticed that methods like `insert`, `remove` or `sort` that only modify the list have no return value printed -- they return the default `None`. This is a design principle for all mutable data structures in Python.

Another thing you might notice is that not all data can be sorted or compared. For instance, `[None, 'hello', 10]` doesn't sort because integers can't be compared to strings and `None` can't be compared to other types. Also, there are some types that don't have a defined ordering relation. For example, `3+4j < 5+7j` isn't a valid comparison.

### 5.1.1. Using Lists as Stacks

The list methods make it very easy to use a list as a stack, where the last element added is the first element retrieved ("last-in, first-out"). To add an item to the top of the stack, use [`append()`](https://docs.python.org/3.15/library/stdtypes.html#list.append). To retrieve an item from the top of the stack, use [`pop()`](https://docs.python.org/3.15/library/stdtypes.html#list.pop) without an explicit index. For example:

```python
stack = [3, 4, 5]
stack.append(6)
stack.append(7)
stack
# Output: [3, 4, 5, 6, 7]
stack.pop()
# Output: 7
stack
# Output: [3, 4, 5, 6]
stack.pop()
# Output: 6
stack.pop()
# Output: 5
stack
# Output: [3, 4]
```

### 5.1.2. Using Lists as Queues

It is also possible to use a list as a queue, where the first element added is the first element retrieved ("first-in, first-out"); however, lists are not efficient for this purpose. While appends and pops from the end of list are fast, doing inserts or pops from the beginning of a list is slow (because all of the other elements have to be shifted by one). See [Time Complexity](https://docs.python.org/3.15/moin/TimeComplexity) for details.

To implement a queue, use [`collections.deque`](https://docs.python.org/3.15/library/collections.html#collections.deque) which was designed to have fast appends and pops from both ends. For example:

```python
from collections import deque
queue = deque(["Eric", "John", "Michael"])
queue.append("Terry")           # Terry arrives
queue.append("Graham")          # Graham arrives
queue.popleft()                 # The first to arrive now leaves
# Output: 'Eric'
queue.popleft()                 # The second to arrive now leaves
# Output: 'John'
queue                           # Remaining queue in order of arrival
# Output: deque(['Michael', 'Terry', 'Graham'])
```

### 5.1.3. List Comprehensions

List comprehensions provide a concise way to create lists. Common applications are to make new lists where each element is the result of some operations applied to each member of another sequence or iterable, or to create a subsequence of those elements that satisfy a certain condition.

For example, assume we want to create a list of squares, like:

```python
squares = []
for x in range(10):
    squares.append(x**2)

squares
# Output: [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]
```

Note that this creates (or overwrites) a variable named `x` that still exists after the loop completes. We can calculate the list of squares without any side effects using:

```python
squares = list(map(lambda x: x**2, range(10)))
```

or, equivalently:

```python
squares = [x**2 for x in range(10)]
```

which is more concise and readable.

A list comprehension consists of brackets containing an expression followed by a `for` clause, then zero or more `for` or `if` clauses. The result will be a new list resulting from evaluating the expression in the context of the `for` and `if` clauses which follow it. For example, this listcomp combines the elements of two lists if they are not equal:

```python
[(x, y) for x in [1,2,3] for y in [3,1,4] if x != y]
# Output: [(1, 3), (1, 4), (2, 3), (2, 1), (2, 4), (3, 1), (3, 4)]
```

which is equivalent to:

```python
combs = []
for x in [1,2,3]:
    for y in [3,1,4]:
        if x != y:
            combs.append((x, y))

combs
# Output: [(1, 3), (1, 4), (2, 3), (2, 1), (2, 4), (3, 1), (3, 4)]
```

Note how the order of the [`for`](https://docs.python.org/3.15/reference/compound_stmts.html#for) and [`if`](https://docs.python.org/3.15/reference/compound_stmts.html#if) statements is the same in both these snippets.

If the expression is a tuple (e.g. the `(x, y)` in the previous example), it must be parenthesized.:

```python
vec = [-4, -2, 0, 2, 4]
# create a new list with the values doubled
[x*2 for x in vec]
# Output: [-8, -4, 0, 4, 8]
# filter the list to exclude negative numbers
[x for x in vec if x >= 0]
# Output: [0, 2, 4]
# apply a function to all the elements
[abs(x) for x in vec]
# Output: [4, 2, 0, 2, 4]
# call a method on each element
freshfruit = ['  banana', '  loganberry ', 'passion fruit  ']
[weapon.strip() for weapon in freshfruit]
# Output: ['banana', 'loganberry', 'passion fruit']
# create a list of 2-tuples like (number, square)
[(x, x**2) for x in range(6)]
# Output: [(0, 0), (1, 1), (2, 4), (3, 9), (4, 16), (5, 25)]
# the tuple must be parenthesized, otherwise an error is raised
[x, x**2 for x in range(6)]
# Output:   File "<stdin>", line 1
# Output:     [x, x**2 for x in range(6)]
# Output:      ^^^^^^^
# Output: SyntaxError: did you forget parentheses around the comprehension target?
# use two 'for's to flatten a nested list
vec = [[1,2,3], [4,5,6], [7,8,9]]
[num for elem in vec for num in elem]
# Output: [1, 2, 3, 4, 5, 6, 7, 8, 9]
```

List comprehensions can contain complex expressions and nested functions:

```python
from math import pi
[str(round(pi, i)) for i in range(1, 6)]
# Output: ['3.1', '3.14', '3.142', '3.1416', '3.14159']
```

### 5.1.4. Nested List Comprehensions

The initial expression in a list comprehension can be any arbitrary expression, including another list comprehension.

Consider the following example of a 3x4 matrix implemented as a list of 3 lists of length 4:

```python
matrix = [
    [1, 2, 3, 4],
    [5, 6, 7, 8],
    [9, 10, 11, 12],
]
```

The following list comprehension will transpose rows and columns:

```python
[[row[i] for row in matrix] for i in range(4)]
# Output: [[1, 5, 9], [2, 6, 10], [3, 7, 11], [4, 8, 12]]
```

As we saw in the previous section, the nested listcomp is evaluated in the context of the [`for`](https://docs.python.org/3.15/reference/compound_stmts.html#for) that follows it, so this example is equivalent to:

```python
transposed = []
for i in range(4):
    transposed.append([row[i] for row in matrix])

transposed
# Output: [[1, 5, 9], [2, 6, 10], [3, 7, 11], [4, 8, 12]]
```

Which, in turn, is same as:

```python
transposed = []
for i in range(4):
    # the following 3 lines implement the nested listcomp
    transposed_row = []
    for row in matrix:
        transposed_row.append(row[i])
    transposed.append(transposed_row)

transposed
# Output: [[1, 5, 9], [2, 6, 10], [3, 7, 11], [4, 8, 12]]
```

In the real world, you should prefer built-in functions to complex flow statements. The [`zip()`](https://docs.python.org/3.15/library/functions.html#zip) function would do a great job for this use case:

```python
list(zip(*matrix))
# Output: [(1, 5, 9), (2, 6, 10), (3, 7, 11), (4, 8, 12)]
```

See [Unpacking Argument Lists](https://docs.python.org/3.15/tutorial/controlflow.html#unpacking-argument-lists) for details on the asterisk in this line.

### 5.1.5. Unpacking in lists and list comprehensions

The section on [Unpacking Argument Lists](https://docs.python.org/3.15/tutorial/controlflow.html#unpacking-argument-lists) described how to use `*` to "unpack" the elements of an iterable, providing each element separately as an argument to a function. Unpacking can also be used in other situations, for example when creating a list. When specifying the elements of a list, prefixing an expression with `*` will unpack the result of that expression, adding each of its elements individually to the list we are creating:

```python
x = [1, 2, 3]
[0, *x, 4, 5, 6]
# Output: [0, 1, 2, 3, 4, 5, 6]
```

This only works if the expression after the `*` evaluates to an iterable; trying to unpack a non-iterable will raise an exception:

```python
x = 1
[0, *x, 2, 3, 4]
# Output: Traceback (most recent call last):
# Output:   File "<python-input-1>", line 1, in <module>
# Output:     [0, *x, 2, 3, 4]
# Output: TypeError: Value after * must be an iterable, not int
```

Unpacking can also be used in list comprehensions, as a way to build a new list representing the concatenation of an arbitrary number of iterables:

```python
x = [[1, 2, 3], [4, 5, 6], [], [7], [8, 9]]
[*element for element in x]
# Output: [1, 2, 3, 4, 5, 6, 7, 8, 9]
```

Note that the result is that each element from `x` is unpacked. This works for any iterable, not just lists:

```python
x = [[1, 2, 3], 'cat', {'spam': 'eggs'}]
[*element for element in x]
# Output: [1, 2, 3, 'c', 'a', 't', 'spam']
```

But if the objects in `x` are not iterable, the expression will again raise an exception.

## 5.2. The `del` statement

There is a way to remove an item from a list given its index instead of its value: the [`del`](https://docs.python.org/3.15/reference/simple_stmts.html#del) statement. This differs from the [`pop()`](https://docs.python.org/3.15/library/stdtypes.html#list.pop) method which returns a value. The `del` statement can also be used to remove slices from a list or clear the entire list (which we did earlier by assignment of an empty list to the slice). For example:

```python
a = [-1, 1, 66.25, 333, 333, 1234.5]
del a[0]
a
# Output: [1, 66.25, 333, 333, 1234.5]
del a[2:4]
a
# Output: [1, 66.25, 1234.5]
del a[:]
a
# Output: []
```

[`del`](https://docs.python.org/3.15/reference/simple_stmts.html#del) can also be used to delete entire variables:

```python
del a
```

Referring to the name `a` hereafter is an error (at least until another value is assigned to it). We will find other uses for [`del`](https://docs.python.org/3.15/reference/simple_stmts.html#del) later.

## 5.3. Tuples and Sequences

We saw that lists and strings have many common properties, such as indexing and slicing operations. They are two examples of *sequence* data types (see [Sequence Types --- list, tuple, range](https://docs.python.org/3.15/library/stdtypes.html#sequence-types-list-tuple-range)). Since Python is an evolving language, other sequence data types may be added. There is also one other standard sequence data type: the *tuple*.

A tuple consists of a number of values separated by commas, for instance:

```python
t = 12345, 54321, 'hello!'
t[0]
# Output: 12345
t
# Output: (12345, 54321, 'hello!')
# Tuples may be nested:
u = t, (1, 2, 3, 4, 5)
u
# Output: ((12345, 54321, 'hello!'), (1, 2, 3, 4, 5))
# Tuples are immutable:
t[0] = 88888
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 1, in <module>
# Output: TypeError: 'tuple' object does not support item assignment
# but they can contain mutable objects:
v = ([1, 2, 3], [3, 2, 1])
v
# Output: ([1, 2, 3], [3, 2, 1])
# they support unpacking like lists:
x = [1, 2, 3]
0, *x, 4
# Output: (0, 1, 2, 3, 4)
```

As you see, on output tuples are always enclosed in parentheses, so that nested tuples are interpreted correctly; they may be input with or without surrounding parentheses, although often parentheses are necessary anyway (if the tuple is part of a larger expression). It is not possible to assign to the individual items of a tuple, although it is possible to create tuples which contain mutable objects, such as lists.

Though tuples may seem similar to lists, they are often used in different situations and for different purposes. Tuples are [immutable](https://docs.python.org/3.15/glossary.html#term-immutable), and usually contain a heterogeneous sequence of elements that are accessed via unpacking (see later in this section) or indexing (or even by attribute in the case of [`namedtuples`](https://docs.python.org/3.15/library/collections.html#collections.namedtuple)). Lists are [mutable](https://docs.python.org/3.15/glossary.html#term-mutable), and their elements are usually homogeneous and are accessed by iterating over the list.

A special problem is the construction of tuples containing 0 or 1 items: the syntax has some extra quirks to accommodate these. Empty tuples are constructed by an empty pair of parentheses; a tuple with one item is constructed by following a value with a comma (it is not sufficient to enclose a single value in parentheses). Ugly, but effective. For example:

```python
empty = ()
singleton = 'hello',    # <-- note trailing comma
len(empty)
# Output: 0
len(singleton)
# Output: 1
singleton
# Output: ('hello',)
```

The statement `t = 12345, 54321, 'hello!'` is an example of *tuple packing*: the values `12345`, `54321` and `'hello!'` are packed together in a tuple. The reverse operation is also possible:

```python
x, y, z = t
```

This is called, appropriately enough, *sequence unpacking* and works for any sequence on the right-hand side. Sequence unpacking requires that there are as many variables on the left side of the equals sign as there are elements in the sequence. Note that multiple assignment is really just a combination of tuple packing and sequence unpacking.

## 5.4. Sets

Python also includes a data type for [sets](https://docs.python.org/3.15/library/stdtypes.html#set-types-set-frozenset). A set is an unordered collection with no duplicate elements. Basic uses include membership testing and eliminating duplicate entries. Set objects also support mathematical operations like union, intersection, difference, and symmetric difference.

Curly braces or the [`set()`](https://docs.python.org/3.15/library/functions.html#func-set) function can be used to create sets. Note: to create an empty set you have to use `set()`, not `{}`; the latter creates an empty dictionary, a data structure that we discuss in the next section.

Since sets are unordered, when you iterate over them or print them, the elements may appear in an order that is not what you expect.

Here is a brief demonstration:

```python
basket = {'apple', 'orange', 'apple', 'pear', 'orange', 'banana'}
print(basket)                      # show that duplicates have been removed
# Output: {'orange', 'banana', 'pear', 'apple'}
'orange' in basket                 # fast membership testing
# Output: True
'crabgrass' in basket
# Output: False
# demonstrate set operations on unique letters from two words

a = set('abracadabra')
b = set('alacazam')
a                                  # unique letters in a
# Output: {'a', 'r', 'b', 'c', 'd'}
a - b                              # letters in a but not in b
# Output: {'r', 'd', 'b'}
a | b                              # letters in a or b or both
# Output: {'a', 'c', 'r', 'd', 'b', 'm', 'z', 'l'}
a & b                              # letters in both a and b
# Output: {'a', 'c'}
a ^ b                              # letters in a or b but not both
# Output: {'r', 'd', 'b', 'm', 'z', 'l'}
```

Similarly to list comprehensions, set comprehensions are also supported, including comprehensions with unpacking:

```python
a = {x for x in 'abracadabra' if x not in 'abc'}
a
# Output: {'r', 'd'}
fruits = [{'apple', 'avocado', 'apricot'}, {'banana', 'blueberry'}]
{*fruit for fruit in fruits}
# Output: {'blueberry', 'banana', 'avocado', 'apple', 'apricot'}
```

## 5.5. Dictionaries

Another useful data type built into Python is the *dictionary* (see [Mapping Types --- dict, frozendict](https://docs.python.org/3.15/library/stdtypes.html#mapping-types-dict)). Dictionaries are sometimes found in other languages as "associative memories" or "associative arrays". Unlike sequences, which are indexed by a range of numbers, dictionaries are indexed by *keys*, which can be any immutable type; strings and numbers can always be keys. Tuples can be used as keys if they contain only strings, numbers, or tuples; if a tuple contains any mutable object either directly or indirectly, it cannot be used as a key. You can't use lists as keys, since lists can be modified in place using index assignments, slice assignments, or methods like [`append()`](https://docs.python.org/3.15/library/stdtypes.html#list.append) and [`extend()`](https://docs.python.org/3.15/library/stdtypes.html#list.extend).

It is best to think of a dictionary as a set of *key: value* pairs, with the requirement that the keys are unique (within one dictionary). A pair of braces creates an empty dictionary: `{}`. Placing a comma-separated list of key:value pairs within the braces adds initial key:value pairs to the dictionary; this is also the way dictionaries are written on output.

The main operations on a dictionary are storing a value with some key and extracting the value given the key. It is also possible to delete a key:value pair with `del`. If you store using a key that is already in use, the old value associated with that key is forgotten.

Attempting to extract a value using a non-existent key via subscripting (`d[key]`) raises a [`KeyError`](https://docs.python.org/3.15/library/exceptions.html#KeyError). To avoid this error when trying to access a key that might not exist, use the [`get()`](https://docs.python.org/3.15/library/stdtypes.html#dict.get) method instead, which returns `None` (or a specified default value) when the key is not in the dictionary.

Performing `list(d)` on a dictionary returns a list of all the keys used in the dictionary, in insertion order (if you want it sorted, just use `sorted(d)` instead). To check whether a single key is in the dictionary, use the [`in`](https://docs.python.org/3.15/reference/expressions.html#in) keyword.

Here is a small example using a dictionary:

```python
tel = {'jack': 4098, 'sape': 4139}
tel['guido'] = 4127
tel
# Output: {'jack': 4098, 'sape': 4139, 'guido': 4127}
tel['jack']
# Output: 4098
tel['irv']
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 1, in <module>
# Output: KeyError: 'irv'
print(tel.get('irv'))
# Output: None
del tel['sape']
tel['irv'] = 4127
tel
# Output: {'jack': 4098, 'guido': 4127, 'irv': 4127}
list(tel)
# Output: ['jack', 'guido', 'irv']
sorted(tel)
# Output: ['guido', 'irv', 'jack']
'guido' in tel
# Output: True
'jack' not in tel
# Output: False
```

The [`dict()`](https://docs.python.org/3.15/library/functions.html#func-dict) constructor builds dictionaries directly from sequences of key-value pairs:

```python
dict([('sape', 4139), ('guido', 4127), ('jack', 4098)])
# Output: {'sape': 4139, 'guido': 4127, 'jack': 4098}
```

In addition, dict comprehensions can be used to create dictionaries from arbitrary key and value expressions:

```python
{x: x**2 for x in (2, 4, 6)}
# Output: {2: 4, 4: 16, 6: 36}
```

And dict unpacking (via `**`) can be used to merge multiple dictionaries:

```python
odds = {i: i**2 for i in (1, 3, 5)}
evens = {i: i**2 for i in (2, 4, 6)}
{**odds, **evens}
# Output: {1: 1, 3: 9, 5: 25, 2: 4, 4: 16, 6: 36}
all_values = [odds, evens, {0: 0}]
{**i for i in all_values}
# Output: {1: 1, 3: 9, 5: 25, 2: 4, 4: 16, 6: 36, 0: 0}
```

When the keys are simple strings, it is sometimes easier to specify pairs using keyword arguments:

```python
dict(sape=4139, guido=4127, jack=4098)
# Output: {'sape': 4139, 'guido': 4127, 'jack': 4098}
```

## 5.6. Looping Techniques

When looping through dictionaries, the key and corresponding value can be retrieved at the same time using the [`items()`](https://docs.python.org/3.15/library/stdtypes.html#dict.items) method.

```python
knights = {'gallahad': 'the pure', 'robin': 'the brave'}
for k, v in knights.items():
    print(k, v)

# Output: gallahad the pure
# Output: robin the brave
```

When looping through a sequence, the position index and corresponding value can be retrieved at the same time using the [`enumerate()`](https://docs.python.org/3.15/library/functions.html#enumerate) function.

```python
for i, v in enumerate(['tic', 'tac', 'toe']):
    print(i, v)

# Output: 0 tic
# Output: 1 tac
# Output: 2 toe
```

To loop over two or more sequences at the same time, the entries can be paired with the [`zip()`](https://docs.python.org/3.15/library/functions.html#zip) function.

```python
questions = ['name', 'quest', 'favorite color']
answers = ['lancelot', 'the holy grail', 'blue']
for q, a in zip(questions, answers):
    print('What is your {0}?  It is {1}.'.format(q, a))

# Output: What is your name?  It is lancelot.
# Output: What is your quest?  It is the holy grail.
# Output: What is your favorite color?  It is blue.
```

To loop over a sequence in reverse, first specify the sequence in a forward direction and then call the [`reversed()`](https://docs.python.org/3.15/library/functions.html#reversed) function.

```python
for i in reversed(range(1, 10, 2)):
    print(i)

# Output: 9
# Output: 7
# Output: 5
# Output: 3
# Output: 1
```

To loop over a sequence in sorted order, use the [`sorted()`](https://docs.python.org/3.15/library/functions.html#sorted) function which returns a new sorted list while leaving the source unaltered.

```python
basket = ['apple', 'orange', 'apple', 'pear', 'orange', 'banana']
for i in sorted(basket):
    print(i)

# Output: apple
# Output: apple
# Output: banana
# Output: orange
# Output: orange
# Output: pear
```

Using [`set()`](https://docs.python.org/3.15/library/functions.html#func-set) on a sequence eliminates duplicate elements. The use of [`sorted()`](https://docs.python.org/3.15/library/functions.html#sorted) in combination with `set()` over a sequence is an idiomatic way to loop over unique elements of the sequence in sorted order.

```python
basket = ['apple', 'orange', 'apple', 'pear', 'orange', 'banana']
for f in sorted(set(basket)):
    print(f)

# Output: apple
# Output: banana
# Output: orange
# Output: pear
```

It is sometimes tempting to change a list while you are looping over it; however, it is often simpler and safer to create a new list instead:

```python
import math
raw_data = [56.2, float('NaN'), 51.7, 55.3, 52.5, float('NaN'), 47.8]
filtered_data = []
for value in raw_data:
    if not math.isnan(value):
        filtered_data.append(value)

filtered_data
# Output: [56.2, 51.7, 55.3, 52.5, 47.8]
```

## 5.7. More on Conditions

The conditions used in `while` and `if` statements can contain any operators, not just comparisons.

The comparison operators `in` and `not in` check whether a value occurs (does not occur) in a container. The operators `is` and `is not` compare whether two objects are really the same object. All comparison operators have the same priority, which is lower than that of any numerical operator.

Comparisons can be chained. For example, `a < b == c` tests whether `a` is less than `b` and moreover `b` equals `c`.

Comparisons may be combined using the Boolean operators `and` and `or`, and the outcome of comparisons (or of any other Boolean expressions) may be negated with `not`. These have lower priorities than comparison operators; between them, `not` has the highest priority and `or` the lowest, so that `A and not B or C` is equivalent to `(A and (not B)) or C`. As always, parentheses can be used to express the desired composition.

The Boolean operators `and` and `or` are so-called *short-circuit* operators: their arguments are evaluated from left to right, and evaluation stops as soon as the outcome is determined. For example, if `A` and `C` are true but `B` is false, `A and B and C` does not evaluate the expression `C`. When used as a general value and not as a Boolean, the return value of a short-circuit operator is the last evaluated argument.

It is possible to assign the result of a comparison or other Boolean expression to a variable. For example,

```python
string1, string2, string3 = '', 'Trondheim', 'Hammer Dance'
non_null = string1 or string2 or string3
non_null
# Output: 'Trondheim'
```

Note that, unlike C, assignment inside expressions must be done explicitly with the [walrus operator](https://docs.python.org/3.15/reference/expressions.html#assignment-expressions) `:=`. This avoids a common class of problems encountered in C programs: typing `=` in an expression when `==` was intended.

## 5.8. Comparing Sequences and Other Types

Sequence objects may be compared to other objects with the same sequence type. The comparison uses *lexicographical* ordering: first the first two items are compared, and if they differ this determines the outcome of the comparison; if they are equal, the next two items are compared, and so on, until either sequence is exhausted. If two items to be compared are themselves sequences of the same type, the lexicographical comparison is carried out recursively. If all items of two sequences compare equal, the sequences are considered equal. If one sequence is an initial sub-sequence of the other, the shorter sequence is the smaller (lesser) one. Lexicographical ordering for strings uses the Unicode code point number to order individual characters. Some examples of comparisons between sequences of the same type:

```python
(1, 2, 3)              < (1, 2, 4)
[1, 2, 3]              < [1, 2, 4]
'ABC' < 'C' < 'Pascal' < 'Python'
(1, 2, 3, 4)           < (1, 2, 4)
(1, 2)                 < (1, 2, -1)
(1, 2, 3)             == (1.0, 2.0, 3.0)
(1, 2, ('aa', 'ab'))   < (1, 2, ('abc', 'a'), 4)
```

Note that comparing objects of different types with `<` or `>` is legal as long as the objects being compared have appropriate comparison methods. For example, mixed numeric types are compared by their numeric value, so 0 equals 0.0, etc. Otherwise, rather than providing an arbitrary ordering, the interpreter will raise a [`TypeError`](https://docs.python.org/3.15/library/exceptions.html#TypeError) exception.
