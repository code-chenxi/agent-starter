# uv 安装

官方链接：https://docs.astral.sh/uv/getting-started/installation/

uv 是 Python 包与项目管理工具，FastAPI 官方教程用它管理项目和依赖。Windows 下用官方安装脚本或 WinGet 装，二选一。

## 使用官方安装脚本

打开 PowerShell，执行：

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

`irm` 下载安装脚本，`iex` 执行它。改执行策略是为了允许运行来自互联网的脚本。

装指定版本，把版本号加进地址：

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/0.14.0/install.ps1 | iex"
```

不放心可以先看脚本内容再装：

```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | more"
```

## 使用 WinGet

电脑能用 `winget` 的话，也可以这样装：

```powershell
winget install --id=astral-sh.uv -e
```

## 验证安装

装完关掉当前 PowerShell 窗口，重新打开一个，执行：

```powershell
uv --version
```

能输出 `uv x.x.x` 形式的版本号，说明终端已能找到并运行 uv。没输出先重开终端，还不行检查 PATH。

## 更新 uv

更新方式跟安装方式对应。

官方脚本装的，自己更新：

```powershell
uv self update
```

更新会重跑安装器，可能改 shell 配置文件。不想让它改 PATH，设环境变量 `UV_NO_MODIFY_PATH=1`。

WinGet 装的，用 WinGet 更新：

```powershell
winget upgrade --id=astral-sh.uv -e
```

包管理器装的 uv 不能自更新，只能用对应包管理器升级。

## Shell 补全

给 PowerShell 加 uv 命令补全（Tab 补全子命令和参数），执行：

```powershell
if (!(Test-Path -Path $PROFILE)) {
    New-Item -ItemType File -Path $PROFILE -Force
}
Add-Content -Path $PROFILE -Value '(& uv generate-shell-completion powershell) | Out-String | Invoke-Expression'
```

`uvx` 同理：

```powershell
if (!(Test-Path -Path $PROFILE)) {
    New-Item -ItemType File -Path $PROFILE -Force
}
Add-Content -Path $PROFILE -Value '(& uvx --generate-shell-completion powershell) | Out-String | Invoke-Expression'
```

加完重启 PowerShell 生效。

Bash / Zsh / fish / Elvish 的补全命令见[官方安装页](https://docs.astral.sh/uv/getting-started/installation/#shell-autocompletion)。

## 卸载

先清数据（可选）：

```powershell
uv cache clean
```

再删二进制：

```powershell
rm $HOME\.local\bin\uv.exe
rm $HOME\.local\bin\uvx.exe
rm $HOME\.local\bin\uvw.exe
```
