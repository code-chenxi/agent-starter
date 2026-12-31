# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/28-openapi-callbacks/main.py
"""阶段 2 / 28-openapi-callbacks：在 OpenAPI 里声明回调。

场景：外部开发者调用你的 API 创建发票，并留一个 callback_url；
等发票付完款，你的 API 要反过来向他的系统发一个 POST 通知——
这个"反打回去"的请求就叫回调。

关键认知：FastAPI 只负责把回调的形状写进 OpenAPI 文档
（对方该实现什么路径、收什么请求体、回什么响应），
真正发那个 HTTP 请求的代码要你自己写（见文末的辅助函数）。
声明方法：单独建一个 APIRouter 写"对方应该实现的接口"，
再把它的 .routes 传给自己路由的 callbacks= 参数。

启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/28-openapi-callbacks/main.py`
然后打开 http://127.0.0.1:8000/docs ，在 POST /invoices/ 下能看到 Callbacks 一节。
"""

import httpx
from fastapi import APIRouter, FastAPI
from pydantic import BaseModel, HttpUrl

app = FastAPI()


# 外部开发者创建发票时提交的请求体。
class Invoice(BaseModel):
    id: str
    title: str | None = None
    customer: str
    total: float


# 回调时我们发给对方的事件内容。
class InvoiceEvent(BaseModel):
    description: str
    paid: bool


# 对方收到回调后应该返回的响应形状。
class InvoiceEventReceived(BaseModel):
    ok: bool


# 这个 router 不是给自己用的：它描述的是"对方系统应该实现的接口"，
# 写的时候要站在对方开发者的视角想：他要收什么、回什么。
invoices_callback_router = APIRouter()


# 路径里可以嵌 OpenAPI 表达式：{$callback_url} 取自创建发票时的
# 查询参数，{$request.body.id} 取自请求体里的发票 id。
# 例如对方传 callback_url=https://www.external.org/events、发票 id 为
# 2expen51ve，回调就会打到 https://www.external.org/events/invoices/2expen51ve。
# 函数体只有 pass：这段代码永远不会在你的应用里执行，纯粹是文档。
@invoices_callback_router.post(
    "{$callback_url}/invoices/{$request.body.id}",
    response_model=InvoiceEventReceived,
)
def invoice_notification(body: InvoiceEvent):
    pass


# callbacks= 传的是 router 的 .routes（路由列表），不是 router 本身；
# FastAPI 拿它生成回调部分的 OpenAPI 文档。
# callback_url 用 HttpUrl 类型，传进来的字符串会被校验成合法 URL。
@app.post("/invoices/", callbacks=invoices_callback_router.routes)
def create_invoice(invoice: Invoice, callback_url: HttpUrl | None = None):
    """
    创建一张发票。

    设想中的完整流程：把发票发给客户、收款，
    然后向调用方留下的 callback_url 发回调通知付款结果。
    这里只演示声明与文档，回调的实际发送见下面的辅助函数。
    """
    # 真实业务在这里落库、收款，事后再调用 notify_invoice_paid 发通知。
    return {"msg": "Invoice received"}


def notify_invoice_paid(callback_url: str, invoice_id: str) -> None:
    """真正发送回调的代码长这样：就是一次普通 HTTP POST。

    框架不会替你发，时机、重试、签名都由你自己决定；
    请求体形状要和上面 InvoiceEvent 的声明对齐，
    这样对方按文档实现的接口才能正确接收。
    """
    httpx.post(
        f"{callback_url.rstrip('/')}/invoices/{invoice_id}",
        json={"description": "Invoice paid", "paid": True},
        timeout=10,
    )
