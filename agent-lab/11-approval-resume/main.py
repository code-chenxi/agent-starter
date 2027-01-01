# 运行：python agent-lab/11-approval-resume/main.py
"""阶段 3 Agent 开发 · 11：人工审批与中断恢复（纯标准库）。

主题：危险动作前把运行状态序列化暂停、批准/拒绝后从存档恢复、
幂等键防重复执行、审批过期作废、参数被篡改拒绝、模型不能自批。
对应项目：app/approvals/service.py 的 ApprovalService、
app/persistence/ 的任务状态机；真实项目存档进 SQLite 而非 dict。
"""

import hashlib
import json
import time
import uuid
from dataclasses import asdict, dataclass, field


@dataclass
class RunState:
    run_id: str
    messages: list[dict]
    pending_tool: str
    pending_args: dict
    idempotency_key: str
    status: str = "awaiting_approval"  # awaiting/approved/rejected/done/expired
    created_at: float = field(default_factory=time.time)
    result: str = ""

    def args_hash(self) -> str:
        raw = json.dumps(self.pending_args, sort_keys=True,
                         ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()

    def serialize(self) -> str:
        data = asdict(self)
        data["args_hash"] = self.args_hash()
        return json.dumps(data, ensure_ascii=False)

    @classmethod
    def deserialize(cls, raw: str) -> "RunState":
        data = json.loads(raw)
        stored_hash = data.pop("args_hash")
        state = cls(**data)
        if state.args_hash() != stored_hash:
            # 存档里的参数被改过：宁可拒绝恢复，不执行未审过的参数
            raise ValueError("APPROVAL_ARGS_TAMPERED")
        return state


class ApprovalStore:
    """模拟落库：只存序列化字符串，恢复时必须反序列化+验哈希。"""

    def __init__(self, ttl_seconds: float = 3600):
        self.rows: dict[str, str] = {}
        self.ttl = ttl_seconds
        self.executed_keys: set[str] = set()

    def pause(self, state: RunState) -> str:
        self.rows[state.run_id] = state.serialize()
        return state.run_id

    def _load(self, run_id: str) -> RunState:
        if run_id not in self.rows:
            raise KeyError("APPROVAL_NOT_FOUND")
        return RunState.deserialize(self.rows[run_id])

    def decide(self, run_id: str, approved: bool, approver: str,
               tools: dict, now: float | None = None) -> RunState:
        """approver 必须是外部身份；模型自称已批准不算数。"""
        if approver == "model":
            raise PermissionError("MODEL_CANNOT_SELF_APPROVE")
        state = self._load(run_id)
        if state.status == "done":
            return state  # 重复批准幂等：直接返回已完成，不再执行
        if state.status != "awaiting_approval":
            raise ValueError(f"APPROVAL_STALE: 状态已是 {state.status}")
        if (now or time.time()) - state.created_at > self.ttl:
            state.status = "expired"
            self.rows[run_id] = state.serialize()
            raise ValueError("TOOL_APPROVAL_STALE: 审批已过期")
        if not approved:
            state.status = "rejected"
            state.result = "人工拒绝，未执行"
            self.rows[run_id] = state.serialize()
            return state
        # 原子认领的离线版：先占幂等键再执行，重复进入直接短路
        if state.idempotency_key in self.executed_keys:
            state.status = "done"
            return state
        self.executed_keys.add(state.idempotency_key)
        state.result = str(tools[state.pending_tool](**state.pending_args))
        state.status = "done"
        state.messages.append({"role": "tool", "content": state.result})
        self.rows[run_id] = state.serialize()
        return state


def main() -> None:
    executed: list[str] = []
    tools = {"delete_record": lambda record_id:
             executed.append(record_id) or f"deleted:{record_id}"}
    store = ApprovalStore(ttl_seconds=60)

    def new_state(record_id: str) -> RunState:
        return RunState(run_id=uuid.uuid4().hex[:8],
                        messages=[{"role": "user",
                                   "content": f"删掉 {record_id}"}],
                        pending_tool="delete_record",
                        pending_args={"record_id": record_id},
                        idempotency_key=f"del-{record_id}")

    # 暂停：状态序列化落库，此时绝不执行
    state = new_state("r1")
    store.pause(state)
    assert executed == []
    # 模型自批被拒
    try:
        store.decide(state.run_id, True, approver="model", tools=tools)
    except PermissionError:
        pass
    else:
        raise AssertionError("模型自批应被拒绝")
    assert executed == []

    # 人工批准：用存档参数执行一次；重复批准不重复执行
    done = store.decide(state.run_id, True, approver="user:qiang",
                        tools=tools)
    assert done.status == "done" and executed == ["r1"]
    again = store.decide(state.run_id, True, approver="user:qiang",
                         tools=tools)
    assert again.status == "done" and executed == ["r1"]

    # 拒绝：不执行，状态落 rejected，再批准也救不回来
    state2 = new_state("r2")
    store.pause(state2)
    rejected = store.decide(state2.run_id, False,
                            approver="user:qiang", tools=tools)
    assert rejected.status == "rejected" and "r2" not in executed
    try:
        store.decide(state2.run_id, True, approver="user:qiang",
                     tools=tools)
    except ValueError:
        pass
    else:
        raise AssertionError("已拒绝的审批不应能再批准执行")

    # 过期：TTL 后批准作废
    state3 = new_state("r3")
    store.pause(state3)
    try:
        store.decide(state3.run_id, True, approver="user:qiang",
                     tools=tools, now=state3.created_at + 61)
    except ValueError as exc:
        assert "STALE" in str(exc)
    else:
        raise AssertionError("过期审批应作废")
    assert "r3" not in executed

    # 篡改存档参数：哈希对不上，恢复即拒绝
    state4 = new_state("r4")
    store.pause(state4)
    raw = json.loads(store.rows[state4.run_id])
    raw["pending_args"]["record_id"] = "r999"
    store.rows[state4.run_id] = json.dumps(raw, ensure_ascii=False)
    try:
        store.decide(state4.run_id, True, approver="user:qiang",
                     tools=tools)
    except ValueError as exc:
        assert "TAMPERED" in str(exc)
    else:
        raise AssertionError("篡改参数应被拒绝")
    assert "r999" not in executed and "r4" not in executed

    print("断言通过：序列化暂停、批准恢复、拒绝/过期/篡改拒绝、"
          "幂等防重复、模型不能自批")
    print("对照项目：app/approvals/service.py、app/persistence/ 状态机")


if __name__ == "__main__":
    main()
