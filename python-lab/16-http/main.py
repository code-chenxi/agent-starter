# 运行：python python-lab/16-http/main.py
# 阶段0 Python 学习 · 16：HTTP 协议（清单 0.11）——本地构造演示，不联网
request = {
    "method": "POST",
    "path": "/chat",
    "headers": {"Content-Type": "application/json", "Authorization": "Bearer <token>"},
    "body": {"text": "你好"},
}
response = {"status": 200, "headers": {"Content-Type": "application/json"}, "body": {"reply": "你好"}}

print(request["method"], request["path"], request["body"])
print(response["status"], response["body"])

codes = {200: "OK", 401: "未认证", 403: "无权限", 404: "不存在", 422: "校验失败", 429: "限流", 500: "服务器错"}
for code, meaning in codes.items():
    print(code, meaning)
print("16 跑完")
