# 运行：python ai-lab/howto/07-custom-docs-ui-assets/main.py
"""如何操作 07：模拟文档 UI 资源来源——CDN vs 自托管（纯标准库）。"""

CDN = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5"
ASSETS = ["swagger-ui-bundle.js", "swagger-ui.css", "redoc.standalone.js"]


def docs_html(asset_base: str) -> str:
    return (
        "<html><head>"
        f'<link rel="stylesheet" href="{asset_base}/swagger-ui.css">'
        "</head><body>"
        f'<script src="{asset_base}/swagger-ui-bundle.js"></script>'
        "</body></html>"
    )


def main() -> None:
    print("默认（CDN，内网会白屏）：")
    print(" ", docs_html(CDN))
    print("自托管（StaticFiles 挂 /static）：")
    print(" ", docs_html("/static"))
    print("\nstatic/ 需放：", "、".join(ASSETS))
    print("套路：docs_url=None 关自动文档 -> 自建 /docs 路由 ->")
    print("get_swagger_ui_html(swagger_js_url='/static/...', ...)")

    assert CDN in docs_html(CDN)
    assert "/static/swagger-ui-bundle.js" in docs_html("/static")
    assert "http" not in docs_html("/static")
    print("断言通过：自托管版不引用任何外网资源")


if __name__ == "__main__":
    main()
