# 子应用挂载

清单：[阶段2 17-sub-applications](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/sub-applications/（MIT 许可）

## 本节目标

- 能 mount 子应用并访问其文档
- 分清 Router 与 mount
- 知道中间件不共享

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **mount 前缀隔离**：子应用路由自动带前缀，内部路径不用写前缀
- **文档各一份**：主应用 /docs 只含自己的路由，子应用有自己的 /子路径/docs
- **适合拼装老服务**：把旧 Flask/WSGI 或独立模块挂进来渐进迁移
- **中间件不共享**：子应用有自己的中间件栈，主应用的不会自动罩住它
- **依赖与状态隔离**：app.state 各一份，共享资源要显式传递
- **与 APIRouter 区别**：同项目拆模块用 Router；独立应用拼装才用 mount

</details>

如果需要两个独立的 FastAPI 应用，拥有各自独立的 OpenAPI 与文档 UI，则需设置一个主应用，并**挂载**一个（或多个）子应用。

### 挂载 **FastAPI** 应用 { #mounting-a-fastapi-application }

**挂载**是指在特定路径中添加完全**独立**的应用，然后在该路径下使用*路径操作*声明的子应用处理所有事务。

#### 顶层应用 { #top-level-application }

首先，创建主（顶层）**FastAPI** 应用及其*路径操作*：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/app")
def read_main():
    return {"message": "Hello World from main app"}

subapi = FastAPI()

@subapi.get("/sub")
def read_sub():
    return {"message": "Hello World from sub API"}

app.mount("/subapi", subapi)
```

#### 子应用 { #sub-application }

接下来，创建子应用及其*路径操作*。

子应用只是另一个标准 FastAPI 应用，但这个应用是被**挂载**的应用：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/app")
def read_main():
    return {"message": "Hello World from main app"}

subapi = FastAPI()

@subapi.get("/sub")
def read_sub():
    return {"message": "Hello World from sub API"}

app.mount("/subapi", subapi)
```

#### 挂载子应用 { #mount-the-sub-application }

在顶层应用 `app` 中，挂载子应用 `subapi`。

本例的子应用挂载在 `/subapi` 路径下：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/app")
def read_main():
    return {"message": "Hello World from main app"}

subapi = FastAPI()

@subapi.get("/sub")
def read_sub():
    return {"message": "Hello World from sub API"}

app.mount("/subapi", subapi)
```

#### 查看自动 API 文档 { #check-the-automatic-api-docs }

现在，运行 `fastapi` 命令：

```console
$ uv run fastapi dev

INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

然后在 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) 打开文档。

下图显示的是主应用 API 文档，只包括其自有的*路径操作*。

![官方示意图](../assets/17-sub-applications-official-image01.png)

然后查看子应用文档 [http://127.0.0.1:8000/subapi/docs](http://127.0.0.1:8000/subapi/docs)。

下图显示的是子应用的 API 文档，也是只包括其自有的*路径操作*，所有这些路径操作都在 `/subapi` 子路径前缀下。

![官方示意图](../assets/17-sub-applications-official-image02.png)

两个用户界面都可以正常运行，因为浏览器能够与每个指定的应用或子应用会话。

#### 技术细节：`root_path` { #technical-details-root-path }

以上述方式挂载子应用时，FastAPI 使用 ASGI 规范中的 `root_path` 机制处理挂载子应用路径之间的通信。

这样，子应用就可以为自动文档使用路径前缀。

并且子应用还可以再挂载子应用，一切都会正常运行，FastAPI 可以自动处理所有 `root_path`。

关于 `root_path` 及如何显式使用 `root_path` 的内容，详见[使用代理](https://fastapi.tiangolo.com/zh/behind-a-proxy/)一章。

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
sub = FastAPI()<br>
@sub.get(&#x27;/ping&#x27;)<br>
def ping(): return {&#x27;sub&#x27;: True}<br>
<br>
app.<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">mount</span>(&#x27;/api/v1&#x27;, sub)
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">mount 前缀隔离</b>：子应用路由自动带前缀，内部路径不用写前缀</span></div>
</div>
</div>

## 一问一答

**问**：子应用文档在哪？

<details><summary>看答案</summary>
挂载前缀下的 /docs。
</details>

**问**：同项目拆模块用什么？

<details><summary>看答案</summary>
APIRouter。
</details>

**问**：主应用中间件罩子应用吗？

<details><summary>看答案</summary>
不，各自独立。
</details>

## 项目对照（agent-starter）

对照 agent-starter：将来车联网模拟服务与 Agent 服务同进程演示时，可把模拟服务 mount 到 /vehicle；日常拆模块仍用 APIRouter，别滥用子应用。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

app.mount 把另一个 FastAPI（或任意 ASGI）应用挂到路径前缀下：多服务拼一个进程，文档与路由各自独立。

- 同项目拆模块误用 mount，文档碎成多份
- 以为主应用中间件罩住子应用

## 本章自检

- [ ] 能 mount 子应用并访问其文档
- [ ] 分清 Router 与 mount
- [ ] 知道中间件不共享
- [ ] 示例 `examples/stage2/17_sub_applications.py` 能独立跑通并看懂每条断言
