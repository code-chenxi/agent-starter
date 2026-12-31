# 运行：python python-lab/18-rest/main.py
# 阶段0 Python 学习 · 18：REST 接口设计概念（清单 0.13）——路由表演示
routes = [
    ("GET", "/users", "用户列表"),
    ("GET", "/users/{id}", "单个用户"),
    ("POST", "/users", "创建用户 -> 201"),
    ("PATCH", "/users/{id}", "部分更新"),
    ("DELETE", "/users/{id}", "删除 -> 204"),
    ("POST", "/chat", "动作型接口，项目当前用法"),
]
for method, path, desc in routes:
    print(f"{method:6} {path:14} {desc}")
print("18 跑完")
