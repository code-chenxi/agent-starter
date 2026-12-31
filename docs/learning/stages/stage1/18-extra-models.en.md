# Extra Models ⭐

Learning index: [Tutorial - User Guide 18-extra-models](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/extra-models/ (MIT license)

## Goals for this section

- Be able to explain why input, output, and database models are split apart
- Be able to use inheritance to reduce duplicated fields across models
- Be able to use `Union` to declare multiple response types
- Be able to declare a list of models and an arbitrary `dict` response

Continuing with the previous example, it's common to have multiple related models.

Especially for user models, because:

* The **input model** needs to have a password.
* The **output model** shouldn't have a password.
* The **database model** would probably need to have a hashed password.

> **Danger**
>
>
> Never store a user's plaintext password. Always store a "secure hash" that you can then use to verify the password.
>
> If you don't know, you can learn what "password hashing" is in the [security chapters](https://fastapi.tiangolo.com/tutorial/security/simple-oauth2/#password-hashing).
>

## Multiple models { #multiple-models }

Here's a rough idea of how the models could look like and where each one would be used:

```python
from fastapi import FastAPI
from pydantic import BaseModel, EmailStr

app = FastAPI()

class UserIn(BaseModel):
    username: str
    password: str
    email: EmailStr
    full_name: str | None = None

class UserOut(BaseModel):
    username: str
    email: EmailStr
    full_name: str | None = None

class UserInDB(BaseModel):
    username: str
    hashed_password: str
    email: EmailStr
    full_name: str | None = None

def fake_password_hasher(raw_password: str):
    return "supersecret" + raw_password

def fake_save_user(user_in: UserIn):
    hashed_password = fake_password_hasher(user_in.password)
    user_in_db = UserInDB(**user_in.model_dump(), hashed_password=hashed_password)
    print("User saved! ..not really")
    return user_in_db

@app.post("/user/", response_model=UserOut)
async def create_user(user_in: UserIn):
    user_saved = fake_save_user(user_in)
    return user_saved
```

### About `**user_in.model_dump()` { #about-user-in-model-dump }

#### Pydantic's `.model_dump()` { #pydantics-model-dump }

`user_in` is an instance of the Pydantic model class `UserIn`.

Pydantic models have a `.model_dump()` method that returns a `dict` with the model's data.

So, if we created a Pydantic object `user_in` like:

```Python
user_in = UserIn(username="john", password="secret", email="john.doe@example.com")
```

then calling:

```Python
user_dict = user_in.model_dump()
```

would give us a `dict` with the data (it is a `dict`, not a Pydantic model object) in the variable `user_dict`.

And calling:

```Python
print(user_dict)
```

would produce a Python `dict` of:

```Python
{
    "username": "john",
    "password": "secret",
    "email": "john.doe@example.com",
    "full_name": None,
}
```

#### Unpacking a `dict` { #unpacking-a-dict }

If you pass a `dict` like `user_dict` to a function (or class) with `**user_dict`, Python will "unpack" it. It will pass the keys and values of the `user_dict` directly as keyword arguments.

So, continuing with the `user_dict` from above, writing something like:

```Python
UserInDB(**user_dict)
```

would generate something like:

```Python
UserInDB(
    username="john",
    password="secret",
    email="john.doe@example.com",
    full_name=None,
)
```

or more accurately, using the `user_dict` directly, whatever fields it might contain in the future:

```Python
UserInDB(
    username=user_dict["username"],
    password=user_dict["password"],
    email=user_dict["email"],
    full_name=user_dict["full_name"],
)
```

#### A Pydantic model from the contents of another { #a-pydantic-model-from-the-contents-of-another }

So, if from the example above, we got `user_dict` from `user_in.model_dump()`, then this code:

```Python
user_dict = user_in.model_dump()
UserInDB(**user_dict)
```

is equivalent to:

```Python
UserInDB(**user_in.model_dump())
```

...because `user_in.model_dump()` is a `dict`, and putting `**` in front of `user_in.model_dump()` when passing it to `UserInDB` lets Python unpack it.

This way, we can create a Pydantic model from the data of another Pydantic model.

#### Unpacking a `dict` and extra keywords { #unpacking-a-dict-and-extra-keywords }

And then we add the extra keyword argument `hashed_password=...`.

```Python
UserInDB(**user_in.model_dump(), hashed_password=hashed_password)
```

...and the output would be:

```Python
UserInDB(
    username=user_dict["username"],
    password=user_dict["password"],
    email=user_dict["email"],
    full_name=user_dict["full_name"],
    hashed_password=hashed_password,
)
```

> **Warning**
>
>
> The accompanying utility functions `fake_password_hasher` and `fake_save_user` are just for demo purposes, to show a possible data flow, they obviously don't provide any real security.
>

## Reduce duplication { #reduce-duplication }

Reducing code duplication is one of the core ideas of **FastAPI**.

Code duplication also leads to bugs, security problems, code desynchronization (when you update in one place, but not in another), etc.

These models above share a lot of data, and have duplicated attribute names and types.

We can do better.

We can declare a `UserBase` model that serves as the base for our other models. And then make subclasses of that model that inherit its attributes (type declarations, validation, etc).

All the data conversion, validation, documentation, etc. will still work as normally.

And then we can declare only the differences between the models (with a plaintext `password`, with a `hashed_password`, and without password):

```python
from fastapi import FastAPI
from pydantic import BaseModel, EmailStr

app = FastAPI()

class UserBase(BaseModel):
    username: str
    email: EmailStr
    full_name: str | None = None

class UserIn(UserBase):
    password: str

class UserOut(UserBase):
    pass

class UserInDB(UserBase):
    hashed_password: str

def fake_password_hasher(raw_password: str):
    return "supersecret" + raw_password

def fake_save_user(user_in: UserIn):
    hashed_password = fake_password_hasher(user_in.password)
    user_in_db = UserInDB(**user_in.model_dump(), hashed_password=hashed_password)
    print("User saved! ..not really")
    return user_in_db

@app.post("/user/", response_model=UserOut)
async def create_user(user_in: UserIn):
    user_saved = fake_save_user(user_in)
    return user_saved
```

## `Union` or `anyOf` { #union-or-anyof }

You can declare a response to be the `Union` of two or more types, meaning, that the response could be any of those types.

In OpenAPI this will be defined using `anyOf`.

To do that, use the standard Python type hint [`typing.Union`](https://docs.python.org/3/library/typing.html#typing.Union):

> **Note**
>
>
> When defining [`Union`](https://pydantic.dev/docs/validation/latest/concepts/unions/) types, include the more specific type first, followed by the less specific type. In the example below, the more specific `PlaneItem` comes before `CarItem` in `Union[PlaneItem, CarItem]`.
>

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class BaseItem(BaseModel):
    description: str
    type: str

class CarItem(BaseItem):
    type: str = "car"

class PlaneItem(BaseItem):
    type: str = "plane"
    size: int

items = {
    "item1": {"description": "All my friends drive a low rider", "type": "car"},
    "item2": {
        "description": "Music is my aeroplane, it's my aeroplane",
        "type": "plane",
        "size": 5,
    },
}

@app.get("/items/{item_id}", response_model=PlaneItem | CarItem)
async def read_item(item_id: str):
    return items[item_id]
```

### `Union` in Python 3.10 { #union-in-python-3-10 }

In this example, we pass `Union[PlaneItem, CarItem]` as the value of the parameter `response_model`.

As this is passed as the "value of a parameter" and not inside a "type annotation", we have to use `Union` even in Python 3.10.

If it was in a type annotation, we could use the vertical bar:

```Python
some_variable: PlaneItem | CarItem
```

But writing it as an assignment, `response_model=PlaneItem | CarItem`, would error, because Python would try to perform an "invalid operation" between `PlaneItem` and `CarItem` instead of parsing it as a type annotation.

## List of models { #list-of-models }

Similarly, you can declare responses that are lists of objects.

To do that, use standard Python `list`:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str

items = [
    {"name": "Foo", "description": "There comes my hero"},
    {"name": "Red", "description": "It's my aeroplane"},
]

@app.get("/items/", response_model=list[Item])
async def read_items():
    return items
```

## Response with arbitrary `dict` { #response-with-arbitrary-dict }

You can also declare a response using a plain arbitrary `dict`, just declaring the type of the keys and values, without using a Pydantic model.

This is useful if you don't know beforehand the valid field/attribute names (that you would need for a Pydantic model).

For that case, you can use `dict`:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/keyword-weights/", response_model=dict[str, float])
async def read_keyword_weights():
    return {"foo": 2.3, "bar": 3.4}
```

## Recap { #recap }

Use multiple Pydantic models and inheritance freely for each case.

There's no need to limit yourself to a single data model per entity. For example, for the **User** "entity" you might have states with `password`, `password_hash`, and without password.

## Summary

In one sentence: **split the same resource into input, output, and database models by purpose, and use inheritance to eliminate duplication**. The plaintext password appears only once, in the input, and is hashed and discarded immediately.
