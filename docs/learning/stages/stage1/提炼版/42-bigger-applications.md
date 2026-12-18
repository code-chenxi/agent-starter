# 大型应用拆分：APIRouter 分模块（清单 阶段1 42-bigger-applications） ⭐

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/bigger-applications/ 。配套示例：`examples/stage1/42_bigger_applications.py`，详细版见 `../详细版/42-bigger-applications.md`。

## 一句话理解

路由全挤在 `app.py` 里迟早失控。`APIRouter` 把接口按业务拆到不同模块，每个模块管自己的前缀、标签和依赖，主文件只负责组装。
类比 Spring 的多个 `@RestController`：每个类管一个资源，框架统一注册。FastAPI 里这个注册动作叫 `include_router`。

## 核心要点

- **APIRouter 是迷你 FastAPI**：`router = APIRouter(prefix="/users", tags=["users"])`，路由装饰器用法与 app 完全相同，写完在主文件 `app.include_router(router)`。
- **prefix 统一加路径前缀**：模块内只写 `/me`、`/{id}`，拼上 prefix 成 `/users/me`。改前缀只改一处。
- **tags 决定文档分组**：`/docs` 里按 tags 折叠分组，接口多了以后找起来快得多。
- **router 级依赖**：`APIRouter(dependencies=[Depends(verify_token)])` 让整组接口共享认证等依赖，不用每个路由重复写。
- **include 时可再加料**：`app.include_router(router, prefix="/api/v1", dependencies=[...])`，同一 router 可挂到不同前缀复用（如新旧版本并存）。
- **responses 统一声明**：router 级 `responses={404: {"description": "不存在"}}` 让整组接口的文档带上统一错误说明。
- **主文件只做组装**：`main.py` 创建 app、加中间件、include 各 router，不写业务路由。看到主文件就知道应用由哪些模块构成。
- **共享代码放 dependencies 模块**：`get_db`、`get_current_user` 这类跨模块依赖放独立文件，router 们共同 import，避免循环导入。

## 最小例子

```python
from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException

async def verify_token(x_token: str = Header()):
    if x_token != "demo-token":
        raise HTTPException(400, "X-Token 头不正确")

users = APIRouter(prefix="/users", tags=["users"],
                  dependencies=[Depends(verify_token)])
items = APIRouter(prefix="/items", tags=["items"],
                  dependencies=[Depends(verify_token)])

@users.get("/me")
async def read_me():
    return {"username": "chenxi"}

@items.get("/")
async def list_items():
    return [{"name": "键盘"}]

app = FastAPI()
app.include_router(users)
app.include_router(items)
```

## 和 agent-starter 的关系

agent-starter 现在 `app.py` 只有两个接口还撑得住；加认证、会话、历史、评估接口后必须拆。
建议结构：`routers/agent.py`、`routers/conversations.py`、`routers/auth.py`、`dependencies.py`（get_db/current_user）、`schemas.py`，主文件只组装。

## 自测题

1. router 级 dependencies 有什么用？
2. include_router 时加 prefix 会怎样？
3. 共享依赖为什么放独立模块？

<details><summary>答案</summary>

1. 整组接口共享认证等依赖，不用逐路由重复声明。
2. 与 router 自带 prefix 叠加，如 /api/v1 + /users。
3. 避免 router 之间互相 import 造成循环导入。

</details>
