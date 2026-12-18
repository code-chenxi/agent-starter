"""阶段2 27-settings ⭐：配置从环境变量读，密钥不进代码。

官方推荐 pydantic-settings 的 BaseSettings；本机未装该包，
这里用 BaseModel + os.environ 做等价模拟（校验逻辑一致），
装好后把基类换成 BaseSettings 并加 model_config 即可。
运行：.venv-learning/bin/python examples/stage2/27_settings.py
"""
import os
from functools import lru_cache

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, ValidationError


class Settings(BaseModel):
    app_name: str = "Mock Agent"
    model_name: str = "mock"
    api_key: str = Field(default="", repr=False)  # repr=False 防日志误打密钥
    timeout_seconds: float = 30.0


def load_settings() -> Settings:
    prefix = "AGENT_"
    raw = {k[len(prefix):].lower(): v for k, v in os.environ.items() if k.startswith(prefix)}
    return Settings(**raw)  # 类型转换+校验都在这一步，错了启动就爆


@lru_cache
def get_settings() -> Settings:
    return load_settings()  # 缓存：整个进程只读一次环境


app = FastAPI()


@app.get("/config")
def config(settings: Settings = Depends(get_settings)):
    return {"app_name": settings.app_name, "model": settings.model_name,
            "has_key": bool(settings.api_key)}  # 只报有没有，永不回显 key


if __name__ == "__main__":
    os.environ["AGENT_MODEL_NAME"] = "deepseek-v4.1-flash-1214"
    os.environ["AGENT_TIMEOUT_SECONDS"] = "12.5"
    print(TestClient(app).get("/config").json())
    print("settings repr（无 key）:", repr(get_settings()))
    try:
        Settings(timeout_seconds="不是数字")
    except ValidationError as e:
        print("非法配置被拦下:", e.errors()[0]["type"])
