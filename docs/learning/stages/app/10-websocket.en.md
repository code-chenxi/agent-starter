# 10 WebSocket Real-time Push

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion reference: `app-lab/10-websocket/main.py` (pure standard library, `python app-lab/10-websocket/main.py`). Project targets: a new websocket route in `app/api/` with the connection manager as its own module (e.g. `app/api/ws_manager.py`); one-way push already exists in `app/api/sse.py` — understand the difference before reaching for WebSocket.

> A chat product cannot avoid real-time delivery: when the other side sends a message, I should see it immediately. The options are polling, SSE, and WebSocket; picking the wrong tier either wastes resources or makes features impossible. This article covers the trade-offs, the connection manager's four core jobs (grouping, broadcast, heartbeat, disconnect cleanup), and why an in-memory connection table breaks under multi-instance deployment and what fixes it.

## Goals

- Choose among polling / SSE / WebSocket by scenario and state each one's cost;
- Write a connection manager: room grouping, broadcast excluding the sender, duplicate-connection replacement;
- Heartbeat keepalive with timeout cleanup of half-open connections; dead connections evicted on send failure;
- Authenticate during the WebSocket handshake, and be clear about the boundary of not re-verifying identity per message;
- Know why broadcasts stop reaching people across instances, and how Redis Pub/Sub fixes it.

## Essential Concepts

### Choosing among the three real-time tiers

| Approach | Direction | Mechanism | Cost | Fits |
| --- | --- | --- | --- | --- |
| Short polling | Client asks repeatedly | Timed GETs, data when available | Many empty requests; latency equals poll interval | Low-frequency state, simple fallback |
| Long polling | Client asks repeatedly | Request held until data or timeout | Held connections, awkward implementation | Legacy compatibility |
| SSE | Server → client, one-way | One HTTP response streaming events | One-way only | Notifications, progress, AI streaming output |
| WebSocket | Full duplex | HTTP upgraded to a long-lived connection, frames either way anytime | Connection management, heartbeat, scaling all on you | Chat, collaboration, real-time games |

The selection principle: **if one-way suffices, do not go duplex**. AI reply streaming, task progress, and system notifications are all server push; SSE is enough and simple (native browser `EventSource`, auto-reconnect, plain HTTP infrastructure), and the project's `app/api/sse.py` already does this. WebSocket earns its cost when the client must send upstream anytime (messages, typing indicators, read receipts) at low latency. Chat systems often combine both: upstream messages go over plain HTTP POST (easy auth, rate limiting, idempotency — see article 11) while downstream push uses WebSocket or SSE. Upstream does not have to ride the long connection; assuming it must is a common over-design.

### The connection manager: four core jobs

A WebSocket connection is long-lived server-side state, and the connection manager is where it lives. Four jobs:

1. **Grouping**: connections organized by room (here, conversation_id); broadcasts reach only the same room. The structure is `dict[room, dict[user_id, connection]]`, exactly the lab's shape.
2. **Broadcast**: iterate the room's connections and send to each. The sender is usually excluded (their own message is already rendered locally) — the lab's `broadcast(exclude_user=...)`. In async code, awaiting each send in turn lets one slow connection stall the whole broadcast; concurrent sends or per-connection send queues are the refined answer. Correctness first, then optimization.
3. **Duplicate replacement**: the same user refreshes the page or reconnects before the old connection is cleaned up. Keying by user_id and letting the new connection replace the old prevents double delivery and leaked connections. Whether multiple devices may be online simultaneously is a product decision (phone + desktop both receiving); if allowed, the key must include device/connection id and replacement logic adjusts accordingly.
4. **Disconnect cleanup**: connections that throw on send are evicted immediately so one dead connection cannot abort the broadcast (the lab collects a dead list during broadcast and cleans up after). Empty rooms are reclaimed on the spot, leaving no garbage structures.

### Heartbeat and half-open connections

TCP has a treacherous state called half-open: the peer process crashed, the cable was pulled, the phone entered an elevator — yet this side gets no error, the connection looks alive, and sent data vanishes into a black hole. The WebSocket protocol has ping/pong frames, and frameworks usually expose `ping_interval`/`ping_timeout` (uvicorn does): the server pings periodically and declares the connection dead after a pong timeout. Application-level heartbeats work too; the lab's `heartbeat()` + `sweep()` demonstrates that variant: record each connection's `last_seen`, periodically scan and evict the timed-out.

Heartbeat interval is a trade-off: too short wastes traffic and battery (mobile especially), too long leaves dead connections holding room seats and receiving pointless broadcasts. Common values are a ping every 20–30 seconds, death after 2–3 missed cycles. Reverse proxies (Nginx etc.) have their own idle timeouts; configure them looser than the heartbeat, or the proxy kills connections first and you debug ghosts.

### Authenticate at handshake time

The WebSocket handshake is an HTTP GET with an `Upgrade` header; authentication happens there: verify the token, confirm the user may enter this room, and refuse the upgrade (401/403) if not — do not accept the connection and then send "no permission" before closing. The browser WebSocket API cannot set custom headers, so tokens commonly travel as a query parameter (which lands in access logs — redact it) or a cookie (which needs Origin validation against cross-site WebSocket hijacking). Once connected, identity is fixed on the connection object and messages are not re-verified per frame; but when permission is revoked (kicked from a conversation), you must be able to actively close that user's connection, which means the manager needs lookup-and-close by user.

### Version the message protocol

A long connection runs a protocol you define; fix at least three things: the envelope shape (e.g. `{"type": "message", "data": {...}}`, dispatched by type); whether delivery acks and resends exist — WebSocket guarantees ordered delivery within a connection only, so messages missed during disconnects are backfilled by fetching history after reconnect, meaning messages need a globally increasing id or timestamp cursor (connecting to article 08's cursor pagination); and unknown-type handling (ignore and log, do not drop the connection). Once clients depend on the protocol, changing its shape is a breaking change, evolved the same way as article 12's versioning rules.

### Multiple instances: the boundary of in-memory tables

The connection manager lives in process memory, so **broadcasts only reach users connected to this instance**. Deploy two instances and A (on instance 1) messages B (on instance 2): the broadcast searches instance 1's room table, does not find B, and the message is lost without any error. The fix is to publish broadcast events to a shared channel (Redis Pub/Sub is the usual choice); every instance subscribes and, on receiving an event, delivers to that room's connections in its own memory:

```text
instance 1 receives msg ──publish──▶ Redis channel room:conv-1
                                        │              │
instance 1 subscriber ◀─────────────────┘              └──────────────▶ instance 2 subscriber
   └─▶ deliver to local connections                      └─▶ deliver to local connections
```

Connection counts, presence, and kick-offline have the same cross-instance nature and need shared storage. This project runs a single instance for personal use, so the in-memory version suffices — but know exactly which day breaks it: the day you scale to two instances. Sticky sessions (load balancer pinning users to instances) reduce cross-instance rooms probabilistically but solve nothing fundamentally; do not mistake them for a solution.

### Comparison with Spring

| Concept | FastAPI | Spring |
| --- | --- | --- |
| Endpoint declaration | `@app.websocket("/ws/{room}")` | `@ServerEndpoint` (JSR-356) or Spring WebSocket handler |
| Message protocol | Hand-defined JSON envelope | Optional STOMP subprotocol (destinations, subscriptions, broadcast built in) |
| Room broadcast | Hand-maintained connection manager | `SimpMessagingTemplate.convertAndSend("/topic/...")` |
| Heartbeat | uvicorn ping config or app-level heartbeat | STOMP heartbeat configuration |
| Multi-instance broadcast | Wire up Redis Pub/Sub yourself | STOMP broker relay to RabbitMQ/ActiveMQ |
| Authentication | Verify token/Origin at handshake | HandshakeInterceptor |

Spring's STOMP turns "rooms/subscriptions/broadcast" into protocol concepts, saving the hand-written manager; the FastAPI ecosystem has no equivalent standard, so the manager is yours to write — which is exactly what the lab does. Master the lab's four core jobs and STOMP becomes just a different API over the same problem domain.

### Connection scale and the resource bill

Each WebSocket connection costs the server a file descriptor plus read/write buffers; thousands to tens of thousands per machine is the normal range, beyond which system tuning (descriptor limits, TCP buffers) and possibly a dedicated gateway enter the picture. Do your own math first: this project's personal-use scenario has single-digit connections and the in-memory table is plenty; for a public service, load-test one instance's connection ceiling and broadcast latency before deciding on a gateway layer. Do not start with a distributed connection gateway — that architecture is forced by connection counts, not a default.

Broadcast cost scales with room size too: one message in a ten-thousand-person room is ten thousand sends. Live-stream danmaku survives on merged pushes (batch 200ms of messages) and tiered dropping (slow connections skip frames). Small chat rooms have no such problem, but keep the ledger in mind when designing the broadcast API: `broadcast` is O(room size), and call frequency times room size is total send volume.

### Dividing responsibilities with HTTP endpoints

To restate the split: write operations (sending messages, changing state) prefer HTTP — auth, rate limiting, idempotency, and validation middleware already exist there, and failures have clear status codes. WebSocket carries downstream notifications and low-latency state sync (typing, presence, read receipts). Stuffing business writes into WebSocket messages redoes everything the HTTP layer already solved, on a long connection, without status-code semantics. The exception is high-frequency duplex scenarios like games and collaborative editing, where the protocol itself is the product core and deserves dedicated design.

### Presence and read receipts

Two common features build on the connection manager; design points:

- **Presence**: a user is online if any connection exists; broadcast changes to interested parties (friends/same-conversation members), never site-wide;
- Suppress flapping: mobile networks reconnect constantly, so debounce online/offline events (e.g. delay offline broadcasts by 10 seconds) or the status light strobes;
- **Read receipts**: the client reports "read up to message id X"; the server persists it and broadcasts to the sender. Receipts are state sync, not business writes — if one is lost, the next history fetch realigns;
- Typing indicators likewise: broadcast only, never persisted, carry an expiry, clients clear them on timeout, the server does no cleanup;
- All three message types are "loss-tolerable": under backpressure, drop them first and protect chat-body delivery.

Classify messages by "what happens if this is dropped" before implementation details, not after.

<details class="fold-quote"><summary>Supplement: reconnect and message backfill</summary>

> On mobile networks disconnects are the norm; clients must auto-reconnect with exponential backoff plus jitter, avoiding the thundering herd when a server restarts and every client returns at once. Backfill works like this: the client reports the last message id it received, and the server pushes the delta or the client fetches history over HTTP (article 08's cursor pagination plugs right in). Decide the "no lost messages" responsibility boundary up front: the database is the source of truth, WebSocket is only the real-time notification channel, and gaps are healed by fetching. Treat the long connection as the only channel and every disconnect loses messages.

</details>

<details class="fold-quote"><summary>Supplement: backpressure — the slow consumer problem</summary>

> During a broadcast, one connection on a slow network accumulates send buffer; awaiting sends one by one lets it stall everyone, while unbounded send queues blow up memory. Countermeasures: bounded per-connection queues; when full, drop non-critical messages (typing indicators) or disconnect that client and let it reconnect and backfill. Critical messages (chat bodies) are backstopped by database-plus-fetch, so a dropped push is not lost data. Decide "what happens if this message type is dropped" first, then choose the queue policy.

</details>

## Hands-on Tasks

Do these on your own project in `app/`, in order:

1. **Run the reference example**: `python app-lab/10-websocket/main.py`, confirm the five assertion groups — room broadcast excluding sender, duplicate replacement, dead-connection eviction, heartbeat timeout cleanup, empty-room reclamation — all pass.
2. **Fix the protocol**: write down the envelope shape and type list (e.g. `message` / `typing` / `read` / `ping`); unknown types are ignored and logged; messages carry ids for backfill.
3. **Write the connection manager**: add `ws_manager.py` in `app/api/`, porting the lab's synchronous logic to asyncio: `connect/disconnect/broadcast/heartbeat/sweep`, evict on send failure, reclaim empty rooms; a background task runs heartbeat sweeps periodically.
4. **Add the websocket route**: `@app.websocket("/ws/conversations/{id}")`, verifying token and conversation ownership at handshake and refusing the upgrade on failure; validate Origin against cross-site hijacking.
5. **Wire up push**: after the existing send-message endpoint persists successfully, broadcast the new message to that conversation's room (excluding the sender); typing-style messages broadcast without persisting.
6. **Add tests**: with FastAPI's `TestClient.websocket_connect`, cover: handshake without token refused, two users in a room with one receiving the broadcast, sender not receiving their own message, no delivery after disconnect, cannot enter another user's conversation. Test heartbeat cleanup as manager unit logic with a fake clock.

## Code Examples

Excerpt from the companion example `app-lab/10-websocket/main.py` — broadcast with dead-connection eviction:

```python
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
```

Heartbeat timeout cleanup (half-open connections):

```python
def sweep(self, now: float | None = None) -> list[str]:
    """清理心跳超时的连接（半开连接：对方消失但 TCP 没报错）。"""
    current = time.monotonic() if now is None else now
    removed = []
    for room in list(self._rooms):
        for user_id, conn in list(self._rooms[room].items()):
            if current - conn.last_seen > self._timeout:
                self.disconnect(user_id, room)
                removed.append(user_id)
    return removed
```

## Acceptance Criteria

- [ ] The reference example's assertions all pass, and you can state the polling/SSE/WebSocket selection boundary (one-way if possible, duplex only when needed);
- [ ] The connection manager is in place: room grouping, broadcast excluding sender, duplicate replacement, empty-room reclamation;
- [ ] Heartbeat keepalive and timeout cleanup run; half-open connections are swept, with fake-clock unit tests;
- [ ] Handshake authentication: connections without token, without permission, or with cross-site Origin are refused the upgrade, covered by tests;
- [ ] Sending a message persists then broadcasts to others in the room; the sender does not receive a duplicate;
- [ ] The message protocol is fixed: envelope shape, type list, unknown-type handling, and backfill approach documented;
- [ ] You can explain why in-memory tables fail across instances and how Redis Pub/Sub fixes it (implementation optional this round).

## Common Pitfalls

- **WebSocket where SSE would do**: one-way push is far simpler with SSE; duplex must justify the connection-management cost.
- **Accepting the connection before authenticating**: refuse at handshake; do not connect, send an error, then close.
- **No heartbeat**: half-open connections occupy rooms forever and broadcasts vanish into black holes; protocol ping/pong or app-level heartbeat — one of them is mandatory.
- **Broadcast aborted by a dead connection**: collect send failures and evict after; one bad connection must not ruin the round.
- **Duplicate connections not replaced**: page refresh delivers everything twice and leaks the old connection; key by user (or user+device) and replace.
- **Tokens in query parameters left in logs**: access logs fill with credentials; redact logs or use cookies with Origin checks.
- **Long connection as the only channel**: disconnect means lost messages; database is truth, push is auxiliary, reconnect backfills by fetching.
- **In-memory broadcast across instances**: cross-instance users silently receive nothing; wire Redis Pub/Sub before scaling out.
- **Proxy idle timeout shorter than heartbeat**: connections get cut by the proxy with no diagnosable cause; align both configurations.
