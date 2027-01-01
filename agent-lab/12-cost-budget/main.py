# 运行：python agent-lab/12-cost-budget/main.py
"""阶段 3 Agent 开发 · 12：成本与 token 预算（纯标准库）。

主题：按模型单价累计输入/输出成本、调用前预估拦截、预算将尽时
降级到便宜模型、超限熔断且失败显形、未知模型 fail-closed。
对应项目：app/agent/runtime.py 的用量累计（add_usage）、
app/models/ 的模型配置；真实单价以供应商账单为准，配置注入不写死。
"""

from dataclasses import dataclass, field

# 单价：元 / 千 token（演示数字，真实值走配置并标注核价日期）
PRICES: dict[str, tuple[float, float]] = {
    "strong": (0.010, 0.030),   # (输入, 输出)
    "cheap": (0.001, 0.002),
    "mock": (0.0, 0.0),
}


@dataclass
class Usage:
    model: str
    input_tokens: int
    output_tokens: int

    @property
    def cost(self) -> float:
        if self.model not in PRICES:
            # 未知模型算不出钱：fail-closed，不能当免费放行
            raise KeyError(f"UNKNOWN_MODEL_PRICE: {self.model}")
        in_price, out_price = PRICES[self.model]
        return (self.input_tokens * in_price
                + self.output_tokens * out_price) / 1000


@dataclass
class BudgetGuard:
    budget_yuan: float
    degrade_at: float = 0.8  # 用到 80% 开始降级
    spent: float = 0.0
    calls: list[Usage] = field(default_factory=list)
    circuit_open: bool = False
    degraded_calls: int = 0
    blocked_calls: int = 0

    @property
    def remaining(self) -> float:
        return self.budget_yuan - self.spent

    def choose_model(self, wanted: str, est_input: int,
                     est_output: int) -> str:
        """调用前决策：先预估再放行，超了就熔断，临界就降级。

        返回实际要用的模型名；熔断时抛错显形，不静默换免费假模型
        冒充成功。降级只换模型不换任务语义，调用方要记录降级事实。
        """
        if self.circuit_open:
            self.blocked_calls += 1
            raise RuntimeError("COST_CIRCUIT_OPEN: 预算熔断已打开")
        estimate = Usage(wanted, est_input, est_output).cost
        if estimate > self.remaining:
            # 强模型装不下：先试降级，降级也装不下才熔断
            if wanted != "cheap" and \
                    Usage("cheap", est_input, est_output).cost <= self.remaining:
                self.degraded_calls += 1
                return "cheap"
            self.circuit_open = True
            self.blocked_calls += 1
            raise RuntimeError("COST_BUDGET_EXCEEDED: 预估成本超预算")
        if self.spent >= self.budget_yuan * self.degrade_at \
                and wanted == "strong":
            self.degraded_calls += 1
            return "cheap"
        return wanted

    def record(self, usage: Usage) -> float:
        """调用后按实际 usage 记账；实际超支同样打开熔断。"""
        cost = usage.cost
        self.calls.append(usage)
        self.spent += cost
        if self.spent >= self.budget_yuan:
            self.circuit_open = True
        return cost

    def report(self) -> dict:
        by_model: dict[str, float] = {}
        for call in self.calls:
            by_model[call.model] = by_model.get(call.model, 0.0) + call.cost
        return {"spent": round(self.spent, 6),
                "remaining": round(self.remaining, 6),
                "calls": len(self.calls),
                "by_model": {k: round(v, 6) for k, v in by_model.items()},
                "degraded": self.degraded_calls,
                "blocked": self.blocked_calls,
                "circuit_open": self.circuit_open}


def fake_model_call(guard: BudgetGuard, wanted: str,
                    input_tokens: int, output_tokens: int) -> str:
    """假模型：先过预算守卫，记账后返回带模型名的回答。"""
    model = guard.choose_model(wanted, input_tokens, output_tokens)
    guard.record(Usage(model, input_tokens, output_tokens))
    return f"[{model}] 回答（in={input_tokens} out={output_tokens}）"


def main() -> None:
    # 单价计算：1000 输入 + 1000 输出的 strong = 0.01 + 0.03
    assert abs(Usage("strong", 1000, 1000).cost - 0.04) < 1e-9
    try:
        Usage("no-such-model", 1, 1).cost
    except KeyError:
        pass
    else:
        raise AssertionError("未知模型应 fail-closed")

    guard = BudgetGuard(budget_yuan=0.10)
    answer = fake_model_call(guard, "strong", 1000, 1000)
    assert answer.startswith("[strong]") and abs(guard.spent - 0.04) < 1e-9

    # 用到 80% 后自动降级到 cheap，任务继续但降级事实被记录
    fake_model_call(guard, "strong", 1000, 1000)  # 累计 0.08
    answer = fake_model_call(guard, "strong", 1000, 1000)
    assert answer.startswith("[cheap]") and guard.degraded_calls == 1

    # 预估装不下且降级也装不下：熔断显形，不发调用
    tight = BudgetGuard(budget_yuan=0.001)
    try:
        fake_model_call(tight, "strong", 100000, 100000)
    except RuntimeError as exc:
        assert "COST_BUDGET_EXCEEDED" in str(exc)
    else:
        raise AssertionError("超预算应熔断")
    assert tight.calls == [] and tight.circuit_open
    # 熔断打开后后续调用直接拒绝，直到人工/周期重置
    try:
        fake_model_call(tight, "cheap", 10, 10)
    except RuntimeError as exc:
        assert "COST_CIRCUIT_OPEN" in str(exc)
    else:
        raise AssertionError("熔断后应拒绝调用")
    assert tight.blocked_calls == 2

    report = guard.report()
    assert report["calls"] == 3 and report["by_model"]["strong"] == 0.08
    print(f"断言通过：单价累计、预估拦截、临界降级、超限熔断 {report}")
    print("对照项目：app/agent/runtime.py 用量累计、app/models/ 模型配置")


if __name__ == "__main__":
    main()
