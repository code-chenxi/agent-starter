# 大型应用拆分：APIRouter 分模块 ⭐

清单：[阶段1 42-bigger-applications](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/bigger-applications/

路由全挤在 `app.py` 里迟早失控。`APIRouter` 把接口按业务拆到不同模块，每个模块管自己的前缀、标签和依赖，主文件只负责组装。
类比 Spring 的多个 `@RestController`：每个类管一个资源，框架统一注册。FastAPI 里这个注册动作叫 `include_router`。

## 本节目标

- 能判断单文件何时该拆 APIRouter
- 会用 prefix/tags/dependencies 配置路由器并 include_router
- 知道循环导入怎么避

## 核心要点速览

- **APIRouter 是迷你 FastAPI**：`router = APIRouter(prefix="/users", tags=["users"])`，路由装饰器用法与 app 完全相同，写完在主文件 `app.include_router(router)`。
- **prefix 统一加路径前缀**：模块内只写 `/me`、`/{id}`，拼上 prefix 成 `/users/me`。改前缀只改一处。
- **tags 决定文档分组**：`/docs` 里按 tags 折叠分组，接口多了以后找起来快得多。
- **router 级依赖**：`APIRouter(dependencies=[Depends(verify_token)])` 让整组接口共享认证等依赖，不用每个路由重复写。
- **include 时可再加料**：`app.include_router(router, prefix="/api/v1", dependencies=[...])`，同一 router 可挂到不同前缀复用（如新旧版本并存）。
- **responses 统一声明**：router 级 `responses={404: {"description": "不存在"}}` 让整组接口的文档带上统一错误说明。
- **主文件只做组装**：`main.py` 创建 app、加中间件、include 各 router，不写业务路由。看到主文件就知道应用由哪些模块构成。
- **共享代码放 dependencies 模块**：`get_db`、`get_current_user` 这类跨模块依赖放独立文件，router 们共同 import，避免循环导入。

## 1. 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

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

![FastAPI 官方文档示意图](../assets/42-bigger-applications-image01.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/bigger-applications/)（MIT 许可）</small>

**问**：拆分按什么标准？

<details><summary>看答案</summary>
按业务资源，一个 router 管一个资源的全部接口。
</details>

## 2. 从单文件到分模块的临界点

接口超过十来个、或出现第二类资源（用户、会话、文件）时就该拆。拆分标准按业务资源，不按 HTTP 方法：一个 router 管一个资源的全部接口。官方教程的目录结构可直接借鉴：

```text
app/
├── main.py            # 组装：建 app、中间件、include_router
├── dependencies.py    # get_db、get_current_user 等共享依赖
├── schemas.py         # 跨模块共用的 Pydantic 模型
└── routers/
    ├── auth.py        # /token
    ├── agent.py       # /agent
    └── conversations.py
```

每个 router 文件顶部声明自己的 prefix/tags/dependencies，文件内自洽；main.py 读起来像目录。

**问**：依赖方向应该怎样？

<details><summary>看答案</summary>
单向：main → routers → dependencies/schemas/models，router 间不互 import。
</details>

## 3. APIRouter 的四个旋钮

```python
router = APIRouter(
    prefix="/conversations",
    tags=["conversations"],
    dependencies=[Depends(get_current_user)],   # 整组要登录
    responses={404: {"description": "会话不存在"}},
)
```

prefix 省去重复路径，tags 管文档分组，dependencies 管整组横切逻辑，responses 管整组错误文档。注意 router 级依赖的返回值路由拿不到（它只做校验/拦截）；路由需要当前用户对象时，仍要在参数里声明 `Depends(get_current_user)`——依赖会被缓存，同一请求只执行一次，不用担心重复查库。

**问**：router 级依赖与路由参数依赖重复声明会执行两次吗？

<details><summary>看答案</summary>
不会，同一请求内依赖结果被缓存。
</details>

## 4. include_router 的叠加规则

```python
app.include_router(users)                              # /users/...
app.include_router(items, prefix="/api/v1")            # /api/v1/items/...
app.include_router(admin, dependencies=[Depends(require_admin)])
```

include 时的参数与 router 自带参数叠加：prefix 拼接、dependencies 合并、tags 合并。这让同一套 router 能同时挂新旧版本前缀做灰度迁移。代价是路径来源变多，排查 404 时要把两层 prefix 都算上；团队约定好哪层写什么，别两边都写一半。

## 5. 循环导入怎么避

分模块最常见的坑：router A import router B 的东西，B 又 import A，启动即报错。解法是把共享物下沉：依赖、Schema、模型放独立模块，router 只依赖这些下层模块，互不 import。main.py 在最上层 import 所有 router 组装。依赖方向永远单向：main → routers → dependencies/schemas/models。

## 6. 拆分后测试与文档的变化

文档页按 tags 自动分组，无需额外配置。测试可以只 include 单个 router 建小 app 单测该模块，也可以照旧测完整 app。依赖覆盖（`app.dependency_overrides`，进阶 25 节）在完整 app 上做，替换 get_db 为测试库——拆分不影响这套打法。

## 7. 示例验证点

配套示例在单文件里模拟两个模块（users/items 两个 router，共享令牌校验依赖），验证：带正确 X-Token 两组接口都通；不带或错令牌被 router 级依赖拦下；路径确实带各自 prefix。真拆文件时把两个 router 各挪一个文件即可，代码不变。

## 8. 常见坑

- router 之间互相 import 共享函数，循环导入启动失败——共享物下沉到 dependencies/schemas。
- prefix 在 router 和 include 两处各写一半，路径拼错查半天。
- 以为 router 级依赖的返回值能进路由参数——它只做拦截，需要值时路由里再声明一次（有缓存不重复执行）。
- 按 HTTP 方法拆文件（get.py/post.py），同一资源的接口散落各处。

## 9. 落到 agent-starter

agent-starter 拆分落地方案：`app.py` 瘦身为组装层（建 app、CORS/日志中间件、include 三个 router）；
`routers/auth.py` 放 `/token`（38 节），`routers/agent.py` 放 `/agent` 并在 router 级挂登录依赖，`routers/conversations.py` 放会话与消息 CRUD（41 节），`dependencies.py` 放 get_db 与 get_current_user，`schemas.py` 放 AgentRequest 等模型，`/health` 留在组装层或单独 system router 且不挂认证。拆的时候先原样搬运、跑通现有测试，再加新接口——重构和新功能别混在一个提交里。

## 总结

一句话：**APIRouter 按模块拆文件，include_router 挂回主应用**。prefix/tags/dependencies 在路由器层统一配。

## 本章自检

- [ ] 能判断单文件何时该拆 APIRouter
- [ ] 会用 prefix/tags/dependencies 配置路由器并 include_router
- [ ] 知道循环导入怎么避
