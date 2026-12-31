# Extra Data Types

Learning index: [Tutorial - User Guide 12-extra-data-types](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/extra-data-types/ (MIT license)

## Goals for this section

- Be able to declare parameters with `UUID`/`datetime`/`date`/`time`/`timedelta`
- Know how these types are represented in requests and responses
- Know that `Decimal`, `bytes`, and `frozenset` can also be used as type declarations
- Be able to do date arithmetic with `datetime` and `timedelta` inside a function

So far you have been using common data types, like:

* `int`
* `float`
* `str`
* `bool`

But you can also use more complex data types.

You will still have the same functionality as so far:

* Great editor support.
* Data conversion for incoming requests.
* Data conversion for response data.
* Data validation.
* Automatic annotation and documentation.

## Other data types { #other-data-types }

Here are some of the other data types you can use:

* `UUID`:
    * A standard "Universally Unique Identifier", common as an ID in many databases and systems.
    * In requests and responses it will be represented as a `str`.
* `datetime.datetime`:
    * A Python `datetime.datetime`.
    * In requests and responses it will be represented as a `str` in ISO 8601 format, for example: `2008-09-15T15:53:00+05:00`.
* `datetime.date`:
    * A Python `datetime.date`.
    * In requests and responses it will be represented as a `str` in ISO 8601 format, for example: `2008-09-15`.
* `datetime.time`:
    * A Python `datetime.time`.
    * In requests and responses it will be represented as a `str` in ISO 8601 format, for example: `14:23:55.003`.
* `datetime.timedelta`:
    * A Python `datetime.timedelta`.
    * In requests and responses it will be represented as a `float` of total seconds.
    * Pydantic also allows representing it as "ISO 8601 time diff encoding", [see the docs for more information](https://pydantic.dev/docs/validation/latest/concepts/serialization/#custom-serializers).
* `frozenset`:
    * In requests and responses, treated the same as a `set`:
        * In requests, a list will be read, duplicates eliminated and converted to a `set`.
        * In responses, the `set` will be converted to a `list`.
        * The generated schema will specify that the `set` values are unique (using JSON Schema's `uniqueItems`).
* `bytes`:
    * Standard Python `bytes`.
    * In requests and responses it will be treated as `str`.
    * The generated schema will specify that it's a `str` with `binary` "format".
* `Decimal`:
    * Standard Python `Decimal`.
    * In requests and responses it will be handled the same as a `float`.
* You can check all the valid Pydantic data types here: [Pydantic data types](https://pydantic.dev/docs/validation/latest/concepts/types/).

## Example { #example }

Here's an example of a *path operation* with parameters using some of the types above.

```python
from datetime import datetime, time, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import Body, FastAPI

app = FastAPI()

@app.put("/items/{item_id}")
async def read_items(
    item_id: UUID,
    start_datetime: Annotated[datetime, Body()],
    end_datetime: Annotated[datetime, Body()],
    process_after: Annotated[timedelta, Body()],
    repeat_at: Annotated[time | None, Body()] = None,
):
    start_process = start_datetime + process_after
    duration = end_datetime - start_process
    return {
        "item_id": item_id,
        "start_datetime": start_datetime,
        "end_datetime": end_datetime,
        "process_after": process_after,
        "repeat_at": repeat_at,
        "start_process": start_process,
        "duration": duration,
    }
```

Notice that the parameters inside of the function have native data types, and you can, for example, perform normal date operations, like:

```python
from datetime import datetime, time, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import Body, FastAPI

app = FastAPI()

@app.put("/items/{item_id}")
async def read_items(
    item_id: UUID,
    start_datetime: Annotated[datetime, Body()],
    end_datetime: Annotated[datetime, Body()],
    process_after: Annotated[timedelta, Body()],
    repeat_at: Annotated[time | None, Body()] = None,
):
    start_process = start_datetime + process_after
    duration = end_datetime - start_process
    return {
        "item_id": item_id,
        "start_datetime": start_datetime,
        "end_datetime": end_datetime,
        "process_after": process_after,
        "repeat_at": repeat_at,
        "start_process": start_process,
        "duration": duration,
    }
```

## Summary

In one sentence: **annotate types like UUID, datetime, and timedelta and they are parsed and validated automatically**. Inside the function you get real objects, and they are serialized again when returned.
