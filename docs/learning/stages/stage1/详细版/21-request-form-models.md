# 表单模型

清单：[阶段1 21-request-form-models](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/request-form-models/

## 本节目标

- 会把散写的 `Form()` 字段收进 Pydantic 模型并正确声明。
- 理解 `extra="forbid"` 的价值与表单模型的能力边界。
- 能判断什么时候用散字段、什么时候用模型。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 写法核心：`data: Annotated[FeedbackForm, Form()]`，模型每个字段就是一个表单字段。
- 约束写在模型里：`Field(min_length=2)`、`Field(ge=1, le=5)`，与 JSON 请求体模型完全同一套。
- 默认值即可选字段，`list[str]` 字段收同名重复值（如 `tags=快&tags=准`）。
- **`extra="forbid"` 值得开**：多传未声明字段直接 422，字段名拼错（如 `scroe`）不会被静默吞掉。
- 与 JSON 模型的区别只在编码：表单值全是字符串再转换，`score="5"` 变 `5`、`remember="true"` 变 `True`。
- 模型可复用：同一个 `LoginForm` 可被多个接口共用，也能脱离 HTTP 单独做单元测试。
- 函数签名只剩一个参数，字段增删只动模型，不动签名，接口层更干净。
- 客户端发送不变：`data=` 传字典，列表值自动展开成同名多值。
- 嵌套模型在表单里基本用不了：表单是扁平键值，需要嵌套就改 JSON。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

你可以在 FastAPI 中使用 **Pydantic 模型**声明**表单字段**。

> **注意：注意**
>
>
> 要使用表单，首先安装 [`python-multipart`](https://github.com/Kludex/python-multipart)。
>
> 将它添加到你的项目：
>
> ```console
> $ uv add python-multipart
> ```
>

> **注意：注意**
>
>
> 自 FastAPI 版本 `0.113.0` 起支持此功能。🤓
>

### 表单的 Pydantic 模型 { #pydantic-models-for-forms }

你只需声明一个 **Pydantic 模型**，其中包含你希望接收的**表单字段**，然后将参数声明为 `Form`：

```python
from typing import Annotated

from fastapi import FastAPI, Form
from pydantic import BaseModel

app = FastAPI()

class FormData(BaseModel):
    username: str
    password: str

@app.post("/login/")
async def login(data: Annotated[FormData, Form()]):
    return data
```

**FastAPI** 将从请求中的**表单数据**中**提取**出**每个字段**的数据，并提供你定义的 Pydantic 模型。

对于 [HTML 复选框](https://fastapi.tiangolo.com/zh/tutorial/request-forms/#boolean-form-fields)，请将布尔字段的默认值声明为 `False`。

### 检查文档 { #check-the-docs }

你可以在文档 UI 中验证它，地址为 `/docs`：

![官方示意图](../assets/21-request-form-models-official-image01.png)

### 禁止额外的表单字段 { #forbid-extra-form-fields }

在某些特殊使用情况下（可能并不常见），你可能希望将表单字段**限制**为仅在 Pydantic 模型中声明过的字段，并**禁止**任何**额外**的字段。

> **注意：注意**
>
>
> 自 FastAPI 版本 `0.114.0` 起支持此功能。🤓
>

你可以使用 Pydantic 的模型配置来 `forbid` 任何 `extra` 字段：

```python
from typing import Annotated

from fastapi import FastAPI, Form
from pydantic import BaseModel

app = FastAPI()

class FormData(BaseModel):
    username: str
    password: str
    model_config = {"extra": "forbid"}

@app.post("/login/")
async def login(data: Annotated[FormData, Form()]):
    return data
```

如果客户端尝试发送一些额外的数据，他们将收到**错误**响应。

例如，客户端尝试发送如下表单字段：

* `username`: `Rick`
* `password`: `Portal Gun`
* `extra`: `Mr. Poopybutthole`

他们将收到一条错误响应，表明字段 `extra` 不被允许：

```json
{
    "detail": [
        {
            "type": "extra_forbidden",
            "loc": ["body", "extra"],
            "msg": "Extra inputs are not permitted",
            "input": "Mr. Poopybutthole"
        }
    ]
}
```

### 组合表单模型 { #combine-form-models }

你可以将多个表单模型与单独的 `Form` 参数组合使用。

```python
from typing import Annotated

from fastapi import FastAPI, Form
from pydantic import BaseModel

app = FastAPI()

class Profile(BaseModel):
    name: str

class Preferences(BaseModel):
    tags: list[str] = []

@app.post("/profiles/")
async def create_profile(
    profile: Annotated[Profile, Form()],
    preferences: Annotated[Preferences, Form()],
    token: Annotated[str, Form()],
):
    return {"profile": profile, "preferences": preferences, "token": token}
```

客户端将 `name`、`tags` 和 `token` 作为表单字段发送。每个模型独立验证表单字段。

每个模型的 `extra` 配置都适用于所有表单字段，包括在其他参数或依赖项中声明的字段和文件。使用 `extra="forbid"` 时，该模型之外的任何字段都会被拒绝。使用 `extra="allow"` 时，这些字段会作为模型的额外数据被包含进来。

如果多个声明使用相同的表单字段名，每个声明都会验证该字段的值。请为共享字段使用兼容的类型和约束，以便 OpenAPI schema 能一致地描述它们。

### 可选表单模型 { #optional-form-models }

使用 `| None` 并将默认值设为 `None` 来声明表单模型，即可使这组字段变为可选。

```python
from typing import Annotated

from fastapi import FastAPI, Form
from pydantic import BaseModel

app = FastAPI()

class Profile(BaseModel):
    name: str
    age: int

@app.post("/profiles/")
async def create_profile(
    token: Annotated[str, Form()],
    profile: Annotated[Profile | None, Form()] = None,
):
    return {"token": token, "profile": profile}
```

如果既未发送 `name` 也未发送 `age`，则 `profile` 为 `None`。如果发送了其中任意一个字段，FastAPI 就会验证模型，并要求提供这两个字段。提交空值也算作提供了字段。

使用 `| None` 但不设置默认值时，该参数仍然是必填的。

额外字段遵循模型的 `extra` 配置。被忽略的额外字段不会使模型被视为已提供。

仅包含未勾选复选框的可选模型会被省略。发送 `enabled=false` 这样的值可以显式提供该模型。

### 可选的表单模型联合类型 { #optional-unions-of-form-models }

你也可以使用可选的模型联合类型。

```python
from typing import Annotated, Literal

from fastapi import FastAPI, Form
from pydantic import BaseModel

app = FastAPI()

class Person(BaseModel):
    kind: Literal["person"]
    name: str

class Company(BaseModel):
    kind: Literal["company"]
    company_name: str

@app.post("/contacts/")
async def create_contact(
    contact: Annotated[Person | Company | None, Form(discriminator="kind")] = None,
):
    return contact
```

如果未发送任何表单字段，则 `contact` 为 `None`。发送 `kind=person` 和 `name`，或发送 `kind=company` 和 `company_name`。判别器会选择要验证的模型。

### 组合表单模型联合类型 { #combine-unions-of-form-models }

你可以将联合类型与其他表单模型、单独的 `Form` 参数以及 `File` 参数组合使用。每个联合类型都会独立验证。

```python
from typing import Annotated, Literal

from fastapi import FastAPI, Form
from pydantic import BaseModel

app = FastAPI()

class Person(BaseModel):
    contact_type: Literal["person"]
    name: str

class Company(BaseModel):
    contact_type: Literal["company"]
    company_name: str

class Email(BaseModel):
    notification_type: Literal["email"]
    email: str

class SMS(BaseModel):
    notification_type: Literal["sms"]
    phone: str

@app.post("/contacts/")
async def create_contact(
    contact: Annotated[Person | Company, Form(discriminator="contact_type")],
    token: Annotated[str, Form()],
    notification: Annotated[
        Email | SMS | None, Form(discriminator="notification_type")
    ] = None,
):
    return {"contact": contact, "notification": notification, "token": token}
```

在同一个表单中发送所有字段。例如，发送 `contact_type=person`、`name=Rick`、`notification_type=email`、`email=rick@example.com` 和 `token=secret`。

省略通知字段即可让 `notification` 保持为 `None`。

### 表单模型与文件 { #form-models-and-files }

你也可以将表单模型与[文件参数](https://fastapi.tiangolo.com/zh/tutorial/request-files/)组合使用。

```python
from typing import Annotated

from fastapi import FastAPI, Form, UploadFile
from pydantic import BaseModel

app = FastAPI()

class Profile(BaseModel):
    name: str

@app.post("/profiles/")
async def create_profile(profile: Annotated[Profile, Form()], avatar: UploadFile):
    return {"profile": profile, "filename": avatar.filename}
```

这里，客户端使用 `multipart/form-data` 发送 `name` 字段和 `avatar` 文件。

### 总结 { #summary }

你可以使用 Pydantic 模型在 FastAPI 中声明表单字段。😎

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
class FeedbackForm(BaseModel):<br>
&nbsp;&nbsp;&nbsp;&nbsp;model_config = ConfigDict(<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">extra=&quot;forbid&quot;</span>)<br>
&nbsp;&nbsp;&nbsp;&nbsp;topic: str = Field(min_length=1, max_length=50)<br>
&nbsp;&nbsp;&nbsp;&nbsp;score: int = <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">Field(ge=1, le=5)</span><br>
<br>
@app.post(&quot;/feedback&quot;)<br>
def feedback(form: <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Annotated[FeedbackForm, Form()]</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return form.model_dump()
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">extra=&quot;forbid&quot;</b>：官方推荐：多传/拼错字段直接 422，不静默忽略</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">Field 约束</b>：表单字段同样带范围校验，和请求体模型一致</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">Form() 注入模型</b>：一组表单字段打包成模型，约等于 Spring 表单对象绑定</span></div>
</div>
</div>

## 增补：一问一答

**问**：表单模型和 JSON 请求体模型，声明写法差在哪？

<details><summary>看答案</summary>
表单模型要写 `Annotated[模型, Form()]`，JSON 模型直接写模型类型即可。
</details>

**问**：`extra="forbid"` 防的是什么问题？

<details><summary>看答案</summary>
多传/拼错字段名被静默忽略；开了之后直接 422 暴露问题。
</details>

**问**：表单模型里能嵌套另一个模型吗，为什么？

<details><summary>看答案</summary>
基本不能，表单编码是扁平键值，没有嵌套结构，复杂数据改 JSON。
</details>

## 增补：项目对照（agent-starter）

- 将来登录接口用 `LoginForm`（username/password/remember）收表单，校验集中一处。
- 若做无 JS 调试页，表单模型可复用 `AgentRequest` 的长度与去空白规则，避免 JSON 与表单两套标准漂移。
- 判断标准：字段 ≤3 个且不复用，散写 `Form()` 更直白；字段多、要复用、要单测校验逻辑，就上模型。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**表单字段打包成 BaseModel，用 Form() 注入**。和查询/Cookie/Header 模型同一思路，extra=forbid 值得开。

## 本章自检

- [ ] 能默写 `Annotated[模型, Form()]` 声明并说清漏写 Form 的后果。
- [ ] 能解释 extra=forbid 防什么、什么场景不开。
- [ ] 能说清表单模型与查询/请求头参数模型的共同模式。
- [ ] 运行示例，确认正常提交、多传字段 422、约束 422、布尔转换四处断言通过。
