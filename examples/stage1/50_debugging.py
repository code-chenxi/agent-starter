# 50-debugging：日志 + 500 断言 + breakpoint 用法（注释演示）
import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("demo")
app = FastAPI()


@app.post("/agent")
async def agent(payload: dict):
    logger.info("收到请求 keys=%s", list(payload))
    # breakpoint()  # 本地取消注释：进 pdb 后 p payload 查看，n 下一行，c 继续
    return {"echo": payload.get("text", "")}


@app.get("/boom")
async def boom():
    raise RuntimeError("故意抛错，演示 500")


if __name__ == "__main__":
    client = TestClient(app)
    assert client.post("/agent", json={"text": "hi"}).json() == {"echo": "hi"}
    # 默认模式：未捕获异常直接抛进调用方，方便看 traceback
    try:
        client.get("/boom")
        raise AssertionError("应抛出 RuntimeError")
    except RuntimeError:
        pass
    # 关闭直抛：拿到 500 响应本身可断言
    quiet = TestClient(app, raise_server_exceptions=False)
    assert quiet.get("/boom").status_code == 500
    print("50 OK：日志输出、异常直抛、500 断言三种模式均验证")
