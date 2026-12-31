# Base64 Bytes in JSON

Learning index: [Advanced User Guide 33-json-base64-bytes](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/json-base64-bytes/ (MIT License)

## Objectives for This Section

- Know that putting binary data in JSON requires base64 and is less efficient than using files directly
- Be able to use val_json_bytes so a bytes field accepts base64 and decodes it
- Be able to use ser_json_bytes so a bytes field outputs base64
- Be able to use the same model to handle both base64 input and output

If your app needs to receive and send JSON data that needs to include binary data, you can encode it as base64.

## Base64 vs. Files { #base64-vs-files }

First consider whether you can use [Request Files](https://fastapi.tiangolo.com/tutorial/request-files/) to upload binary data and [Custom Response - FileResponse](https://fastapi.tiangolo.com/advanced/custom-response/#fileresponse) to send binary data, instead of encoding it into JSON.

JSON can only contain UTF-8 encoded strings, so it cannot directly contain raw bytes.

Base64 can encode binary data as a string, but it uses more characters than the original binary for this, so it is usually less efficient than using files directly.

Only use base64 when you really need to include binary data in JSON and cannot use files.

## Pydantic `bytes` { #pydantic-bytes }

You can declare a Pydantic model with a `bytes` field, then in the model config use `val_json_bytes` to specify using base64 to *validate* the incoming JSON data; as part of validation, it will decode that base64 string into bytes.

```python
from fastapi import FastAPI
from pydantic import BaseModel

class DataInput(BaseModel):
    description: str
    data: bytes

    model_config = {"val_json_bytes": "base64"}
app = FastAPI()

@app.post("/data")
def post_data(body: DataInput):
    content = body.data.decode("utf-8")
    return {"description": body.description, "content": content}
```
When you check `/docs`, you will see that the field `data` expects to receive base64-encoded bytes:

<div class="screenshot">
![Field data expects to receive base64-encoded bytes](assets/33-json-base64-bytes-official-image01.png)
</div>

You can send a request like this:

```json
{
    "description": "Some data",
    "data": "aGVsbG8="
}
```

> **Tip: Tip**
>
>
> `aGVsbG8=` is the base64 encoding of `hello`.

Pydantic will then decode that base64 string and provide the raw bytes in the model's `data` field.

You will receive a response like this:

```json
{
  "description": "Some data",
  "content": "hello"
}
```

## Pydantic `bytes` for Output Data { #pydantic-bytes-for-output-data }

For output data, you can also use `ser_json_bytes` in the model config for a `bytes` field, and Pydantic will *serialize* the bytes as base64 when generating the JSON response.

```python
from fastapi import FastAPI
from pydantic import BaseModel
class DataOutput(BaseModel):
    description: str
    data: bytes

    model_config = {"ser_json_bytes": "base64"}
app = FastAPI()
@app.get("/data")
def get_data() -> DataOutput:
    data = "hello".encode("utf-8")
    return DataOutput(description="A plumbus", data=data)
```
## Pydantic `bytes` for Input and Output Data { #pydantic-bytes-for-input-and-output-data }

Of course, you can also use the same model configured with base64 to handle both input (using `val_json_bytes` for *validation*) and output (using `ser_json_bytes` for *serialization*) when receiving and sending JSON data.

```python
from fastapi import FastAPI
from pydantic import BaseModel
class DataInputOutput(BaseModel):
    description: str
    data: bytes

    model_config = {
        "val_json_bytes": "base64",
        "ser_json_bytes": "base64",
    }
app = FastAPI()
@app.post("/data-in-out")
def post_data_in_out(body: DataInputOutput) -> DataInputOutput:
    return body
```
