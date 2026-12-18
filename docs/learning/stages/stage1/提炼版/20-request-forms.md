# 表单请求（清单 阶段1 20-request-forms）

提炼版。详细版见 `../详细版/20-request-forms.md`。
配套代码：`examples/stage1/20_request_forms.py`（TestClient 自测，直接运行；需 python-multipart）。
官方链接：https://fastapi.tiangolo.com/tutorial/request-forms/

## 一句话

**表单是另一种请求体编码（`application/x-www-form-urlencoded`），字段用 `Form()` 声明**，OAuth2 登录接口就是它。

## 要点

- JSON 接口字段靠模型或裸参数推断；表单字段必须显式写 `Annotated[str, Form()]`，否则会被当查询参数。
- 表单编码长得像查询串：`username=ada&password=s3cret`，放在请求体里，Content-Type 是 `application/x-www-form-urlencoded`。
- **必须装 `python-multipart`** 才能解析表单与文件，没装时接口直接报错，这是新手最常见的坑。
- `Form()` 与 `Query()/Path()` 用法一致：`min_length`、`ge/le`、默认值、可选字段都能写，校验失败同样 422。
- 表单值全是字符串，`score: int` 会自动把 `"5"` 转成 `5`，转不了 422。
- 客户端发送方式：浏览器原生 `<form>`、curl 用 `-d`、TestClient/httpx 用 `data=`；**用 `json=` 发表单接口必然 422**。
- 什么时候用表单：OAuth2 密码模式登录（规范要求）、对接只支持表单的第三方、简单 HTML 页面提交。
- 什么时候不用：自家前后端 API 优先 JSON，结构化、嵌套、类型都更清楚；表单只适合扁平键值。
- 密码字段照样只进不出：响应、日志里都不回显，示例用断言验证了这一点。

## 最小代码

```python
from typing import Annotated
from fastapi import Form

@app.post("/login")
def login(username: Annotated[str, Form()],
          password: Annotated[str, Form()]):
    return {"username": username, "token_type": "bearer"}
```

## 项目对照（agent-starter）

- 现在 `/agent` 是 JSON 接口，保持不变；将来加登录时，`POST /login` 按 OAuth2 规范必须是表单，这节是前置。
- 若做一个无 JS 的极简调试页（原生 form 提交 prompt），后端就得收表单；正式前端仍走 JSON。
- 类比 Spring：`@ModelAttribute` 绑表单、`@RequestBody` 绑 JSON，FastAPI 的 `Form()` 对应前者。
- 表单字段多起来就该升级成表单模型（下一节 21），别在函数签名里堆十几个 `Form()`。

## 自测题

1. 表单接口用 `json=` 发送会怎样，为什么？
2. 没装 python-multipart 时表单接口会怎样？
3. 自家 API 为什么优先 JSON 而不是表单？

<details><summary>答案</summary>

1. 422。Content-Type 对不上，框架按表单编码解析不到字段。
2. 解析直接失败报错，表单与文件上传都依赖它。
3. JSON 支持嵌套结构与明确类型，表单只有扁平字符串键值。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/request-forms/
下一节 21-request-form-models 把一堆 Form 字段收进一个模型。
