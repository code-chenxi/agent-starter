# FastAPI CLI（清单 阶段2 36-fastapi-cli）

官方：https://fastapi.tiangolo.com/advanced/fastapi-cli/
示例：`examples/stage2/36_fastapi_cli.py`（本地模拟，未真启动服务器）

## 1. 它是什么
FastAPI CLI 是官方提供的命令行工具，封装 uvicorn 的常用启动方式：不用记 `uvicorn app:app --reload --host ...` 一串参数，一条 `fastapi dev` 就起开发服务器。它随 `fastapi[standard]` 安装，standard extras 含 uvicorn、CLI 依赖等「开箱即用」套装。本机学习环境只装了 fastapi 本体，直接跑 `fastapi` 命令会提示安装 standard（实测确认），示例因此只打印命令对照、不真启动，避免占端口也避免假装跑通。

## 2. dev 与 run
- `fastapi dev app.py`：开发模式。文件改动自动重载，默认监听 127.0.0.1:8000，启动时打印文档地址等友好信息。适合本地开发。
- `fastapi run app.py`：生产模式。不重载，默认监听 0.0.0.0:8000，适合作为容器/服务器的启动命令。
区别本质是预设参数不同：重载开关、监听地址。生产用 dev 的后果：重载监听有开销、文件变动可能触发意外重启、行为不可控。开发用 run 的后果：改代码要手动重启，效率低。别混用。

## 3. 常用参数
- `--port 8080`：换端口，本地多服务并行时常用。
- `--host 127.0.0.1`：限制监听地址；run 默认 0.0.0.0 对外暴露，部署前确认鉴权与防火墙。
- `--workers N`：run 模式多进程，吞吐与 CPU 核数相关；注意每 worker 一份 lifespan 资源（21 节），连接池总量要乘 worker 数。
- 入口文件参数可省略时 CLI 会自动探测常见文件名（main.py/app.py），项目结构非常规时显式写清。

## 4. 与 uvicorn 的关系
CLI 底层就是 uvicorn：dev ≈ `uvicorn app:app --reload`，run ≈ `uvicorn app:app --host 0.0.0.0`。理解这层关系的好处：CLI 参数不够用时能落回 uvicorn 的完整参数（日志级别、超时、代理头信任等）；看部署文档时两种写法都能读。团队内统一一种启动方式写进 README，避免新人两种都试。

## 5. 入口约定
CLI 需要找到 FastAPI 应用实例：默认在文件里找名为 app 的变量。变量改名或工厂函数模式时，按 CLI 文档指定入口。项目结构变大后（阶段1 42 大型应用拆分），入口文件保持薄：只组装 app，不写业务，启动命令长期稳定。

## 6. 联系本项目
当前启动方式是 uvicorn app:app --reload。装 standard 后可换 fastapi dev app.py，效果等价、命令更短。生产/容器里用 fastapi run 或 uvicorn 均可，关键是参数明确：监听地址、端口、workers、日志。示例打印了命令对照表与本机 uvicorn 未装的事实，没有真起服务。

## 7. 环境与依赖管理
standard extras 适合应用项目；库项目或精简镜像可只装本体+uvicorn。依赖写进 pyproject 并锁定版本，CLI 行为随版本变化时可控升级。虚拟环境里装，命令才找得到；找不到 fastapi 命令先查 venv 是否激活、extras 是否装全。

## 8. 排障顺序
命令找不到 → venv/extras；提示安装 standard → 补装 extras；端口占用 → 换 --port 或查占用进程；改代码不重载 → 确认用的是 dev 且文件在监听范围内；生产起不来 → 看 run 的 host/port 与权限。

## 9. 与部署章节的衔接
阶段3 部署会讲 workers、容器、HTTPS 等。CLI 的 run 是部署启动命令的候选之一，参数选择要与部署形态一起定，不要本地 dev 参数直接搬上生产。

## 10. 记忆句
dev 给开发、run 给生产，底层都是 uvicorn；装 standard 才有完整 CLI。

## 11. 启动命令写进项目文档
README 里固定一条开发启动命令、一条生产启动命令，含端口与环境变量说明。新人照抄能跑，部署照抄能起。命令变更时同步改文档与容器启动配置，三处一致。示例的命令对照表就是文档素材，标注了每条的用途与本机未真启动的事实。

## 12. 日志与信号
生产模式下日志走标准输出，由容器/进程管理器收集，不要写文件自管轮转。进程要正确响应 SIGTERM 做优雅关闭（lifespan 关闭段，21 节），容器宽限期给够。启动命令里不要套 shell 包装导致信号传不到 Python 进程。

## 13. 参数对照速查
- 开发：fastapi dev app.py --port 8000（重载、本地）。
- 生产：fastapi run app.py --port 8000 --workers 2（不重载、多进程）。
- 等价 uvicorn 开发：uvicorn app:app --reload --port 8000。
- 等价 uvicorn 生产：uvicorn app:app --host 0.0.0.0 --port 8000 --workers 2。
四条对照写进 README，团队成员按场景抄，不再现场拼参数。

## 14. 版本与升级
CLI 随 fastapi[standard] 版本演进，参数可能增减。升级依赖后跑一遍启动冒烟：dev 能起、run 能起、/health 正常。把冒烟做成脚本或 CI 步骤，别等部署时才发现启动命令失效。

## 15. 容器启动形态
```dockerfile
CMD ["fastapi", "run", "app.py", "--port", "8000"]
```
用 exec 形式（JSON 数组）让 Python 进程直接收信号，优雅关闭才能触发 lifespan 关闭段。不要用 shell 形式套一层 sh，信号被 shell 吞掉，容器停机变成强杀。端口与 workers 按部署平台约定注入，不写死在镜像里多份。

## 16. 健康检查配合
容器/编排的健康检查打 /health，启动期 lifespan 未完成前应返回未就绪（24 节 readiness）。CLI 只负责把进程拉起来，就绪语义靠应用自己表达，两者别混。

## 17. 本机实测记录
学习环境跑 fastapi 命令得到提示：需安装 fastapi[standard]；uvicorn 亦未装。示例据此只打印对照不真启动。正式开发环境装 standard 后，dev/run 均可直接用。

## 18. 结论
命令记 dev/run 两个，参数记 host/port/workers 三个，其余查官方文档。

## 19. 启动失败速查表
- command not found：venv 未激活或 extras 未装。
- 提示安装 standard：补装 fastapi[standard]。
- address already in use：端口被占，换 --port。
- 找不到 app：入口文件/变量名不对，显式指定。
- 改代码不重载：用的不是 dev，或文件不在监听范围。

## 20. 收尾
CLI 是入口工具，学完这节应能独立起开发/生产两种模式并排障，不再把启动命令当玄学。

## 常见坑
- 只装本体就跑 CLI，提示安装还以为是 bug。
- 生产用 dev 模式。
- run 默认绑 0.0.0.0 未评估暴露面。
- 多 workers 时忘了 lifespan 资源按进程复制。

## 本章自检
- [ ] 能区分 dev/run 并写等价 uvicorn 命令
- [ ] 知道 standard extras 与本机现状
- [ ] 能按场景选 host/port/workers
