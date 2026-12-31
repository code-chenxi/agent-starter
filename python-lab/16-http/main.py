# 运行：python python-lab/16-http/main.py
# 阶段0 Python 学习 · 16：HTTP 协议（清单 0.11）——本地构造演示，不联网
import json

request = {
    "method": "POST",
    "path": "/chat",
    "headers": {"Content-Type": "application/json", "Authorization": "Bearer <token>"},
    "body": {"text": "你好"},
}
response = {"status": 200, "headers": {"Content-Type": "application/json"}, "body": {"reply": "你好"}}


def render_request(req):
    """把请求字典拼成 HTTP 报文的样子：请求行 + 头 + 空行 + 体。"""
    lines = [f"{req['method']} {req['path']} HTTP/1.1"]
    lines += [f"{name}: {value}" for name, value in req["headers"].items()]
    if req.get("body") is not None:
        lines += ["", json.dumps(req["body"], ensure_ascii=False)]
    return "\n".join(lines)


print(render_request(request))
print("---")
print(response["status"], response["body"])

# 幂等性：重复发结果一样的方法，超时可以放心重试
idempotent = {"GET", "PUT", "DELETE"}
for method in ["GET", "POST", "PUT", "PATCH", "DELETE"]:
    print(method, "幂等，可重试" if method in idempotent else "不保证幂等，重试要小心")


def classify(code):
    """按大类判断状态码问题出在哪一侧。"""
    if 200 <= code < 300:
        return "成功"
    if 300 <= code < 400:
        return "重定向"
    if 400 <= code < 500:
        return "客户端错，先查自己请求"
    return "服务端错，查服务端和上游"


codes = {200: "OK", 201: "Created", 401: "未认证", 403: "无权限", 404: "不存在",
         422: "校验失败", 429: "限流", 500: "服务器错", 503: "服务不可用"}
for code, meaning in codes.items():
    print(code, meaning, "->", classify(code))

# Content-Type 是体的说明书，解析前先看它
content_type = response["headers"]["Content-Type"]
print("响应体格式:", content_type, "按 JSON 解析" if content_type == "application/json" else "非 JSON")
print("16 跑完")
