# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/29-openapi-webhooks/main.py
"""阶段 2 / 29-openapi-webhooks：在 OpenAPI 里声明 Webhook。

和上一节回调的区别：回调是"某次请求顺带留个地址、事后回打"，
Webhook 是"提前登记好事件目录"——你的应用在某些事件发生时
（比如新用户订阅），主动向用户登记的 URL 发请求通知他。

同样地，FastAPI 只负责把事件名、方法、请求体写进 OpenAPI 文档，
方便对方照着实现接收端（甚至自动生成代码）；
登记 URL 的逻辑、真正发送请求的代码，都由你自己实现。

声明方法：用 @app.webhooks.post("事件名") 注册，
app.webhooks 本质上就是一个 APIRouter。
注意括号里不是路径而是事件标识符——实际 URL 由用户
在控制台之类的地方登记，不写死在你的代码里。
（Webhook 需要 OpenAPI 3.1+，FastAPI 0.99+ 已支持。）

启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/29-openapi-webhooks/main.py`
然后打开 http://127.0.0.1:8000/docs ，除了普通路径操作，还能看到 Webhooks 一节。
"""

from datetime import datetime

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


# 事件发生时我们发给对方的请求体形状。
class Subscription(BaseModel):
    username: str
    monthly_fee: float
    start_date: datetime


# 注册一个名为 new-subscription 的 webhook 事件。
# 函数体可以为空：它不会被你的应用调用，纯粹是给对方看的声明；
# docstring 会出现在文档里，写清"什么时候发、发到哪"最有用。
@app.webhooks.post("new-subscription")
def new_subscription(body: Subscription):
    """
    有新用户订阅时，我们会把这份数据 POST 到你为
    new-subscription 事件登记的 URL。
    """


# 普通路径操作照常写，和 webhook 声明互不影响。
@app.get("/users/")
def read_users():
    return ["Rick", "Morty"]
