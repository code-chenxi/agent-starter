# uv 安装与更新（Windows / PowerShell）

- 整理日期：2026-12-07
- 适用环境：Windows、PowerShell
- 内容：安装 uv、验证安装结果、更新 uv。
- 官方依据：[uv 安装文档](https://docs.astral.sh/uv/getting-started/installation/)

## 一、选择安装方式

Windows 下可以使用官方安装脚本或 WinGet 安装，选择其中一种即可。

| 安装方式     | 安装命令                                  | 后续更新命令                                |
| -------- | ------------------------------------- | ------------------------------------- |
| 官方独立安装脚本 | 见下一节 PowerShell 命令                    | `uv self update`                      |
| WinGet   | `winget install --id=astral-sh.uv -e` | `winget upgrade --id=astral-sh.uv -e` |

## 二、方式一：使用官方安装脚本

打开 PowerShell，执行：

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

命令会下载并执行 uv 官方安装脚本。

安装完成后，关闭当前 PowerShell 窗口，再重新打开一个窗口，检查安装结果：

```powershell
uv --version
```

如果显示 `uv x.x.x` 形式的版本号，说明当前终端已能找到并运行 uv。这里的 `x.x.x` 是版本号占位符，以实际输出为准。

参考：[官方独立安装脚本说明](https://docs.astral.sh/uv/getting-started/installation/#standalone-installer)

## 三、方式二：使用 WinGet

如果电脑已能使用 `winget`，也可以在 PowerShell 中执行：

```powershell
winget install --id=astral-sh.uv -e
```

安装完成后，重新打开 PowerShell，再执行 `uv --version` 检查。

参考：[官方 WinGet 安装说明](https://docs.astral.sh/uv/getting-started/installation/#winget)

## 四、更新 uv

### 使用官方脚本安装的 uv

```powershell
uv self update
```

### 使用 WinGet 安装的 uv

```powershell
winget upgrade --id=astral-sh.uv -e
```

更新方式应与安装方式对应。官方独立安装器安装的 uv 支持自行更新；通过包管理器安装的 uv 应使用对应包管理器更新。

更新后可以再次执行 `uv --version` 查看版本。

参考：[官方更新说明](https://docs.astral.sh/uv/getting-started/installation/#upgrading-uv)

## 五、官方链接汇总

- [uv 安装文档](https://docs.astral.sh/uv/getting-started/installation/)
- [官方独立安装脚本说明](https://docs.astral.sh/uv/getting-started/installation/#standalone-installer)
- [Windows PowerShell 安装脚本](https://astral.sh/uv/install.ps1)
- [官方 WinGet 安装说明](https://docs.astral.sh/uv/getting-started/installation/#winget)
- [官方更新说明](https://docs.astral.sh/uv/getting-started/installation/#upgrading-uv)
