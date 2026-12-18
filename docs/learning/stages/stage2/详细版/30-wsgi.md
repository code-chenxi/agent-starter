# WSGI 兼容（清单 阶段2 30-wsgi）

官方：https://fastapi.tiangolo.com/advanced/wsgi/
示例：`examples/stage2/30_wsgi.py`（本地模拟，未装 a2wsgi、未真挂载）

## 1. 两种协议的来历
WSGI 是 Python Web 的老标准（PEP 3333）：服务器把请求装进 environ 字典，调用应用函数，应用通过 start_response 报状态和头、返回字节迭代器。Flask、Django（传统模式）都是 WSGI。它的模型是同步的：一请求一线程/进程，处理完才返回，天然不支持 WebSocket 这类长连接。
ASGI 是新标准：应用是 async callable，收 scope 字典加 receive/send 两个异步通道，HTTP、WebSocket、lifespan 都是事件。FastAPI/Starlette 是 ASGI。对照 Java：WSGI 像传统 Servlet 的同步模型，ASGI 像响应式/异步 Servlet。

## 2. 为什么要共存
现实里大量老系统跑在 Flask/Django 上。想给它加 FastAPI 新接口（比如 Agent 能力），推倒重写风险大、周期长。挂载共存让新旧在同一进程、同一端口下运行：新路由走 FastAPI，旧路由原样保留，之后按路由逐步迁移，每步可回滚。

## 3. 官方挂载方式
```python
from a2wsgi import WSGIMiddleware
from fastapi import FastAPI

app = FastAPI()
app.mount("/old", WSGIMiddleware(flask_app))  # flask_app 是旧 WSGI 应用

@app.get("/new")
def new():
    return {"from": "fastapi"}
```
a2wsgi 的 WSGIMiddleware 把 ASGI 调用翻译成 WSGI 调用：组 environ、在线程池里执行同步旧代码、把响应转回 ASGI 事件。mount 的子路径前缀会被剥掉再传给旧应用（PATH_INFO 不含 /old，SCRIPT_NAME 记录前缀），旧应用生成 URL 时要意识到自己在子路径下。

**本机现状**：学习环境未装 a2wsgi，也没有 Flask。示例手写了最小 WSGI callable 并直接调用，演示 environ/start_response/字节迭代器这套协议本身，并打印真挂载写法；没有真挂载、没有真跑任何旧框架。真迁移时装 a2wsgi 后按上面三行挂载即可。

## 4. 性能与阻塞
WSGI 部分同步执行，桥接层放线程池，所以不堵事件循环；但线程池大小就是旧部分的并发上限，旧代码慢（同步查库、同步调外部 API）会占满线程。FastAPI 侧 async 接口若调用同步阻塞代码同样要丢线程池，原则一致：同步活不进事件循环。

## 5. 共存期的边界问题
- **鉴权/会话**：两边各管各的，Cookie 名、签名密钥不共享时用户跨界要重新登录；要统一就把鉴权抽到网关或共享 token 校验。
- **中间件**：FastAPI 中间件对挂载的 WSGI 部分是否生效取决于挂载层级，别假设全覆盖，逐项验证（日志、CORS、限流）。
- **错误格式**：旧应用返回 HTML 错误页、新接口返回 JSON，调用方要能区分；迁移期在文档里标明。
- **部署**：一个进程跑两套，资源与扩缩容绑在一起；旧部分若需独立扩缩，考虑拆服务而非挂载。

## 6. 反向挂载
也可以反过来：旧 WSGI 应用为主，把 FastAPI 以 ASGI 形式挂进去需要 asgiref 等桥接，官方文档主推的是本节方向（FastAPI 为主、WSGI 为客）。迁移目标是最终全 ASGI，主客关系别搞反。

## 7. 联系本项目
本项目全新 FastAPI，无 WSGI 历史，这节是知识储备。将来若给老 Flask 系统加 Agent 接口：先挂载共存上线新接口，再逐路由迁移旧接口，最后摘掉 WSGI 部分。每步都有可运行的整体，而不是大爆炸重写。

## 8. 迁移节奏建议
1. 挂载共存，旧路由零改动，验证流量与监控正常。
2. 新功能只写 FastAPI 侧。
3. 旧路由按访问量/改动频率逐个迁，迁一个删一个，契约测试守行为一致。
4. 旧应用只剩空壳时移除挂载与依赖。

## 9. WSGI 协议细节（示例拆解）
示例的手写 callable 展示了协议全貌：
```python
def legacy_wsgi(environ, start_response):
    body = f"legacy path={environ['PATH_INFO']}".encode()
    start_response("200 OK", [("Content-Type", "text/plain"),
                              ("Content-Length", str(len(body)))])
    return [body]
```
environ 里有请求方法、路径、头（HTTP_ 前缀）、输入流 wsgi.input；应用必须先调 start_response 再返回字节迭代器。Flask/Django 在这层之上做了路由、请求对象、响应对象等封装。理解这层原始协议，就理解为什么 WSGI 不支持 WebSocket：它只有一次请求—响应，没有双向通道概念。

## 10. 挂载后的路由优先级
mount 的子路径与 FastAPI 自有路由冲突时，先匹配到的生效；把旧应用挂在明确前缀（如 /old 或 /legacy）避免与新路由重叠。迁移期每迁走一个旧路由，就在 FastAPI 侧同路径建新路由并从旧应用删除，靠契约测试保证行为一致。不要新旧同路径并存靠优先级猜，那是事故温床。

## 11. 监控与日志的统一
共存期两套日志格式会并存，至少统一 trace_id 注入（22 节）与访问日志字段，否则排障时跨界请求拼不起来。健康检查要覆盖两边：新接口活着不代表旧部分活着。

## 12. 决策清单
动手挂载前逐项确认：旧应用是标准 WSGI callable 吗、子路径前缀对旧应用 URL 生成的影响、鉴权是否要统一、线程池大小与旧代码阻塞程度、监控日志是否统一、迁移终点与摘除条件。六项有答案再挂，挂载本身只有三行，难的全在边界。

## 13. 迁移期契约测试
每迁一个路由，先用旧应用录下请求/响应样本，再对新实现跑同一组断言：
```python
cases = [
    ("GET", "/old/items", None, 200),
    ("POST", "/old/items", {"name": "x"}, 201),
]
for method, path, body, expect in cases:
    r = client.request(method, path, json=body)
    assert r.status_code == expect
```
状态码之外还要比响应体关键字段与错误格式。契约测试在挂载共存期就建好，迁移时是安全网，迁移完是回归集。

## 常见坑
- 以为挂载后两边自动共享会话/鉴权。
- 旧应用生成绝对 URL 没考虑子路径前缀，链接全错。
- 同步旧代码并发打满线程池，误以为是 FastAPI 慢。
- 中间件覆盖范围想当然，日志/CORS 在旧部分缺失。

## 本章自检
- [ ] 能说清 WSGI/ASGI 区别与桥接原理
- [ ] 能写挂载三行并解释子路径处理
- [ ] 知道本项目为何用不上、什么场景才用
