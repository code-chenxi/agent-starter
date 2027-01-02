# 日志 logging（清单 配套知识 11-logging）

## 1. 为什么不用 print

本地调试 print 够用，上线后它有三个致命问题：没有级别（分不清正常信息和错误）、没有时间与来源（无法排序定位）、无法控制输出（想关关不掉、想收集收集不了）。`logging` 是标准库的日志系统，类比 Java 的 SLF4J+Logback：代码里只管打日志，输出到哪、什么格式、什么级别由配置决定。

## 2. 五个级别

| 级别 | 用途 | 例子 |
|---|---|---|
| DEBUG | 开发排障细节 | 请求参数、中间变量 |
| INFO | 正常关键事件 | 服务启动、任务完成 |
| WARNING | 异常但可恢复 | 重试成功、配置缺省 |
| ERROR | 功能失败 | 接口 500、调用 LLM 失败 |
| CRITICAL | 服务级灾难 | 数据库连不上、进程要退出 |

生产默认 INFO；出问题时临时调 DEBUG 抓细节，完事调回。级别判断：**这条日志在半夜被叫醒时有没有用**，决定它该不该是 ERROR。

## 3. 基本用法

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

要点：

- `getLogger(__name__)` 按模块命名，日志自带来源；
- 参数用 `%s` 占位懒格式化，不打的级别不付出拼接成本；
- `basicConfig` 只在应用入口调用一次，库代码只取 logger 不配 handler。

## 4. 异常日志

```python
try:
    result = call_llm(prompt)
except Exception:
    logger.exception("LLM 调用失败")
    raise
```

`logger.exception` 在 except 块里自动附带完整堆栈。只打 `str(e)` 会丢掉出错位置，排障时等于没打。注意别吞异常只打日志：要么处理、要么上抛，打完日志假装没事是最难查的 bug 来源。

## 5. 输出目标与部署

- **本地**：控制台输出，格式可读优先；
- **部署**：打到标准输出（stdout/stderr），由 Docker/平台/journald 统一收集、轮转、检索；
- **不要**在应用里自己写日志文件又不做轮转，磁盘会被打满；
- 结构化日志（JSON 格式）方便机器检索，大项目常用；个人项目先保证「有时间、有级别、有来源、有关键上下文」。

请求级上下文：给每个请求生成 ID 并贯穿日志，排查单个请求的全链路。简单做法是中间件生成 request_id 存 contextvar，日志格式里带上。

## 6. Agent 场景的日志设计

Agent 应用日志要能还原决策过程：

```python
logger.info("agent step=%d tool=%s args=%s", step, tool_name, args_summary)
logger.info("agent step=%d tool=%s ok=%s cost_ms=%d", step, tool_name, ok, cost)
logger.info("agent done steps=%d tokens=%d", steps, total_tokens)
```

参数只记摘要（截断长文本），结果记状态与耗时。这样的日志既是排障工具，也是配套知识 评估环节分析失败用例的原料。**但用户输入全文、模型回复全文要谨慎**：涉及隐私与存储，记长度/摘要即可，确需全文先想清保留策略。

## 7. 性能与刷屏控制

- 高频路径（循环内、每请求多条 DEBUG）生产关掉；
- 相同错误重复出现要限流或聚合，别让日志系统先被打爆；
- 日志本身也是 IO，同步写文件在高并发下会成瓶颈，大流量场景用队列 handler 异步落盘。

## 8. 与本项目的关系

starter 从第 2 周接 LLM 起就应有正经日志：每次模型调用的耗时、token、成败；每个接口的异常堆栈。部署后（部署）日志打标准输出进平台收集。养成习惯：**写功能时顺手想「这块出问题时我需要看到什么日志」**，而不是出事后再补。

## 常见坑

- **print 满天飞**：上线后无级别无时间，等于没日志。
- **只打 str(e) 不带堆栈**：知道错了但不知道错在哪行。
- **密钥/隐私进日志**：日志被收集、备份、分享，泄露面比代码还大。
- **每个模块都 basicConfig**：配置互相覆盖，格式与级别失控。
- **ERROR 滥用**：正常业务拒绝（如参数非法）打 ERROR，真正的故障被淹没。
- **日志文件不轮转**：磁盘打满导致服务整体挂掉。

## 本章自检

- [ ] 能说清五级日志用途与生产默认级别；
- [ ] 能写出入口配置+模块 logger 的标准结构；
- [ ] 知道 logger.exception 的用法与吞异常的危害；
- [ ] 能为 Agent 工具调用设计可还原过程的日志；
- [ ] 能列出绝不进日志的内容。
