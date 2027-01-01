# 运行：python app-lab/10-websocket/main.py
"""阶段 2 应用开发 · 10：WebSocket 实时推送（纯标准库等价演示）。

真实项目里是 FastAPI 的 @app.websocket + 连接管理器（asyncio），
或 Java 世界的 Spring WebSocket / STOMP。这里用同步假连接等价演示
连接管理器的四件核心事，逻辑与异步版一一对应：
- connect/disconnect + 房间分组   ≈ 按 conversation_id 分组的连接池
- broadcast()                    ≈ 遍历房间连接逐个 send_json
- 心跳 last_seen + sweep()        ≈ ping/pong 超时清理半开连接
- 发送失败即剔除                  ≈ 断线清理，避免死连接拖垮广播
注意：单进程内存连接表只适用于单实例；多实例部署要靠 Redis
Pub/Sub（或消息队列）把广播转发到每个实例再下发。
"""

import time
from dataclasses import dataclass, field


@dataclass
class FakeSocket:
    """假 WebSocket：记录收到的消息，可模拟发送时断线。"""

    name: str
    inbox: list[dict] = field(default_factory=list)
    alive: bool = True

    def send(self, message: dict) -> None:
        if not self.alive:
            raise ConnectionError(f"{self.name} 已断线")
        self.inbox.append(message)


@dataclass
class Connection:
    socket: FakeSocket
    user_id: str
    room: str
    last_seen: float          # 最近一次心跳/消息时间（单调时钟）


class ConnectionManager:
    """按房间管理连接：广播、心跳清理、断线剔除都在这里收口。"""

    def __init__(self, heartbeat_timeout: float = 30.0):
        self._rooms: dict[str, dict[str, Connection]] = {}
        self._timeout = heartbeat_timeout

    def connect(self, socket: FakeSocket, user_id: str, room: str,
                now: float | None = None) -> Connection:
        conn = Connection(socket, user_id, room,
                          time.monotonic() if now is None else now)
        # 同一用户在同一房间重复连接（刷新页面）：新连接顶掉旧连接，
        # 否则广播会给同一个人发两份，旧连接还永远等不到清理。
        self._rooms.setdefault(room, {})[user_id] = conn
        return conn

    def disconnect(self, user_id: str, room: str) -> None:
        members = self._rooms.get(room, {})
        members.pop(user_id, None)
        if not members:
            self._rooms.pop(room, None)        # 空房间不留垃圾

    def heartbeat(self, user_id: str, room: str,
                  now: float | None = None) -> None:
        conn = self._rooms.get(room, {}).get(user_id)
        if conn is not None:
            conn.last_seen = time.monotonic() if now is None else now

    def broadcast(self, room: str, message: dict,
                  exclude_user: str | None = None) -> int:
        """给房间内所有人发消息，返回成功送达数。

        发送失败的连接当场剔除（断线清理），不让一个死连接
        中断整轮广播——异步版同理：逐个 await send，捕获异常收集后清理。
        """
        delivered, dead = 0, []
        for user_id, conn in list(self._rooms.get(room, {}).items()):
            if user_id == exclude_user:
                continue
            try:
                conn.socket.send(message)
                delivered += 1
            except ConnectionError:
                dead.append(user_id)
        for user_id in dead:
            self.disconnect(user_id, room)
        return delivered

    def sweep(self, now: float | None = None) -> list[str]:
        """清理心跳超时的连接（半开连接：对方消失但 TCP 没报错）。

        返回被清理的 user_id 列表。真实项目由后台定时任务周期调用，
        或依赖框架的 ping_interval/ping_timeout。
        """
        current = time.monotonic() if now is None else now
        removed = []
        for room in list(self._rooms):
            for user_id, conn in list(self._rooms[room].items()):
                if current - conn.last_seen > self._timeout:
                    self.disconnect(user_id, room)
                    removed.append(user_id)
        return removed

    def members(self, room: str) -> list[str]:
        return sorted(self._rooms.get(room, {}))


def main() -> None:
    manager = ConnectionManager(heartbeat_timeout=30.0)
    alice, bob, carol = FakeSocket("alice"), FakeSocket("bob"), FakeSocket("carol")
    manager.connect(alice, "alice", "conv-1", now=100.0)
    manager.connect(bob, "bob", "conv-1", now=100.0)
    manager.connect(carol, "carol", "conv-2", now=100.0)

    # 广播只到同房间；exclude 用于「自己发的消息不用回显给自己」
    sent = manager.broadcast("conv-1", {"type": "message", "text": "你好"},
                             exclude_user="alice")
    assert sent == 1 and len(bob.inbox) == 1 and not alice.inbox
    assert not carol.inbox                     # 别的房间收不到

    # 重复连接顶掉旧连接：alice 刷新页面后只有一个连接
    alice_new = FakeSocket("alice-new")
    manager.connect(alice_new, "alice", "conv-1", now=110.0)
    assert manager.members("conv-1") == ["alice", "bob"]
    manager.broadcast("conv-1", {"type": "message", "text": "第二条"})
    assert len(alice_new.inbox) == 1 and not alice.inbox

    # 断线清理：bob 的连接已死，广播时被剔除且不影响其他人
    bob.alive = False
    sent = manager.broadcast("conv-1", {"type": "message", "text": "第三条"})
    assert sent == 1 and manager.members("conv-1") == ["alice"]

    # 心跳超时清理：alice 一直有心跳，carol 沉默超过 30 秒被清
    manager.heartbeat("alice", "conv-1", now=145.0)
    removed = manager.sweep(now=145.0)
    assert removed == ["carol"] and manager.members("conv-2") == []
    assert manager.members("conv-1") == ["alice"]

    # 主动断开后房间清空、不留空房间
    manager.disconnect("alice", "conv-1")
    assert manager.members("conv-1") == []
    assert manager.broadcast("conv-1", {"type": "x"}) == 0

    print("断言通过：房间广播与排除发送者、重复连接顶替、"
          "断线剔除、心跳超时清理、空房间回收")
    print("对照项目：app/api/sse.py 是单向推送；双向实时在 app/api/ "
          "加 websocket 路由，连接管理器独立成模块")


if __name__ == "__main__":
    main()
