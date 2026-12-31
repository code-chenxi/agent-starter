# 运行：python python-lab/18-rest/main.py
# 阶段0 Python 学习 · 18：REST 接口设计概念（清单 0.13）——路由表演示
routes = [
    ("GET", "/users", "用户列表"),
    ("GET", "/users/{id}", "单个用户"),
    ("POST", "/users", "创建用户 -> 201"),
    ("PUT", "/users/{id}", "整体替换"),
    ("PATCH", "/users/{id}", "部分更新"),
    ("DELETE", "/users/{id}", "删除 -> 204"),
    ("GET", "/users/{id}/orders", "嵌套资源：某用户的订单"),
    ("POST", "/chat", "动作型接口，项目当前用法"),
]
for method, path, desc in routes:
    print(f"{method:6} {path:20} {desc}")


def match(method, path):
    """模拟路由分发：方法+路径匹配到路由表，{id} 匹配任意一段。"""
    for m, pattern, desc in routes:
        parts, want = path.strip("/").split("/"), pattern.strip("/").split("/")
        if m == method and len(parts) == len(want) and all(
            w.startswith("{") or w == p for p, w in zip(parts, want)
        ):
            return desc
    return "404 不存在"


for method, path in [("GET", "/users/1"), ("DELETE", "/users/1"), ("GET", "/users/1/orders"), ("GET", "/nope")]:
    print(method, path, "->", match(method, path))

# 资源命名：名词复数、小写连字符、不写动词
print("命名对照: /getChatSessions ✗  ->  GET /chat-sessions ✓")

# 分页：列表接口别一次返回全部，响应带 total
users = [{"id": i, "name": f"user{i}"} for i in range(1, 138)]  # 共 137 个
page, size = 2, 20
items = users[(page - 1) * size: page * size]
resp = {"items": items, "total": len(users), "page": page, "size": size}
print(f"第 {page} 页 {len(items)} 条，首条 {items[0]}，总数 {resp['total']}，共 {(resp['total'] + size - 1) // size} 页")
print("18 跑完")
