# Pydantic Data Validation in Detail

- Date compiled: 2026-12-09
- Applicable environment: Python 3.13, Pydantic 2.14.4, FastAPI, uv
- Learning starting point: `class Item(BaseModel)` in the FastAPI request body.
- Official materials: [Pydantic official documentation](https://docs.pydantic.dev/latest/), [Models](https://docs.pydantic.dev/latest/concepts/models/), [Fields](https://docs.pydantic.dev/latest/concepts/fields/), [Validators](https://docs.pydantic.dev/latest/concepts/validators/), [Serialization](https://docs.pydantic.dev/latest/concepts/serialization/), [Errors](https://docs.pydantic.dev/latest/errors/errors/).
- FastAPI related: [Request Body](https://fastapi.tiangolo.com/zh/tutorial/body/).

## 1. What Pydantic Is

Pydantic is a library that uses Python type annotations to define data structures and parses, validates, and converts data at runtime. It is commonly used for API requests and responses, configuration files, message queue data, and return values from external services.

Python type annotations themselves mainly provide information for editors, static checking tools, and developers; an ordinary Python function does not automatically check passed-in values just because `age: int` is written. Pydantic's `BaseModel`, however, performs runtime validation when a model instance is created.

It can first be understood as: **using a class to describe the shape of data, turning untrusted input into checked Python objects.**

## 2. Installation and Version Confirmation

FastAPI projects usually already have Pydantic installed through dependencies. After entering the `ai-lab` project directory, check the version:

```powershell
uv run python -c "import pydantic; print(pydantic.__version__)"
```

If using Pydantic in a standalone project, you can add the dependency:

```powershell
uv add pydantic
```

The examples in these notes are written for Pydantic v2, using v2 APIs such as `model_dump()` and `model_validate()`. Do not treat the old Pydantic v1 `.dict()` and `.parse_obj()` as the preferred form for new code.

## 3. Defining a Model and Validating Data

```python
from pydantic import BaseModel


class User(BaseModel):
    name: str
    age: int


user = User(name="Ada", age="37")
print(user)
print(user.name)
print(user.age, type(user.age).__name__)
```

By default, Pydantic attempts to parse convertible input into the type declared for the field. So the string `"37"` passed in here is parsed into the integer `37`. If the input cannot be parsed, e.g. `age="many"`, creating the instance raises `ValidationError`.

After successful validation, `user` is a `User` instance, and fields are accessed via attributes: `user.name`, `user.age`. When validation fails, the raw input should not be treated as a valid model and used further.

## 4. Required Fields, Optional Fields, and Default Values

```python
class Product(BaseModel):
    name: str
    description: str | None = None
    price: float
    in_stock: bool = True
```

- `name: str`: Required; the value should parse as a string.
- `description: str | None = None`: Can be omitted, with value `None` when omitted; when provided, it can be a string or `None`.
- `price: float`: Required.
- `in_stock: bool = True`: Can be omitted, using `True` when omitted.

Whether a type allows `None` and whether a field can be omitted are two concepts:

```python
class Example(BaseModel):
    required_but_nullable: str | None  # 必须提供；值可以是 str 或 None
    optional_text: str | None = None  # 可以不提供；省略时为 None
```

In Pydantic v2, writing only `str | None` does not automatically provide a default value for the field; to allow omission, you usually need to explicitly write `= None`.

> Mutable default values (such as `list`, `dict`) have a dedicated copy-handling mechanism in Pydantic models, but explicitly using `Field(default_factory=...)` is clearer and better expresses "each instance creates its own default value".

## 5. Declaring Constraints and Metadata with `Field`

`Field` can provide a field with a default value factory, numeric ranges, string length limits, title, description, and other information:

```python
from pydantic import BaseModel, Field


class Item(BaseModel):
    name: str = Field(min_length=1, max_length=80, title="商品名称")
    price: float = Field(gt=0, description="价格必须大于 0")
    quantity: int = Field(default=1, ge=1, le=1000)
    tags: list[str] = Field(default_factory=list)
```

Common constraints:

| Parameter | Meaning | Example |
|---|---|---|
| `min_length` / `max_length` | Minimum / maximum number of characters or collection length | `Field(max_length=80)` |
| `gt` / `ge` | Greater than / greater than or equal to | `Field(gt=0)` |
| `lt` / `le` | Less than / less than or equal to | `Field(le=100)` |
| `default` | The value used when omitted | `Field(default=1)` |
| `default_factory` | Generates the default value each time a model is created | `Field(default_factory=list)` |
| `title` / `description` | Field description metadata | `Field(description="...")` |

You can also put `Field` inside `Annotated`, making the type and validation metadata clearer:

```python
from typing import Annotated
from pydantic import BaseModel, Field


PositivePrice = Annotated[float, Field(gt=0)]


class Item(BaseModel):
    price: PositivePrice
```

## 6. Nested Models and Collections

Model fields can be lists, dictionaries, or another model, suitable for describing nested structures in JSON:

```python
from pydantic import BaseModel, Field


class Address(BaseModel):
    city: str
    country: str = "China"


class Customer(BaseModel):
    name: str
    addresses: list[Address] = Field(default_factory=list)
    labels: dict[str, str] = Field(default_factory=dict)


customer = Customer.model_validate({
    "name": "Lin",
    "addresses": [{"city": "Shanghai"}],
    "labels": {"level": "gold"},
})
print(customer.addresses[0].city)
print(customer.addresses[0].country)
```

Nested dictionaries continue to be validated against the `Address` model, and errors in fields inside the model also appear in the location path of the validation error.

## 7. Parsing Data and Strict Mode

Common entry points are:

```python
from pydantic import BaseModel


class User(BaseModel):
    name: str
    age: int


payload = {"name": "Ada", "age": "37"}
user = User.model_validate(payload)
user_from_json = User.model_validate_json('{"name": "Ada", "age": 37}')
```

- `Model(...)`: Create a model directly with keyword arguments.
- `Model.model_validate(data)`: Validate a Python dictionary or other supported data.
- `Model.model_validate_json(json_text)`: Parse and validate JSON text.

The default mode performs some reasonable type conversions. Some boundary scenarios need to reject conversion, in which case strict mode can be enabled:

```python
strict_user = User.model_validate({"name": "Ada", "age": "37"}, strict=True)
```

In strict mode, the string form `"37"` is not accepted as an integer and produces a validation error. Whether strict mode is suitable depends on the input format: in JSON transmission numbers are often represented as JSON numbers, while form and query parameters are naturally transmitted in text form; blindly applying global strict validation may reject input that was meant to be accepted.

## 8. Serialization: Model to Dictionary or JSON

```python
user = User(name="Ada", age=37)

python_data = user.model_dump()
json_text = user.model_dump_json()
only_name = user.model_dump(include={"name"})
without_none = user.model_dump(exclude_none=True)
```

- `model_dump()` returns a Python dictionary; nested Pydantic models are also converted to dictionaries by default.
- `model_dump_json()` returns a JSON string.
- `include` / `exclude` can select fields.
- `exclude_none=True` can omit fields whose value is `None`.

Do not confuse a Python dictionary with a JSON string: use `model_dump()` when handing data to code that normally accepts Python objects; use `model_dump_json()` when JSON text is needed.

## 9. Custom Validators

For simple constraints, prefer `Field`. When custom rules are needed, you can use a field validator:

```python
from typing import Any
from pydantic import BaseModel, field_validator


class Signup(BaseModel):
    username: str

    @field_validator("username")
    @classmethod
    def username_must_be_trimmed(cls, value: str) -> str:
        if value != value.strip():
            raise ValueError("用户名首尾不能包含空格")
        return value
```

A field validator should return the validated value; on validation failure it can raise `ValueError` or similar exceptions, which Pydantic integrates into `ValidationError`. Do not raise `ValidationError` directly in a validator.

When you need to check relationships among multiple fields, you can use a model validator:

```python
from typing import Self
from pydantic import BaseModel, model_validator


class DateRange(BaseModel):
    start: int
    end: int

    @model_validator(mode="after")
    def end_must_not_precede_start(self) -> Self:
        if self.end < self.start:
            raise ValueError("end 不能早于 start")
        return self
```

A `mode="after"` model validator runs after field validation, receives the model instance, and returns it. Avoid writing rules that can be clearly expressed with `Field` as complex validators.

## 10. Using Pydantic in FastAPI

FastAPI uses Pydantic models to declare request bodies and automatically completes parsing, validation, and OpenAPI documentation generation:

```python
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()


class Item(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    price: float = Field(gt=0)
    description: str | None = None


@app.post("/items/", response_model=Item)
async def create_item(item: Item) -> Item:
    return item
```

When the client sends JSON, FastAPI first validates the input against `Item`. Missing required fields or a price less than or equal to 0 returns a request validation error; on success, the route function receives an `Item` instance. `response_model=Item` declares and filters the response output structure.

The sources of path parameters, query parameters, and the request body are determined jointly by FastAPI's route definition and parameter types. Generally speaking, Pydantic model parameters are used for the request body, and simple-type parameters are usually used for path or query parameters. See the [FastAPI official request body tutorial](https://fastapi.tiangolo.com/zh/tutorial/body/) and the [query parameters and string validations tutorial](https://fastapi.tiangolo.com/zh/tutorial/query-params-str-validations/).

## 11. Error Handling

When Pydantic validation fails, it raises `ValidationError`. You can use `errors()` to view the structured error list:

```python
from pydantic import ValidationError

try:
    User(name="Ada", age="many")
except ValidationError as exc:
    for error in exc.errors():
        print(error["loc"], error["type"], error["msg"])
```

Error information includes the field location, error type, and a readable description. When handling untrusted input, errors can be converted into responses or logs suitable for the caller to read; note that sensitive input should not be written as-is into public logs.

## 12. Common Pitfalls

1. **Type annotations do not equal runtime validation.** An ordinary function's `age: int` does not automatically validate; Pydantic model instantiation does.
2. **Pydantic parses some types by default.** Validation is not only "rejection"; it may also include conversion; enable strict mode when needed.
3. **Nullable does not mean omittable.** `str | None` may still be a required field; only `= None` provides a default value.
4. **`model_dump()` and `model_dump_json()` give different results.** One returns a Python dictionary, the other returns JSON text.
5. **Avoid treating Pydantic models as database entities.** Request/response data models and persistence-layer models have different responsibilities; complex projects should usually be clearly layered.
6. **Do not stuff all rules into validators.** Constraints that can be expressed with types and `Field` should prefer the declarative form.

## 13. Practicing in ai-lab

Create a new `pydantic_demo.py` in the project directory and write the following complete example:

```python
from pydantic import BaseModel, Field, ValidationError


class Item(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    price: float = Field(gt=0)
    tags: list[str] = Field(default_factory=list)
    description: str | None = None


item = Item.model_validate({
    "name": "Notebook",
    "price": "12.5",
    "tags": ["study", "python"],
})
print(item.model_dump())
print(item.model_dump_json())

try:
    Item(name="", price=-1)
except ValidationError as exc:
    print(exc.errors())
```

Run it in PowerShell:

```powershell
cd 'D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab'
uv run python pydantic_demo.py
```

Observe how `"12.5"` is parsed into a float, how omitted fields are assigned values, and how an invalid product name and price produce validation errors.

## 14. Official Materials and Related Notes

- [Pydantic official documentation](https://docs.pydantic.dev/latest/)
- [Models: Defining, parsing, and validating models](https://docs.pydantic.dev/latest/concepts/models/)
- [Fields: Default values and field constraints](https://docs.pydantic.dev/latest/concepts/fields/)
- [Validators: Field and model validators](https://docs.pydantic.dev/latest/concepts/validators/)
- [Serialization: Model serialization](https://docs.pydantic.dev/latest/concepts/serialization/)
- [Errors: Validation errors](https://docs.pydantic.dev/latest/errors/errors/)
- [FastAPI official: Request Body](https://fastapi.tiangolo.com/zh/tutorial/body/)

- [Local: 08-Python Standard Type Annotations in Detail](08-Python标准类型注解详解.en.md)

---

This document is written for Pydantic v2. After project dependencies are updated, for specific APIs and behavior please refer to the Pydantic official documentation and the locally installed version.
