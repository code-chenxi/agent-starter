# Debugging: Breakpoints, Logs, and How to Locate Problems

Learning index: [Tutorial - User Guide 50-debugging](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/debugging/ (MIT license)

## Goals for This Section

- Be able to write `uvicorn.run` into the application file and use `__name__ == "__main__"` to start it only when run directly.
- Be able to explain the difference in `__name__` between running directly and being imported by another file.
- Be able to run the application with the VS Code or PyCharm debugger and stop at breakpoints.

You can connect the debugger in your editor, for example with Visual Studio Code or PyCharm.

## Call `uvicorn` { #call-uvicorn }

Import and run `uvicorn` directly in your FastAPI app:

```python
import uvicorn
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    a = "a"
    b = "b" + a
    return {"hello world": b}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
```
### About `__name__ == "__main__"` { #about-name-main }

The main purpose of `__name__ == "__main__"` is to execute some code when the file is called with:

```console
$ uv run python myapp.py
```
and not when it's imported by another file, like:

```Python
from myapp import app
```
#### More Details { #more-details }

Let's say your file is named `myapp.py`.

If you run it like:

```console
$ uv run python myapp.py
```
then the internal variable `__name__`, automatically created by Python in the file, will have the string `"__main__"` as its value.

So, this section:

```Python
    uvicorn.run(app, host="0.0.0.0", port=8000)
```
will run.

---

It won't if you import the module (file).

So, if you have another file `importer.py` like:

```Python
from myapp import app

# some other code
```
in that case, the variable `__name__` automatically created inside `myapp.py` won't have the value `"__main__"`.

So, that line:

```Python
    uvicorn.run(app, host="0.0.0.0", port=8000)
```
won't be executed.

> **Note: Note**
>
>
> For more information check the [official Python documentation](https://docs.python.org/3/library/__main__.html).
>

## Run Your Code with Your Debugger { #run-your-code-with-your-debugger }

As the Uvicorn server is run directly from the code, you can call the Python program (your FastAPI application) directly from your debugger.

---

For example, in Visual Studio Code you can:

* Go to the "Debug" panel.
* "Add Configuration...".
* Select "Python".
* Use the option "`Python: Current File (Integrated Terminal)`" to run the debugger.

Then it will start the server with your **FastAPI** code, stop at breakpoints, etc.

It might look like this:

![VS Code debugging: stopped at a breakpoint](assets/50-debugging-official-image01.png)

---

If you use PyCharm, you can:

* Open the "Run" menu.
* Select "Debug...".
* Then a context menu appears.
* Select the file to debug (in this example `main.py`).

Then it will start the server with your **FastAPI** code, stop at breakpoints, etc.

It might look like this:

![PyCharm debugging: stopped at a breakpoint](assets/50-debugging-official-image02.png)

## Summary

In one sentence: **first triage by status code (404 matching / 422 validation / 500 function), then locate with breakpoints or logs**. Turn a minimal reproduction into a test to prevent regressions.
