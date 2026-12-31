# Body - Nested Models ⭐

Learning index: [Tutorial - User Guide 10-body-nested-models](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/body-nested-models/ (MIT license)

## Goals for this section

- Be able to declare `list`/`set` type fields
- Be able to define a submodel and nest it in a parent model
- Be able to declare lists of submodels and deeply nested models
- Be able to declare a request body with an arbitrary `dict`

With **FastAPI**, you can define, validate, document and use deeply nested models (thanks to Pydantic).

## List fields { #list-fields }

You can define an attribute to be a subtype. For example, a Python `list`:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: list = []

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    results = {"item_id": item_id, "item": item}
    return results
```

This will make `tags` be a list of some items. But it doesn't declare the type of the items.

## List fields with type parameter { #list-fields-with-type-parameter }

But Python has a specific way to declare lists with internal types, or "type parameters":

### Declare a `list` with a type parameter { #declare-a-list-with-a-type-parameter }

To declare types that have type parameters (internal types), like `list`, `dict`, `tuple`, use square brackets `[` and `]` to pass the internal type(s) as "type parameters":

```Python
my_list: list[str]
```

This is standard Python syntax for type declarations.

The same standard syntax is used for model attributes with internal types.

So, in our example, we can make `tags` be specifically a "list of strings":

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: list[str] = []

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    results = {"item_id": item_id, "item": item}
    return results
```

## Set types { #set-types }

But then we think about it and realize that tags shouldn't repeat, they will probably be unique strings.

And Python has a special data type for sets of unique items, the `set`.

Then we can declare `tags` as a set of strings:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    results = {"item_id": item_id, "item": item}
    return results
```

With this, even if you receive a request with duplicate data, it will be converted to a set of unique items.

And whenever you output that data, it will be output as a set of unique items, even if the source had duplicates.

And it will be annotated / documented accordingly.

## Nested models { #nested-models }

Each attribute of a Pydantic model has a type.

But that type can itself be another Pydantic model.

So, you can declare deeply nested JSON "objects" with specific attribute names, types and validations.

All that, arbitrarily nested.

### Define a submodel { #define-a-submodel }

For example, we can define an `Image` model:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Image(BaseModel):
    url: str
    name: str

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()
    image: Image | None = None

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    results = {"item_id": item_id, "item": item}
    return results
```

### Use the submodel as a type { #use-the-submodel-as-a-type }

And then we can use it as the type of an attribute:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Image(BaseModel):
    url: str
    name: str

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()
    image: Image | None = None

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    results = {"item_id": item_id, "item": item}
    return results
```

This means that **FastAPI** will expect a body like:

```JSON
{
    "name": "Foo",
    "description": "The pretender",
    "price": 42.0,
    "tax": 3.2,
    "tags": ["rock", "metal", "bar"],
    "image": {
        "url": "http://example.com/baz.jpg",
        "name": "The Foo live"
    }
}
```

Again, with just that declaration, you get with **FastAPI**:

* Editor support (completion, etc), even for the embedded model
* Data conversion
* Data validation
* Automatic documentation

## Special types and validation { #special-types-and-validation }

Apart from common singular types like `str`, `int`, `float`, etc. you can use more complex singular types that inherit from `str`.

To see all the options you have, see [Pydantic's types overview](https://pydantic.dev/docs/validation/latest/concepts/types/). You will see some examples in the next chapter.

For example, in the `Image` model we have a `url` field, and we can declare it to be an instance of Pydantic's `HttpUrl` instead of a `str`:

```python
from fastapi import FastAPI
from pydantic import BaseModel, HttpUrl

app = FastAPI()

class Image(BaseModel):
    url: HttpUrl
    name: str

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()
    image: Image | None = None

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    results = {"item_id": item_id, "item": item}
    return results
```

That string will be checked to be a valid URL, and documented in JSON Schema / OpenAPI.

## Attributes with lists of submodels { #attributes-with-lists-of-submodels }

You can also use Pydantic models as subtypes of `list`, `set`, etc.:

```python
from fastapi import FastAPI
from pydantic import BaseModel, HttpUrl

app = FastAPI()

class Image(BaseModel):
    url: HttpUrl
    name: str

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()
    images: list[Image] | None = None

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    results = {"item_id": item_id, "item": item}
    return results
```

This will expect (convert, validate, document, etc) a JSON body like:

```JSON hl_lines="11"
{
    "name": "Foo",
    "description": "The pretender",
    "price": 42.0,
    "tax": 3.2,
    "tags": [
        "rock",
        "metal",
        "bar"
    ],
    "images": [
        {
            "url": "http://example.com/baz.jpg",
            "name": "The Foo live"
        },
        {
            "url": "http://example.com/dave.jpg",
            "name": "The Baz"
        }
    ]
}
```

> **Note**
>
>
> Notice how the `images` key now has a list of image objects.
>

## Deeply nested models { #deeply-nested-models }

You can define arbitrarily deeply nested models:

```python
from fastapi import FastAPI
from pydantic import BaseModel, HttpUrl

app = FastAPI()

class Image(BaseModel):
    url: HttpUrl
    name: str

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()
    images: list[Image] | None = None

class Offer(BaseModel):
    name: str
    description: str | None = None
    price: float
    items: list[Item]

@app.post("/offers/")
async def create_offer(offer: Offer):
    return offer
```

> **Note**
>
>
> Notice how the `Offer` has a list of `Item`s, which in turn have an optional list of `Image`s.
>

## Bodies of pure lists { #bodies-of-pure-lists }

If the top level of the JSON body you expect is a JSON `array` (i.e. a Python `list`), you can declare the type in the parameter of the *path operation function*, the same way as Pydantic models:

```Python
images: list[Image]
```

For example:

```python
from fastapi import FastAPI
from pydantic import BaseModel, HttpUrl

app = FastAPI()

class Image(BaseModel):
    url: HttpUrl
    name: str

@app.post("/images/multiple/")
async def create_multiple_images(images: list[Image]):
    return images
```

## Editor support everywhere { #editor-support-everywhere }

You will get editor support everywhere.

Even for items in a list:

![Editor: completion for image.url, an item in a list](assets/10-body-nested-models-official-image01.png)

If you used `dict` directly instead of a Pydantic model, you wouldn't have this editor support.

But you don't have to worry about either of them, the incoming dict will be converted automatically, and your output will be converted to JSON automatically.

## Bodies of arbitrary dicts { #bodies-of-arbitrary-dicts }

You can also declare a body as a `dict` with keys of some type and values of another type.

This way, you wouldn't need to know beforehand what are the valid field/attribute names (as would be the case with Pydantic models).

This would be useful if you want to receive keys that you don't already know.

---

Another useful case is when you want to have keys of another type, for example, `int`.

This is what we will see next.

In the example below, you will accept any `dict` as long as it has `int` keys with `float` values:

```python
from fastapi import FastAPI

app = FastAPI()

@app.post("/index-weights/")
async def create_index_weights(weights: dict[int, float]):
    return weights
```

> **Tip**
>
>
> Keep in mind that JSON only supports `str` as keys.
>
> But Pydantic has data conversion.
>
> This means that, even though your API clients can only send strings as keys, as long as those strings contain only integers, Pydantic will convert and validate them.
>
> And the `dict` you receive as `weights` will actually have `int` keys and `float` values.
>

## Recap { #recap }

With **FastAPI** you get the maximum flexibility provided by Pydantic models, while keeping your code simple, short and elegant.

And you get benefits:

* Editor support (completion everywhere!)
* Data conversion (also known as parsing / serialization)
* Data validation
* Schema documentation
* Automatic docs

## Summary

In one sentence: **models nested in models, with validation applied recursively**. A list[Message] is validated item by item, and inside the function you use object attribute access throughout.
