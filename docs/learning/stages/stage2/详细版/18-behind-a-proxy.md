# 反向代理之后

清单：[阶段2 18-behind-a-proxy](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/behind-a-proxy/（MIT 许可）

## 本节目标

- 能用 root_path 模拟代理前缀
- 知道转发头可信边界
- 说清 Nginx 三个要点

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **root_path 声明前缀**：代理把 /api 转给应用时，FastAPI(root_path='/api') 让 url_for 与文档地址正确
- **转发头要可信才读**：X-Forwarded-For/Proto 可伪造，只在自家代理后才信，并配 trusted hosts
- **uvicorn --proxy-headers**：服务器层解析转发头，应用层拿到正确的 scheme/host
- **文档打不开先查前缀**：/docs 里的 openapi.json 地址带没带前缀是最常见故障
- **本地模拟 root_path**：TestClient(app, root_path='/api') 可在本地复现代理前缀行为

</details>

在很多情况下，你会在 FastAPI 应用前面使用像 Traefik 或 Nginx 这样的**代理**。

这些代理可以处理 HTTPS 证书等事项。

### 代理转发的请求头 { #proxy-forwarded-headers }

在你的应用前面的**代理**通常会在把请求转发给你的**服务器**之前，临时设置一些请求头，让服务器知道该请求是由代理**转发**的，并告知原始（公网）URL，包括域名、是否使用 HTTPS 等。

由 `fastapi run` 启动的**服务器**能够解析这些请求头，然后把这些信息传递给你的应用。

但出于安全考虑，由于服务器并不知道自己处在受信任的代理之后，它默认不会解析这些请求头。

> **注意：技术细节**
>
>
> 这些代理相关的请求头包括：
>
> * [X-Forwarded-For](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Forwarded-For)
> * [X-Forwarded-Proto](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Forwarded-Proto)
> * [X-Forwarded-Host](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Forwarded-Host)
>

#### 启用代理转发的请求头 { #enable-proxy-forwarded-headers }

你可以用 *CLI 选项* `--forwarded-allow-ips` 启动 FastAPI CLI，并传入应该被信任、允许读取这些转发请求头的 IP 地址列表。

如果设置为 `--forwarded-allow-ips="*"`，就会信任所有来源 IP。

如果你的**服务器**位于受信任的**代理**之后，并且只有代理会与它通信，这将使其接受该**代理**的任何 IP。

```console
$ uv run fastapi run --forwarded-allow-ips="*"
```

#### 使用 HTTPS 的重定向 { #redirects-with-https }

例如，假设你定义了一个*路径操作* `/items/`：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/items/")
def read_items():
    return ["plumbus", "portal gun"]
```

如果客户端尝试访问 `/items`，默认会被重定向到 `/items/`。

但在设置 *CLI 选项* `--forwarded-allow-ips` 之前，它可能会重定向到 `http://localhost:8000/items/`。

而你的应用可能托管在 `https://mysuperapp.com`，重定向应当是 `https://mysuperapp.com/items/`。

通过设置 `--proxy-headers`，FastAPI 现在就可以重定向到正确的位置。😎

```
https://mysuperapp.com/items/
```

> **提示：提示**
>
>
> 如果你想了解更多关于 HTTPS 的内容，查看指南：[关于 HTTPS](https://fastapi.tiangolo.com/zh/.deployment/https/)。
>

#### 代理转发请求头如何工作 { #how-proxy-forwarded-headers-work }

下面是一个可视化图示，展示了**代理**如何在客户端与**应用服务器**之间添加转发请求头：

```mermaid
sequenceDiagram
    participant Client
    participant Proxy as Proxy/Load Balancer
    participant Server as FastAPI Server

    Client->>Proxy: HTTPS RequestHost: mysuperapp.comPath: /items

    Note over Proxy: Proxy adds forwarded headers

    Proxy->>Server: HTTP RequestX-Forwarded-For: [client IP]X-Forwarded-Proto: httpsX-Forwarded-Host: mysuperapp.comPath: /items

    Note over Server: Server interprets headers(if --forwarded-allow-ips is set)

    Server->>Proxy: HTTP Responsewith correct HTTPS URLs

    Proxy->>Client: HTTPS Response
```

**代理**会拦截原始客户端请求，并在将请求传递给**应用服务器**之前，添加特殊的*转发*请求头（`X-Forwarded-*`）。

这些请求头保留了原始请求中否则会丢失的信息：

* **X-Forwarded-For**：原始客户端的 IP 地址
* **X-Forwarded-Proto**：原始协议（`https`）
* **X-Forwarded-Host**：原始主机（`mysuperapp.com`）

当 **FastAPI CLI** 配置了 `--forwarded-allow-ips` 后，它会信任并使用这些请求头，例如用于在重定向中生成正确的 URL。

### 移除路径前缀的代理 { #proxy-with-a-stripped-path-prefix }

你可能会有一个代理，为你的应用添加一个路径前缀。

在这些情况下，你可以使用 `fastapi run --root-path` 来配置服务器。

`root_path` 是 ASGI 规范（FastAPI 基于该规范，通过 Starlette 构建）提供的机制。

`root_path` 用于处理这些特定情况。

在挂载子应用时，它也会在内部使用。

“移除路径前缀的代理”在这里的意思是：你可以在代码中声明一个路径 `/app`，然后在顶层添加一层（代理），把你的 **FastAPI** 应用放在类似 `/api/v1` 的路径下。

在这种情况下，原始路径 `/app` 实际上会在 `/api/v1/app` 提供服务。

即使你的所有代码都假设只有 `/app`。

```python
from fastapi import FastAPI, Request

app = FastAPI()

@app.get("/app")
def read_main(request: Request):
    return {"message": "Hello World", "root_path": request.scope.get("root_path")}
```

代理会在将请求传递给服务器之前，实时**“移除”**这个**路径前缀**，让你的应用认为它是在 `/app` 被服务，这样你就不需要更新所有代码去包含 `/api/v1` 前缀。

到这里，一切都会像往常一样工作。

但是，当你打开集成的文档界面（前端）时，它会期望在 `/openapi.json` 获取 OpenAPI 模式，而不是在 `/api/v1/openapi.json`。

因此，（在浏览器中运行的）前端会尝试访问 `/openapi.json`，但无法获取 OpenAPI 模式。

因为我们的应用使用了路径前缀为 `/api/v1` 的代理，前端需要从 `/api/v1/openapi.json` 获取 OpenAPI 模式。

```mermaid
graph LR

browser("Browser")
proxy["Proxy on http://0.0.0.0:9999/api/v1/app"]
server["Server on http://127.0.0.1:8000/app"]

browser --> proxy
proxy --> server
```

> **提示：提示**
>
>
> IP `0.0.0.0` 通常表示程序监听该机器/服务器上的所有可用 IP。
>

文档界面还需要 OpenAPI 模式声明该 API 的 `server` 位于 `/api/v1`（代理后面）。例如：

```JSON hl_lines="4-8"
{
    "openapi": "3.1.0",
    // 这里还有更多内容
    "servers": [
        {
            "url": "/api/v1"
        }
    ],
    "paths": {
            // 这里还有更多内容
    }
}
```

在此示例中，“Proxy” 可以是 **Traefik** 之类的。而 `fastapi run` 会启动运行你的 FastAPI 应用的服务器。

#### 提供 `root_path` { #providing-the-root-path }

为此，你可以像下面这样使用命令行选项 `--root-path`：

```console
$ uv run fastapi run main.py --forwarded-allow-ips="*" --root-path /api/v1
```

> **注意：技术细节**
>
>
> ASGI 规范为这种用例定义了 `root_path`。
>
> 命令行选项 `--root-path` 会提供该 `root_path`。
>

#### 查看当前的 `root_path` { #checking-the-current-root-path }

你可以获取应用在每个请求中使用的当前 `root_path`，它是 `scope` 字典的一部分（ASGI 规范的一部分）。

这里我们把它包含在响应消息中仅用于演示。

```python
from fastapi import FastAPI, Request

app = FastAPI()

@app.get("/app")
def read_main(request: Request):
    return {"message": "Hello World", "root_path": request.scope.get("root_path")}
```

然后，如果你这样启动服务器：

```console
$ uv run fastapi run main.py --forwarded-allow-ips="*" --root-path /api/v1
```

响应类似于：

```JSON
{
    "message": "Hello World",
    "root_path": "/api/v1"
}
```

> **警告：已弃用的 `root_path` 参数**
>
>
> 在 FastAPI 0.145.0 及更早版本中，也可以在 `FastAPI()` 中配置 `root_path`。此参数现已弃用，因为其行为与服务器配置不一致。请改用 `fastapi run --root-path /api/v1`。
>

### 关于移除路径前缀的代理 { #about-proxies-with-a-stripped-path-prefix }

请记住，移除路径前缀只是配置代理的一种方式。

在很多情况下，默认是代理不会移除路径前缀。

在这种情况下（没有移除路径前缀），代理会监听类似 `https://myawesomeapp.com`，当浏览器访问 `https://myawesomeapp.com/api/v1/app` 且你的服务器监听 `http://127.0.0.1:8000` 时，代理（未移除路径前缀）会以相同路径访问服务器：`http://127.0.0.1:8000/api/v1/app`。

### 使用 Traefik 进行本地测试 { #testing-locally-with-traefik }

你可以很容易地使用 [Traefik](https://docs.traefik.io/) 在本地运行一个移除路径前缀的实验。

[下载 Traefik](https://github.com/traefik/traefik/releases)，它是一个单独的二进制文件，你可以解压压缩包并直接在终端中运行。

然后创建一个 `traefik.toml` 文件，内容如下：

```TOML hl_lines="3"
[entryPoints]
  [entryPoints.http]
    address = ":9999"

[providers]
  [providers.file]
    filename = "routes.toml"
```

这告诉 Traefik 监听端口 9999，并使用另一个文件 `routes.toml`。

> **提示：提示**
>
>
> 我们使用 9999 端口而不是标准 HTTP 端口 80，这样你就不需要用管理员（`sudo`）权限运行。
>

现在创建另一个文件 `routes.toml`：

```TOML hl_lines="5  12  20"
[http]
  [http.middlewares]

    [http.middlewares.api-stripprefix.stripPrefix]
      prefixes = ["/api/v1"]

  [http.routers]

    [http.routers.app-http]
      entryPoints = ["http"]
      service = "app"
      rule = "PathPrefix(`/api/v1`)"
      middlewares = ["api-stripprefix"]

  [http.services]

    [http.services.app]
      [http.services.app.loadBalancer]
        [[http.services.app.loadBalancer.servers]]
          url = "http://127.0.0.1:8000"
```

这个文件配置 Traefik 使用路径前缀 `/api/v1`。

随后 Traefik 会把请求转发到运行在 `http://127.0.0.1:8000` 的服务器。

现在启动 Traefik：

```console
$ ./traefik --configFile=traefik.toml

INFO[0000] Configuration loaded from file: /home/user/awesomeapi/traefik.toml
```

然后使用 `--root-path` 选项启动你的应用：

```console
$ uv run fastapi run main.py --forwarded-allow-ips="*" --root-path /api/v1
```

#### 查看响应 { #check-the-responses }

现在，如果你访问服务器端口对应的 URL：[http://127.0.0.1:8000/app](http://127.0.0.1:8000/app)，你会看到正常响应：

```JSON
{
    "message": "Hello World",
    "root_path": "/api/v1"
}
```

> **提示：提示**
>
>
> 注意，尽管你是通过 `http://127.0.0.1:8000/app` 访问，它仍显示 `root_path` 为 `/api/v1`，该值来自 `--root-path` 选项。
>

现在打开包含路径前缀、使用 Traefik 端口的 URL：[http://127.0.0.1:9999/api/v1/app](http://127.0.0.1:9999/api/v1/app)。

我们得到相同的响应：

```JSON
{
    "message": "Hello World",
    "root_path": "/api/v1"
}
```

但这次 URL 中带有代理提供的前缀路径：`/api/v1`。

当然，这里的想法是每个人都通过代理访问应用，因此带有路径前缀 `/api/v1` 的版本才是“正确”的。

而不带路径前缀的版本（`http://127.0.0.1:8000/app`）由服务器直接提供，仅供_代理_（Traefik）访问。

这说明了代理（Traefik）如何使用路径前缀，以及服务器如何使用 `--root-path` 选项提供的 `root_path`。

#### 查看文档界面 { #check-the-docs-ui }

有趣的部分来了。✨

访问应用的“官方”方式应该是通过我们定义的带有路径前缀的代理。因此，正如预期的那样，如果你尝试不带路径前缀、直接由服务器提供的文档界面，它将无法工作，因为它期望通过代理访问。

你可以在 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) 查看：

![官方示意图](../assets/18-behind-a-proxy-official-image01.png)

但如果我们在“官方”URL（代理端口为 `9999`）的 `/api/v1/docs` 访问文档界面，它就能正常工作！🎉

你可以在 [http://127.0.0.1:9999/api/v1/docs](http://127.0.0.1:9999/api/v1/docs) 查看：

![官方示意图](../assets/18-behind-a-proxy-official-image02.png)

完全符合我们的预期。✔️

这是因为 FastAPI 使用该 `root_path` 在 OpenAPI 中创建默认的 `server`，其 URL 来自 `root_path`。

### 附加的服务器 { #additional-servers }

> **警告：警告**
>
>
> 这是一个更高级的用例，可以跳过。
>

默认情况下，**FastAPI** 会在 OpenAPI 模式中使用 `root_path` 的 URL 创建一个 `server`。

但你也可以提供其他备选的 `servers`，例如你希望让“同一个”文档界面同时与预发布环境和生产环境交互。

如果你传入了自定义的 `servers` 列表，并且存在 `root_path`（因为你的 API 位于代理后面），**FastAPI** 会在列表开头插入一个使用该 `root_path` 的“server”。

例如，使用相同的 `fastapi run --root-path /api/v1` 服务器配置：

```python
from fastapi import FastAPI, Request

app = FastAPI(
    servers=[
        {"url": "https://stag.example.com", "description": "Staging environment"},
        {"url": "https://prod.example.com", "description": "Production environment"},
    ],
)

@app.get("/app")
def read_main(request: Request):
    return {"message": "Hello World", "root_path": request.scope.get("root_path")}
```

会生成如下的 OpenAPI 模式：

```JSON hl_lines="5-7"
{
    "openapi": "3.1.0",
    // 这里还有更多内容
    "servers": [
        {
            "url": "/api/v1"
        },
        {
            "url": "https://stag.example.com",
            "description": "Staging environment"
        },
        {
            "url": "https://prod.example.com",
            "description": "Production environment"
        }
    ],
    "paths": {
            // 这里还有更多内容
    }
}
```

> **提示：提示**
>
>
> 注意这个自动生成的服务器，`url` 的值为 `/api/v1`，取自 `root_path`。
>

在文档界面 [http://127.0.0.1:9999/api/v1/docs](http://127.0.0.1:9999/api/v1/docs) 中，它看起来是这样的：

![官方示意图](../assets/18-behind-a-proxy-official-image03.png)

> **提示：提示**
>
>
> 文档界面会与你所选择的服务器交互。
>

> **注意：技术细节**
>
>
> OpenAPI 规范中的 `servers` 属性是可选的。
>
> 如果你没有指定 `servers` 参数，并且 `root_path` 等于 `/`，则默认情况下，生成的 OpenAPI 模式中会完全省略 `servers` 属性，这等价于只有一个 `url` 值为 `/` 的服务器。
>

#### 从 `root_path` 禁用自动服务器 { #disable-automatic-server-from-root-path }

如果你不希望 **FastAPI** 包含一个使用 `root_path` 的自动服务器，可以使用参数 `root_path_in_servers=False`：

```python
from fastapi import FastAPI, Request

app = FastAPI(
    servers=[
        {"url": "https://stag.example.com", "description": "Staging environment"},
        {"url": "https://prod.example.com", "description": "Production environment"},
    ],
    root_path_in_servers=False,
)

@app.get("/app")
def read_main(request: Request):
    return {"message": "Hello World", "root_path": request.scope.get("root_path")}
```

这样它就不会被包含到 OpenAPI 模式中。

### 挂载子应用 { #mounting-a-sub-application }

如果你需要在使用带有 `root_path` 的代理时挂载一个子应用（参见 [子应用 - 挂载](https://fastapi.tiangolo.com/zh/sub-applications/)），你可以像预期的那样正常操作。

FastAPI 会在内部智能地使用 `root_path`，因此它可以直接正常工作。✨

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
app = FastAPI(<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">root_path</span>=&#x27;/api&#x27;)<br>
# 内部路由 /chat，对外 /api/chat，url_for 自动带 /api
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">root_path 声明前缀</b>：代理把 /api 转给应用时，FastAPI(root_path=&#x27;/api&#x27;) 让 url_for 与文档地址正确</span></div>
</div>
</div>

## 一问一答

**问**：root_path 解决什么？

<details><summary>看答案</summary>
对外前缀与内部路由的地址生成。
</details>

**问**：真实 IP 在哪？

<details><summary>看答案</summary>
X-Forwarded-For，且只信自家代理。
</details>

**问**：流式过 Nginx 要关什么？

<details><summary>看答案</summary>
proxy_buffering。
</details>

## 项目对照（agent-starter）

对照 agent-starter：将来部署到云服务器用 Nginx 把 /api/ 转到 uvicorn，就要设 root_path='/api' 并开 --proxy-headers；流式接口还要关 proxy_buffering（01节）。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

上线后应用躲在 Nginx 后面：路径前缀靠 root_path、真实 IP 与协议靠转发头，配错了文档和跳转全是错地址。

- root_path 与 proxy_pass 剥前缀方式不配套，404 或文档坏
- 无条件信 X-Forwarded-For，被伪造 IP 绕限流

## 本章自检

- [ ] 能用 root_path 模拟代理前缀
- [ ] 知道转发头可信边界
- [ ] 说清 Nginx 三个要点
- [ ] 示例 `examples/stage2/18_behind_a_proxy.py` 能独立跑通并看懂每条断言
