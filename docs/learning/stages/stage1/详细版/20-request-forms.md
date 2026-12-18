# 表单请求（清单 阶段1 20-request-forms）

详细版。提炼版见 `../提炼版/20-request-forms.md`。
配套代码：`examples/stage1/20_request_forms.py`（TestClient 自测，直接运行；需 python-multipart）。
官方链接：https://fastapi.tiangolo.com/tutorial/request-forms/

## 学习目标

- 能说清表单编码与 JSON 编码的区别，以及各自适用场景。
- 会用 `Annotated[..., Form()]` 声明带校验的表单字段。
- 知道 python-multipart 的作用，客户端发送方式不会用错。

## 1. 表单是什么编码

HTML 表单提交时，浏览器把字段拼成 `username=ada&password=s3cret` 放在请求体里，Content-Type 标为 `application/x-www-form-urlencoded`。
它和 URL 查询串长得一模一样，区别只是位置：查询串在 URL 里，表单在请求体里。
**所有值都是字符串**，没有嵌套、没有数组字面量（同名字段可重复出现），这是它与 JSON 的根本差距。
类比 Spring：`@ModelAttribute` 绑的就是这种编码，`@RequestBody` 绑 JSON，两条路在 FastAPI 里分别对应 `Form()` 与请求体模型。

## 2. 声明表单字段

```python
from typing import Annotated
from fastapi import Form

@app.post("/login")
def login(username: Annotated[str, Form()],
          password: Annotated[str, Form()]):
    return {"username": username, "token_type": "bearer",
            "access_token": f"demo-token-for-{username}"}
```

- 必须显式写 `Form()`：不写的话，标量参数默认被当成查询参数，表单里传的值根本绑不上。
- 旧写法 `username: str = Form()` 也能用，但新代码统一 `Annotated` 风格，与 Query/Path 保持一致。
- 校验照常可用：`Form(min_length=2)`、`Form(ge=1, le=5)`，默认值表示可选字段，失败自动 422 并指出字段。
- 类型转换自动发生：表单传来的 `"5"` 绑到 `int` 字段变 `5`，传 `"abc"` 则 422。
- **依赖 python-multipart**：FastAPI 把表单/文件解析交给它，没装时一调接口就报错；装包时注意包名是 `python-multipart`，导入名是 `multipart`。

## 3. 客户端怎么发

```python
# TestClient / httpx：data= 是表单，json= 是 JSON，别混
client.post("/login", data={"username": "ada", "password": "s3cret"})
# curl：-d 自动带表单 Content-Type
# curl -X POST localhost:8000/login -d 'username=ada&password=s3cret'
```

示例专门演示了错误用法：同一接口用 `json=` 发送得到 422。原因不是字段不对，而是 Content-Type 对不上——框架按表单编码去解析 JSON 文本，解析不出字段。
反过来 JSON 接口收到表单编码同样 422。**先对编码，再谈字段**，这是排查这类 422 的第一步：看请求头 Content-Type 是什么、接口声明的是什么。

## 4. 什么时候用表单，什么时候不用

用表单的场合：

- **OAuth2 密码模式登录**：规范要求 `username/password` 以表单提交（35 节起的安全章节会用到），这是学表单的主要理由。
- 对接只支持表单的第三方回调、支付通知等。
- 无 JS 的简单 HTML 页面原生提交。

不用表单的场合：自家前后端 API 一律 JSON。嵌套对象、列表、布尔、null 这些 JSON 都有原生表达，表单只能靠约定硬凑；校验错误信息 JSON 路径也更完整。
一句话：**表单是兼容性选项，不是默认选项。**

## 5. 落到 agent-starter

- `/agent` 保持 JSON 不变，`AgentRequest` 模型就是正确形态。
- 将来加登录鉴权时，`POST /login` 必须按 OAuth2 规范收表单，本节的 `login` 示例就是雏形；真实实现要查库验哈希、发 token，密码绝不回显（示例断言了响应不含密码）。
- 若想做个零构建的调试页（原生 `<form>` 直接提交 prompt），后端需要一个表单版入口；但正式前端走 JSON，不要为调试页污染主接口。
- 字段超过四五个就升级到表单模型（21 节），签名保持干净。

## 6. 常见坑

- **忘装 python-multipart**：报错信息不直观，先查这个包在不在。
- **字段忘写 `Form()`**：被当查询参数，表单传什么都绑不上，还容易误以为是前端没传。
- **客户端用 `json=` 发表单接口**：422，先查 Content-Type。
- **把密码写进日志或响应**：表单登录接口最容易顺手打印整个请求体，禁止。
- **指望表单传嵌套结构**：只能扁平键值，复杂结构改 JSON 或用表单模型 + JSON 字符串字段（不推荐）。

## 7. 字段细节：同名多值与可选字段

表单允许同名字段重复出现，声明为列表即可收下：

```python
@app.post("/survey")
def survey(tags: Annotated[list[str], Form()]):
    return {"tags": tags}
# 发送 data={"tags": ["快", "准"]}，编码为 tags=快&tags=准
```

- 可选字段给默认值：`comment: Annotated[str, Form()] = ""`，不传时用默认值，传了空串也是空串，两者要分清。
- 布尔字段传 `"true"/"false"` 能转，传 `"yes"` 之类非标准写法容易 422，前端统一用 true/false。
- 字段名要和表单里的 `name` 属性逐字一致，包括下划线；对不上时必填字段报缺失，排查先对名字。

## 本章自检

- [ ] 能说清表单编码与 JSON 编码在结构、类型、Content-Type 上的区别。
- [ ] 能写出带校验与默认值的 `Form()` 字段，并用 `data=` 正确发送。
- [ ] 知道 OAuth2 登录为什么必须是表单。
- [ ] 运行示例，确认正常登录、json 误发 422、评分校验 422 三处断言通过。

官方链接：https://fastapi.tiangolo.com/tutorial/request-forms/
