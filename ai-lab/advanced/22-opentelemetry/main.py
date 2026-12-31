# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/22-opentelemetry/main.py
"""阶段 2 / 22-opentelemetry：用 OpenTelemetry 看应用运行情况。

遥测分三类：指标（请求数、耗时这类可汇总的数）、
追踪（单个请求走过哪些操作，每步叫一个 span）、
日志（带时间戳的事件记录）。OpenTelemetry 是收集这些数据、
再发给监控服务的标准工具链。

装了 fastapi[standard] 后，HTTP 请求的追踪/指标/日志默认就有，
WebSocket 连接也有追踪和日志，不写任何代码也能收集；
要做的是把数据送到某个监控服务。两种送法：
1. 环境变量自动配置（启动前在终端里设好）：
     export FASTAPI_OTEL_AUTO_CONFIGURE=true
     export OTEL_SERVICE_NAME=my-api
     export OTEL_EXPORTER_OTLP_ENDPOINT=https://collector.example.com
   追踪/指标/日志会分别发到该地址下的 /v1/traces、/v1/metrics、/v1/logs；
   服务要鉴权时再设 OTEL_EXPORTER_OTLP_HEADERS 为它指定的请求头。
   若别的库已经往同一目标导出了，就别开自动配置，免得数据重复。
   部署到 FastAPI Cloud 时指标自动可用，无需这些配置。
2. 代码里用 telemetry 字典传 provider / 开关，见下面三个 app。

opentelemetry 相关包已包含在 fastapi[standard] 里，不用再单独安装。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/22-opentelemetry/main.py`
然后 curl http://127.0.0.1:8000/items/1 ，终端里能看到打印出的 span。
"""

from fastapi import FastAPI, WebSocket
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

# ---------------------------------------------------------------------------
# 主 app：自己配一个 tracer provider，把 span 打印到控制台。
# provider 负责生产记录追踪的对象，exporter 负责把 span 送到目的地，
# BatchSpanProcessor 把 span 攒一批、在后台发送，不阻塞请求。
# 真实项目把 ConsoleSpanExporter 换成监控库给的 exporter 即可；
# 也可以不传 provider、启动前先用遥测库配好全局 provider，
# FastAPI 会自动用它（默认不额外加 exporter）。
# 同一个字典里还能传 meter_provider（指标）和 logger_provider（日志）；
# 自己创建的 provider 由自己负责关闭，FastAPI 只管它自己加的导出组件。
# 注意全局 provider 是进程级的，挂载的子应用不保证能有独立遥测配置。
# ---------------------------------------------------------------------------
tracer_provider = TracerProvider()
tracer_provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))

app = FastAPI(telemetry={"tracer_provider": tracer_provider})


@app.get("/items/{item_id}")
async def read_item(item_id: int):
    # 这个请求会产生一条追踪：HTTP span 之下还挂着依赖解析、
    # 路径函数执行、响应序列化等操作 span（后台任务的 span 也算
    # 这条追踪的一部分，但不计入响应耗时）。
    return {"item_id": item_id}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.websocket("/ws/{room}")
async def websocket_room(websocket: WebSocket, room: str):
    # 每个 WebSocket 连接有一条形如 "WS /ws/{room}" 的 span，
    # 覆盖处理函数和依赖清理；HTTP 指标只统计 HTTP 请求。
    # 用 1000/1001 正常断开不会记成错误日志。
    await websocket.accept()
    await websocket.send_json({"room": room})
    await websocket.close()


@app.get("/boom")
async def boom():
    # 未处理异常会被记成一条和追踪关联的错误日志（哪怕追踪没被采样），
    # 内容含异常类型、消息和堆栈——可能带敏感信息，
    # 要么在 provider 的日志处理器里过滤脱敏，要么像下面那样关掉 logs。
    # 参数校验失败则记为警告日志，只含路由和错误个数，不含非法输入本身。
    raise RuntimeError("演示用异常")


# ---------------------------------------------------------------------------
# 变体一：只要 HTTP 请求 span，不要操作级 span。
# telemetry 字典的可选项（默认值）：tracing=True、metrics=True、
# logs=True、operation_spans=True、exclude=None、
# auto_configure 跟随环境变量 FASTAPI_OTEL_AUTO_CONFIGURE。
# ---------------------------------------------------------------------------
app_no_operation_spans = FastAPI(telemetry={"operation_spans": False})


@app_no_operation_spans.get("/items/{item_id}")
async def read_item_no_operation_spans(item_id: int):
    return {"item_id": item_id}


# ---------------------------------------------------------------------------
# 变体二：只收指标、关追踪和日志，并排除健康检查路径。
# exclude 收到 ASGI scope，返回 True 的请求直接跳过遥测。
# auto_configure 在字典里显式写 False 时，会压过环境变量的设置，
# 适合"全局开了自动配置、但这个 app 不要"的场景（反之写 True 也行）。
# ---------------------------------------------------------------------------
app_metrics_only = FastAPI(
    telemetry={
        "tracing": False,
        "logs": False,
        "auto_configure": False,
        "exclude": lambda scope: scope["path"] == "/health",
    }
)


@app_metrics_only.get("/items/{item_id}")
async def read_item_metrics_only(item_id: int):
    return {"item_id": item_id}


@app_metrics_only.get("/health")
async def health_metrics_only():
    # 这个路径被 exclude 排除，不产生遥测数据。
    return {"status": "ok"}
