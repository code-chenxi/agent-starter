# Logging (Checklist: Companion Knowledge 04-logging)

## 1. Why not print

print is fine for local debugging, but in production it has three fatal problems: no levels (normal information and errors are indistinguishable), no time or source (cannot sort or locate), and no output control (cannot turn it off, cannot collect it). `logging` is the standard library's logging system, analogous to Java's SLF4J+Logback: code just logs, while where output goes, in what format, and at what level is decided by configuration.

## 2. The five levels

| Level | Purpose | Example |
|---|---|---|
| DEBUG | Development troubleshooting detail | Request parameters, intermediate variables |
| INFO | Normal key events | Service startup, task completion |
| WARNING | Abnormal but recoverable | Retry succeeded, config defaulted |
| ERROR | Function failure | Endpoint 500, LLM call failed |
| CRITICAL | Service-level disaster | Database unreachable, process about to exit |

Production defaults to INFO; when problems arise, temporarily raise to DEBUG to capture detail, then set it back. The level test: **would this log line be useful when you are woken up at 3 a.m.** — that decides whether it deserves to be ERROR.

## 3. Basic usage

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)

logger.info("服务启动完成")
logger.warning("LLM 调用重试第 %d 次", 2)
logger.error("处理请求失败: %s", err)
```

Key points:

- `getLogger(__name__)` names by module, so logs carry their source;
- Arguments use `%s` placeholders with lazy formatting, so levels that are not emitted pay no string-building cost;
- `basicConfig` is called once at the application entry point only; library code just gets a logger and does not configure handlers.

## 4. Exception logging

```python
try:
    result = call_llm(prompt)
except Exception:
    logger.exception("LLM 调用失败")
    raise
```

`logger.exception` inside an except block automatically attaches the full stack trace. Logging only `str(e)` loses where the error occurred, which for troubleshooting is as good as not logging. Note: do not swallow an exception and merely log it — either handle it or re-raise; logging and then pretending nothing happened is the hardest kind of bug to find.

## 5. Output targets and deployment

- **Local**: console output, readability first;
- **Deployment**: log to standard output (stdout/stderr) and let Docker/the platform/journald collect, rotate, and index uniformly;
- **Do not** write your own log files in the application without rotation; the disk will fill up;
- Structured logging (JSON format) suits machine search and is common in large projects; for personal projects, first ensure "time, level, source, and key context are present".

Request-level context: generate an ID per request and thread it through the logs to trace one request's full chain. A simple approach is middleware generating a request_id stored in a contextvar, included in the log format.

## 6. Log design for Agent scenarios

Agent application logs must be able to reconstruct the decision process:

```python
logger.info("agent step=%d tool=%s args=%s", step, tool_name, args_summary)
logger.info("agent step=%d tool=%s ok=%s cost_ms=%d", step, tool_name, ok, cost)
logger.info("agent done steps=%d tokens=%d", steps, total_tokens)
```

Log only argument summaries (truncate long text), and record result status and duration. Such logs are both a troubleshooting tool and raw material for analyzing failure cases in the companion-knowledge evaluation lesson. **But be careful with full user input and full model replies**: privacy and storage are involved, so log lengths/summaries; if full text is truly needed, think through the retention policy first.

## 7. Performance and flood control

- Turn off high-frequency paths in production (inside loops, multiple DEBUG lines per request);
- Rate-limit or aggregate repeated identical errors; do not let the logging system be flooded first;
- Logging is itself IO; synchronous file writes bottleneck under high concurrency, so high-traffic scenarios use a queue handler for async flushing.

## 8. Relation to this project

From week 2, when the starter connects an LLM, it should have proper logging: duration, tokens, and success/failure of every model call; the exception stack of every endpoint. After deployment, logs go to standard output into platform collection. Build the habit: **when writing a feature, think "what logs will I need to see when this breaks"** — not adding them after the incident.

## Common pitfalls

- **print everywhere**: in production, no levels and no timestamps means effectively no logs.
- **Logging only str(e) without a stack trace**: you know it failed but not on which line.
- **Secrets/privacy in logs**: logs get collected, backed up, and shared; the leak surface is bigger than code.
- **Every module calling basicConfig**: configurations overwrite each other and format/level run out of control.
- **ERROR abuse**: normal business rejections (illegal parameters, say) logged as ERROR bury real failures.
- **Log files without rotation**: a full disk takes the whole service down.

## Chapter self-check

- [ ] Can state the purpose of the five log levels and the production default;
- [ ] Can write the standard structure of entry-point config plus module loggers;
- [ ] Knows how to use logger.exception and the harm of swallowing exceptions;
- [ ] Can design process-reconstructing logs for Agent tool calls;
- [ ] Can list what must never enter logs.
