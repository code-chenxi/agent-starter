# Stage 0 Python Learning · 11: 11. Brief Tour of the Standard Library --- Part II

Official link: https://docs.python.org/3.15/tutorial/stdlib2.html (Python official tutorial 3.15, © Python Software Foundation, PSF License)

Companion code: `python-lab/11-stdlib2/main.py`

## Section Goals

- Be able to format output with `reprlib`, `pprint`, `textwrap`, and `locale`;
- Understand `string.Template` templates and `struct` binary record layouts;
- Know the uses and caveats of multithreading, logging, and weak references;
- Be able to work with lists and exact decimal numbers using `array`, `deque`, `bisect`, `heapq`, and `decimal`.

Part II covers more advanced modules that support professional programming needs. These modules rarely occur in small scripts.

## 11.1. Output Formatting

The [`reprlib`](https://docs.python.org/3.15/library/reprlib.html#module-reprlib) module provides a version of [`repr()`](https://docs.python.org/3.15/library/functions.html#repr) customized for abbreviated displays of large or deeply nested containers:

```python
import reprlib
reprlib.repr(set('supercalifragilisticexpialidocious'))
# Output: "{'a', 'c', 'd', 'e', 'f', 'g', ...}"
```

The [`pprint`](https://docs.python.org/3.15/library/pprint.html#module-pprint) module offers more sophisticated control over printing both built-in and user defined objects in a way that is readable by the interpreter. When the result is longer than one line, the "pretty printer" adds line breaks and indentation to more clearly reveal data structure:

```python
import pprint
t = [[[['black', 'cyan'], 'white', ['green', 'red']], [['magenta',
    'yellow'], 'blue']]]

pprint.pprint(t, width=30)
# Output: [[[['black', 'cyan'],
# Output:    'white',
# Output:    ['green', 'red']],
# Output:   [['magenta', 'yellow'],
# Output:    'blue']]]
```

The [`textwrap`](https://docs.python.org/3.15/library/textwrap.html#module-textwrap) module formats paragraphs of text to fit a given screen width:

```python
import textwrap
doc = """The wrap() method is just like fill() except that it returns
a list of strings instead of one big string with newlines to separate
the wrapped lines."""

print(textwrap.fill(doc, width=40))
# Output: The wrap() method is just like fill()
# Output: except that it returns a list of strings
# Output: instead of one big string with newlines
# Output: to separate the wrapped lines.
```

The [`locale`](https://docs.python.org/3.15/library/locale.html#module-locale) module accesses a database of specific cultural data formats. The locale module's format function includes a grouping attribute which gives a direct way of formatting numbers with group separators:

```python
import locale
locale.setlocale(locale.LC_ALL, 'English_United States.1252')
# Output: 'English_United States.1252'
conv = locale.localeconv()          # get a mapping of conventions
x = 1234567.8
locale.format_string("%d", x, grouping=True)
# Output: '1,234,567'
locale.format_string("%s%.*f", (conv['currency_symbol'],
                     conv['frac_digits'], x), grouping=True)
# Output: '$1,234,567.80'
```

## 11.2. Templating

The [`string`](https://docs.python.org/3.15/library/string.html#module-string) module includes a versatile [`Template`](https://docs.python.org/3.15/library/string.html#string.Template) class with a simplified syntax suitable for editing by end-users. This allows users to customize their applications without having to alter the application.

The formatting uses placeholder names formed by `$` with valid Python identifiers (alphanumeric characters and underscores). Braces allow the placeholder to be followed by more alphanumeric letters with no intervening spaces. Write `$$` to create a single escaped `$`:

```python
from string import Template
t = Template('${village}folk send $$10 to $cause.')
t.substitute(village='Nottingham', cause='the ditch fund')
# Output: 'Nottinghamfolk send $10 to the ditch fund.'
```

The [`substitute()`](https://docs.python.org/3.15/library/string.html#string.Template.substitute) method raises a [`KeyError`](https://docs.python.org/3.15/library/exceptions.html#KeyError) when a placeholder is not supplied in a dictionary or a keyword argument. For mail-merge style applications, user supplied data may be incomplete and the [`safe_substitute()`](https://docs.python.org/3.15/library/string.html#string.Template.safe_substitute) method may be more appropriate — it will leave placeholders unchanged when data is missing.

```python
t = Template('Return the $item to $owner.')
d = dict(item='unladen swallow')
t.substitute(d)
# Output: Traceback (most recent call last):
# Output:   ...
# Output: KeyError: 'owner'
t.safe_substitute(d)
# Output: 'Return the unladen swallow to $owner.'
```

Template subclasses can specify a custom delimiter. For example, a photo browser for a batch rename facility might choose to use percent signs for placeholders for the date, sequence number, or file format:

```python
import time, os.path
photofiles = ['img_1074.jpg', 'img_1076.jpg', 'img_1077.jpg']
class BatchRename(Template):
    delimiter = '%'

fmt = input('Enter rename style (%d-date %n-seqnum %f-format):  ')
# Output: Enter rename style (%d-date %n-seqnum %f-format):  Ashley_%n%f
t = BatchRename(fmt)
date = time.strftime('%d%b%y')
for i, filename in enumerate(photofiles):
    base, ext = os.path.splitext(filename)
    newname = t.substitute(d=date, n=i, f=ext)
    print('{0} --> {1}'.format(filename, newname))
# Output: img_1074.jpg --> Ashley_0.jpg
# Output: img_1076.jpg --> Ashley_1.jpg
# Output: img_1077.jpg --> Ashley_2.jpg
```

Another application for templating is separating program logic from the details of multiple output formats. This makes it possible to substitute custom templates for XML files, plain text reports, and HTML web reports.

## 11.3. Working with Binary Data Record Layouts

The [`struct`](https://docs.python.org/3.15/library/struct.html#module-struct) module provides [`pack()`](https://docs.python.org/3.15/library/struct.html#struct.pack) and [`unpack()`](https://docs.python.org/3.15/library/struct.html#struct.unpack) functions for working with variable length binary record formats. The following example shows how to loop through the header information in a ZIP file without using the [`zipfile`](https://docs.python.org/3.15/library/zipfile.html#module-zipfile) module. The pack codes `"H"` and `"I"` represent two and four byte unsigned numbers respectively. The `"<"` indicates that they are standard size and in little-endian byte order:

```python
import struct

with open('myfile.zip', 'rb') as f:
    data = f.read()

start = 0
for i in range(3):                      # show first 3 file headers
    start += 14
    fields = struct.unpack('<IIIHH', data[start:start+16])
    crc32, comp_size, uncomp_size, filenamesize, extra_size = fields

    start += 16
    filename = data[start:start+filenamesize]
    start += filenamesize
    extra = data[start:start+extra_size]
    print(filename, hex(crc32), comp_size, uncomp_size)
    start += extra_size + comp_size     # skip to the next header
```

## 11.4. Multi-threading

Threading is a technique for decoupling tasks which are not sequentially dependent. Threads can improve the responsiveness of applications that accept user input while other tasks run in the background. A related use case is running I/O in parallel with computations in another thread.

The following code shows how the high level [`threading`](https://docs.python.org/3.15/library/threading.html#module-threading) module can run tasks in the background while the main program continues to run:

```python
import threading, zipfile

class AsyncZip(threading.Thread):
    def __init__(self, infile, outfile):
        super().__init__()
        self.infile = infile
        self.outfile = outfile

    def run(self):
        with zipfile.ZipFile(self.outfile, 'w', zipfile.ZIP_DEFLATED) as f:
            f.write(self.infile)
        print('Finished background zip of:', self.infile)

background = AsyncZip('mydata.txt', 'myarchive.zip')
background.start()
print('The main program continues to run in the foreground.')

background.join()    # Wait for the background task to finish
print('Main program waited until the background task was done.')
```

The main challenge of multi-threaded applications is coordinating threads that share data or other resources. To that end, the threading module provides a number of synchronization primitives including locks, events, condition variables, and semaphores.

While those tools are powerful, minor design errors can result in problems that are difficult to reproduce. So, the preferred approach to task coordination is to concentrate all access to a resource in a single thread and then use the [`queue`](https://docs.python.org/3.15/library/queue.html#module-queue) module to supply that thread with requests from other threads. Applications using [`Queue`](https://docs.python.org/3.15/library/queue.html#queue.Queue) objects for inter-thread communication and coordination are easier to design, more readable, and more reliable.

## 11.5. Logging

The [`logging`](https://docs.python.org/3.15/library/logging.html#module-logging) module offers a full featured and flexible logging system. At its simplest, log messages are sent to a file or to `sys.stderr`:

```python
import logging

logging.debug('Debugging information')
logging.info('Informational message')
logging.warning('Warning:config file %s not found', 'server.conf')
logging.error('Error occurred')
logging.critical('Critical error -- shutting down')
```

This produces the following output:

```text
WARNING:root:Warning:config file server.conf not found
ERROR:root:Error occurred
CRITICAL:root:Critical error -- shutting down
```

By default, informational and debugging messages are suppressed and the output is sent to standard error. Other output options include routing messages through email, datagrams, sockets, or to an HTTP server. New filters can select different routing based on message priority: [`DEBUG`](https://docs.python.org/3.15/library/logging.html#logging.DEBUG), [`INFO`](https://docs.python.org/3.15/library/logging.html#logging.INFO), [`WARNING`](https://docs.python.org/3.15/library/logging.html#logging.WARNING), [`ERROR`](https://docs.python.org/3.15/library/logging.html#logging.ERROR), and [`CRITICAL`](https://docs.python.org/3.15/library/logging.html#logging.CRITICAL).

The logging system can be configured directly from Python or can be loaded from a user editable configuration file for customized logging without altering the application.

## 11.6. Weak References

Python does automatic memory management (reference counting for most objects and [garbage collection](https://docs.python.org/3.15/library/gc.html#module-gc) to eliminate cycles). The memory is freed shortly after the last reference to it has been eliminated.

This approach works fine for most applications but occasionally there is a need to track objects for as long as they are being used by something else. Unfortunately, tracking them creates a reference that makes them permanent. The [`weakref`](https://docs.python.org/3.15/library/weakref.html#module-weakref) module provides tools for tracking objects without creating a reference. When the object is no longer needed, it is automatically removed from a weakref table and a callback is triggered for weakref objects. Typical applications include caching objects that are expensive to create:

```python
import weakref, gc
class A:
    def __init__(self, value):
        self.value = value
    def __repr__(self):
        return str(self.value)

a = A(10)                   # create a reference
d = weakref.WeakValueDictionary()
d['primary'] = a            # does not create a reference
d['primary']                # fetch the object if it is still alive
# Output: 10
del a                       # remove one reference
gc.collect()                # run garbage collection right away
# Output: 0
d['primary']                # entry was automatically removed
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 1, in <module>
# Output:     d['primary']                # entry was automatically removed
# Output:   File "C:/python315/lib/weakref.py", line 46, in __getitem__
# Output:     o = self.data[key]()
# Output: KeyError: 'primary'
```

## 11.7. Tools for Working with Lists

Many data structure needs are met by the built-in list type. But sometimes there is a need for alternative implementations with different performance trade-offs.

The [`array`](https://docs.python.org/3.15/library/array.html#module-array) module provides an [`array`](https://docs.python.org/3.15/library/array.html#array.array) object that is like a list that stores only homogeneous data and stores it more compactly. The following example shows an array of numbers stored as two-byte unsigned binary numbers (type code `"H"`) rather than the usual 16 bytes per entry for regular lists of Python int objects:

```python
from array import array
a = array('H', [4000, 10, 700, 22222])
sum(a)
# Output: 26932
a[1:3]
# Output: array('H', [10, 700])
```

The [`collections`](https://docs.python.org/3.15/library/collections.html#module-collections) module provides a [`deque`](https://docs.python.org/3.15/library/collections.html#collections.deque) object that is like a list with faster appends and pops from the left side but slower lookups in the middle. These objects are well suited for implementing queues and breadth first tree searches:

```python
from collections import deque
d = deque(["task1", "task2", "task3"])
d.append("task4")
print("Handling", d.popleft())
# Output: Handling task1
```

```python
def breadth_first_search(starting_node):
    unsearched = deque([starting_node])
    while unsearched:
        node = unsearched.popleft()
        if is_goal(node):
            return node
        unsearched.extend(gen_moves(node))
```

In addition to alternative list implementations, the standard library also offers other tools such as the [`bisect`](https://docs.python.org/3.15/library/bisect.html#module-bisect) module with functions for manipulating sorted lists:

```python
import bisect
scores = [(100, 'perl'), (200, 'tcl'), (400, 'lua'), (500, 'python')]
bisect.insort(scores, (300, 'ruby'))
scores
# Output: [(100, 'perl'), (200, 'tcl'), (300, 'ruby'), (400, 'lua'), (500, 'python')]
```

The [`heapq`](https://docs.python.org/3.15/library/heapq.html#module-heapq) module provides functions for implementing heaps based on regular lists. The lowest valued entry is always kept at position zero. This is useful for applications which repeatedly access the smallest element but do not want to run a full list sort:

```python
from heapq import heapify, heappop, heappush
data = [1, 3, 5, 7, 9, 2, 4, 6, 8, 0]
heapify(data)                      # rearrange the list into heap order
heappush(data, -5)                 # add a new entry
[heappop(data) for i in range(3)]  # fetch the three smallest entries
# Output: [-5, 0, 1]
```

## 11.8. Decimal Floating Point Arithmetic

The [`decimal`](https://docs.python.org/3.15/library/decimal.html#module-decimal) module offers a [`Decimal`](https://docs.python.org/3.15/library/decimal.html#decimal.Decimal) datatype for decimal floating point arithmetic. Compared to the built-in [`float`](https://docs.python.org/3.15/library/functions.html#float) implementation of binary floating point, the class is especially helpful for

- financial applications and other uses which require exact decimal representation,
- control over precision,
- control over rounding to meet legal or regulatory requirements,
- tracking of significant decimal places, or
- applications where the user expects the results to match calculations done by hand.

For example, calculating a 5% tax on a 70 cent phone charge gives different results in decimal floating point and binary floating point. The difference becomes significant when results are rounded to the nearest cent:

```python
from decimal import *
round(Decimal('0.70') * Decimal('1.05'), 2)
# Output: Decimal('0.74')
round(.70 * 1.05, 2)
# Output: 0.73
```

The [`Decimal`](https://docs.python.org/3.15/library/decimal.html#decimal.Decimal) result keeps a trailing zero, automatically inferring four significant places from the multiplicands with two significant places. Decimal replicates the mathematics done by hand and avoids issues that can arise when binary floating point cannot exactly represent decimal quantities.

The exact representation enables the [`Decimal`](https://docs.python.org/3.15/library/decimal.html#decimal.Decimal) class to perform modulo calculations and equality tests that are unsuitable for binary floating point:

```python
Decimal('1.00') % Decimal('.10')
# Output: Decimal('0.00')
1.00 % 0.10
# Output: 0.09999999999999995
sum([Decimal('0.1')]*10) == Decimal('1.0')
# Output: True
0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 == 1.0
# Output: False
```

The [`decimal`](https://docs.python.org/3.15/library/decimal.html#module-decimal) module provides arithmetic with as much precision as needed:

```python
getcontext().prec = 36
Decimal(1) / Decimal(7)
# Output: Decimal('0.142857142857142857142857142857142857')
```
