# OpenAPI Webhooks

清单：[阶段2 29-openapi-webhooks](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/openapi-webhooks/（MIT 许可）

## 本节目标

- 能写 webhooks 声明并在 schema 里找到事件目录
- 能区分 webhooks 与 callbacks 的适用场景
- 能列出真推送要自建的五件事

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 与 callbacks 的区别：**callbacks 绑在某个接口上**（这次请求的回调），**webhooks 是全局事件清单**（订阅后长期接收，如 agent-finished）。
- 写法：建 APIRouter 定义事件端点样子，`FastAPI(webhooks=router)` 传入；事件名就是路径名。
- **只进 OpenAPI schema 的 webhooks 节点**，不注册真路由、不真推送；发送、签名、重试、幂等全自己实现。
- 订阅方要实现接收端并验签；事件体结构就是契约，改结构要版本化。
- 需要 OpenAPI 3.1（FastAPI 0.99+），老工具链可能不认 webhooks 节点。

</details>

有些情况下，您可能想告诉您的 API **用户**，您的应用程序可以携带一些数据调用*他们的*应用程序（给它们发送请求），通常是为了**通知**某种**事件**。

这意味着，与通常由您的用户向您的 API 发送请求的流程相反，是**您的 API**（或您的应用）可以**向他们的系统**（他们的 API、他们的应用）**发送请求**。

这通常被称为**网络钩子**（Webhook）。

### 使用网络钩子的步骤 { #webhooks-steps }

通常的过程是**您**在代码中**定义**要发送的消息，即**请求的主体**。

您还需要以某种方式定义您的应用程序将在**何时**发送这些请求或事件。

**用户**会以某种方式（例如在某个网页仪表板上）定义您的应用程序发送这些请求应该使用的 **URL**。

所有关于注册网络钩子的 URL 的**逻辑**以及发送这些请求的实际代码都由您决定。您可以在**自己的代码**中以任何想要的方式来编写它。

### 使用 `FastAPI` 和 OpenAPI 文档化网络钩子 { #documenting-webhooks-with-fastapi-and-openapi }

使用 **FastAPI**，您可以利用 OpenAPI 来自定义这些网络钩子的名称、您的应用可以发送的 HTTP 操作类型（例如 `POST`、`PUT` 等）以及您的应用将发送的**请求体**。

这能让您的用户更轻松地**实现他们的 API** 来接收您的**网络钩子**请求，他们甚至可能能够自动生成一些自己的 API 代码。

> **注意：注意**
>
>
> 网络钩子在 OpenAPI 3.1.0 及以上版本中可用，FastAPI `0.99.0` 及以上版本支持。
>

### 带有网络钩子的应用程序 { #an-app-with-webhooks }

当您创建一个 **FastAPI** 应用程序时，有一个 `webhooks` 属性可以用来定义网络钩子，方式与您定义*路径操作*的时候相同，例如使用 `@app.webhooks.post()` 。

```python
from datetime import datetime

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Subscription(BaseModel):
    username: str
    monthly_fee: float
    start_date: datetime

@app.webhooks.post("new-subscription")
def new_subscription(body: Subscription):
    """
    When a new user subscribes to your service we'll send you a POST request with this
    data to the URL that you register for the event `new-subscription` in the dashboard.
    """

@app.get("/users/")
def read_users():
    return ["Rick", "Morty"]
```

您定义的网络钩子将被包含在 `OpenAPI` 的架构中，并出现在自动生成的**文档 UI** 中。

> **注意：注意**
>
>
> `app.webhooks` 对象实际上只是一个 `APIRouter` ，与您在使用多个文件来构建应用程序时所使用的类型相同。
>

请注意，使用网络钩子时，您实际上并没有声明一个*路径*（比如 `/items/` ），您传递的文本只是这个网络钩子的**标识符**（事件的名称）。例如在 `@app.webhooks.post("new-subscription")` 中，网络钩子的名称是 `new-subscription` 。

这是因为我们预计**您的用户**会以其他方式（例如通过网页仪表板）来定义他们希望接收网络钩子的请求的实际 **URL 路径**。

#### 查看文档 { #check-the-docs }

现在您可以启动您的应用程序并访问 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)。

您会看到您的文档不仅有正常的*路径操作*显示，现在还多了一些**网络钩子**：

![官方示意图](../assets/29-openapi-webhooks-official-image01.png)

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">webhooks</span> = APIRouter()<br>
<br>
@webhooks.post(&quot;agent-finished&quot;)<br>
def agent_finished(body: AgentFinished):<br>
&nbsp;&nbsp;&nbsp;&nbsp;pass<br>
<br>
app = FastAPI(webhooks=webhooks)
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">只进 OpenAPI schema 的 webhooks 节点</b>：，不注册真路由、不真推送；发送、签名、重试、幂等全自己实现。</span></div>
</div>
</div>

## 一问一答

**问**：webhooks 和 callbacks 的核心区别？
2. 声明 webhooks 后框架会真推事件吗？
3. 订阅方为什么要验签？

<details><summary>看答案</summary>
1. callbacks 绑单个接口的本次回调；webhooks 是全局事件目录。
2. 不会，只写进 OpenAPI 文档，发送逻辑自己实现。
3. 防伪造事件打到接收端，确认事件确实来自你的服务。
</details>

## 项目对照（agent-starter）

以后 Agent 平台化：任务完成、工具报错等事件推给订阅方，webhooks 文档就是事件目录。现阶段用不上，先理解它和 callbacks 的分工。示例验证了 schema 里出现 agent-finished 事件，且没有真推送。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

**webhooks 是独立于具体接口的事件目录：声明「我会主动推这些事件给你」，同样只进文档、不真推。**

- 声明不等于推送；没写发送逻辑就什么都不会发生。
- 事件推送要签名（如 HMAC），否则订阅方无法分辨真假事件。

## 本章自检

- [ ] 能写 webhooks 声明并在 schema 里找到事件目录
- [ ] 能区分 webhooks 与 callbacks 的适用场景
- [ ] 能列出真推送要自建的五件事
