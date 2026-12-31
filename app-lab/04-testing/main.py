# 运行：python app-lab/04-testing/main.py
"""阶段 2 应用开发 · 04：接口测试（纯标准库等价演示，含 WEEK1 修复）。

用一个极简 dispatch 模拟 FastAPI TestClient 的调用形状
（client.post(path, json=...) → status_code + json），把原 WEEK1
「修复 starter」钉住的坏输入逐条变成断言：纯空白、bool 冒充数字、
非有限值、溢出、工具失败不伪装成功。真实项目里对应
tests/test_app.py 的 test_* 函数 + @pytest.mark.parametrize。
"""

import math


def calculator(expr_values: tuple) -> float:
    """WEEK1 的数值边界：先拒 bool，常量与结果都查 isfinite。"""
    a, b = expr_values
    for value in (a, b):
        if isinstance(value, bool) or not math.isfinite(value):
            raise ValueError(f"不是有限数：{value!r}")
    result = a + b
    if not math.isfinite(result):
        raise ValueError("结果溢出为非有限数")
    return result


class FakeClient:
    """TestClient 的等价物：不起端口，直接调应用并返回状态码+JSON。"""

    def post(self, path: str, json: dict) -> tuple[int, dict]:
        if path != "/agent":
            return 404, {"detail": "not found"}
        text = json.get("text", "")
        if not isinstance(text, str) or not text.strip():
            return 422, {"detail": "text 不能为空"}  # 纯空白也拒绝
        if text.startswith("calc "):
            try:
                left, right = text[5:].split("+")
                values = tuple(
                    True if part.strip() == "True" else float(part)
                    for part in (left, right)
                )
                return 200, {"result": str(calculator(values))}
            except (ValueError, ZeroDivisionError) as exc:
                # 工具失败显形：422 + detail，不包装成 200 成功
                return 422, {"detail": f"工具执行失败: {exc}"}
        return 200, {"result": f"echo: {text.strip()}"}


def main() -> None:
    client = FakeClient()
    # 正常路径先钉住：修坏路径时不能把好路径改坏
    assert client.post("/agent", {"text": "calc 12+8"}) == (
        200, {"result": "20.0"})
    # 参数化坏输入表：每组自带期望（pytest 里就是 parametrize）
    bad_cases = [
        ("   ", 422),                 # 纯空白
        ("", 422),                    # 空字符串
        ("calc True+1", 422),         # bool 冒充数字
        ("calc 1e999+1", 422),        # inf 输入
        ("calc nan+1", 422),          # nan 输入
        ("calc 1e308+1e308", 422),    # 结果溢出
    ]
    for text, expected_status in bad_cases:
        status, body = client.post("/agent", {"text": text})
        assert status == expected_status, (text, status, body)
        assert body["detail"]  # 同时断言响应体，不只看状态码
    assert client.post("/nope", {"text": "hi"})[0] == 404
    print(f"断言通过：正常路径 + {len(bad_cases)} 组坏输入 + 404")
    print("真实写法：tests/test_app.py 里 test_* + TestClient + parametrize")
    print("跑项目测试：.venv/bin/python -m pytest -q（本示例不替代它）")


if __name__ == "__main__":
    main()
