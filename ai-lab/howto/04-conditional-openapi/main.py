# 运行：python ai-lab/howto/04-conditional-openapi/main.py
"""如何操作 04：模拟按环境开关 OpenAPI 文档（纯标准库）。"""


def openapi_url_from_env(env: dict) -> str | None:
    """OPENAPI_URL 未设 -> 默认开；设为空字符串 -> 关（转 None）。"""
    return env.get("OPENAPI_URL", "/openapi.json") or None


def routes_for(openapi_url: str | None) -> list[str]:
    routes = ["/items/"]
    if openapi_url:
        routes += [openapi_url, "/docs", "/redoc"]
    return routes


def main() -> None:
    for label, env in [
        ("本地（未设变量）", {}),
        ("生产（OPENAPI_URL=''）", {"OPENAPI_URL": ""}),
        ("内网（自定义路径）", {"OPENAPI_URL": "/internal/openapi.json"}),
    ]:
        url = openapi_url_from_env(env)
        print(f"{label}: openapi_url={url!r} 路由={routes_for(url)}")

    assert openapi_url_from_env({}) == "/openapi.json"
    assert openapi_url_from_env({"OPENAPI_URL": ""}) is None
    assert routes_for(None) == ["/items/"]  # 关文档不关接口
    print("断言通过：空字符串转 None，文档关、接口还在")


if __name__ == "__main__":
    main()
