# FastAPI 版 mock Agent（约 20 分钟）

你主要用 FastAPI，所以把工具调用骨架直接套成了你熟悉的接口层。不用 API Key，不用 GPU。

## 文件
- `app.py`：`GET /health`、`POST /agent` 两个接口
- `agent_tools.py`：mock 模型 + `calculator` / `make_todo` 两个工具（只用标准库）
- `test_app.py`：5 个接口测试

## 跑起来
```bash
pip install fastapi uvicorn
uvicorn app:app --reload
curl -X POST localhost:8000/agent -H 'content-type: application/json' -d '{"text": "calc 12*8+5"}'
# {"tool":"calculator","args":{"expr":"12*8+5"},"result":"101"}
```
也可以打开 `localhost:8000/docs` 直接在页面里试。

## 只看三步
1. `mock_llm()` 决定调哪个工具、传什么参数——真实模型以后就替换这一步，接口不用改。
2. `TOOLS.get(...)` 校验工具名——模型输出永远不能盲信。
3. 工具由你的代码执行，失败走兜底，不让接口崩。

## 一个小练习
自己加第三个工具，例如 `now`（返回当前时间）：在 `agent_tools.py` 里写函数、注册进 `TOOLS`、在 `mock_llm()` 里加一条路由，再补一个测试。做完你就完整走过一遍「加工具」的全流程了。

## 验证范围
以上代码只在 Muse 自己的虚拟机上写好并实测（5 个测试通过）。没有连接或操作你的电脑或服务器，也没有在你那边启动任何服务。
