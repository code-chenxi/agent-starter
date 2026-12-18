# 大型应用拆分：APIRouter 分模块（清单 阶段1 42-bigger-applications） ⭐

详细版。官方教程：https://fastapi.tiangolo.com/tutorial/bigger-applications/ 。配套示例：`examples/stage1/42_bigger_applications.py`，提炼版见 `../提炼版/42-bigger-applications.md`。讲解与代码均为自写，示例里的用户、密钥、数据都是本地假数据。

路由全挤在 `app.py` 里迟早失控。`APIRouter` 把接口按业务拆到不同模块，每个模块管自己的前缀、标签和依赖，主文件只负责组装。
类比 Spring 的多个 `@RestController`：每个类管一个资源，框架统一注册。FastAPI 里这个注册动作叫 `include_router`。

## 代码骨架（与配套示例对应）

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

## 从单文件到分模块的临界点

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

## APIRouter 的四个旋钮

```python
router = APIRouter(
    prefix="/conversations",
    tags=["conversations"],
    dependencies=[Depends(get_current_user)],   # 整组要登录
    responses={404: {"description": "会话不存在"}},
)
```

prefix 省去重复路径，tags 管文档分组，dependencies 管整组横切逻辑，responses 管整组错误文档。注意 router 级依赖的返回值路由拿不到（它只做校验/拦截）；路由需要当前用户对象时，仍要在参数里声明 `Depends(get_current_user)`——依赖会被缓存，同一请求只执行一次，不用担心重复查库。

## include_router 的叠加规则

```python
app.include_router(users)                              # /users/...
app.include_router(items, prefix="/api/v1")            # /api/v1/items/...
app.include_router(admin, dependencies=[Depends(require_admin)])
```

include 时的参数与 router 自带参数叠加：prefix 拼接、dependencies 合并、tags 合并。这让同一套 router 能同时挂新旧版本前缀做灰度迁移。代价是路径来源变多，排查 404 时要把两层 prefix 都算上；团队约定好哪层写什么，别两边都写一半。

## 循环导入怎么避

分模块最常见的坑：router A import router B 的东西，B 又 import A，启动即报错。解法是把共享物下沉：依赖、Schema、模型放独立模块，router 只依赖这些下层模块，互不 import。main.py 在最上层 import 所有 router 组装。依赖方向永远单向：main → routers → dependencies/schemas/models。

## 拆分后测试与文档的变化

文档页按 tags 自动分组，无需额外配置。测试可以只 include 单个 router 建小 app 单测该模块，也可以照旧测完整 app。依赖覆盖（`app.dependency_overrides`，进阶 25 节）在完整 app 上做，替换 get_db 为测试库——拆分不影响这套打法。

## 示例验证点

配套示例在单文件里模拟两个模块（users/items 两个 router，共享令牌校验依赖），验证：带正确 X-Token 两组接口都通；不带或错令牌被 router 级依赖拦下；路径确实带各自 prefix。真拆文件时把两个 router 各挪一个文件即可，代码不变。

## 常见坑

- router 之间互相 import 共享函数，循环导入启动失败——共享物下沉到 dependencies/schemas。
- prefix 在 router 和 include 两处各写一半，路径拼错查半天。
- 以为 router 级依赖的返回值能进路由参数——它只做拦截，需要值时路由里再声明一次（有缓存不重复执行）。
- 按 HTTP 方法拆文件（get.py/post.py），同一资源的接口散落各处。

## 落到 agent-starter

agent-starter 拆分落地方案：`app.py` 瘦身为组装层（建 app、CORS/日志中间件、include 三个 router）；
`routers/auth.py` 放 `/token`（38 节），`routers/agent.py` 放 `/agent` 并在 router 级挂登录依赖，`routers/conversations.py` 放会话与消息 CRUD（41 节），`dependencies.py` 放 get_db 与 get_current_user，`schemas.py` 放 AgentRequest 等模型，`/health` 留在组装层或单独 system router 且不挂认证。拆的时候先原样搬运、跑通现有测试，再加新接口——重构和新功能别混在一个提交里。

## 本章自检

1. 拆分按什么标准？
2. 依赖方向应该怎样？
3. router 级依赖与路由参数依赖重复声明会执行两次吗？

<details><summary>答案</summary>

1. 按业务资源，一个 router 管一个资源的全部接口。
2. 单向：main → routers → dependencies/schemas/models，router 间不互 import。
3. 不会，同一请求内依赖结果被缓存。

</details>
