# uv Installation and Updates (Windows / PowerShell)

- Date compiled: 2026-12-07
- Applicable environment: Windows, PowerShell
- Content: Installing uv, verifying the installation, and updating uv.
- Official basis: [uv installation documentation](https://docs.astral.sh/uv/getting-started/installation/)

## 1. Choosing an Installation Method

On Windows you can install with the official install script or with WinGet; just pick one of them.

| Installation method | Install command | Subsequent update command |
| -------- | ------------------------------------- | ------------------------------------- |
| Official standalone install script | See the PowerShell command in the next section | `uv self update` |
| WinGet | `winget install --id=astral-sh.uv -e` | `winget upgrade --id=astral-sh.uv -e` |

## 2. Method One: Using the Official Install Script

Open PowerShell and run:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

The command downloads and executes the official uv install script.

After installation completes, close the current PowerShell window, open a new one, and check the installation result:

```powershell
uv --version
```

If it shows a version number in the form `uv x.x.x`, the current terminal can find and run uv. The `x.x.x` here is a version-number placeholder; the actual output is what counts.

Reference: [Official standalone installer instructions](https://docs.astral.sh/uv/getting-started/installation/#standalone-installer)

## 3. Method Two: Using WinGet

If `winget` is already available on your computer, you can also run this in PowerShell:

```powershell
winget install --id=astral-sh.uv -e
```

After installation completes, reopen PowerShell and run `uv --version` to check.

Reference: [Official WinGet installation instructions](https://docs.astral.sh/uv/getting-started/installation/#winget)

## 4. Updating uv

### uv Installed with the Official Script

```powershell
uv self update
```

### uv Installed with WinGet

```powershell
winget upgrade --id=astral-sh.uv -e
```

The update method should match the installation method. uv installed with the official standalone installer supports updating itself; uv installed through a package manager should be updated with the corresponding package manager.

After updating, you can run `uv --version` again to see the version.

Reference: [Official update instructions](https://docs.astral.sh/uv/getting-started/installation/#upgrading-uv)

## 5. Summary of Official Links

- [uv installation documentation](https://docs.astral.sh/uv/getting-started/installation/)
- [Official standalone installer instructions](https://docs.astral.sh/uv/getting-started/installation/#standalone-installer)
- [Windows PowerShell install script](https://astral.sh/uv/install.ps1)
- [Official WinGet installation instructions](https://docs.astral.sh/uv/getting-started/installation/#winget)
- [Official update instructions](https://docs.astral.sh/uv/getting-started/installation/#upgrading-uv)
