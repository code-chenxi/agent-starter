# 调试：断点、日志与定位问题的方法（清单 阶段1 50-debugging）

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/debugging/ 。配套示例：`examples/stage1/50_debugging.py`，详细版见 `../详细版/50-debugging.md`。

## 一句话理解

接口不对时别靠猜。调试三件套：**看状态码与 detail、打日志、下断点**。FastAPI 的校验错误和异常信息本身就写得很清楚，先读它。
本节讲本地调试流程：uvicorn 热重载、breakpoint()、IDE 断点、TestClient 复现，以及哪些调试手段不能带上生产。

## 核心要点

- **先读错误响应**：422 的 detail 精确指出哪个字段什么问题；500 看服务端 traceback 最后一行。多数问题读完就定位了。
- **uvicorn --reload 开发**：`uvicorn app:app --reload` 改代码自动重启；生产环境绝不用 reload（性能与稳定性）。
- **breakpoint() 下断点**：代码里写 `breakpoint()`，运行到此处进 pdb：`n` 下一行、`s` 步入、`p 变量` 查看、`c` 继续、`l` 看上下文。
- **IDE 断点更顺手**：VS Code/PyCharm 配调试启动 uvicorn，图形化看变量与调用栈；openidea 里给 app 配一个 Debug 运行配置即可。
- **日志代替 print**：用 `logging` 分级输出（DEBUG/INFO/WARNING/ERROR），带时间与模块名；print 调试完容易忘删且无分级。
- **TestClient 复现最小化**：把出问题请求写成一条测试用例复现，修完它就变成回归测试（49 节），一举两得。
- **raise_server_exceptions=False**：想看 500 响应长什么样时关掉异常直抛；平时保持默认让 traceback 直接暴露。
- **文档页在线试调**：`/docs` 里直接发请求看真实响应与校验提示，排查参数形状问题最快。

## 最小例子

```python
import logging
from fastapi import FastAPI

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
app = FastAPI()

@app.post("/agent")
async def agent(payload: dict):
    logger.info("收到请求: %s", payload)
    # breakpoint()  # 取消注释：运行到此处进 pdb，p payload 查看，c 继续
    text = payload.get("text", "")
    return {"echo": text}
```

## 和 agent-starter 的关系

agent-starter 调试习惯：接口异常先看 detail 与 traceback；逻辑不对在工具执行处下断点看模型给的参数；
复现后补一条回归测试进 tests/test_app.py。模型输出不稳定类问题靠日志记录原始输出，事后回放分析。

## 自测题

1. 422 响应先看哪里？
2. breakpoint() 进 pdb 后常用命令？
3. 为什么生产不用 --reload？

<details><summary>答案</summary>

1. detail 数组，指出字段位置与错误原因。
2. n 下一行、s 步入、p 变量、c 继续。
3. 文件监听开销与自动重启风险，生产用多 worker 稳定运行。

</details>
