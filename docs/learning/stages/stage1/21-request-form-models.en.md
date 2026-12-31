# Request Form Models

Learning index: [Tutorial - User Guide 21-request-form-models](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/request-form-models/ (MIT license)

## Goals for this section

- Be able to collect scattered `Form()` fields into a Pydantic model and declare it correctly.
- Understand the value of `extra="forbid"` and the capability boundaries of form models.
- Be able to judge when to use scattered fields and when to use a model.

You can declare **form fields** in FastAPI using **Pydantic models**.

> **Note**
>
>
> To use forms, first install [`python-multipart`](https://github.com/Kludex/python-multipart).
>
> Add it to your project:
>
> ```console
> $ uv add python-multipart
> ```
>

> **Note**
>
>
> FastAPI supports this feature since version `0.113.0`. 🤓
>

## Pydantic models for forms { #pydantic-models-for-forms }

Just declare a **Pydantic model** with the **form fields** you want to receive, and then declare the parameter as `Form`:

```python
from typing import Annotated

from fastapi import FastAPI, Form
from pydantic import BaseModel

app = FastAPI()

class FormData(BaseModel):
    username: str
    password: str

@app.post("/login/")
async def login(data: Annotated[FormData, Form()]):
    return data
```

**FastAPI** will **extract** the data for **each field** from the **form data** in the request and give you the Pydantic model you defined.

For [HTML checkboxes](https://fastapi.tiangolo.com/tutorial/request-forms/#boolean-form-fields), declare boolean fields with a default of `False`.

## Check the docs { #check-the-docs }

You can check it in the docs UI at `/docs`:

![Swagger UI: form model fields](assets/21-request-form-models-official-image01.png)

## Forbid extra form fields { #forbid-extra-form-fields }

In some special use cases (maybe not very common), you might want to **limit** the form fields to only those declared in the Pydantic model, and **forbid** any **extra** fields.

> **Note**
>
>
> FastAPI supports this feature since version `0.114.0`. 🤓
>

You can use Pydantic's model config to `forbid` any `extra` fields:

```python
from typing import Annotated

from fastapi import FastAPI, Form
from pydantic import BaseModel

app = FastAPI()

class FormData(BaseModel):
    username: str
    password: str
    model_config = {"extra": "forbid"}

@app.post("/login/")
async def login(data: Annotated[FormData, Form()]):
    return data
```

If a client tries to send some extra data, they will receive an **error** response.

For example, a client tries to send form fields like:

* `username`: `Rick`
* `password`: `Portal Gun`
* `extra`: `Mr. Poopybutthole`

They will receive an error response indicating that the field `extra` is not allowed:

```json
{
    "detail": [
        {
            "type": "extra_forbidden",
            "loc": ["body", "extra"],
            "msg": "Extra inputs are not permitted",
            "input": "Mr. Poopybutthole"
        }
    ]
}
```

## Combine form models { #combine-form-models }

You can combine multiple form models with individual `Form` parameters.

```python
from typing import Annotated

from fastapi import FastAPI, Form
from pydantic import BaseModel

app = FastAPI()

class Profile(BaseModel):
    name: str

class Preferences(BaseModel):
    tags: list[str] = []

@app.post("/profiles/")
async def create_profile(
    profile: Annotated[Profile, Form()],
    preferences: Annotated[Preferences, Form()],
    token: Annotated[str, Form()],
):
    return {"profile": profile, "preferences": preferences, "token": token}
```

The client sends `name`, `tags`, and `token` as form fields. Each model validates the form fields independently.

Each model's `extra` configuration applies to all form fields, including fields and files declared in other parameters or dependencies. With `extra="forbid"`, any field outside that model is rejected. With `extra="allow"`, those fields are included as the model's extra data.

If multiple declarations use the same form field name, each declaration validates that field's value. Use compatible types and constraints for shared fields so the OpenAPI schema can describe them consistently.

## Optional form models { #optional-form-models }

Declare a form model with `| None` and set the default to `None` to make the group of fields optional.

```python
from typing import Annotated

from fastapi import FastAPI, Form
from pydantic import BaseModel

app = FastAPI()

class Profile(BaseModel):
    name: str
    age: int

@app.post("/profiles/")
async def create_profile(
    token: Annotated[str, Form()],
    profile: Annotated[Profile | None, Form()] = None,
):
    return {"token": token, "profile": profile}
```

If neither `name` nor `age` is sent, `profile` is `None`. If either field is sent, FastAPI validates the model and requires both fields. Submitting an empty value also counts as providing the field.

Using `| None` without setting a default still makes the parameter required.

Extra fields follow the model's `extra` configuration. Ignored extra fields do not make the model count as provided.

An optional model containing only an unchecked checkbox is omitted. Sending a value such as `enabled=false` explicitly provides the model.

## Optional unions of form models { #optional-unions-of-form-models }

You can also use optional unions of models.

```python
from typing import Annotated, Literal

from fastapi import FastAPI, Form
from pydantic import BaseModel

app = FastAPI()

class Person(BaseModel):
    kind: Literal["person"]
    name: str

class Company(BaseModel):
    kind: Literal["company"]
    company_name: str

@app.post("/contacts/")
async def create_contact(
    contact: Annotated[Person | Company | None, Form(discriminator="kind")] = None,
):
    return contact
```

If no form fields are sent, `contact` is `None`. Send `kind=person` and `name`, or send `kind=company` and `company_name`. The discriminator selects the model to validate.

## Combine unions of form models { #combine-unions-of-form-models }

You can combine unions with other form models, individual `Form` parameters, and `File` parameters. Each union validates independently.

```python
from typing import Annotated, Literal

from fastapi import FastAPI, Form
from pydantic import BaseModel

app = FastAPI()

class Person(BaseModel):
    contact_type: Literal["person"]
    name: str

class Company(BaseModel):
    contact_type: Literal["company"]
    company_name: str

class Email(BaseModel):
    notification_type: Literal["email"]
    email: str

class SMS(BaseModel):
    notification_type: Literal["sms"]
    phone: str

@app.post("/contacts/")
async def create_contact(
    contact: Annotated[Person | Company, Form(discriminator="contact_type")],
    token: Annotated[str, Form()],
    notification: Annotated[
        Email | SMS | None, Form(discriminator="notification_type")
    ] = None,
):
    return {"contact": contact, "notification": notification, "token": token}
```

Send all fields in the same form. For example, send `contact_type=person`, `name=Rick`, `notification_type=email`, `email=rick@example.com`, and `token=...`.

Omit the notification fields to keep `notification` as `None`.

## Form models and files { #form-models-and-files }

You can also combine form models with [file parameters](https://fastapi.tiangolo.com/tutorial/request-files/).

```python
from typing import Annotated

from fastapi import FastAPI, Form, UploadFile
from pydantic import BaseModel

app = FastAPI()

class Profile(BaseModel):
    name: str

@app.post("/profiles/")
async def create_profile(profile: Annotated[Profile, Form()], avatar: UploadFile):
    return {"profile": profile, "filename": avatar.filename}
```

Here, the client sends the `name` field and the `avatar` file using `multipart/form-data`.

## Summary { #summary }

You can declare form fields in FastAPI using Pydantic models. 😎

## Summary

In one sentence: **bundle form fields into a BaseModel and inject it with Form()**. Same approach as query/Cookie/Header models, and extra=forbid is worth enabling.
