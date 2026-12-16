# FastAPI Cloud 云部署实操：ai-lab

- 记录日期：2026-12-07。
- 适用环境：Windows、PowerShell、uv、FastAPI。
- 本地项目：`D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab`。
- 应用名称：`ai-lab`。
- 云端地址：[https://ai-lab.fastapicloud.dev](https://ai-lab.fastapicloud.dev)。
- 记录依据：本次实际操作提供的八张截图，覆盖 CLI 登录、部署配置、构建完成、控制台状态和浏览器访问结果。
- 记录结果：CLI 输出应用就绪地址，控制台显示 `Live`，浏览器访问线上根路径返回 `Hello World`。
- 附件处理：前五张截图包含设备登录链接，保存到仓库的版本已遮盖含一次性验证码的链接行；其余截图保留原图。

## 一、本次要完成什么

本次将 `ai-lab` 项目从本机部署到 FastAPI Cloud，获得一个 HTTPS 在线访问地址。

| 命令 | 用途 | 本次使用场景 |
| --- | --- | --- |
| `uv run fastapi dev` | 启动本机开发服务器 | 前一篇教程中访问 `127.0.0.1:8000` |
| `uv run fastapi deploy` | 发起 FastAPI Cloud 部署 | 本文的云端发布流程 |

本地运行过程见：[FastAPI 官方教程：第一步（ai-lab 本机实操版）](../01-guides/02-FastAPI官方教程-第一步-ai-lab实操版.md)。

官方流程参考：[FastAPI Cloud — Getting Started](https://fastapicloud.com/docs/getting-started/)。

## 二、本地项目和代码

本次 `main.py` 和 `pyproject.toml` 都位于项目根目录：

```text
ai-lab/
├── main.py
├── pyproject.toml
├── uv.lock
├── .venv/
└── .agents/
```

根路径接口的代码如下：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

## 三、进入项目并发起部署

在 PowerShell 中执行：

```powershell
cd 'D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab'
uv run fastapi deploy
```

随后按终端提示依次完成登录和部署配置。本次操作过程如下。

## 四、登录并选择团队

终端先提示：

```text
You need to be logged in to deploy to FastAPI Cloud.
Do you want to log in now?
```

本次选择 `Yes`，浏览器打开设备登录页面。完成登录后，终端显示：

```text
Now you are logged in!
```

随后出现团队选择：

```text
Select the team you want to deploy to:
Filter:
```

本次只有一个团队选项，选择自己的目标团队并按回车即可。`Filter:` 是筛选框，本次留空。

![CLI 登录完成，进入团队选择界面；设备登录链接已遮盖](../images/05-cloud-01-登录与选择团队.png)

## 五、确认创建新应用

选择团队后，终端询问：

```text
Do you want to create a new app?
```

本次是首次创建 `ai-lab` 云应用，选择 `Yes` 并按回车。

![选择 Yes，创建新的云应用](../images/05-cloud-02-确认创建应用.png)

## 六、填写应用名称

终端询问：

```text
What's your app name?
```

本次填写：

```text
ai-lab
```

输入后按回车确认。

![填写应用名称 ai-lab](../images/05-cloud-03-输入应用名称.png)

## 七、选择 pyproject.toml 所在目录

接下来终端询问：

```text
Directory where your app's pyproject.toml file lives (e.g. src, backend):
Leave empty if pyproject.toml is in the current directory
```

意思是：指定应用的 `pyproject.toml` 所在目录；如果就在当前目录，留空即可。

当前终端已经位于 `ai-lab`，其中直接包含 `pyproject.toml`，所以这里**不输入内容，直接按回车**。

```text
当前目录：ai-lab/
配置文件：ai-lab/pyproject.toml
填写内容：留空
最终目录：.
```

`.` 表示当前目录。本次无需再填写 `ai-lab` 或完整路径。

![当前目录包含 pyproject.toml，目录选项留空并按回车](../images/05-cloud-04-选择项目目录.png)

## 八、核对配置并开始部署

终端汇总部署配置：

```text
Deployment configuration:

Team: 本次选择的团队
App name: ai-lab
Directory: .
```

对应关系如下：

| 配置项 | 本次含义 | 核对内容 |
| --- | --- | --- |
| `Team` | 云应用所属团队 | 是自己刚才选择的目标团队 |
| `App name` | 云应用名称 | `ai-lab` |
| `Directory` | 项目配置文件所在目录 | `.`，即当前项目根目录 |

确认无误后，在：

```text
Does everything look right?
```

选择：

```text
Yes, start the deployment!
```

按回车开始部署。如果配置不对，可选择 `No, let me start over` 返回重新配置。

![部署前核对团队、应用名称和目录](../images/05-cloud-05-部署前确认.png)

这张截图仍停留在确认界面；部署结果见下一步。

## 九、等待构建和部署完成

本次确认后，终端依次出现：

```text
App created successfully! App slug: ai-lab
Deploying app...
Build complete!
```

最后输出：

```text
Ready the chicken!
Your app is ready at https://ai-lab.fastapicloud.dev
```

终端随后回到 `PS ...>` 提示符。这些是本次 CLI 报告应用构建和部署完成的依据。

![CLI 显示应用创建成功、构建完成，并给出在线访问地址](../images/05-cloud-06-构建与部署完成.png)

## 十、在控制台确认应用状态

打开 [FastAPI Cloud 控制台](https://dashboard.fastapicloud.com)，查看 `Apps` 列表。

本次截图中可以看到：

- 应用名称为 `ai-lab`。
- 应用卡片状态为 `Live`。
- 应用地址为 `https://ai-lab.fastapicloud.dev`。
- 显示的部署区域为 `us-east-1`。

![FastAPI Cloud 控制台 Apps 列表，ai-lab 显示 Live](../images/05-cloud-07-控制台Live状态.png)

这些值记录的是本次截图时的状态；后续控制台界面以实际显示为准。

## 十一、在浏览器验证线上接口

访问：[https://ai-lab.fastapicloud.dev](https://ai-lab.fastapicloud.dev)。

本次浏览器截图显示线上根路径返回：

```json
{
  "message": "Hello World"
}
```

![浏览器通过 HTTPS 访问线上应用，返回 Hello World JSON](../images/05-cloud-08-线上JSON响应.png)

这是本次截图记录的线上业务响应，与前面的 CLI 完成信息、控制台 `Live` 状态相互印证。

## 十二、本次完成情况

| 阶段 | 截图记录 |
| --- | --- |
| 登录 | CLI 显示 `Now you are logged in!` |
| 应用配置 | 选择目标团队，创建 `ai-lab`，项目目录为 `.` |
| 创建与构建 | CLI 显示 `App created successfully!` 和 `Build complete!` |
| 部署结果 | CLI 输出 `Your app is ready at ...` |
| 控制台 | 应用卡片显示 `Live` |
| 线上访问 | HTTPS 根路径返回 `{"message":"Hello World"}` |

本文记录已完成的首次部署过程；八张截图均为用户本次操作提供，文档整理过程没有重新执行部署。

## 十三、相关链接

- [本次应用在线地址](https://ai-lab.fastapicloud.dev)
- [FastAPI Cloud 控制台](https://dashboard.fastapicloud.com)
- [FastAPI Cloud 官方入门指南](https://fastapicloud.com/docs/getting-started/)
- [FastAPI 官方教程：可选云部署](https://fastapi.tiangolo.com/zh/tutorial/first-steps/#deploy-your-app-optional)
- [本地：第一步与 ai-lab 本机实操](../01-guides/02-FastAPI官方教程-第一步-ai-lab实操版.md)
- [本地：uv 安装与更新](01-uv安装与更新-Windows-20261207.md)
- [上一篇：FastAPI 应用入口配置详解](04-FastAPI入口配置-entrypoint详解-20261207.md)
- [本地：VS Code Python 扩展与环境配置](03-VSCode安装Python扩展与环境配置-20261207.md)
