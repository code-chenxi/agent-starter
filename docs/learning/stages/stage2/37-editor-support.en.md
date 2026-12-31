# Editor Support

Learning index: [Advanced User Guide 37-editor-support](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/editor-support/ (MIT License)

## Objectives for This Section

- Know that the official FastAPI extension works with VS Code and Cursor
- Be able to use the path operation explorer and route search to jump to definitions
- Know that the extension can auto-discover apps, and configure entryPoint when it cannot
- Know that the extension supports deploying to FastAPI Cloud and live log streaming

The official [FastAPI extension](https://marketplace.visualstudio.com/items?itemName=FastAPILabs.fastapi-vscode) brings enhancements to your FastAPI development workflow, including *path operation* discovery and navigation, deployment to FastAPI Cloud, and live log streaming.

For more details about the extension, see the README in its [GitHub repository](https://github.com/fastapi/fastapi-vscode).

## Setup and Installation { #setup-and-installation }

The **FastAPI extension** works with both [VS Code](https://code.visualstudio.com/) and [Cursor](https://www.cursor.com/). You can search for "FastAPI" directly in each editor's extension panel and install the extension published by **FastAPI Labs**. The extension also works in browser-based editors such as [vscode.dev](https://vscode.dev) and [github.dev](https://github.dev).

### Application Discovery { #application-discovery }

By default, the extension automatically discovers FastAPI apps in the workspace by scanning for files that instantiate `FastAPI()`. If your project structure cannot be auto-detected, you can specify the entrypoint via `[tool.fastapi]` in `pyproject.toml` or the VS Code setting `fastapi.entryPoint`, using module notation (e.g. `myapp.main:app`).

## Features { #features }

- **Path Operation Explorer** - A sidebar tree view showing all <dfn title="route, endpoint">*path operations*</dfn> in the app. Click to jump to the definition of any route or router.
- **Route Search** - Use <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>E</kbd> (<kbd>Cmd</kbd> + <kbd>Shift</kbd> + <kbd>E</kbd> on macOS) to search by path, method, or name.
- **CodeLens Navigation** - Clickable links above test client calls (e.g. `client.get('/items')`) that jump to the matching *path operation*, for quickly going back and forth between tests and implementation.
- **Deploy to FastAPI Cloud** - Deploy your app to [FastAPI Cloud](https://fastapicloud.com/) with one click.
- **App Log Streaming** - Stream logs in real time from apps deployed on FastAPI Cloud, with level filtering and text search.

If you want to get familiar with the extension features first, open the command palette (<kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>P</kbd>, <kbd>Cmd</kbd> + <kbd>Shift</kbd> + <kbd>P</kbd> on macOS), select "Welcome: Open walkthrough...", then select the "Get started with FastAPI" walkthrough.

## AI Coding Agents { #ai-coding-agents }

See [Developing with AI](https://fastapi.tiangolo.com/ai-development/) to learn how to install and use the official FastAPI skill.
