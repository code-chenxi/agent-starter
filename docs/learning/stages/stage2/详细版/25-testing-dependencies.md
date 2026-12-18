# 测试依赖覆盖 ⭐（清单 阶段2 25-testing-dependencies）

官方：https://fastapi.tiangolo.com/advanced/testing-dependencies/
示例：`examples/stage2/25_testing_dependencies.py`

## 1. 问题：测试不能真调模型/真连库
接口测试要快、稳、可重复。真调大模型又慢又花钱、结果还不确定；真连生产库更不可接受。传统做法是 mock.patch 到处打补丁，脆弱且和实现细节绑死。FastAPI 的答案是：外部资源本来就该通过 Depends 注入，测试时把依赖换成假实现——这就是 dependency_overrides。对照 Spring：相当于测试里用 @MockBean 替换容器里的 bean，只是 Python 这边是一个字典赋值。

## 2. 前提：资源走依赖注入
```python
from typing import Annotated
from fastapi import Depends, FastAPI

def get_llm():
    return {"mode": "real", "reply": "真模型回复"}

app = FastAPI()

@app.post("/agent")
def agent(llm: Annotated[dict, Depends(get_llm)]):
    return {"mode": llm["mode"], "reply": llm["reply"]}
```
接口只声明「我要一个 llm」，不关心它怎么来。生产环境 get_llm 返回真客户端，测试环境换假的，接口代码零改动。反过来，若接口里 `from agent_tools import mock_llm` 直接调用，覆盖机制根本拦截不到——可测性取决于设计，这也是本项目当前要改的地方。

## 3. 覆盖与清理
```python
def fake_llm():
    return {"mode": "mock", "reply": "固定回复，可断言"}

app.dependency_overrides[get_llm] = fake_llm
try:
    r = client.post("/agent").json()
    assert r == {"mode": "mock", "reply": "固定回复，可断言"}
finally:
    app.dependency_overrides.clear()
```
三个细节：
- **key 是函数对象**。`app.dependency_overrides["get_llm"]` 写错不报错、永不生效，测试会悄悄走真依赖——可能真发网络请求还以为是假的。排查覆盖没生效，第一查 key。
- **清理必须保证执行**，放 try/finally 或 fixture 的 yield 之后。不清的后果是跨测试污染：单独跑挂、全量跑过，或反之，极难查。
- 覆盖在请求解析依赖时生效，改完立刻对后续请求有效，不需要重建 client。

## 4. fixture 化（推荐形态）
```python
import pytest

@pytest.fixture
def mock_llm_client():
    app.dependency_overrides[get_llm] = fake_llm
    yield TestClient(app)
    app.dependency_overrides.clear()
```
每个测试拿到干净的覆盖状态。多个依赖要换就逐个赋值；只清自己设的可用 `del app.dependency_overrides[get_llm]`，全清用 clear——团队约定统一一种。

## 5. 假依赖怎么设计
- **固定成功**：返回确定结果，测正常路径与响应结构。
- **模拟失败**：抛超时/连接错误，测接口的兜底与状态码。本项目 /agent 对模型输出非法、未知工具、工具执行失败都有 422 兜底，这些分支只有靠假模型喂特定输出才测得到。
- **记录调用**：假实现把入参记下来，断言接口确实把用户输入、工具列表正确传给了模型。
- 签名兼容：假依赖可以比真依赖少参数（无参返回固定值），框架按假函数的签名解析；但若要测参数传递，就保留相同签名。
- yield 依赖的假实现也要用 yield 形态，保证清理逻辑被测到。

## 6. 子依赖与鉴权覆盖
依赖链里覆盖底层即可：接口依赖 service、service 依赖 get_db，覆盖 get_db 后整条链用假库。鉴权同理：覆盖 `get_current_user` 直接返回假用户，业务测试跳过登录；但必须另留不覆盖的真鉴权测试（无 token 401、错 token 401），否则鉴权坏了没人发现。原则：覆盖是为了隔离被测对象，不是把所有真实逻辑都绕开。

## 7. 联系本项目（⭐ 落地清单）
当前 `app.py` 直接 import 并调用 `mock_llm`。第 2 周接真模型前先重构：
1. 新增 `get_llm()` 依赖：mock 模式返回 mock 实现，真模式返回调哆啦小站的客户端（配置来自 27-settings）。
2. `/agent` 改为 Depends 注入，函数内只用注入对象。
3. 测试用 overrides 喂四种假模型：正常工具调用、非法结构、未知工具、抛超时，逐条断言状态码与 detail。
4. fixture 统一管理覆盖与清理，CI 里加一条「覆盖后断言 mode==mock」防 key 写错悄悄走真模型。

## 8. 与 unittest.mock 的分工
能用 overrides 就不用 patch：patch 绑实现路径（patch 错模块就失效），overrides 绑依赖契约。patch 留给没走依赖注入的第三方调用、时间/随机数这类。两者混用时注意 patch 的目标是「使用处」不是「定义处」，这是经典坑。

## 9. 覆盖数据库依赖的形态
阶段1 41 的 SQL 依赖同理：生产 get_db 给真 session，测试覆盖成内存 SQLite 的 session：
```python
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
```
yield 形态要保持，清理逻辑才会被执行。每个测试建表/删表或用事务回滚隔离，避免数据串扰。官方 SQL 教程的测试章节就是这个套路，值得对照看一遍。

## 10. 防「假覆盖」的安全网
最危险的失败是覆盖没生效、测试真调了外部服务还全绿。安全网三件套：
- 假依赖返回带明显标记的值（如 mode="mock"），断言里钉死这个标记。
- CI 环境不配真密钥：真依赖一旦被走到就因缺 key 报错，暴露问题。
- 假依赖里若被以真参数调用可主动抛错，逼出误用。
本项目示例断言 mode=="mock" 就是第一件套的示范。

## 11. 覆盖的边界
overrides 只换依赖，不换中间件、不换 lifespan 里建的资源。lifespan 里建的客户端若被接口直接取用（app.state），测试要么预置假 state，要么把取用也收进依赖函数——后者更干净：`get_llm` 依赖内部读 app.state.llm，测试覆盖 get_llm 即可，lifespan 甚至不用跑。这也是推荐「资源进 lifespan、取用走依赖」组合的原因。

## 常见坑
- key 写成字符串或另一个同名函数，覆盖不生效且不报错。
- 忘了 clear，测试互相污染、顺序依赖。
- 假依赖返回结构与真不一致，测出一片假绿。
- 把鉴权全覆盖掉又不留真鉴权测试。
- 接口硬编码调用外部资源，根本没给覆盖留入口。

## 本章自检
- [ ] 能默写覆盖+清理并解释 key 必须是函数对象
- [ ] 能设计成功/失败/记录调用三类假依赖
- [ ] 能说出本项目 /agent 的重构步骤与四种假模型测试
