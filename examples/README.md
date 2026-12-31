# 学习示例代码

自学用的可运行示例，和 `docs/` 里的讲解文档配套：文档讲原理，这里跑代码。目录与学习阶段对应，以后新阶段只往这里加子目录，不平铺到仓库根目录。

```text
examples/
├── stage0/    # 阶段 0 前置基础
├── stage3/    # 阶段 3 部署
├── howto/     # 如何操作 - 诀窍
└── stage4/    # 阶段 4 配套知识
```

## 怎么跑

在 openidea 里打开示例文件，确认解释器是项目 `.venv`，点编辑器左侧绿色三角运行即可。每个文件都是独立脚本；阶段 0 与诀窍只用标准库，阶段 3、4 需要项目 `.venv` 里的 fastapi 等依赖。阶段 1、2 的完整代码在 `ai-lab/stage1`、`ai-lab/stage2`（每节一个 `main.py`），不在这里，不依赖项目代码，改坏了不影响 `app.py` 和测试。

建议看法：先读配套文档，再运行代码对照输出；代码里标了「先预测」的地方，先猜结果再看输出。练习题在配套文档末尾，答案折叠在题后。

| 阶段 | 示例 | 配套文档 |
|---|---|---|
| 阶段 0-01 | [01_variables_and_types.py](stage0/01_variables_and_types.py) | [变量和简单的数据类型](../docs/learning/stages/stage0/01-variables-and-types.md) |
| 阶段 0-02 | [02_lists.py](stage0/02_lists.py) | [列表](../docs/learning/stages/stage0/02-lists.md) |
| 阶段 0-03 | [03_if_statements.py](stage0/03_if_statements.py) | [if 语句](../docs/learning/stages/stage0/03-if-statements.md) |
| 阶段 0-04 | [04_dictionaries.py](stage0/04_dictionaries.py) | [字典](../docs/learning/stages/stage0/04-dictionaries.md) |
| 阶段 0-05 | [05_input_and_while.py](stage0/05_input_and_while.py) | [用户输入和 while 循环](../docs/learning/stages/stage0/05-input-and-while.md) |
| 阶段 0-06 | [06_functions.py](stage0/06_functions.py) | [函数](../docs/learning/stages/stage0/06-functions.md) |
| 阶段 0-07 | [07_type_annotations.py](stage0/07_type_annotations.py) | [类型注解](../docs/learning/stages/stage0/07-type-annotations.md) |
| 阶段 0-08 | [08_classes.py](stage0/08_classes.py) | [类与对象、继承](../docs/learning/stages/stage0/08-classes.md) |
| 阶段 0-09 | [09_decorators.py](stage0/09_decorators.py) | [装饰器原理](../docs/learning/stages/stage0/09-decorators.md) |
| 阶段 0-10 | [10_exceptions.py](stage0/10_exceptions.py) | [异常处理](../docs/learning/stages/stage0/10-exceptions.md) |
| 阶段 0-11 | [11_context_managers.py](stage0/11_context_managers.py) | [上下文管理器 with](../docs/learning/stages/stage0/11-context-managers.md) |
| 阶段 0-12 | [12_generators.py](stage0/12_generators.py) | [生成器与迭代器](../docs/learning/stages/stage0/12-generators.md) |
| 阶段 0-13 | [13_async.py](stage0/13_async.py) | [async/await 与事件循环](../docs/learning/stages/stage0/13-async.md) |
| 阶段 0-14 | [14_modules.py](stage0/14_modules.py) | [模块与包、导入机制](../docs/learning/stages/stage0/14-modules.md) |
| 阶段 0-15 | [15_venv.py](stage0/15_venv.py) | [虚拟环境与包管理](../docs/learning/stages/stage0/15-venv.md) |
| 阶段 0-16 | [16_http.py](stage0/16_http.py) | [HTTP 协议](../docs/learning/stages/stage0/16-http.md) |
| 阶段 0-17 | [17_json.py](stage0/17_json.py) | [JSON 数据格式](../docs/learning/stages/stage0/17-json.md) |
| 阶段 0-18 | [18_rest.py](stage0/18_rest.py) | [REST 接口设计概念](../docs/learning/stages/stage0/18-rest.md) |
| 阶段 0-19 | [19_pydantic.py](stage0/19_pydantic.py) | [Pydantic 基础](../docs/learning/stages/stage0/19-pydantic.md) |
| 阶段 0-20 | [20_cli_git.py](stage0/20_cli_git.py) | [命令行与 Git 基础](../docs/learning/stages/stage0/20-cli-git.md) |

## 阶段 3 示例

| 编号 | 示例 | 配套文档 |
|---|---|---|
| 00-index | [00_index.py](stage3/00_index.py) | [部署总览](../docs/learning/stages/stage3/00-index.md) |
| 01-versions | [01_versions.py](stage3/01_versions.py) | [版本管理](../docs/learning/stages/stage3/01-versions.md) |
| 02-fastapicloud | [02_fastapicloud.py](stage3/02_fastapicloud.py) | [FastAPI Cloud](../docs/learning/stages/stage3/02-fastapicloud.md) |
| 03-https | [03_https.py](stage3/03_https.py) | [HTTPS](../docs/learning/stages/stage3/03-https.md) |
| 04-manually | [04_manually.py](stage3/04_manually.py) | [手动部署](../docs/learning/stages/stage3/04-manually.md) |
| 05-concepts | [05_concepts.py](stage3/05_concepts.py) | [部署概念](../docs/learning/stages/stage3/05-concepts.md) |
| 06-cloud | [06_cloud.py](stage3/06_cloud.py) | [云部署](../docs/learning/stages/stage3/06-cloud.md) |
| 07-server-workers | [07_server_workers.py](stage3/07_server_workers.py) | [服务器与 Worker](../docs/learning/stages/stage3/07-server-workers.md) |
| 08-docker | [08_docker.py](stage3/08_docker.py) | [Docker 部署](../docs/learning/stages/stage3/08-docker.md) |

## 阶段 4 示例

| 编号 | 示例 | 配套文档 |
|---|---|---|
| 01-pytest | [01_pytest.py](stage4/01_pytest.py) | [pytest](../docs/learning/stages/stage4/01-pytest.md) |
| 02-httpx | [02_httpx.py](stage4/02_httpx.py) | [httpx](../docs/learning/stages/stage4/02-httpx.md) |
| 03-sqlite | [03_sqlite.py](stage4/03_sqlite.py) | [SQLite 与 SQL 基础](../docs/learning/stages/stage4/03-sqlite.md) |
| 04-logging | [04_logging.py](stage4/04_logging.py) | [日志 logging](../docs/learning/stages/stage4/04-logging.md) |
| 05-docker | [05_docker.py](stage4/05_docker.py) | [Docker 基础](../docs/learning/stages/stage4/05-docker.md) |
| 06-llm-api | [06_llm_api.py](stage4/06_llm_api.py) | [LLM 接口](../docs/learning/stages/stage4/06-llm-api.md) |
| 07-agent-loop | [07_agent_loop.py](stage4/07_agent_loop.py) | [Agent Loop 与工具注册](../docs/learning/stages/stage4/07-agent-loop.md) |
| 08-evaluation | [08_evaluation.py](stage4/08_evaluation.py) | [评估方法](../docs/learning/stages/stage4/08-evaluation.md) |
