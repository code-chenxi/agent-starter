# 调试：断点、日志与定位问题的方法

清单：[阶段1 50-debugging](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/debugging/

## 本节目标

- 能按状态码分诊问题在哪一环
- 会用 breakpoint/IDE 断点调试
- 会写分级结构化日志定位线上问题

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **先读错误响应**：422 的 detail 精确指出哪个字段什么问题；500 看服务端 traceback 最后一行。多数问题读完就定位了。
- **uvicorn --reload 开发**：`uvicorn app:app --reload` 改代码自动重启；生产环境绝不用 reload（性能与稳定性）。
- **breakpoint() 下断点**：代码里写 `breakpoint()`，运行到此处进 pdb：`n` 下一行、`s` 步入、`p 变量` 查看、`c` 继续、`l` 看上下文。
- **IDE 断点更顺手**：VS Code/PyCharm 配调试启动 uvicorn，图形化看变量与调用栈；openidea 里给 app 配一个 Debug 运行配置即可。
- **日志代替 print**：用 `logging` 分级输出（DEBUG/INFO/WARNING/ERROR），带时间与模块名；print 调试完容易忘删且无分级。
- **TestClient 复现最小化**：把出问题请求写成一条测试用例复现，修完它就变成回归测试（49 节），一举两得。
- **raise_server_exceptions=False**：想看 500 响应长什么样时关掉异常直抛；平时保持默认让 traceback 直接暴露。
- **文档页在线试调**：`/docs` 里直接发请求看真实响应与校验提示，排查参数形状问题最快。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

你可以在编辑器中连接调试器，例如使用 Visual Studio Code 或 PyCharm。

### 调用 `uvicorn` { #call-uvicorn }

在你的 FastAPI 应用中直接导入 `uvicorn` 并运行：

```python
import uvicorn
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    a = "a"
    b = "b" + a
    return {"hello world": b}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

#### 关于 `__name__ == "__main__"` { #about-name-main }

`__name__ == "__main__"` 的主要目的是使用以下代码调用文件时执行一些代码：

```console
$ uv run python myapp.py
```

而当其它文件导入它时并不会被调用，像这样：

```Python
from myapp import app
```

##### 更多细节 { #more-details }

假设你的文件命名为 `myapp.py`。

如果你这样运行：

```console
$ uv run python myapp.py
```

那么文件中由 Python 自动创建的内部变量 `__name__`，会将字符串 `"__main__"` 作为值。

所以，这一段：

```Python
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

会运行。

---

如果你是导入这个模块（文件）就不会这样。

因此，如果你的另一个文件 `importer.py` 像这样：

```Python
from myapp import app

# 其他一些代码
```

在这种情况下，`myapp.py` 内部自动创建的变量 `__name__` 不会有值 `"__main__"`。

所以，这一行：

```Python
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

不会被执行。

> **注意：注意**
>
>
> 更多信息请检查 [Python 官方文档](https://docs.python.org/3/library/__main__.html).
>

### 使用你的调试器运行代码 { #run-your-code-with-your-debugger }

由于是从代码直接运行的 Uvicorn 服务器，所以你可以从调试器直接调用 Python 程序（你的 FastAPI 应用）。

---

例如，你可以在 Visual Studio Code 中：

* 进入到「调试」面板。
* 「添加配置...」。
* 选中「Python」
* 使用选项 "`Python: Current File (Integrated Terminal)`" 运行调试器。

然后它会使用你的 **FastAPI** 代码开启服务器，停在断点处，等等。

看起来可能是这样：

![官方示意图](../assets/50-debugging-official-image01.png)

---

如果使用 PyCharm，你可以：

* 打开「运行」菜单。
* 选中「调试...」。
* 然后出现一个上下文菜单。
* 选择要调试的文件（本例中的 `main.py`）。

然后它会使用你的 **FastAPI** 代码开启服务器，停在断点处，等等。

看起来可能是这样：

![官方示意图](../assets/50-debugging-official-image02.png)

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
import logging<br>
logger = logging.getLogger(__name__)<br>
<br>
@app.post(&quot;/agent&quot;)<br>
def agent(req: AgentRequest):<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">logger.info(&quot;agent 调用开始 text=%s&quot;, req.text)</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">breakpoint()</span>  # 断在这里看变量<br>
&nbsp;&nbsp;&nbsp;&nbsp;return run(req)
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">结构化日志</b>：官方：日志带上下文，线上不用断点靠它定位</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">breakpoint()</b>：代码里埋断点，IDE 里也能打，停下看变量和调用栈</span></div>
</div>
</div>

## 增补：一问一答

**问**：500 先看什么？

<details><summary>看答案</summary>
服务端 traceback 最后一行与自己代码的帧。
</details>

**问**：复现 bug 的最佳载体？

<details><summary>看答案</summary>
一条 TestClient 测试用例，修完作回归。
</details>

**问**：日志里绝不能打什么？

<details><summary>看答案</summary>
密码、token、API Key 等凭据。
</details>

## 增补：项目对照（agent-starter）

agent-starter 调试落地方案：openidea 里配两个运行配置——uvicorn --reload 日常开发、Debug 模式断点调试；
logging 统一格式（时间+级别+模块），/agent 记录工具名与耗时不记录敏感原文；每个 bug 修复附带回归用例。接真实模型后，模型原始输出在 DEBUG 级别记录，排查结构化输出解析失败时打开。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**先按状态码分诊（404 匹配/422 校验/500 函数），再断点或日志定位**。最小复现转成测试防回归。

## 本章自检

- [ ] 能按状态码分诊问题在哪一环
- [ ] 会用 breakpoint/IDE 断点调试
- [ ] 会写分级结构化日志定位线上问题
