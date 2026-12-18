# 第 1 周：修复 starter，建立 pytest 基础

周期：2026-12-15（周二）至 2026-12-21（周一），预算投入 3–4 小时。
原则：先写失败测试，再逐个修复；一次修一个，修完跑全部测试。

**状态：已完成（2026-12-16），实际投入约 2 小时，6 项验收全部通过。**

## 起点问题（2026-12-15 复现确认）

- `calc 1/0` → HTTP 200，失败被包装成成功响应
- 纯空白 `"   "` → HTTP 200，未被拦截
- `calc True+1` → `2`，bool 被当数字
- `calc 1e999` → `inf`，非有限值未拦截
- 另发现：`calc 1e308*10` 溢出返回 `inf`；未知工具返回 200；模型输出缺字段直接 500

## 任务清单

### 第一次：把测试搬进 pytest，先写失败用例
- [x] 建 `tests/` 目录，把顶层断言改写成 `test_*` 函数，删除根目录旧 `test_app.py`
- [x] 新增失败用例：纯空白输入应返回 422
- [x] 新增失败用例：`calc True+1` 应报错而不是返回 2
- [x] 新增失败用例：`calc 1e999` 应报错而不是返回 inf，另补溢出结果用例
- [x] 新增失败用例：工具执行失败返回 422 + `detail`，不伪装成功
- [x] 全量运行确认新用例先红、旧用例通过（IDE 全量 pytest 配置一键运行）

### 第二次：逐个修复
- [x] 空白校验：`field_validator` 去空白后为空拒绝，并规范化文本
- [x] 数值边界：calculator 先拒绝 bool，常量与运算结果都过 `math.isfinite` 检查
- [x] 工具失败：抛 `HTTPException(422, detail="工具执行失败: ...")`
- [x] 模型输出校验：新增 `ToolCall` 模型，`model_validate` 校验后使用；未知工具返回 422
- [x] 每修一个跑一次全部测试，先红后绿

### 第三次：收尾
- [x] 未知工具、模型输出缺字段、缺参数、参数类型错误四个 monkeypatch 用例补齐
- [x] 更新 README：环境安装、启动命令、测试命令、本周改动
- [x] GitHub 仓库 `code-chenxi/agent-starter` 已建，提交按英文多行规范并绑定进度事件
- [x] FastAPI 原理回补四节 + pytest / Python 坑笔记入仓（`docs/learning/`），含 Windows 环境前置资料 10 篇

## 本周验收

- [x] W01-T01（[Issue #1](https://github.com/code-chenxi/agent-starter/issues/1)）pytest 自动发现测试
- [x] W01-T02（[Issue #2](https://github.com/code-chenxi/agent-starter/issues/2)）全部测试通过（13 passed）
- [x] W01-T03（[Issue #3](https://github.com/code-chenxi/agent-starter/issues/3)）工具失败不再伪装成成功（422 + detail）
- [x] W01-T04（[Issue #4](https://github.com/code-chenxi/agent-starter/issues/4)）非法输入得到明确错误（空白、bool、非有限值、溢出、坏参数）
- [x] W01-T05（[Issue #5](https://github.com/code-chenxi/agent-starter/issues/5)）`/health` 与 `/agent` 原有正常行为不变
- [x] W01-T06（[Issue #6](https://github.com/code-chenxi/agent-starter/issues/6)）第 2 周模型选型已定并完成最小验证

## 第 2 周模型选型（已定）

哆啦小站 OpenAI 兼容接口，`base_url = https://open.cdn01.cn/v1`，模型 `deepseek-v4.1-flash-1214`。Tool Calling 与流式输出已实测通过。Key 只放本地 `.env`，不进 Git；保留 mock 模式，没 Key 时测试仍全绿。详见 `docs/learning/weeks/week1/week1-fastapi.md`。

## 复盘

- 做成了什么：测试迁移到 pytest（13 条全绿）；请求、模型输出、工具参数三层校验；错误统一 422；README 更新；原理回补入仓
- 卡在哪：一开始没学过 FastAPI，看不懂代码为什么这么写。先做完任务再回头补原理，这个顺序验证可行
- 下周调整：接真实模型；新概念继续先讲原理再动手，不只给抄写步骤
