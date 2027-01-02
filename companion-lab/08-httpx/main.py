# 运行：python companion-lab/08-httpx/main.py
"""配套知识 02-httpx：用 MockTransport 模拟接口，不真连网络。"""

import asyncio

import httpx


def handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/health":
        return httpx.Response(200, json={"status": "ok"})
    if request.url.path == "/chat":
        return httpx.Response(200, json={"reply": "模拟回复（未真连 LLM）"})
    return httpx.Response(404, json={"detail": "not found"})


def sync_demo() -> None:
    transport = httpx.MockTransport(handler)
    timeout = httpx.Timeout(connect=5.0, read=60.0, write=10.0, pool=5.0)
    with httpx.Client(transport=transport, base_url="http://test", timeout=timeout) as client:
        resp = client.get("/health")
        resp.raise_for_status()
        print("同步 GET /health:", resp.json())
        assert resp.json()["status"] == "ok"

        resp = client.get("/missing")
        print("同步 GET /missing 状态码:", resp.status_code)
        try:
            resp.raise_for_status()
            raise AssertionError("404 应抛 HTTPStatusError")
        except httpx.HTTPStatusError as e:
            print("raise_for_status 正确抛出:", e.response.status_code)


async def async_demo() -> None:
    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://test", timeout=10.0) as client:
        resp = await client.post("/chat", json={"message": "你好"})
        resp.raise_for_status()
        print("异步 POST /chat:", resp.json())
        assert "模拟回复" in resp.json()["reply"]


def main() -> None:
    sync_demo()
    asyncio.run(async_demo())
    print("断言通过：同步/异步调用与错误处理均走 MockTransport，未真连网络")


if __name__ == "__main__":
    main()
