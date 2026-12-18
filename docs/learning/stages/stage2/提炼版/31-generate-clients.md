# 生成客户端（清单 阶段2 31-generate-clients）

官方：https://fastapi.tiangolo.com/advanced/generate-clients/
示例：`examples/stage2/31_generate_clients.py`（本地模拟生成物，未真运行生成器）

## 一句话
**OpenAPI schema 是机器可读的契约，工具能据此生成带类型的客户端 SDK，调用方不用手写请求拼装。**

## 要点
- 前提是 schema 质量：**operation_id 稳定有意义、模型字段有类型、响应模型写全**，生成物质量取决于此。
- 工具举例：openapi-python-client（生成 Python 客户端）、openapi-typescript / orval（前端 TS）；读 `/openapi.json` 生成代码。
- **本机未装生成器**，示例导出 schema 并手写等价迷你客户端演示产物形态，没有真运行生成工具。
- 生成代码不要手改：改接口后重新生成，手改会在下次生成时被覆盖。
- `generate_unique_id_function` 可自定义 operation_id 生成规则，避免重名与难看的方法名。

## 和本项目对照
本项目接口少，手写调用足够；但给前端/其他服务对接时，生成 TS 客户端能省掉手写类型与请求代码，还能随接口变更自动更新。先把 operation_id 与响应模型写规范（示例已演示），将来生成即用。

## 最小骨架（真实生成，未在本机运行）
```bash
pip install openapi-python-client
openapi-python-client generate --url http://127.0.0.1:8000/openapi.json
```

## 易错提醒
- operation_id 缺省由路径+方法拼，可能又长又重名，生成前先规范。
- schema 里没写的响应结构，生成客户端也变不出来。

## 自测
1. 生成客户端的质量取决于什么？
2. 生成代码为什么不能手改？
3. operation_id 在生成物里变成什么？

<details><summary>答案</summary>

1. OpenAPI schema 的完整度：类型、响应模型、operation_id。
2. 重新生成会覆盖手改，改动应回到接口定义或生成配置。
3. 客户端的方法名。

</details>
