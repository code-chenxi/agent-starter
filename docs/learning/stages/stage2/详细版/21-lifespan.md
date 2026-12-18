# 生命周期事件 lifespan ⭐（清单 阶段2 21-lifespan）

官方：https://fastapi.tiangolo.com/advanced/lifespan/
示例：`examples/stage2/21_lifespan.py`

## 1. 为什么需要它
有些资源的特点是：贵、全局一份、要优雅关闭。例如数据库连接池、httpx.AsyncClient（内部有连接池）、加载到内存的模型、工具注册表。若在每个请求里新建，等于每次重新握手建连；若用模块级全局变量硬建，又没人负责关闭、测试时也难替换。lifespan 就是框架给的「应用级 try/finally」：启动跑一段，运行期让出，关闭再跑一段。

对照 Spring：相当于 `@PostConstruct` + `@PreDestroy`，或 ApplicationRunner 加销毁回调，只是 Python 这边用一个上下文管理器函数表达。

## 2. 基本写法
```python
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.llm = FakeLLMClient()   # 启动：建资源
    yield                              # 运行期：应用在此处理请求
    await app.state.llm.aclose()       # 关闭：释放资源

app = FastAPI(lifespan=lifespan)

@app.get("/health")
def health(request: Request):
    return {"llm_ready": not request.app.state.llm.closed}
```
要点：函数必须是 async 且被 `@asynccontextmanager` 装饰；`yield` 只能出现一次；yield 前抛异常 = 启动失败，应用不对外服务，这通常正是想要的（配置错、连不上依赖就别假装活着）。

## 3. 资源放哪：app.state
`app.state` 是框架提供的应用级状态袋。接口里通过 `request.app.state` 取；依赖函数里同样能拿到 Request 再取。相比裸全局变量，好处是：状态跟 app 实例绑定，测试时造一个新 app 就有一份新状态，不互相污染；也方便在测试里预置假资源。

注意 `app.state` 没有类型检查，属性名写错运行时才爆。讲究一点可以给 state 定义一个类型化容器类再挂上去。

## 4. 旧写法 on_event 已弃用
`@app.on_event("startup")` / `"shutdown"` 是老 API，官方已标记弃用。老教程里还常见，看到要能认出来，但新代码不要写。lifespan 还能保证启动/关闭成对出现、共享同一作用域的变量（比如启动时打开的连接，关闭时直接用局部变量关，不必绕道 state）。

## 5. 多个资源的顺序
启动按依赖顺序建（先配置、再连接池、再预热），关闭按逆序释放。把多个 lifespan 逻辑拆成小函数再组合，比一个巨型函数好维护。关闭逻辑要容错：某个资源关失败不应阻止其他资源释放，必要时逐个 try/finally。

## 6. 联系本项目（⭐ 落地清单）
本项目当前 `app.py` 是 mock，无外部连接。第 2 周接哆啦小站真模型时：
1. lifespan 里建 `httpx.AsyncClient(base_url=..., timeout=...)` 挂 `app.state.llm_http`，关闭时 `aclose()`。
2. `/agent` 改 async，复用这个客户端发请求；超时/重试策略在客户端层统一。
3. 工具注册表若改成启动时扫描加载，也放 yield 之前，`/health` 里报工具数验证加载成功。
4. 测试用 `with TestClient(app)` 触发 lifespan；想测「启动失败」就让假客户端构造抛错，断言进 with 时报错。

## 7. 与 yield 依赖的区别
阶段1 33 的 yield 依赖是「每个请求」级：请求进来建、响应后释放（如数据库 session）。lifespan 是「整个应用」级：进程活多久它活多久。判断标准：资源是请求独占还是全局共享。连接池本身放 lifespan，每请求从池里借 session 放 yield 依赖，两者配合。

## 8. 启动里能做与不能做的事
能做：读配置并校验、建连接池、预热缓存、加载工具注册表、探活依赖（连不上就启动失败）。不能做：长时间同步阻塞（启动超时且事件循环被堵，健康检查都回不了）；依赖「第一个请求才知道」的信息；无限重试连数据库导致进程假死——重试要有上限和退避，超了就抛错让编排系统重启/告警。

## 9. 多 worker 时的重复执行
uvicorn 多 worker = 多进程，每个进程各跑一份 lifespan。连接池、缓存每进程一份是正常的（总量 = 单进程配置 × worker 数，算数据库连接上限时别忘乘）。但「全局只能跑一次」的活（如定时任务、迁移）不能无脑放 lifespan，否则每个 worker 都跑一份互相打架，这类活要单独进程或加分布式锁。

## 10. 关闭的优雅程度
进程收到 SIGTERM 后，服务器先停接新请求、等存量请求结束，再跑 lifespan 关闭段。关闭段里释放资源要快且容错：逐个 try/finally 关，某个关失败不挡其他的；也不要在关闭段里再发新请求依赖外部服务。容器编排给的宽限期有限，关闭逻辑拖太久会被 SIGKILL 强杀，等于没关。

## 11. 完整落地示例（本项目形态）
```python
import httpx
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()  # 27 节：配置先行，错了启动就爆
    app.state.llm_http = httpx.AsyncClient(
        base_url=settings.base_url,
        timeout=settings.timeout_seconds,
        headers={"Authorization": f"Bearer {settings.api_key}"},
    )
    app.state.tools = load_tools()      # 工具注册表启动加载
    yield
    await app.state.llm_http.aclose()   # 关闭释放连接池

app = FastAPI(lifespan=lifespan)

@app.get("/health")
def health(request: Request):
    return {"tools": sorted(request.app.state.tools)}
```
注意密钥只进客户端默认头，不打印、不进 /health 响应。mock 模式下可让 get_settings 返回 mock 配置，lifespan 建一个不真连的假客户端，接口代码不用分支。

## 12. 排查顺序
接口报 state 无属性 → 先查测试/启动方式有没有触发 lifespan；启动卡住 → 查 yield 前有没有同步阻塞或无限重试；关闭报错 → 查释放顺序和重复关闭；多 worker 连接数超限 → 算单进程池大小乘 worker 数。

## 常见坑
- 测试裸用 TestClient 不进 with，lifespan 没跑，接口取 state 属性报 AttributeError（示例专门演示）。
- 在 yield 之前做长时间阻塞同步操作，启动卡住且事件循环被堵。
- 关闭逻辑里再发请求/写日志依赖已关的资源，顺序搞反。
- 把每请求独占的东西（如当前用户）塞 app.state，并发下互相覆盖。

## 本章自检
- [ ] 能默写 lifespan 骨架并解释 yield 前后时机
- [ ] 能区分 lifespan 与 yield 依赖的粒度
- [ ] 能说出本项目接真模型时哪些东西进 lifespan、哪些不进
