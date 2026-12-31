# Advanced Python Types

Learning index: [Advanced User Guide 32-advanced-python-types](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/advanced-python-types/ (MIT License)

## Objectives for This Section

- Know that when you cannot use |, you can use Union instead for union types
- Be able to distinguish the meanings of Optional and Union[X, None]
- Know that an Optional parameter is still required, it just can be passed None
- Prefer writing nullable types as X | None

Here are some additional ideas that might be useful when using Python types.

## Using `Union` or `Optional` { #using-union-or-optional }

If for some reason your code cannot use `|`, for example because it is not in a type annotation but in a parameter such as `response_model=`, then you can use `Union` from `typing` instead of the pipe (`|`).

For example, you can declare that a value can be `str` or `None`:

```python
from typing import Union

def say_hi(name: Union[str, None]):
    print(f"Hi {name}!")
```

`typing` also provides a shortcut to declare "might be `None`": `Optional`.

A little suggestion from my very subjective point of view:

- 🚨 Avoid using `Optional[SomeType]`
- Use ✨`Union[SomeType, None]`✨ instead.

The two are equivalent, and actually the same underneath. But I recommend using `Union` instead of `Optional`, because the word "optional" seems to suggest that the value is optional, while its real meaning is "it can be `None`", even though it is not optional and is still required.

I think `Union[SomeType, None]` expresses its meaning more clearly.

This is just about words and naming, but these words affect how you and your teammates think about the code.

For example, look at this function:

```python
from typing import Optional

def say_hi(name: Optional[str]):
    print(f"Hey {name}!")
```

The parameter `name` is defined as `Optional[str]`, but it is not "optional"; you cannot call the function without passing this parameter:

```Python
say_hi()  # Oops, this will error! 😱
```

The parameter `name` is still required (not "optional"), because it has no default value. However, `name` accepts `None` as a value:

```Python
say_hi(name=None)  # This works, None is valid 🎉
```

The good news is that in most cases, you can directly use `|` to define type unions:

```python
def say_hi(name: str | None):
    print(f"Hey {name}!")
```

Therefore, usually you don't need to worry about names like `Optional` and `Union`. 😎
