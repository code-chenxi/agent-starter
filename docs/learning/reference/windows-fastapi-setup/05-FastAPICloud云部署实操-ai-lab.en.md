# FastAPI Cloud Deployment Hands-On: ai-lab

- Date recorded: 2026-12-07.
- Applicable environment: Windows, PowerShell, uv, FastAPI.
- Local project: `D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab`.
- Application name: `ai-lab`.
- Cloud address: [https://ai-lab.fastapicloud.dev](https://ai-lab.fastapicloud.dev).
- Basis for this record: Eight screenshots provided from this actual operation, covering CLI login, deployment configuration, build completion, console status, and browser access results.
- Recorded result: The CLI output the app-ready address, the console showed `Live`, and visiting the online root path in the browser returned `Hello World`.
- Attachment handling: The first five screenshots contained device login links; in the version saved to the repository, the link lines containing one-time verification codes have been masked; the remaining screenshots retain the original images.

## 1. What This Session Accomplishes

This session deploys the `ai-lab` project from the local machine to FastAPI Cloud, obtaining an HTTPS online access address.

| Command | Purpose | Use scenario this time |
| --- | --- | --- |
| `uv run fastapi dev` | Start the local development server | Visiting `127.0.0.1:8000` in the previous tutorial |
| `uv run fastapi deploy` | Initiate a FastAPI Cloud deployment | The cloud release flow in this document |

For the local running process, see: [FastAPI Official Tutorial: First Steps (ai-lab local hands-on edition)](10-FastAPI官方教程练习截图.en.md).

Official flow reference: [FastAPI Cloud — Getting Started](https://fastapicloud.com/docs/getting-started/).

## 2. Local Project and Code

This time, both `main.py` and `pyproject.toml` are located in the project root directory:

```text
ai-lab/
├── main.py
├── pyproject.toml
├── uv.lock
├── .venv/
└── .agents/
```

The code for the root path endpoint is as follows:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

## 3. Entering the Project and Initiating Deployment

In PowerShell, run:

```powershell
cd 'D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab'
uv run fastapi deploy
```

Then follow the terminal prompts to complete login and deployment configuration in order. The operation process this time is as follows.

## 4. Logging In and Selecting a Team

The terminal first prompts:

```text
You need to be logged in to deploy to FastAPI Cloud.
Do you want to log in now?
```

This time, select `Yes`, and the browser opens the device login page. After completing login, the terminal shows:

```text
Now you are logged in!
```

Then team selection appears:

```text
Select the team you want to deploy to:
Filter:
```

This time there is only one team option; just select your target team and press Enter. `Filter:` is a filter box, left empty this time.

![CLI login complete, entering the team selection screen; device login link masked](../images/05-cloud-01-登录与选择团队.png)

## 5. Confirming Creation of a New App

After selecting the team, the terminal asks:

```text
Do you want to create a new app?
```

This time is the first creation of the `ai-lab` cloud app; select `Yes` and press Enter.

![Selecting Yes to create a new cloud app](../images/05-cloud-02-确认创建应用.png)

## 6. Entering the App Name

The terminal asks:

```text
What's your app name?
```

This time, enter:

```text
ai-lab
```

Press Enter after typing to confirm.

![Entering the app name ai-lab](../images/05-cloud-03-输入应用名称.png)

## 7. Selecting the Directory Where pyproject.toml Lives

Next, the terminal asks:

```text
Directory where your app's pyproject.toml file lives (e.g. src, backend):
Leave empty if pyproject.toml is in the current directory
```

This means: specify the directory where the app's `pyproject.toml` lives; if it is in the current directory, leave it empty.

The terminal is already in `ai-lab`, which directly contains `pyproject.toml`, so here **enter nothing and press Enter directly**.

```text
当前目录：ai-lab/
配置文件：ai-lab/pyproject.toml
填写内容：留空
最终目录：.
```

`.` means the current directory. This time there is no need to enter `ai-lab` or the full path again.

![The current directory contains pyproject.toml; leave the directory option empty and press Enter](../images/05-cloud-04-选择项目目录.png)

## 8. Checking the Configuration and Starting Deployment

The terminal summarizes the deployment configuration:

```text
Deployment configuration:

Team: 本次选择的团队
App name: ai-lab
Directory: .
```

The correspondence is as follows:

| Configuration item | Meaning this time | What to check |
| --- | --- | --- |
| `Team` | The team the cloud app belongs to | It is the target team you just selected |
| `App name` | The cloud app name | `ai-lab` |
| `Directory` | The directory where the project configuration file lives | `.`, i.e. the current project root directory |

After confirming everything is correct, at:

```text
Does everything look right?
```

Select:

```text
Yes, start the deployment!
```

Press Enter to start deployment. If the configuration is wrong, you can select `No, let me start over` to go back and reconfigure.

![Checking the team, app name, and directory before deployment](../images/05-cloud-05-部署前确认.png)

This screenshot is still on the confirmation screen; the deployment result is in the next step.

## 9. Waiting for the Build and Deployment to Complete

After confirming this time, the terminal shows in sequence:

```text
App created successfully! App slug: ai-lab
Deploying app...
Build complete!
```

Finally it outputs:

```text
Ready the chicken!
Your app is ready at https://ai-lab.fastapicloud.dev
```

The terminal then returns to the `PS ...>` prompt. These are the basis on which the CLI reported that the app build and deployment completed this time.

![The CLI shows the app was created successfully, the build completed, and gives the online access address](../images/05-cloud-06-构建与部署完成.png)

## 10. Confirming the App Status in the Console

Open the [FastAPI Cloud console](https://dashboard.fastapicloud.com) and view the `Apps` list.

In this screenshot you can see:

- The app name is `ai-lab`.
- The app card status is `Live`.
- The app address is `https://ai-lab.fastapicloud.dev`.
- The deployment region shown is `us-east-1`.

![FastAPI Cloud console Apps list, ai-lab showing Live](../images/05-cloud-07-控制台Live状态.png)

These values record the status at the time of this screenshot; for the console interface afterwards, the actual display is what counts.

## 11. Verifying the Online Endpoint in the Browser

Visit: [https://ai-lab.fastapicloud.dev](https://ai-lab.fastapicloud.dev).

This browser screenshot shows the online root path returning:

```json
{
  "message": "Hello World"
}
```

![The browser accesses the online app over HTTPS, returning Hello World JSON](../images/05-cloud-08-线上JSON响应.png)

This is the online business response recorded in this screenshot, corroborating the earlier CLI completion information and the console `Live` status.

## 12. Completion Status This Time

| Stage | Screenshot record |
| --- | --- |
| Login | The CLI showed `Now you are logged in!` |
| App configuration | Selected the target team, created `ai-lab`, project directory `.` |
| Creation and build | The CLI showed `App created successfully!` and `Build complete!` |
| Deployment result | The CLI output `Your app is ready at ...` |
| Console | The app card showed `Live` |
| Online access | The HTTPS root path returned `{"message":"Hello World"}` |

This document records the completed first deployment process; all eight screenshots were provided by the user from this operation, and deployment was not re-executed during document compilation.

## 13. Related Links

- [Online address of this app](https://ai-lab.fastapicloud.dev)
- [FastAPI Cloud console](https://dashboard.fastapicloud.com)
- [FastAPI Cloud official getting-started guide](https://fastapicloud.com/docs/getting-started/)
- [FastAPI official tutorial: optional cloud deployment](https://fastapi.tiangolo.com/zh/tutorial/first-steps/#deploy-your-app-optional)
- [Local: First Steps and ai-lab Local Hands-On](10-FastAPI官方教程练习截图.en.md)
- [Local: uv Installation and Updates](01-uv安装与更新-Windows.en.md)
- [Previous: FastAPI Application Entrypoint Configuration in Detail](04-FastAPI应用入口配置-entrypoint详解.en.md)
- [Local: VS Code Python Extension and Environment Configuration](03-VSCode安装Python扩展与环境配置.en.md)
