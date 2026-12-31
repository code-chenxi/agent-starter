# Change the Response Status Code

Learning index: [Advanced User Guide 09-response-change-status-code](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/response-change-status-code/ (MIT License)

## Goals for this section

- Be able to use a `Response` parameter to change the status code and write an endpoint with two statuses, 200/201
- Know that after changing the status code, `response_model` still filters and converts the returned data
- Know that the status code can also be set in a dependency, and the last one set wins

You might have already learned that you can set the default [response status code](https://fastapi.tiangolo.com/tutorial/response-status-code/).

But in some cases, you need to return a status code different from the default.

## Use Case { #use-case }

For example, suppose you want to return an HTTP status code of "OK" `200` by default.

But if the data doesn't exist, you want to create it and return an HTTP status code of "CREATED" `201`.

But you still want to be able to filter and convert the data you return with a `response_model`.

For these cases, you can use a `Response` parameter.

## Use a `Response` Parameter { #use-a-response-parameter }

You can declare a parameter of type `Response` in your *path operation function* (just as you can for cookies and headers).

Then you can set the `status_code` in that *temporary* response object.

```python
from fastapi import FastAPI, Response, status

app = FastAPI()

tasks = {"foo": "Listen to the Bar Fighters"}

@app.put("/get-or-create-task/{task_id}", status_code=200)
def get_or_create_task(task_id: str, response: Response):
    if task_id not in tasks:
        tasks[task_id] = "This didn't exist before"
        response.status_code = status.HTTP_201_CREATED
    return tasks[task_id]
```
Then you can return whatever object you need as usual (a `dict`, a database model, etc.).

If you declare a `response_model`, it will still be used to filter and convert the object you return.

**FastAPI** will use that *temporary* response to extract the status code (and also cookies and headers) and put them in the final response containing the value you returned, filtered by any `response_model`.

You can also declare a `Response` parameter in a dependency and set the status code in it. But note that the last status code set will be the one that takes effect.
