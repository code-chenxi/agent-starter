# 运行：python agent-lab/08-context-management/main.py
"""阶段 3 Agent 开发 · 08：上下文管理与压缩（纯标准库）。

主题：token 预算内滑动窗口 + 摘要压缩，保留系统提示与最近轮次，
工具调用与结果成对保留/丢弃，单条超长消息截断并显形。
对应项目：app/agent/runtime.py 的上下文组装、app/agent/loop.py
每轮调用模型前的消息裁剪；真实项目把 estimate_tokens 换成
所用模型的 tokenizer，summarize 换成一次受控的模型调用。
"""

from dataclasses import dataclass, field


def estimate_tokens(text: str) -> int:
    """粗估 token 数：中文约 1 字 1 token，英文约 4 字符 1 token。

    这只是离线演示的估算；生产必须用目标模型的 tokenizer，
    估算偏差要留安全边际，不能贴着窗口上限组装。
    """
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    rest = len(text) - cjk
    return cjk + (rest + 3) // 4 + 4  # +4 是每条消息的角色开销


@dataclass
class Message:
    role: str  # system / user / assistant / tool
    content: str
    call_id: str = ""  # assistant 工具调用与 tool 结果靠它配对

    @property
    def tokens(self) -> int:
        return estimate_tokens(self.content)


@dataclass
class ContextReport:
    kept: int = 0
    dropped: int = 0
    summarized: int = 0
    truncated: int = 0
    total_tokens: int = 0


def fake_summarize(messages: list[Message]) -> str:
    """假摘要器：抽每条首句拼起来。真实版调模型，但输入仍是不可信文本，
    摘要结果也要当普通 assistant 内容看待，不能升格成系统指令。"""
    heads = []
    for m in messages:
        head = m.content.split("。")[0].split(".")[0].strip()
        if head:
            heads.append(f"{m.role}:{head[:16]}")
    # 摘要本身也要有长度上限，否则压缩完比原文还占地方
    return ("此前对话摘要（自动压缩，非用户原话）：" + "；".join(heads))[:90]


@dataclass
class ContextManager:
    budget: int  # 本轮允许的上下文 token 上限（已扣输出预留）
    keep_recent_turns: int = 2  # 最近几轮 user 起的消息原样保留
    report: ContextReport = field(default_factory=ContextReport)

    def build(self, messages: list[Message]) -> list[Message]:
        """组装一轮上下文：系统必留 → 最近轮次必留 → 中段先摘要后丢弃。

        顺序纪律：system 在最前，摘要紧随其后，其余保持原有相对顺序；
        assistant 工具调用与对应 tool 结果同生共死，绝不拆对。
        """
        self.report = ContextReport()
        system = [m for m in messages if m.role == "system"]
        rest = [m for m in messages if m.role != "system"]

        # 最近轮次：从尾部数 keep_recent_turns 个 user 消息起全部保留
        user_idx = [i for i, m in enumerate(rest) if m.role == "user"]
        cut = user_idx[-self.keep_recent_turns] if len(user_idx) > self.keep_recent_turns else 0
        middle, recent = rest[:cut], rest[cut:]

        # 单条超长先截断并标记，失败显形而不是静默吞掉
        recent = [self._truncate(m) for m in recent]

        fixed = sum(m.tokens for m in system + recent)
        room = self.budget - fixed
        if room < 0:
            raise ValueError("CONTEXT_BUDGET_TOO_SMALL: 系统+最近轮次已超预算")

        middle = self._drop_broken_pairs(middle)
        if sum(m.tokens for m in middle) <= room:
            kept_middle = middle
        elif middle:
            summary = Message("assistant", fake_summarize(middle))
            if summary.tokens <= room:
                kept_middle = [summary]
                self.report.summarized = len(middle)
            else:  # 摘要也放不下：整段丢弃并计数，不假装记得
                kept_middle = []
                self.report.dropped = len(middle)
        else:
            kept_middle = []

        result = system + kept_middle + recent
        self.report.kept = len(result)
        self.report.total_tokens = sum(m.tokens for m in result)
        assert self.report.total_tokens <= self.budget
        return result

    def _truncate(self, m: Message) -> Message:
        cap = max(self.budget // 2, 16)
        if m.tokens <= cap:
            return m
        self.report.truncated += 1
        return Message(m.role, m.content[: cap] + "…[已截断，原文超长]",
                       m.call_id)

    @staticmethod
    def _drop_broken_pairs(messages: list[Message]) -> list[Message]:
        """中段里配不上对的工具消息整对丢弃，避免模型看到悬空结果。"""
        call_ids = {m.call_id for m in messages if m.call_id}
        paired = {cid for cid in call_ids
                  if sum(1 for m in messages if m.call_id == cid) >= 2}
        return [m for m in messages if not m.call_id or m.call_id in paired]


def main() -> None:
    history = [Message("system", "你是客服助手，只能查订单，不能退款。")]
    for i in range(1, 7):
        history.append(Message("user", f"第{i}轮问题：订单{i}到哪了。补充细节{i}。"))
        history.append(Message("assistant", f"第{i}轮答复：订单{i}在途。"))
    history.append(Message("assistant", "调用查单", call_id="c7"))
    history.append(Message("tool", "订单7已签收", call_id="c7"))
    history.append(Message("user", "那订单7的发票呢？"))

    mgr = ContextManager(budget=160, keep_recent_turns=2)
    ctx = mgr.build(history)
    assert ctx[0].role == "system" and "不能退款" in ctx[0].content
    assert ctx[-1].content == "那订单7的发票呢？"
    assert any("摘要" in m.content for m in ctx), "中段应被压缩成摘要"
    assert mgr.report.summarized > 0 and mgr.report.total_tokens <= 160
    # 工具对要么都在要么都不在
    ids = [m.call_id for m in ctx if m.call_id]
    assert ids.count("c7") in (0, 2)

    # 预算充足时不压缩、不丢弃
    roomy = ContextManager(budget=100000, keep_recent_turns=2)
    assert len(roomy.build(history)) == len(history)
    assert roomy.report.summarized == 0 and roomy.report.dropped == 0

    # 单条超长：截断且留标记
    long_mgr = ContextManager(budget=200, keep_recent_turns=1)
    ctx = long_mgr.build([Message("system", "规则"),
                          Message("user", "长" * 5000)])
    assert long_mgr.report.truncated == 1 and "已截断" in ctx[-1].content

    # 预算小到连系统+最近轮次都放不下：显形报错，不静默丢系统提示
    try:
        ContextManager(budget=5).build(history)
    except ValueError as exc:
        assert "CONTEXT_BUDGET_TOO_SMALL" in str(exc)
    else:
        raise AssertionError("预算过小应报错")

    print(f"断言通过：预算内组装、系统/最近轮次保留、摘要压缩、"
          f"工具成对、超长截断（本轮 {mgr.report.total_tokens} tokens）")
    print("对照项目：app/agent/runtime.py 组装上下文、loop.py 每轮裁剪")


if __name__ == "__main__":
    main()
