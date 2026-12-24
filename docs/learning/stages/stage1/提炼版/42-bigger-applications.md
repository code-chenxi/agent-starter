# 大型应用拆分：APIRouter 分模块 ⭐

清单：[阶段1 42-bigger-applications](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/bigger-applications/

## 本节目标

- 能判断单文件何时该拆 APIRouter
- 会用 prefix/tags/dependencies 配置路由器并 include_router
- 知道循环导入怎么避

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **APIRouter 是迷你 FastAPI**：`router = APIRouter(prefix="/users", tags=["users"])`，路由装饰器用法与 app 完全相同，写完在主文件 `app.include_router(router)`。
- **prefix 统一加路径前缀**：模块内只写 `/me`、`/{id}`，拼上 prefix 成 `/users/me`。改前缀只改一处。
- **tags 决定文档分组**：`/docs` 里按 tags 折叠分组，接口多了以后找起来快得多。
- **router 级依赖**：`APIRouter(dependencies=[Depends(verify_token)])` 让整组接口共享认证等依赖，不用每个路由重复写。
- **include 时可再加料**：`app.include_router(router, prefix="/api/v1", dependencies=[...])`，同一 router 可挂到不同前缀复用（如新旧版本并存）。
- **responses 统一声明**：router 级 `responses={404: {"description": "不存在"}}` 让整组接口的文档带上统一错误说明。
- **主文件只做组装**：`main.py` 创建 app、加中间件、include 各 router，不写业务路由。看到主文件就知道应用由哪些模块构成。
- **共享代码放 dependencies 模块**：`get_db`、`get_current_user` 这类跨模块依赖放独立文件，router 们共同 import，避免循环导入。

</details>

## 最小示例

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

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
router = <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">APIRouter(prefix=&quot;/items&quot;, tags=[&quot;items&quot;],</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">dependencies=[Depends(get_token_header)]</span>)<br>
<br>
@router.get(&quot;/&quot;)<br>
def read_items(): ...<br>
<br>
# main.py<br>
app.include_router(users.router)<br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">app.include_router(items.router, prefix=&quot;/api/v1&quot;)</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">APIRouter</b>：官方：路由器自带前缀和分组，约等于 Spring 的 @RequestMapping 类级路径</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">路由器级依赖</b>：整组接口统一校验，不用每个接口重复写</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">include_router</b>：挂载时还能再叠前缀，版本管理靠它</span></div>
</div>
</div>

## 增补：一问一答（自测题）

1. router 级 dependencies 有什么用？
   <details><summary>看答案</summary>
   整组接口共享认证等依赖，不用逐路由重复声明。
   </details>
2. include_router 时加 prefix 会怎样？
   <details><summary>看答案</summary>
   与 router 自带 prefix 叠加，如 /api/v1 + /users。
   </details>
3. 共享依赖为什么放独立模块？
   <details><summary>看答案</summary>
   避免 router 之间互相 import 造成循环导入。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**APIRouter 按模块拆文件，include_router 挂回主应用**。prefix/tags/dependencies 在路由器层统一配。
