# 教程总览（清单 阶段1 00-tutorial）

官方链接：https://fastapi.tiangolo.com/tutorial/tutorial/

这一节没有新语法，是官方教程的地图：告诉你教程按什么顺序展开、每节默认你已会什么、以及怎么用自带文档页边学边试。

## 核心要点

- **官方教程（tutorial）是主线，进阶（advanced）在其后**：先把 tutorial 51 节按序过完，再碰 advanced。
- **教程默认你会 Python 类型注解**：`def f(x: int) -> str` 这种写法贯穿全程，不熟先补阶段 0 的 0.2。
- **每个应用自带三件套文档**：`/docs`（Swagger UI，可在线试调）、`/redoc`（ReDoc，只读排版）、`/openapi.json`（机器可读的接口描述）。
- **文档不是手写的**：FastAPI 从你的类型注解、参数默认值、Field 描述自动生成 OpenAPI，所以注解写对，文档自动对。
- **教程代码片段可直接复制运行**：官方每节的代码都是完整可跑的最小应用，边看边改参数看 422 报错是最快的学法。
- **⭐ 标记是本项目筛过的必学项**：非 ⭐ 先理解概念、用到再深挖，不必每节都落代码进仓库。
- **查证以官网为准**：仓库里的离线副本只是备份，版本差异时以 fastapi.tiangolo.com 当前页面为准。

## 最小示例

```python
from fastapi import FastAPI

app = FastAPI(title="Mock Agent")

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
# 启动后浏览器开 /docs 就能看到并试调这个接口
```

完整可运行示例：`examples/stage1/00_tutorial.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- agent-starter 的 app.py 已经能开 /docs：AgentRequest 的字段、/agent 的请求体结构都是自动生成的。
- 学每一节时先在示例文件里试，再对照 app.py 看项目里对应写法在哪（如 Field 校验、HTTPException）。
- 以后给 /agent 加参数时，先想「/docs 里会长什么样」，注解和描述写清楚，前端/调用方就少猜。

## 自测题

1. /docs、/redoc、/openapi.json 分别是什么？
   <details><summary>看答案</summary>
   /docs 是可交互试调的 Swagger UI；/redoc 是只读文档页；/openapi.json 是生成前两者的原始 OpenAPI 描述。
   </details>
2. 文档页里的参数类型是从哪来的？
   <details><summary>看答案</summary>
   从路径操作函数的类型注解和参数声明自动推导，不需要另外维护文档。
   </details>
3. 教程和进阶（advanced）的先后关系？
   <details><summary>看答案</summary>
   先 tutorial 主线，后 advanced；advanced 假设你已掌握 tutorial。
   </details>
