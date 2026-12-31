# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/25-testing-dependencies/main.py
"""阶段 2 / 25-testing-dependencies：测试时覆盖依赖。

有些依赖背后是外部服务（比如第三方鉴权）：真调用又慢又可能收费，
测试时没必要每次都打过去。这时把依赖换成一个返回写死值的假版本，
路由代码一行不用改。

做法是往 app.dependency_overrides 这个字典里塞一条：
键是原依赖函数本身（对象，不是名字字符串），值是替代函数。
之后凡是声明了这个依赖的地方——路径函数参数、装饰器 dependencies=、
include_router 时传的依赖——都会改走替代函数，原依赖及其子依赖都不执行。

启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/25-testing-dependencies/main.py`
测试：在 ai-lab 目录执行 `uv run pytest advanced/25-testing-dependencies/main.py`
（需环境装有 pytest；也可以 import 后按顺序直接调用 test_ 函数。）
"""

from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()


# 原依赖：解析一组通用分页/搜索参数，两个路由共用。
async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}


@app.get("/items/")
async def read_items(commons: Annotated[dict, Depends(common_parameters)]):
    return {"message": "Hello Items!", "params": commons}


@app.get("/users/")
async def read_users(commons: Annotated[dict, Depends(common_parameters)]):
    return {"message": "Hello Users!", "params": commons}


client = TestClient(app)


# 替代依赖：只认 q，skip/limit 永远返回写死值，
# 这样测试断言可以写死，也证明原依赖确实没被执行。
async def override_dependency(q: str | None = None):
    return {"q": q, "skip": 5, "limit": 10}


# 在模块层就装上覆盖，下面几个 test_ 都在覆盖生效的状态下跑。
# （只想给个别测试覆盖时，就把这行挪进测试函数开头、结尾再重置。）
app.dependency_overrides[common_parameters] = override_dependency


def test_override_in_items():
    response = client.get("/items/")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello Items!",
        "params": {"q": None, "skip": 5, "limit": 10},
    }


def test_override_in_items_with_q():
    # 替代依赖自己声明的 q 仍然从查询参数里正常解析。
    response = client.get("/items/?q=foo")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello Items!",
        "params": {"q": "foo", "skip": 5, "limit": 10},
    }


def test_override_in_items_with_params():
    # URL 里传了 skip/limit 也没用：替代依赖根本没声明它们，
    # 返回的仍是写死值——这正是"原依赖被整体换掉"的证据。
    response = client.get("/items/?q=foo&skip=100&limit=200")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello Items!",
        "params": {"q": "foo", "skip": 5, "limit": 10},
    }


def test_override_in_users():
    # 同一个依赖在另一个路由上也被覆盖，一处设置、处处生效。
    response = client.get("/users/")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello Users!",
        "params": {"q": None, "skip": 5, "limit": 10},
    }


def test_reset_overrides():
    # 测完把覆盖字典清空，恢复原依赖，后面的测试/请求走真实逻辑。
    app.dependency_overrides = {}
    response = client.get("/items/?skip=100&limit=200")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello Items!",
        "params": {"q": None, "skip": 100, "limit": 200},
    }
    # 重新装回覆盖，保证本文件重复 import/重复跑时状态一致。
    app.dependency_overrides[common_parameters] = override_dependency
