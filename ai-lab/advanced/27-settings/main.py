# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/27-settings/main.py
"""阶段 2 / 27-settings：配置与环境变量。

密钥、数据库地址这类东西不该写死在代码里，惯例是放环境变量。
环境变量全是字符串，类型转换和校验要自己做——pydantic-settings
的 BaseSettings 把这件事包好了：声明字段和类型，它负责
不区分大小写地读环境变量（APP_NAME 对应 app_name）、
把 "50" 这种字符串转成 int、缺了必填项就报错。

文档的几个版本在这里合并成一个文件：
- Settings 类（最终版带 env_file=".env"，也能从 .env 文件读）；
- 全局 settings 对象 + /info-global（最早的写法）；
- get_settings 依赖 + lru_cache + /info（推荐写法，方便测试覆盖）；
- 测试里覆盖 get_settings 换一份测试配置。

真实项目常把 Settings 放单独的 config.py，main.py 里
from .config import Settings；单文件练习就都放这里。
pydantic-settings 已包含在 fastapi[standard] 里；
读 .env 还需要 python-dotenv，同样已包含。
启动方式：在 ai-lab 目录执行
  ADMIN_EMAIL="deadpool@example.com" APP_NAME="ChimichangApp" uv run fastapi dev advanced/27-settings/main.py
（PowerShell 里先 $Env:ADMIN_EMAIL = "..." 再启动，效果一样；
也可以在 ai-lab 下建 .env 文件写同样的键值，见下面注释。）
"""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


# 字段声明和普通 Pydantic 模型一样：有默认值的可不填，
# admin_email 没默认值 = 必填，必须由环境变量 / .env / 构造参数提供。
# model_config 里的 env_file 指定 dotenv 文件名，内容长这样：
#   ADMIN_EMAIL="deadpool@example.com"
#   APP_NAME="ChimichangApp"
# 文件不存在时会被忽略，环境变量仍然照常读取。
# （文档早期版本没有 model_config 这一行，只能读环境变量。）
class Settings(BaseSettings):
    app_name: str = "Awesome API"
    admin_email: str
    items_per_user: int = 50

    model_config = SettingsConfigDict(env_file=".env")


def _make_settings() -> Settings:
    # 正常情况 Settings() 直接从环境变量/.env 读齐必填项；
    # 没配 ADMIN_EMAIL 时它会抛 ValidationError 让应用启动失败——
    # 真实项目这正是想要的"配置缺失就别硬撑"。
    # 这里为了练习文件能直接 import 和跑通接口，兜底给一个示例邮箱，
    # 并在真实部署时记得用环境变量覆盖它。
    try:
        return Settings()
    except ValidationError:
        return Settings(admin_email="deadpool@example.com")


# 写法一：模块层建一个全局 settings，路由直接用。
# 简单，但测试时想换配置就只能改全局变量，不太顺手。
settings = _make_settings()

app = FastAPI()


@app.get("/info-global")
async def info_global():
    return {
        "app_name": settings.app_name,
        "admin_email": settings.admin_email,
        "items_per_user": settings.items_per_user,
    }


# 写法二（推荐）：把 Settings 的创建包成依赖函数。
# @lru_cache 让它只真正执行第一次：读 .env 是磁盘 IO，
# 没必要每个请求都重读一遍；之后每次调用都返回同一个对象，
# 效果像全局变量，但测试时可以整体覆盖（见下面 test_app）。
@lru_cache
def get_settings():
    return _make_settings()


@app.get("/info")
async def info(settings: Annotated[Settings, Depends(get_settings)]):
    # 参数名 settings 和全局变量同名，函数内用的是注入进来的这一份。
    return {
        "app_name": settings.app_name,
        "admin_email": settings.admin_email,
        "items_per_user": settings.items_per_user,
    }


# lru_cache 的小例子：同一组参数只算一次，之后直接返回缓存结果。
# get_settings 没有参数，所以永远返回第一次那一份。
@lru_cache
def say_hi(name: str, salutation: str = "Ms."):
    return f"Hello {salutation} {name}"


# ---------------------------------------------------------------------------
# 测试：覆盖 get_settings，注入一份写死的测试配置，
# 断言 /info 返回的正是测试值，完全不依赖本机环境变量。
# ---------------------------------------------------------------------------

client = TestClient(app)


def get_settings_override():
    # 只改 admin_email，其余字段走默认值。
    return Settings(admin_email="testing_admin@example.com")


def test_app():
    # 文档里覆盖是在模块层设置的；这里放进测试内并在 finally 清理，
    # 避免影响其他测试，效果一样。
    app.dependency_overrides[get_settings] = get_settings_override
    try:
        response = client.get("/info")
        data = response.json()
        assert data == {
            "app_name": "Awesome API",
            "admin_email": "testing_admin@example.com",
            "items_per_user": 50,
        }
    finally:
        app.dependency_overrides = {}
