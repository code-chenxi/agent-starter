# WSGI 兼容（清单 阶段2 30-wsgi）

官方：https://fastapi.tiangolo.com/advanced/wsgi/
示例：`examples/stage2/30_wsgi.py`（本地模拟 WSGI callable，未装 a2wsgi、未真挂载）

## 一句话
**老 Flask/Django（WSGI 同步协议）可以挂进 FastAPI（ASGI 异步协议）共存，靠 a2wsgi 桥接，适合渐进迁移。**

## 要点
- 两种协议：**WSGI 是同步的**（environ 字典进、字节迭代器出），**ASGI 是异步的**（scope/receive/send），FastAPI 本体是 ASGI。
- 官方做法：`pip install a2wsgi`，`app.mount("/old", WSGIMiddleware(flask_app))`，旧应用挂在子路径下。
- **本机未装 a2wsgi**，示例手写最小 WSGI callable 直接调用演示协议，并打印真挂载写法，没有真跑 Flask/Django。
- WSGI 部分是同步阻塞的，桥接层放线程池执行；旧代码慢会占线程，但不堵事件循环。
- 挂载后旧应用的路由、中间件、会话都还是它自己的，两边共享同一进程与端口。

## 和本项目对照
本项目是全新 FastAPI，无历史包袱，用不上 WSGI 挂载。知道这条路存在即可：将来若接手老 Flask 服务要加 Agent 接口，可以先挂载共存、再逐步把路由迁到 FastAPI，而不是推倒重写。

## 最小骨架（真实挂载，未在本机运行）
```python
from a2wsgi import WSGIMiddleware
app.mount("/old", WSGIMiddleware(flask_app))
```

## 易错提醒
- mount 的子路径要在旧应用里考虑：它看到的 PATH_INFO 不含挂载前缀，生成 URL 时注意 root_path。
- 两边鉴权/会话不自动共享，跨界跳转要自己处理。

## 自测
1. WSGI 与 ASGI 的根本区别？
2. 为什么 WSGI 代码不堵事件循环？
3. 什么场景才值得挂载共存？

<details><summary>答案</summary>

1. WSGI 同步阻塞式调用，ASGI 异步事件式（支持 WebSocket 等长连接）。
2. 桥接层把同步 WSGI 放线程池执行。
3. 老系统渐进迁移：新接口用 FastAPI、旧路由暂留，逐步搬。

</details>
