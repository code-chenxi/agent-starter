# Python Types Intro ⭐

Learning index: [Tutorial - User Guide 00-python-types](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/python-types/ (MIT license)

## Goals for this section

- Be able to declare a function parameter's type with a colon, and know how it differs from a default value (equals sign)
- Be able to declare simple types, generics (`list[str]`, `dict[str, float]`), Union and `str | None`
- Know that a class can be used as a type, and that Pydantic models use types to declare data structures
- Know that `Annotated` is standard Python, and that FastAPI relies on type hints for validation and documentation

Python supports optional "type hints" (also called "type annotations").

These **"type hints"** or annotations are a special syntax that allow declaring the *type* of a variable.

By declaring types for your variables, editors and tools can give you better support.

This is just a **quick tutorial / refresher** about Python type hints. It covers only the minimum necessary to use them with **FastAPI**... which is actually very little.

**FastAPI** is all based on these type hints, they give it many advantages and benefits.

But even if you never use **FastAPI**, you would benefit from learning a bit about type hints.

> **Note**
>
>
> If you are a Python expert and you know everything about type hints, skip to the next chapter.

## Motivation { #motivation }

Let's start with a simple example:

```Python
def get_full_name(first_name, last_name):
    full_name = first_name.title() + " " + last_name.title()
    return full_name

print(get_full_name("john", "doe"))
```

Running this program will output:

```
John Doe
```

This function does the following:

- Receives `first_name` and `last_name`.
- Converts the first letter of each parameter to uppercase with `title()`.
- *Concatenates* them with a space in between.

### Edit it { #edit-it }

This is a very simple program.

But now imagine that you were writing it from scratch.

At some point you would start the definition of the function, you had the parameters ready...

Then you would need to call "that method that converts the first letter to uppercase".

Is it `upper`? Is it `uppercase`? `first_uppercase`? `capitalize`?

Then, you try the old programmer friend, the editor auto-completion.

You type the first parameter of the function, `first_name`, then a dot (`.`), and then hit `Ctrl+Space` to trigger the completion.

But, sadly, you get nothing useful:

![Editor auto-completion without type hints](https://fastapi.tiangolo.com/img/python-types/image01.png)

### Add types { #add-types }

Let's change one line from the previous version.

We will change this fragment, the parameters of the function, from:

```Python
first_name, last_name
```

to:

```Python
first_name: str, last_name: str
```

That's it.

These are the "type hints":

```Python
def get_full_name(first_name: str, last_name: str):
    full_name = first_name.title() + " " + last_name.title()
    return full_name

print(get_full_name("john", "doe"))
```

That is not the same as declaring default values like:

```Python
first_name="john", last_name="doe"
```

Those are different things.

We are using colons (`:`), not equals (`=`).

And adding type hints normally doesn't change the behavior from what would happen without them.

Now, imagine you are again in the middle of creating that function, but with the type hints.

At the same point, you trigger the completion with `Ctrl+Space`, and you get:

![Editor auto-completion with type hints](https://fastapi.tiangolo.com/img/python-types/image02.png)

With that, you can scroll through the options, until you find the one that "looks familiar":

![Scrolling through auto-completion to the title method](https://fastapi.tiangolo.com/img/python-types/image03.png)

## More motivation { #more-motivation }

Check this function that already has type hints:

```Python
def get_name_with_age(name: str, age: int):
    name_with_age = name + " is this old: " + age
    return name_with_age
```

As the editor knows the types of variables, you not only get completion, you also get error checks:

![Type error checks in the editor](https://fastapi.tiangolo.com/img/python-types/image04.png)

Now you know you have to fix it, convert `age` to a string with `str(age)`:

```Python
def get_name_with_age(name: str, age: int):
    name_with_age = name + " is this old: " + str(age)
    return name_with_age
```

## Declaring types { #declaring-types }

The main place where you just saw type hints declared is in function parameters.

This is also the main place you would use them in **FastAPI**.

### Simple types { #simple-types }

You can declare all the standard Python types, not just `str`.

For example:

- `int`
- `float`
- `bool`
- `bytes`

```Python
def get_items(item_a: str, item_b: int, item_c: float, item_d: bool, item_e: bytes):
    return item_a, item_b, item_c, item_d, item_e
```

### The `typing` module { #the-typing-module }

In some extra use cases, you might need to import from the standard library `typing` module. For example, when you want to declare "any type", you can use `Any` from `typing`:

```Python
from typing import Any

def some_function(data: Any):
    print(data)
```

### Generic types { #generic-types }

Some types can take "type parameters" in square brackets, to declare the types of their internal values. For example, "a list of strings" can be written as `list[str]`.

These types that can take type parameters are called **generic types** or **generics**.

You can use the same built-in types as generics (with square brackets and internal types):

- `list`
- `tuple`
- `set`
- `dict`

#### `list` { #list }

For example, let's define a variable to be a `list` of `str`.

Declare the variable with the same colon (`:`) syntax.

Put `list` as the type.

As a list is a type that contains some internal type(s), you put that internal type in square brackets:

```Python
def process_items(items: list[str]):
    for item in items:
        print(item)
```

> **Note**
>
>
> Those internal types in square brackets are called "type parameters".
>
> In this case, `str` is the type parameter passed to `list`.
>
> It means: "The variable `items` is a `list`, and each of the items in this list is a `str`".

Doing this, the editor can provide support even while processing items of the list:

![Editor support while processing list items](https://fastapi.tiangolo.com/img/python-types/image05.png)

Without types, that's almost impossible to achieve.

Notice that the variable `item` is one of the items in the list `items`.

And still, the editor knows it's a `str`, and provides support for that.

#### `tuple` and `set` { #tuple-and-set }

You would declare `tuple`s and `set`s in the same way:

```Python
def process_items(items_t: tuple[int, int, str], items_s: set[bytes]):
    return items_t, items_s
```

This means:

- The variable `items_t` is a `tuple` with 3 items, an `int`, another `int`, and a `str`.
- The variable `items_s` is a `set`, and each item in it is of type `bytes`.

#### `dict` { #dict }

To define a `dict`, you pass 2 type parameters, separated by commas.

The first type parameter is for the keys of the dict.

The second type parameter is for the values of the dict:

```Python
def process_items(prices: dict[str, float]):
    for item_name, item_price in prices.items():
        print(item_name)
        print(item_price)
```

This means:

- The variable `prices` is a `dict`:
  - The keys of this `dict` are of type `str` (let's say, the name of each item).
  - The values of this `dict` are of type `float` (let's say, the price of each item).

#### Union { #union }

You can declare that a variable can be **any of several types**, for example, an `int` or a `str`.

To define it, use the *vertical bar (`|`)* to separate the types.

This is called a "union" type, because the variable can be any one of the types in the union of the two sets of types.

```Python
def process_item(item: int | str):
    print(item)
```

This means that `item` could be an `int` or a `str`.

#### Possibly `None` { #possibly-none }

You can declare that a value could have a type, like `str`, but that it could also be `None`.

```Python
def say_hi(name: str | None = None):
    if name is not None:
        print(f"Hey {name}!")
    else:
        print("Hello World")
```

Using `str | None` instead of just `str` will let the editor help you catch errors where you could be assuming that a value is always a `str`, when it could actually be `None` as well.

### Classes as types { #classes-as-types }

You can also declare a class as the type of a variable.

Let's say you have a class `Person`, with a name:

```Python
class Person:
    def __init__(self, name: str):
        self.name = name

def get_person_name(one_person: Person):
    return one_person.name
```

Then you can declare a variable to be of type `Person`:

```Python
class Person:
    def __init__(self, name: str):
        self.name = name

def get_person_name(one_person: Person):
    return one_person.name
```

And again, you get all the editor support:

![Editor support for a class used as a type](https://fastapi.tiangolo.com/img/python-types/image06.png)

Notice that this means "`one_person` is an **instance** of the class `Person`".

It doesn't mean "`one_person` is the **class** called `Person`".

## Pydantic models { #pydantic-models }

[Pydantic](https://pydantic.dev) is a Python library to perform data validation.

You declare the "shape" of the data as classes with attributes.

Each attribute has a type.

Then you create an instance of that class with some values and it will validate the values, convert them to the appropriate type if needed, and give you an object with all the data.

And you get all the editor support with that resultant object.

Here's an example from Pydantic's docs:

```Python
from datetime import datetime

from pydantic import BaseModel

class User(BaseModel):
    id: int
    name: str = "John Doe"
    signup_ts: datetime | None = None
    friends: list[int] = []

external_data = {
    "id": "123",
    "signup_ts": "2017-06-01 12:22",
    "friends": [1, "2", b"3"],
}

user = User(**external_data)

print(user)
# > User id=123 name='John Doe' signup_ts=datetime.datetime(2017, 6, 1, 12, 22) friends=[1, 2, 3]

print(user.id)
# > 123
```

**FastAPI** is all based on Pydantic.

You will see much more of this in action in the [Tutorial - User Guide](https://fastapi.tiangolo.com/tutorial/).

## `Annotated` { #annotated }

Python also has a feature that allows putting **additional *metadata*** in these type hints using `Annotated`.

You can import `Annotated` from `typing`.

```Python
from typing import Annotated

def say_hello(name: Annotated[str, "this is just metadata"]) -> str:
    return f"Hello {name}"
```

Python itself won't do anything with this `Annotated`. For editors and other tools, the type is still `str`.

But you can use the space inside `Annotated` to provide **FastAPI** with additional metadata about how you want your application to behave.

The important thing to remember is that the **first *type parameter*** you pass to `Annotated` is the **actual type**. The rest is just metadata for other tools.

For now, you just need to know that `Annotated` exists, and that it's standard Python. 😎

You will see how **powerful** it is later.

> **Tip**
>
>
> This is **standard Python**, which means you will still have the **best possible developer experience** in your editor, and good compatibility with the tools you use to analyze and refactor your code, etc. ✨
>
> And your code will also be highly compatible with many other Python tools and libraries. 🚀

## Type hints in **FastAPI** { #type-hints-in-fastapi }

**FastAPI** takes advantage of these type hints to do several things.

In **FastAPI** you declare parameters with type hints and you get:

- **Editor support**.
- **Type checks**.

...and **FastAPI** will use the same declarations to:

- **Define requirements**: from request path parameters, query parameters, headers, bodies, dependencies, etc.
- **Convert data**: from the request to the required type.
- **Validate data**: coming from each request:
  - Generating automatic **errors** returned to the client when the data is invalid.
- **Document** the API using OpenAPI:
  - Which is then used by the automatic interactive documentation user interfaces.

This might sound abstract. Don't worry. You will see all of this in action in the [Tutorial - User Guide](https://fastapi.tiangolo.com/tutorial/).

The important thing is that by using standard Python types, in a single place (instead of adding more classes, decorators, etc.), **FastAPI** will do a lot of the work for you.
