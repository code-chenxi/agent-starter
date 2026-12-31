# Generate Clients

Learning index: [Advanced User Guide 31-generate-clients](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/generate-clients/ (MIT License)

## Objectives for This Section

- Be able to explain the process of generating a client SDK based on OpenAPI
- Know generator options such as OpenAPI Generator and Hey API
- Be able to use Hey API to generate a TypeScript SDK from openapi.json
- Know that tags split the client and operation_id determines the generated method names
- Be able to customize generate_unique_id_function and preprocess OpenAPI to simplify method names

Because **FastAPI** is based on the **OpenAPI** specification, its API can be described in a standard format that many tools understand.

This lets you easily generate up-to-date **documentation**, client libraries (<abbr title="Software Development Kits">**SDKs**</abbr>) in multiple languages, and **tests** or **automation workflows** that stay in sync with the code.

This guide will walk you through generating a **TypeScript SDK** for a FastAPI backend.

## Open Source SDK Generators { #open-source-sdk-generators }

A versatile option is [OpenAPI Generator](https://openapi-generator.tech/), which supports **many programming languages** and can generate SDKs from your OpenAPI specification.

For **TypeScript clients**, [Hey API](https://heyapi.dev/) is a dedicated solution built for the TypeScript ecosystem, providing an optimized experience.

You can also discover more SDK generators on [OpenAPI.Tools](https://openapi.tools/categories/sdk-generators).

> **Tip: Tip**
>
>
> FastAPI automatically generates an **OpenAPI 3.1** specification, so any tool you use must support that version.

## Create a TypeScript SDK { #create-a-typescript-sdk }

Start with a simple FastAPI app:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    price: float

class ResponseMessage(BaseModel):
    message: str

@app.post("/items/", response_model=ResponseMessage)
async def create_item(item: Item):
    return {"message": "item received"}

@app.get("/items/", response_model=list[Item])
async def get_items():
    return [
        {"name": "Plumbus", "price": 3},
        {"name": "Portal Gun", "price": 9001},
    ]
```
Note that these *path operations* use the `Item` and `ResponseMessage` models to define their request payloads and response payloads.

### API Docs { #api-docs }

When you visit `/docs`, you will see **schemas** for the data sent in requests and received in responses:

![Request and response schemas in the API docs come from model declarations](assets/31-generate-clients-official-image01.png)

You can see these schemas because they are declared with models in the app.

This information is included in the app's **OpenAPI schema** and shown in the API docs.

This model information contained in OpenAPI is the basis used to **generate client code**.

### Hey API { #hey-api }

Once we have a FastAPI app with models, we can use Hey API to generate a TypeScript client. The fastest way is via npx.

```sh
npx @hey-api/openapi-ts -i http://localhost:8000/openapi.json -o src/client
```

This generates a TypeScript SDK in `./src/client`.

You can learn on its official website how to [install `@hey-api/openapi-ts`](https://heyapi.dev/openapi-ts/get-started) and read the [generated output](https://heyapi.dev/openapi-ts/output) documentation.

### Using the SDK { #using-the-sdk }

Now you can import and use the client code. It might look like this, and you will find that methods have autocompletion:

![Autocompletion and type hints for generated client methods](assets/31-generate-clients-official-image02.png)

The payload to send will also have autocompletion:

![Autocompletion for the payload fields name and price to send](assets/31-generate-clients-official-image03.png)

> **Tip: Tip**
>
>
> Note the autocompletion for `name` and `price`, which are defined in the `Item` model in the FastAPI app.

The data you send will have **inline errors**:

![Inline error when sent data is missing a field](assets/31-generate-clients-official-image04.png)

The response object likewise has autocompletion:

![Autocompletion for the message property of the response object](assets/31-generate-clients-official-image05.png)

## FastAPI App with Tags { #fastapi-app-with-tags }

In many cases, your FastAPI app will be larger, and you may use tags to divide different groups of *path operations*.

For example, you can have an **items**-related part and another **users**-related part, separated with tags:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    price: float

class ResponseMessage(BaseModel):
    message: str

class User(BaseModel):
    username: str
    email: str

@app.post("/items/", response_model=ResponseMessage, tags=["items"])
async def create_item(item: Item):
    return {"message": "Item received"}

@app.get("/items/", response_model=list[Item], tags=["items"])
async def get_items():
    return [
        {"name": "Plumbus", "price": 3},
        {"name": "Portal Gun", "price": 9001},
    ]

@app.post("/users/", response_model=ResponseMessage, tags=["users"])
async def create_user(user: User):
    return {"message": "User received"}
```
### Generate a TypeScript Client with Tags { #generate-a-typescript-client-with-tags }

If you generate a client for a FastAPI app that uses tags, the client code is usually also split according to the tags.

That way you can correctly organize and group things in the client code:

![ItemsService and UsersService split by tag](assets/31-generate-clients-official-image06.png)

In this example, you will have:

* `ItemsService`
* `UsersService`

### Client Method Names { #client-method-names }

Now, generated method names like `createItemItemsPost` don't look very clean:

```TypeScript
ItemsService.createItemItemsPost({name: "Plumbus", price: 5})
```

...because the client generator uses each *path operation*'s OpenAPI internal **operation ID**.

OpenAPI requires each operation ID to be unique across all *path operations*, so FastAPI uses the **function name**, **path**, and **HTTP method/operation** to generate the operation ID, because that ensures the operation ID is unique.

Next I will show you how to improve it. 🤓

## Custom Operation IDs and Better Method Names { #custom-operation-ids-and-better-method-names }

You can **modify** how these operation IDs are **generated** to make them simpler, so you get **cleaner method names** in the client.

In that case, you need to ensure in another way that each operation ID is still **unique**.

For example, you can ensure each *path operation* has a tag, then generate the operation ID based on the **tag** and the *path operation* **name** (function name).

### Custom Generate Unique ID Function { #custom-generate-unique-id-function }

FastAPI uses a **unique ID** for each *path operation*, used both for the **operation ID** and for any custom model names needed in requests or responses.

You can customize this function. It receives an `APIRoute` and returns a string.

For example, here it uses the first tag (you most likely have only one tag) and the *path operation* name (function name).

Then you can pass this custom function to **FastAPI** via the `generate_unique_id_function` parameter:

```python
from fastapi import FastAPI
from fastapi.routing import APIRoute
from pydantic import BaseModel

def custom_generate_unique_id(route: APIRoute):
    return f"{route.tags[0]}-{route.name}"

app = FastAPI(generate_unique_id_function=custom_generate_unique_id)

class Item(BaseModel):
    name: str
    price: float

class ResponseMessage(BaseModel):
    message: str

class User(BaseModel):
    username: str
    email: str

@app.post("/items/", response_model=ResponseMessage, tags=["items"])
async def create_item(item: Item):
    return {"message": "Item received"}

@app.get("/items/", response_model=list[Item], tags=["items"])
async def get_items():
    return [
        {"name": "Plumbus", "price": 3},
        {"name": "Portal Gun", "price": 9001},
    ]

@app.post("/users/", response_model=ResponseMessage, tags=["users"])
async def create_user(user: User):
    return {"message": "User received"}
```
### Generate a TypeScript Client with Custom Operation IDs { #generate-a-typescript-client-with-custom-operation-ids }

Now generate the client again, and you will see the method names have improved:

![After custom operation IDs, method names consist of the tag and function name](assets/31-generate-clients-official-image07.png)

As you can see, method names now consist of the tag and function name, no longer including URL path and HTTP operation information.

### Preprocess the OpenAPI Specification for the Client Generator { #preprocess-the-openapi-specification-for-the-client-generator }

There is still some **duplicate information** in the generated code.

We already know this method is related to **items** because it is in `ItemsService` (from the tag), but the method name still has the tag name prefix. 😕

Usually we still want to keep it in OpenAPI to ensure operation ID **uniqueness**.

But for the generated client, we can **modify** the OpenAPI operation IDs before generation, just to make method names nicer and **cleaner**.

We can download the OpenAPI JSON to an `openapi.json` file, then use a script like the following to **remove this tag prefix**:

```python
import json
from pathlib import Path

file_path = Path("./openapi.json")
openapi_content = json.loads(file_path.read_text())

for path_data in openapi_content["paths"].values():
    for operation in path_data.values():
        tag = operation["tags"][0]
        operation_id = operation["operationId"]
        to_remove = f"{tag}-"
        new_operation_id = operation_id[len(to_remove) :]
        operation["operationId"] = new_operation_id

file_path.write_text(json.dumps(openapi_content))
```
//// tab | Node.js

```Javascript
import * as fs from 'fs'

async function modifyOpenAPIFile(filePath) {
  try {
    const data = await fs.promises.readFile(filePath)
    const openapiContent = JSON.parse(data)

    const paths = openapiContent.paths
    for (const pathKey of Object.keys(paths)) {
      const pathData = paths[pathKey]
      for (const method of Object.keys(pathData)) {
        const operation = pathData[method]
        if (operation.tags && operation.tags.length > 0) {
          const tag = operation.tags[0]
          const operationId = operation.operationId
          const toRemove = `${tag}-`
          if (operationId.startsWith(toRemove)) {
            const newOperationId = operationId.substring(toRemove.length)
            operation.operationId = newOperationId
          }
        }
      }
    }

    await fs.promises.writeFile(
      filePath,
      JSON.stringify(openapiContent, null, 2),
    )
    console.log('File successfully modified')
  } catch (err) {
    console.error('Error:', err)
  }
}

const filePath = './openapi.json'
modifyOpenAPIFile(filePath)
```

////

That way, operation IDs are renamed from names like `items-get_items` to `get_items`, letting the client generator generate cleaner method names.

### Generate a TypeScript Client with the Preprocessed OpenAPI { #generate-a-typescript-client-with-the-preprocessed-openapi }

Because the final result is now saved in `openapi.json`, you need to update the input location:

```sh
npx @hey-api/openapi-ts -i ./openapi.json -o src/client
```

After generating the new client, you will have **clean method names** with **autocompletion**, **inline errors**, and more:

![Clean method names after preprocessing OpenAPI](assets/31-generate-clients-official-image08.png)

## Benefits { #benefits }

When using an auto-generated client, you get **autocompletion** for:

* Methods.
* Data in the request body, query parameters, etc.
* Response data.

You will also get **inline errors** for everything.

Whenever you update the backend code and **regenerate** the frontend, new *path operations* become available as methods, old methods are removed, and any other changes are reflected in the generated code. 🤓

This also means that if there are any changes, they are automatically **reflected** in the client code. And when you **build** the client, if there is any **mismatch** in the data used, it will error directly.

Therefore, you can **find many errors** early in the development cycle, without waiting until errors are exposed to end users in production before debugging where the problem is. ✨
