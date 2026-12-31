# OpenTelemetry Observability

Learning index: [Advanced User Guide 22-opentelemetry](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/opentelemetry/ (MIT License)

## Objectives for This Section

- Be able to distinguish the three types of telemetry — metrics, traces, and logs — and what a span means
- Know that after installing fastapi[standard], HTTP tracing, metrics, and logs are available by default
- Be able to use FASTAPI_OTEL_AUTO_CONFIGURE and an OTLP endpoint to send data to a monitoring service
- Be able to pass providers via the telemetry dictionary and toggle tracing/metrics/logs
- Know that exception logs may contain sensitive information and can be filtered or logs can be turned off

When your API is running, you may want to know how much traffic it receives, which requests are slow, and when errors occur.

**Telemetry** is data reflecting application behavior that can help you answer these questions. Common types include:

- **Metrics**: measurements that can be aggregated over time, such as response time and the number of requests being processed.
- **Traces**: records of a single request and the operations performed to handle it. Each timed operation is called a **span**.
- **Logs**: timestamped event records, such as application startup or an operation failure.

[**OpenTelemetry**](https://opentelemetry.io/) is a set of standards and tools for collecting telemetry data and sending it to a monitoring service, where you can view the data in the monitoring service's dashboard.

**FastAPI provides OpenTelemetry support by default** for tracing, metrics, and logs for HTTP requests. WebSocket connections also provide tracing and logs. To view this data, configure a monitoring service to receive it.

## Install FastAPI { #install-fastapi }

When installing FastAPI, enable the `standard` extra dependencies, which include the packages needed to send telemetry data:

<div class="termy">

```console
$ uv add "fastapi[standard]"
---> 100%
```

</div>

## Create the App { #create-the-app }

Create the file `main.py`:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/items/{item_id}")
async def read_item(item_id: int):
    return {"item_id": item_id}
```
You don't need to write any custom code to collect telemetry data.

## FastAPI Cloud { #fastapi-cloud }

When deploying to [FastAPI Cloud](https://fastapicloud.com) with `fastapi[standard]`, metrics work automatically. You don't need any other configuration.

With the Pro plan, you can view request counts, error rates, and response times in the [metrics dashboard](https://fastapicloud.com/docs/monitoring-and-performance/metrics/).

![Metrics dashboard: request count, error rate, latency, and per-path statistics](assets/22-opentelemetry-official-image01.png)

## Other Monitoring Services { #other-monitoring-services }

To send telemetry data to another monitoring service, configure an endpoint that accepts **OTLP**, the protocol OpenTelemetry uses to send telemetry data. Use that service's HTTP/protobuf base endpoint.

Set the following environment variables, replacing the example URL with your endpoint:

```bash
export FASTAPI_OTEL_AUTO_CONFIGURE=true
export OTEL_SERVICE_NAME=my-api
export OTEL_EXPORTER_OTLP_ENDPOINT=https://collector.example.com
```

`FASTAPI_OTEL_AUTO_CONFIGURE=true` enables FastAPI's exporter auto-configuration. `OTEL_SERVICE_NAME` identifies your app in the monitoring service. The endpoint is the base URL that receives data. Traces are sent to `/v1/traces` under that URL, metrics to `/v1/metrics`, and logs to `/v1/logs`.

If your service requires authentication, set `OTEL_EXPORTER_OTLP_HEADERS` to the headers specified by that service, for example `api-key=...`.

## Run the App { #run-the-app }

Start the app in the same terminal:

<div class="termy">

```console
$ uv run fastapi run
```

</div>

Send a request in another terminal:

```console
$ curl http://127.0.0.1:8000/items/1
{"item_id":1}
```

Open your monitoring service and find `my-api`. After the next export, you will see a trace containing a `GET /items/{item_id}` span, as well as metrics for request count, response duration, and active request count.

## Customize Telemetry { #customize-telemetry }

### Configure Providers and Exporters { #configure-providers-and-exporters }

A **provider** provides objects for recording traces, metrics, or logs. Its configuration determines how that data is processed and exported.

A telemetry library can configure OpenTelemetry's global providers. Configure that library before the app starts, and FastAPI will automatically use those providers.

By default, FastAPI uses the configured providers and does not add exporters. When auto-configuration is enabled and an OTLP endpoint is set in the environment, FastAPI adds an exporter to each enabled provider that sends data to that destination. Existing exporters continue sending data to their own destinations.

If another library has already configured exporting data to the same destination, do not set `FASTAPI_OTEL_AUTO_CONFIGURE`, or set it to `false`, to avoid duplicate telemetry data.

You can also pass a provider directly in the `telemetry` dictionary. For example, the provider below uses OpenTelemetry's console exporter to print request spans in the terminal:

```python
from fastapi import FastAPI
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

tracer_provider = TracerProvider()
tracer_provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))

app = FastAPI(telemetry={"tracer_provider": tracer_provider})

@app.get("/items/{item_id}")
async def read_item(item_id: int):
    return {"item_id": item_id}
```
An **exporter** sends spans to a destination. `BatchSpanProcessor` groups spans and sends them in the background. To use a monitoring library's destination, replace the console exporter with the exporter provided by that library. For more configuration options, see [OpenTelemetry's Python instrumentation guide](https://opentelemetry.io/docs/languages/python/instrumentation/).

Use `meter_provider` or `logger_provider` in the same dictionary to provide a metrics or logs provider. The app or library that creates a provider is responsible for managing its shutdown. FastAPI manages the export components it adds.

> **Warning: Warning**
>
>
> OpenTelemetry uses global providers by default. There is no guarantee that [mounted sub-applications](https://fastapi.tiangolo.com/advanced/sub-applications/) can have independent telemetry configurations.

### Trace Request Operations { #trace-request-operations }

By default, request tracing includes spans for the following operations: resolving dependencies, running the path operation function, serializing the response, and running each task in FastAPI's `BackgroundTasks`. These spans use the same provider and exporter.

Background task spans still belong to that request's trace. They run after the HTTP response span ends, so they do not increase the measured response time.

To record only the HTTP request span, set `operation_spans` to `False`:

```python
from fastapi import FastAPI

app = FastAPI(telemetry={"operation_spans": False})

@app.get("/items/{item_id}")
async def read_item(item_id: int):
    return {"item_id": item_id}
```
### Trace WebSocket Connections { #trace-websocket-connections }

Each WebSocket connection has a span like `WS /ws/{room}`, covering the handler function and dependency cleanup. It uses the same provider and settings, including `operation_spans` for dependency resolution and endpoint execution.

HTTP request metrics only cover HTTP requests. WebSocket connections that disconnect normally with code `1000` or `1001` do not produce log errors.

### Inspect Errors { #inspect-errors }

FastAPI records unhandled exceptions as OpenTelemetry logs, associated with the request's or connection's trace. Error logs are recorded even if the trace is not sampled.

Exception logs contain the exception type, message, and stack trace. The message and stack trace may contain sensitive information. Use the provider's log processor to filter or redact them, or set `logs` to `False` to disable these logs.

FastAPI also records request validation failures as warning logs, containing the route and number of errors. These logs do not contain invalid input.

## Choose What to Record { #choose-what-to-record }

The `telemetry` dictionary also accepts the following settings:

| Setting | Purpose | Default |
| --- | --- | --- |
| `tracing` | Record spans for HTTP requests and WebSocket connections | `True` |
| `metrics` | Record HTTP request metrics | `True` |
| `logs` | Record validation failures and unhandled exceptions | `True` |
| `operation_spans` | Add spans for request operations | `True` |
| `exclude` | Skip the request when the function receiving the ASGI scope returns `True` | `None` |
| `auto_configure` | Add exporters for the endpoint set in environment variables | `True` if `FASTAPI_OTEL_AUTO_CONFIGURE=true`, otherwise `False` |

For example, to collect metrics while excluding health checks:

```python
from fastapi import FastAPI

app = FastAPI(
    telemetry={
        "tracing": False,
        "exclude": lambda scope: scope["path"] == "/health",
    }
)
```

An `auto_configure` value explicitly set in the `telemetry` dictionary overrides `FASTAPI_OTEL_AUTO_CONFIGURE`. Use `telemetry={"auto_configure": True}` to enable auto-configuration in code, or use `telemetry={"auto_configure": False}` to disable auto-configuration for an app even if the environment variable enables it.
