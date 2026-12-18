# 服务器与 Worker（清单 阶段3 07-server-workers）

官方链接：https://fastapi.tiangolo.com/deployment/server-workers/

## 一句话

**Worker 是处理请求的进程；多 Worker 用多进程绕开 GIL 用满多核**，但数量要按应用类型与机器规格算，不是越多越好。

## 要点

- **单 Worker 异步并发**：一个进程靠事件循环同时等很多 IO 请求，调 LLM/查库这类场景够用。
- **多 Worker 并行**：`uvicorn app:app --workers 4` 起 4 个进程，CPU 密集任务才能真正并行。
- **经验值**：CPU 密集 Worker≈核数；IO 密集 1~2 个起步，靠异步扛并发。
- **每个 Worker 一份内存**：模型、缓存都复制 N 份，开多了先爆内存。
- **容器/平台里常单 Worker**：扩容靠加容器实例，而不是容器内堆 Worker。

## 项目对照

- 本仓库 starter 调 LLM 是典型 IO 等待，单 Worker 异步即可，多开只增加内存占用。
- 若以后本地跑小模型推理（CPU 密集），才需要认真算 Worker 数或拆独立服务。
- 全局状态在多 Worker 下不一致（05 节演示过），开多 Worker 前先无状态化。

## 常见误解

- 以为 Worker 越多越快——**超过核数后上下文切换与内存压力反而拖慢**。
- 以为异步和多 Worker 二选一——两者解决不同问题，可以叠加。

## 自测题

1. 异步并发和多 Worker 并行各解决什么问题？
2. IO 密集与 CPU 密集的 Worker 数经验值？
3. 为什么容器里常只跑单 Worker？

<details>
<summary>折叠答案</summary>

1. 异步解决单进程内大量 IO 等待的并发；多 Worker 用多进程绕开 GIL 实现 CPU 并行。
2. IO 密集 1~2 个起步；CPU 密集约等于 CPU 核数。
3. 扩容靠加容器实例（水平扩展），容器内堆 Worker 不利于资源调度与隔离。

</details>

## 示例

运行 `examples/stage3/07_server_workers.py`：本地用多进程模拟 Worker 分发并对比单/多进程处理 CPU 任务的耗时。
