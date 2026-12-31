# Custom Request and APIRoute Class

Learning index: [How-To 03-custom-request-and-route](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/how-to/custom-request-and-route/ (MIT license)

## Goals for This Section

- Understand the chain a request goes through before entering the path operation function: route matching → `get_route_handler` → dependencies and validation → function;
- Be able to write an `APIRoute` subclass that uniformly adds behavior to routes (such as timing, logging, changing request body parsing);
- Know what a custom `Request` subclass can change, and when middleware or dependencies should be used instead.

In some cases, you may want to override the logic used by the `Request` and `APIRoute` classes.

In particular, this is a good alternative when you would otherwise put that logic in middleware.

For example, if you want to read or manipulate the request body before the application processes it.

> **Danger: Danger**
>
>
> This is an "advanced" feature.
>
> If you are just starting with **FastAPI**, you can skip this section for now.

## Use Cases { #use-cases }

Some use cases include:

* Converting a non-JSON request body to JSON (for example [`msgpack`](https://msgpack.org/index.html)).
* Decompressing a gzip-compressed request body.
* Automatically logging all request bodies.

## Handle Custom Request Body Encodings { #handle-custom-request-body-encodings }

Let's see how to decompress gzip requests with a custom `Request` subclass.

And an `APIRoute` subclass to use that custom request class.

### Create a Custom `GzipRequest` Class { #create-a-custom-gziprequest-class }

First, we create a `GzipRequest` class that overrides the `Request.body()` method: it decompresses the request body when the corresponding marker is present in the request headers.

If there is no `gzip` in the request headers, it will not try to decompress.

That way, the same route class can handle both gzip-compressed and uncompressed requests.

```python
import gzip
from collections.abc import Callable
from typing import Annotated

from fastapi import Body, FastAPI, Request, Response
from fastapi.routing import APIRoute


class GzipRequest(Request):
    async def body(self) -> bytes:
        if not hasattr(self, "_body"):
            body = await super().body()
            if "gzip" in self.headers.getlist("Content-Encoding"):
                body = gzip.decompress(body)
            self._body = body
        return self._body


class GzipRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            request = GzipRequest(request.scope, request.receive)
            return await original_route_handler(request)

        return custom_route_handler


app = FastAPI()
app.router.route_class = GzipRoute


@app.post("/sum")
async def sum_numbers(numbers: Annotated[list[int], Body()]):
    return {"sum": sum(numbers)}
```

### Create a Custom `GzipRoute` Class { #create-a-custom-gziproute-class }

Next, we create a custom subclass of `fastapi.routing.APIRoute` to use `GzipRequest`.

This time, we override the `APIRoute.get_route_handler()` method.

This method returns a function responsible for receiving the request and returning the response.

Here we use it to wrap the original request as a `GzipRequest`.

```python
import gzip
from collections.abc import Callable
from typing import Annotated

from fastapi import Body, FastAPI, Request, Response
from fastapi.routing import APIRoute


class GzipRequest(Request):
    async def body(self) -> bytes:
        if not hasattr(self, "_body"):
            body = await super().body()
            if "gzip" in self.headers.getlist("Content-Encoding"):
                body = gzip.decompress(body)
            self._body = body
        return self._body


class GzipRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            request = GzipRequest(request.scope, request.receive)
            return await original_route_handler(request)

        return custom_route_handler


app = FastAPI()
app.router.route_class = GzipRoute


@app.post("/sum")
async def sum_numbers(numbers: Annotated[list[int], Body()]):
    return {"sum": sum(numbers)}
```

> **Note: Technical Details**
>
>
> `Request` has a `request.scope` attribute, which is a Python `dict` containing metadata related to the request.
>
> `Request` also contains `request.receive`, which is a function used to "receive" the request body.
>
> Both the `scope` dictionary and the `receive` function are part of the ASGI specification.
>
> Creating a new `Request` instance requires both of these: `scope` and `receive`.
>
> To learn more about `Request`, see [Starlette's Request documentation](https://starlette.dev/requests/).

The only difference in the function returned by `GzipRequest.get_route_handler` is that it converts the `Request` to a `GzipRequest`.

That way, before being passed to our *path operation*, `GzipRequest` is responsible for decompressing the data (when needed).

After that, the rest of the processing logic is exactly the same.

But because we modified `GzipRequest.body`, when **FastAPI** needs to read it, the request body will be decompressed automatically.

## Accessing the Request Body in an Exception Handler { #accessing-the-request-body-in-an-exception-handler }

> **Tip: Tip**
>
>
> To solve similar problems, using the `body` in a custom handler for `RequestValidationError` is often simpler ([Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/)).
>
> But this example also works, and shows how to interact with the internal components.

We can also use the same approach to access the request body in an exception handler.

All that's needed is to process the request in a `try`/`except` block:

```python
from collections.abc import Callable
from typing import Annotated

from fastapi import Body, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute


class ValidationErrorLoggingRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            try:
                return await original_route_handler(request)
            except RequestValidationError as exc:
                body = await request.body()
                detail = {"errors": exc.errors(), "body": body.decode()}
                raise HTTPException(status_code=422, detail=detail)

        return custom_route_handler


app = FastAPI()
app.router.route_class = ValidationErrorLoggingRoute


@app.post("/")
async def sum_numbers(numbers: Annotated[list[int], Body()]):
    return sum(numbers)
```

If an exception occurs, the `Request` instance is still in scope, so we can read and use the request body when handling the error:

```python
from collections.abc import Callable
from typing import Annotated

from fastapi import Body, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute


class ValidationErrorLoggingRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            try:
                return await original_route_handler(request)
            except RequestValidationError as exc:
                body = await request.body()
                detail = {"errors": exc.errors(), "body": body.decode()}
                raise HTTPException(status_code=422, detail=detail)

        return custom_route_handler


app = FastAPI()
app.router.route_class = ValidationErrorLoggingRoute


@app.post("/")
async def sum_numbers(numbers: Annotated[list[int], Body()]):
    return sum(numbers)
```

## Custom `APIRoute` Class in a Router { #custom-apiroute-class-in-a-router }

You can also set the `route_class` parameter of `APIRouter`:

```python
import time
from collections.abc import Callable

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.routing import APIRoute


class TimedRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            before = time.time()
            response: Response = await original_route_handler(request)
            duration = time.time() - before
            response.headers["X-Response-Time"] = str(duration)
            print(f"route duration: {duration}")
            print(f"route response: {response}")
            print(f"route response headers: {response.headers}")
            return response

        return custom_route_handler


app = FastAPI()
router = APIRouter(route_class=TimedRoute)


@app.get("/")
async def not_timed():
    return {"message": "Not timed"}


@router.get("/timed")
async def timed():
    return {"message": "It's the time of my life"}


app.include_router(router)
```

In this example, the *path operations* under `router` will use the custom `TimedRoute` class, and the response will have an extra `X-Response-Time` header containing the time taken to generate the response:

```python
import time
from collections.abc import Callable

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.routing import APIRoute


class TimedRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            before = time.time()
            response: Response = await original_route_handler(request)
            duration = time.time() - before
            response.headers["X-Response-Time"] = str(duration)
            print(f"route duration: {duration}")
            print(f"route response: {response}")
            print(f"route response headers: {response.headers}")
            return response

        return custom_route_handler


app = FastAPI()
router = APIRouter(route_class=TimedRoute)


@app.get("/")
async def not_timed():
    return {"message": "Not timed"}


@router.get("/timed")
async def timed():
    return {"message": "It's the time of my life"}


app.include_router(router)
```
