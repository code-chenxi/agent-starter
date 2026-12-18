# 测试 lifespan（清单 阶段2 24-testing-lifespan）

官方：https://fastapi.tiangolo.com/advanced/testing-lifespan/
示例：`examples/stage2/24_testing_lifespan.py`

## 1. 核心事实：with 才触发
TestClient 是 Starlette 提供的进程内客户端。它发不发 lifespan 事件，取决于用法：
```python
bare = TestClient(app)
bare.get("/tools")          # lifespan 没跑，启动资源不存在

with TestClient(app) as client:
    client.get("/tools")    # startup 已执行
# 退出 with，shutdown 已执行
```
原因是 lifespan 是独立于请求的一组事件（startup/shutdown），TestClient 用上下文管理器对应「应用启动→运行→关闭」的完整生命周期。不进 with 就只发请求事件，启动逻辑被跳过。这也是阶段2 21 那个 AttributeError 坑的根源：代码没错，测试姿势错了。

## 2. 测什么、怎么断言
三类断言：
1. **启动产物可用**：with 内请求依赖启动资源的接口，断言返回正常（如示例里 cache 里的工具列表）。
2. **关闭已释放**：出 with 后断言标志位/计数器（started==stopped==1）、客户端 closed 为真、缓存已清。
3. **启动失败要暴露**：构造一个 lifespan 必抛错的 app，断言 `with TestClient(bad_app)` 进入时抛异常。生产上配置错、连不上数据库就该启动失败，测试要守住这个行为，防止有人把异常吞掉改成「带病运行」。

## 3. 状态隔离
lifespan 往 app.state 写东西，测试间共用同一个 app 就会残留。做法：用 fixture 每个测试造新 app（把建 app 写成工厂函数 `create_app()`），或在 fixture 里重置 state。工厂函数还有个好处：能传不同配置造不同 app，测配置分支。项目变大后这几乎是必选项。

## 4. 与异步测试的关系
httpx.AsyncClient + ASGITransport（26-async-tests）默认不触发 lifespan——它只发请求。需要启动资源的异步测试，要么手动用 `app.router.lifespan_context(app)` 包一层，要么用 asgi-lifespan 库的 LifespanManager。忘了这一步的症状和裸 TestClient 一样：state 里没东西。选测试工具时先想清楚：这个测试依赖启动资源吗？依赖就必须显式触发。

## 5. 联系本项目
接真模型后建议固定两条测试：
- `test_health_after_startup`：with 内 GET /health，断言模型客户端就绪、工具数正确。
- `test_shutdown_closes_client`：出 with 后断言客户端已关闭（给假客户端加 closed 标志）。
再加一条启动失败：配置缺 key 时进 with 抛错。这三条守住「启动建、关闭放、失败暴露」的契约。

## 6. fixture 写法
把「进 with」收进 fixture，测试函数就不用每次写 with：
```python
import pytest
from fastapi.testclient import TestClient

@pytest.fixture
def client():
    with TestClient(app) as c:   # startup 在此执行
        yield c
    # shutdown 在此执行
```
依赖启动资源的测试用这个 fixture；不依赖的普通接口测试可用裸 TestClient，跑得快一点，但团队内最好统一姿势，免得有人写出「本地裸用能过、CI 里顺序不同就挂」的测试。判断标准写进项目约定：凡接口读 app.state，测试必须进 with。

## 7. 启动慢的代价与取舍
lifespan 里若有连数据库、预热模型等重活，每个测试进一次 with 就付一次成本，测试套件会变慢。取舍：单元测试用假资源（dependency_overrides 或预置 state）绕开真启动，只留少数集成测试真跑 lifespan 验证契约；重活本身也要能注入假实现。别为了快把 lifespan 逻辑全 mock 掉——那等于没测启动路径，生产启动失败时才发现。

## 8. 与健康检查的关系
生产上 /health 往往分 liveness（进程活着）和 readiness（依赖就绪、能接流量）。lifespan 完成前 readiness 应为否；测试里 with 内断言 readiness 为真、出 with 后不再服务，就是把这个契约钉住。编排系统靠 readiness 决定是否导流量，写错会导致启动期请求打到没就绪的实例上报错。

## 9. 启动失败测试的完整形态
```python
import pytest
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.testclient import TestClient

@asynccontextmanager
async def bad_lifespan(app: FastAPI):
    raise RuntimeError("连不上数据库")
    yield

bad_app = FastAPI(lifespan=bad_lifespan)

def test_startup_failure_is_visible():
    with pytest.raises(RuntimeError, match="连不上数据库"):
        with TestClient(bad_app):
            pass
```
这条测试守的是运维契约：依赖没就绪时进程不该假装健康。有人为了「先跑起来」把启动异常吞掉，这条测试会立刻变红，逼着讨论而不是悄悄上线。

## 10. 计数断言防重复启动
started/stopped 计数成对断言还能抓另一类 bug：lifespan 被重复注册、fixture 嵌套进两次 with、关闭逻辑重复释放。只断言「接口能用」抓不到这些，计数断言成本低、收益明确，建议固定保留。

## 11. 一句话记忆
进 with 才启动，出 with 才关闭；测启动看 with 内，测关闭看 with 外，测失败看进 with 抛不抛。

## 常见坑
- 裸 TestClient 测接口，lifespan 没跑还以为代码 bug。
- 只断言 with 内正常，不断言关闭释放，连接泄漏没人发现。
- 测试共用 app 且 state 残留，单独跑过、全量跑挂（顺序依赖）。
- 异步测试忘了手动触发 lifespan，症状和裸用一样难查。

## 本章自检
- [ ] 能解释 with 与裸用 TestClient 的区别
- [ ] 能写启动可用、关闭释放、启动失败三类断言
- [ ] 知道异步测试里 lifespan 要手动触发
