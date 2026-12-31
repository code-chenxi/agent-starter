# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/32-advanced-python-types/main.py
"""阶段 2 / 32-advanced-python-types：Union、Optional 与竖线写法。

一句话：三种写法表达的是同一件事——「这个值可以是某类型，也可以是 None」。
差别只在可读性，以及个别场合（比如把类型当参数传）竖线用不了。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/32-advanced-python-types/main.py`
"""

from typing import Optional, Union

from fastapi import FastAPI
from pydantic import BaseModel


# 写法一：Union[str, None]。当类型不是写在注解位置、而是作为参数
# 传给别的函数时（例如 response_model=...），老代码常用这种写法。
def say_hi_union(name: Union[str, None]) -> str:
    message = f"Hi {name}!"
    print(message)
    return message


# 写法二：Optional[str]，是 Union[str, None] 的简写，底层完全一样。
# 不推荐的原因纯粹是词义误导：optional 看着像「可以不传」，
# 其实它只表示「可以传 None」，参数本身照样必填（没有默认值时）。
# 也就是说 say_hi_optional() 不传参会报错，say_hi_optional(name=None) 才合法。
def say_hi_optional(name: Optional[str]) -> str:
    message = f"Hey {name}!"
    print(message)
    return message


# 写法三：str | None，现代 Python 的首选，短且意思直白。
# 大多数场合都能直接用它，不必再纠结前两种名字。
def say_hi_pipe(name: str | None) -> str:
    message = f"Hey {name}!"
    print(message)
    return message


# 同样的道理也适用于模型字段：下面三个字段类型等价，
# 只是最后一个字段给了默认值 None，所以它才是真的可以省略不传。
class Greeting(BaseModel):
    name_union: Union[str, None]
    name_optional: Optional[str]
    name_pipe: str | None = None


class Item(BaseModel):
    name: str
    price: float


class Message(BaseModel):
    message: str


app = FastAPI()


# 把三种函数各挂一条路由对照。注意路由参数给了默认值 None，
# 所以查询参数可以省略——这是默认值带来的可选，和类型里有没有 None 无关。
@app.get("/say-hi-union")
def greet_union(name: Union[str, None] = None):
    return {"message": say_hi_union(name)}


@app.get("/say-hi-optional")
def greet_optional(name: Optional[str] = None):
    return {"message": say_hi_optional(name)}


@app.get("/say-hi-pipe")
def greet_pipe(name: str | None = None):
    return {"message": say_hi_pipe(name)}


# response_model= 这里传的是一个类型对象，正是文档说的
# 「竖线不方便时用 Union」的典型位置：响应要么是 Item，要么是 Message。
@app.get("/maybe-item", response_model=Union[Item, Message])
def maybe_item(found: bool = True):
    if found:
        return Item(name="Plumbus", price=3)
    return Message(message="not found")


@app.post("/greeting")
def create_greeting(greeting: Greeting):
    # 三个字段回显出来，方便在 /docs 里试传 null 对照行为。
    return greeting
