# 运行：python ai-lab/deploy/06-cloud/main.py
"""部署 06-cloud：本地模拟部署档位推荐，不真连任何云厂商。"""


def recommend(needs_daemon: bool, time_tight: bool, budget_tight: bool) -> str:
    """按决策顺序推荐档位：硬需求优先，其次时间/预算。"""
    if needs_daemon:
        return "云服务器(IaaS)或容器平台：有常驻进程等硬需求，全托管受限"
    if time_tight:
        return "全托管 PaaS：交代码即可，最快上线"
    if budget_tight:
        return "云服务器(IaaS)：自己运维换低成本"
    return "容器平台：交镜像，兼顾可移植与省心"


SCENARIOS = [
    ("项目部署快速上线", dict(needs_daemon=False, time_tight=True, budget_tight=True)),
    ("车联网自建 MQTT 常驻", dict(needs_daemon=True, time_tight=False, budget_tight=True)),
    ("练运维且预算紧", dict(needs_daemon=False, time_tight=False, budget_tight=True)),
    ("通用业务服务", dict(needs_daemon=False, time_tight=False, budget_tight=False)),
]


def main() -> None:
    for name, kwargs in SCENARIOS:
        print(f"{name}: {recommend(**kwargs)}")

    print("\n云上通用清单: 环境变量管密钥 / 托管数据库 / 对象存储 / 日志告警 / 预算告警")

    assert "PaaS" in recommend(False, True, True)
    assert "IaaS" in recommend(True, True, False)  # 硬需求优先于时间
    print("断言通过：推荐逻辑符合决策顺序（未真连云厂商）")


if __name__ == "__main__":
    main()
