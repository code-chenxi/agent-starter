# FastAPI CLI（清单 阶段2 36-fastapi-cli）

官方：https://fastapi.tiangolo.com/advanced/fastapi-cli/
示例：`examples/stage2/36_fastapi_cli.py`（本地模拟打印命令，未真启动服务器）

## 一句话
**`fastapi dev` 开发模式自动重载，`fastapi run` 生产模式不重载，本质是给 uvicorn 的友好封装。**

## 要点
- 安装：`pip install "fastapi[standard]"` 才有完整 CLI 与 uvicorn；**本机只有 fastapi 本体，跑 fastapi 命令会提示安装**（实测确认）。
- `fastapi dev app.py`：开发模式，文件改动自动重载，默认 127.0.0.1:8000。
- `fastapi run app.py`：生产模式，不重载，默认 0.0.0.0:8000，适合容器/服务器启动命令。
- 常用参数：`--port`、`--host`、`--workers`（run 模式多进程）。
- 等价 uvicorn 写法：`uvicorn app:app --reload` ≈ dev；理解 CLI 是封装，排障时能落回 uvicorn 参数。

## 和本项目对照
本项目 README 里写的启动方式是 uvicorn；装了 standard 后可用 `fastapi dev app.py` 代替，少记参数。示例没有真启动服务器，只打印命令对照与本机安装状态，避免占端口。

## 最小骨架
```bash
pip install "fastapi[standard]"
fastapi dev app.py        # 开发：自动重载
fastapi run app.py        # 生产：不重载
```

## 易错提醒
- dev 模式不要上生产：重载机制有开销且行为不可控。
- run 默认绑 0.0.0.0，对外暴露前确认鉴权与防火墙。

## 自测
1. dev 与 run 的核心区别？
2. 为什么本机跑 fastapi 命令提示安装？
3. dev 等价的 uvicorn 命令是什么？

<details><summary>答案</summary>

1. dev 自动重载绑本地，run 不重载绑全部网卡面向生产。
2. 只装了 fastapi 本体，没装 standard  extras 里的 CLI 依赖与 uvicorn。
3. uvicorn app:app --reload。

</details>
