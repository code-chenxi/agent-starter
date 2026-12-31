# 运行：python ai-lab/howto/00-index/main.py
"""如何操作 00-index：诀窍七个主题的地图，按问题查篇目。"""

TOPICS = [
    ("01", "Pydantic v1 迁移到 v2", "老项目升级模型层"),
    ("02", "GraphQL", "字段聚合、前端选字段"),
    ("03", "自定义 Request 和 APIRoute", "统一改请求处理链"),
    ("04", "按条件配置 OpenAPI", "生产环境关文档"),
    ("05", "扩展 OpenAPI", "给 schema 加 x-logo 等"),
    ("06", "输入输出分别生成 Schema", "同一模型两份 schema"),
    ("07", "自托管文档 UI 静态资源", "内网 /docs 白屏"),
]


def find(keyword: str) -> list[str]:
    return [f"{no} {name}" for no, name, scene in TOPICS
            if keyword in name or keyword in scene]


def main() -> None:
    print("== 如何操作 - 诀窍：七个主题 ==")
    for no, name, scene in TOPICS:
        print(f"{no} {name} —— {scene}")
    print("\n内网文档白屏该看：", find("白屏"))
    print("生产关文档该看：", find("关文档"))

    assert len(TOPICS) == 7
    assert find("白屏") == ["07 自托管文档 UI 静态资源"]
    assert find("关文档") == ["04 按条件配置 OpenAPI"]
    print("断言通过：七个主题齐全，按场景能查到篇目")


if __name__ == "__main__":
    main()
