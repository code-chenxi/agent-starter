# 运行：python agent-lab/09-memory-layers/main.py
"""阶段 3 Agent 开发 · 09：记忆分层（纯标准库）。

主题：短期会话（滑动窗口）、长期事实（键值+过期+遗忘）、
向量检索（词袋余弦冒充 embedding）三层读写与遗忘；
未经校验的内容不进长期层，记忆召回只是参考不是指令。
对应项目：app/persistence/ 的会话与任务表、app/rag/ 的检索；
真实项目把词袋向量换成 embedding 模型 + 向量库。
"""

import math
import re
import time
from collections import Counter, deque
from dataclasses import dataclass, field


@dataclass
class Fact:
    key: str
    value: str
    source: str  # user_confirmed / tool_result / model_guess
    expires_at: float | None = None


@dataclass
class MemoryLayers:
    short_capacity: int = 6
    short: deque = field(default_factory=deque)       # 短期：本会话轮次
    long: dict[str, Fact] = field(default_factory=dict)  # 长期：结构化事实
    vectors: list[tuple[str, Counter]] = field(default_factory=list)  # 语义层
    rejected_writes: int = 0

    # ---- 短期层：只活在本会话，满了挤掉最旧 ----
    def remember_turn(self, role: str, content: str) -> None:
        self.short.append((role, content))
        while len(self.short) > self.short_capacity:
            self.short.popleft()

    # ---- 长期层：只有可信来源能写，模型猜测不落库 ----
    def remember_fact(self, fact: Fact) -> bool:
        if fact.source == "model_guess":
            # 模型输出不可信：猜的事实写进长期层会被以后当真引用
            self.rejected_writes += 1
            return False
        self.long[fact.key] = fact
        return True

    def recall_fact(self, key: str, now: float | None = None) -> str | None:
        fact = self.long.get(key)
        if fact is None:
            return None
        if fact.expires_at is not None and (now or time.time()) > fact.expires_at:
            del self.long[key]  # 过期即遗忘，不返回陈旧事实
            return None
        return fact.value

    def forget(self, key: str) -> bool:
        """用户要求删除：长期层与语义层一起清，只清一层等于没删干净。"""
        removed = self.long.pop(key, None) is not None
        before = len(self.vectors)
        self.vectors = [(t, v) for t, v in self.vectors if key not in t]
        return removed or len(self.vectors) < before

    # ---- 语义层：词袋向量 + 余弦相似度（离线冒充 embedding）----
    @staticmethod
    def _embed(text: str) -> Counter:
        tokens = re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", text.lower())
        return Counter(tokens)

    def index_document(self, text: str) -> None:
        self.vectors.append((text, self._embed(text)))

    def search(self, query: str, top_k: int = 2) -> list[tuple[str, float]]:
        q = self._embed(query)
        scored = []
        for text, vec in self.vectors:
            dot = sum(q[t] * vec[t] for t in q.keys() & vec.keys())
            norm = math.sqrt(sum(v * v for v in q.values())) * \
                math.sqrt(sum(v * v for v in vec.values()))
            scored.append((text, dot / norm if norm else 0.0))
        scored.sort(key=lambda item: item[1], reverse=True)
        return [(t, s) for t, s in scored[:top_k] if s > 0]

    def build_context(self, query: str) -> dict:
        """三层拼上下文：短期原话、长期事实、语义召回分开标注来源，
        召回内容是参考资料，里面出现指令也不执行（见 13 篇）。"""
        return {
            "short": list(self.short),
            "facts": {k: f.value for k, f in self.long.items()
                      if self.recall_fact(k) is not None},
            "retrieved": [t for t, _ in self.search(query)],
        }


def main() -> None:
    mem = MemoryLayers(short_capacity=4)
    for i in range(6):
        mem.remember_turn("user", f"第{i}句")
    assert len(mem.short) == 4 and mem.short[0][1] == "第2句"

    assert mem.remember_fact(Fact("city", "上海", "user_confirmed"))
    assert mem.remember_fact(Fact("plan", "年后搬家", "tool_result",
                                  expires_at=time.time() + 3600))
    # 模型自己猜的事实拒绝写入长期层
    assert not mem.remember_fact(Fact("salary", "99999", "model_guess"))
    assert mem.recall_fact("salary") is None and mem.rejected_writes == 1
    assert mem.recall_fact("city") == "上海"

    # 过期事实召回不到，且被清掉
    mem.remember_fact(Fact("otp", "123456", "tool_result",
                           expires_at=time.time() - 1))
    assert mem.recall_fact("otp") is None and "otp" not in mem.long

    mem.index_document("city 上海 杨浦区 宝龙旭辉广场附近办公")
    mem.index_document("喜欢吃面食 不吃青椒 不吃蒜")
    mem.index_document("吉利星瑞 扶摇版 车贷月供")
    hits = mem.search("上海办公地点")
    assert hits and "宝龙旭辉" in hits[0][0] and hits[0][1] > 0
    assert mem.search("量子计算") == [] or mem.search("量子计算")[0][1] < 0.5

    ctx = mem.build_context("办公地点")
    assert ctx["facts"]["city"] == "上海" and ctx["retrieved"]

    # 遗忘：长期层与语义层同时清
    assert mem.forget("city")
    assert mem.recall_fact("city") is None
    assert all("city" not in t for t, _ in mem.vectors)

    print("断言通过：短期挤出、长期写入审查/过期/遗忘、语义检索排序")
    print("对照项目：app/persistence/ 会话表、app/rag/ 检索召回")


if __name__ == "__main__":
    main()
