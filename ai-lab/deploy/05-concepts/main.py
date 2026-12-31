# 运行：python ai-lab/deploy/05-concepts/main.py
"""部署 05-concepts：模拟请求分层路径与多 Worker 状态不一致问题。"""


class Worker:
    """模拟一个 Worker 进程：内存独立。"""

    def __init__(self, name: str) -> None:
        self.name = name
        self.counter = 0  # 进程内全局状态（反面教材）

    def handle(self) -> int:
        self.counter += 1
        return self.counter


def main() -> None:
    print("请求路径: 浏览器 -> 反向代理(HTTPS) -> Uvicorn -> Worker -> FastAPI app")

    workers = [Worker(f"worker-{i}") for i in range(2)]
    results = []
    for i in range(4):  # 负载均衡轮询分发
        w = workers[i % 2]
        value = w.handle()
        results.append(value)
        print(f"请求{i + 1} 落到 {w.name}，其进程内计数器 = {value}")

    # 演示问题：4 次请求后计数器不是 4，而是两个进程各记 2
    assert results == [1, 1, 2, 2], results
    print("可见：状态放进程内存时，多 Worker 下计数不一致")
    print("正确做法：状态放数据库/Redis 等外部存储，应用保持无状态")


if __name__ == "__main__":
    main()
