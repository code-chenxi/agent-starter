# 运行：python ai-lab/howto/03-custom-request-and-route/main.py
"""如何操作 03：模拟 APIRoute 子类包裹处理函数，给响应加计时头。"""

import time


def original_handler(request: dict) -> dict:
    """模拟父类 get_route_handler 返回的函数：校验+依赖+调用。"""
    return {"status": 200, "body": {"path": request["path"]}, "headers": {}}


class TimedRoute:
    """模拟自定义 APIRoute：重写 get_route_handler 包一层。"""

    def get_route_handler(self):
        original = original_handler

        def handler(request: dict) -> dict:
            start = time.perf_counter()
            response = original(request)
            elapsed = time.perf_counter() - start
            response["headers"]["X-Process-Time"] = f"{elapsed:.4f}"
            return response

        return handler


def main() -> None:
    handler = TimedRoute().get_route_handler()
    response = handler({"path": "/ping"})
    print("响应：", response)
    print("\n真实写法：class TimedRoute(APIRoute)，")
    print("app.router.route_class = TimedRoute 全局生效，")
    print("或 APIRouter(route_class=TimedRoute) 局部生效。")

    assert response["status"] == 200
    assert "X-Process-Time" in response["headers"]
    print("断言通过：包裹层加上了计时头，原处理逻辑未被绕过")


if __name__ == "__main__":
    main()
