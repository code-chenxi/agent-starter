# 运行：python ai-lab/howto/05-extending-openapi/main.py
"""如何操作 05：模拟扩展 OpenAPI——生成、注入 x-logo、缓存（纯标准库）。"""


class FakeApp:
    def __init__(self) -> None:
        self.openapi_schema: dict | None = None
        self.generated = 0

    def _get_openapi(self) -> dict:
        self.generated += 1
        return {"openapi": "3.1.0",
                "info": {"title": "我的 API", "version": "1.0.0"},
                "paths": {"/items/": {"get": {}}}}

    def openapi(self) -> dict:
        """对应 custom_openapi：先查缓存，再生成、注入、写回。"""
        if self.openapi_schema:
            return self.openapi_schema
        schema = self._get_openapi()
        schema["info"]["x-logo"] = {"url": "https://example.com/logo.png"}
        self.openapi_schema = schema
        return schema


def main() -> None:
    app = FakeApp()
    first = app.openapi()
    second = app.openapi()
    print("info：", first["info"])
    print(f"生成次数：{app.generated}（第二次走缓存）")

    assert first is second
    assert app.generated == 1
    assert first["info"]["x-logo"]["url"].endswith("logo.png")
    print("断言通过：x-logo 已注入且只生成一次")


if __name__ == "__main__":
    main()
