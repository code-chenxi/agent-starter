# 运行：python ai-lab/deploy/00-index/main.py
"""部署 00-index 部署总览：本地模拟打印部署命令与检查清单。

不真正启动服务器，只把开发/生产命令与检查项组装出来并断言关键点。
"""

DEV_CMD = ["fastapi", "dev", "app.py"]
PROD_CMD = ["fastapi", "run", "app.py", "--host", "0.0.0.0", "--port", "8000"]

CHECKLIST = [
    "依赖版本锁定（pyproject.toml）",
    "密钥走环境变量，不进仓库",
    "有 /health 健康检查接口",
    "日志打到标准输出",
    "生产关闭 reload 与 debug",
    "知道如何回滚到上一版本",
]


def main() -> None:
    print("开发命令:", " ".join(DEV_CMD))
    print("生产命令:", " ".join(PROD_CMD))
    print("部署前检查清单:")
    for i, item in enumerate(CHECKLIST, 1):
        print(f"  {i}. {item}")

    # 断言：生产命令不能带 reload，必须绑 0.0.0.0
    assert "--reload" not in PROD_CMD
    assert "0.0.0.0" in PROD_CMD
    assert "dev" in DEV_CMD and "run" in PROD_CMD
    print("断言通过：生产命令无 reload 且监听所有网卡")


if __name__ == "__main__":
    main()
