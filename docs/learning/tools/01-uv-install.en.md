# 01 Installing uv

Official link: https://docs.astral.sh/uv/getting-started/installation/

## Installation Methods

Install uv using our standalone installer, or the package manager of your choice.

### Standalone Installer

uv provides a standalone installer to download and install uv:

=== "macOS and Linux"

    Use `curl` to download the script and execute it with `sh`:

    ```console
    $ curl -LsSf https://astral.sh/uv/install.sh | sh
    ```

    If your system doesn't have `curl`, you can use `wget`:

    ```console
    $ wget -qO- https://astral.sh/uv/install.sh | sh
    ```

    Request a specific version by including it in the URL:

    ```console
    $ curl -LsSf https://astral.sh/uv/0.14.0/install.sh | sh
    ```

=== "Windows"

    Use `irm` to download the script and execute it with `iex`:

    ```pwsh-session
    PS> powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    ```

    Changing the [execution policy](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_execution_policies?view=powershell-7.4#powershell-execution-policies) allows running a script from the internet.

    Request a specific version by including it in the URL:

    ```pwsh-session
    PS> powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/0.14.0/install.ps1 | iex"
    ```

> **Tip**
>
> The installer script can be inspected before use:
>
> === "macOS and Linux"
>
>     ```console
>     $ curl -LsSf https://astral.sh/uv/install.sh | less
>     ```
>
> === "Windows"
>
>     ```pwsh-session
>     PS> powershell -c "irm https://astral.sh/uv/install.ps1 | more"
>     ```
>
> Alternatively, the installer or binaries can be downloaded directly from [GitHub](#github-releases).

For more details on customizing your uv installation, see the [installer](https://docs.astral.sh/uv/reference/installer/) reference documentation.

### PyPI

For convenience, uv is published to [PyPI](https://pypi.org/project/uv/).

If installing from PyPI, we recommend installing uv into an isolated environment, e.g., with `pipx`:

```console
$ pipx install uv
```

However, `pip` can also be used:

```console
$ pip install uv
```

> **Note**
>
> uv provides pre-built distributions (wheels) for many platforms; if a wheel is not available for your platform, uv will be built from source, which requires a Rust toolchain. For more details on building uv from source, see the [contributing setup guide](https://github.com/astral-sh/uv/blob/main/CONTRIBUTING.md#setup).

### Homebrew

uv is available in Homebrew core.

```console
$ brew install uv
```

### MacPorts

uv is available via [MacPorts](https://ports.macports.org/port/uv/).

```console
$ sudo port install uv
```

### WinGet

uv is available via [WinGet](https://winstall.app/apps/astral-sh.uv).

```console
$ winget install --id=astral-sh.uv  -e
```

### Scoop

uv is available via [Scoop](https://scoop.sh/#/apps?q=uv).

```console
$ scoop install main/uv
```

### Docker

uv provides a Docker image at [`ghcr.io/astral-sh/uv`](https://github.com/astral-sh/uv/pkgs/container/uv).

For more details, see our [Using uv in Docker](https://docs.astral.sh/uv/guides/integration/docker/) guide.

### GitHub Releases

uv release artifacts can be downloaded directly from [GitHub Releases](https://github.com/astral-sh/uv/releases).

Each release page contains binaries for all supported platforms, along with instructions for using the standalone installer via `github.com` instead of `astral.sh`.

### Cargo

uv is available via [crates.io](https://crates.io).

```console
$ cargo install --locked uv
```

> **Note**
>
> This method builds uv from source and requires a compatible Rust toolchain.

## Updating uv

When installed via the standalone installer, uv can update itself on demand:

```console
$ uv self update
```

> **Tip**
>
> Updating uv will rerun the installer and may modify your shell configuration files. To disable this behavior, set `UV_NO_MODIFY_PATH=1`.

When using other installation methods, self-updates are disabled. Use the package manager's upgrade method instead. For example, with `pip`:

```console
$ pip install --upgrade uv
```

## Shell Autocompletion

> **Tip**
>
> You can run `echo $SHELL` to help determine your shell.

To enable shell autocompletion for uv commands, run one of the following:

=== "Bash"

    ```bash
    echo 'eval "$(uv generate-shell-completion bash)"' >> ~/.bashrc
    ```

=== "Zsh"

    ```bash
    echo 'eval "$(uv generate-shell-completion zsh)"' >> ~/.zshrc
    ```

=== "fish"

    ```bash
    echo 'uv generate-shell-completion fish | source' > ~/.config/fish/completions/uv.fish
    ```

=== "Elvish"

    ```bash
    echo 'eval (uv generate-shell-completion elvish | slurp)' >> ~/.elvish/rc.elv
    ```

=== "PowerShell / pwsh"

    ```powershell
    if (!(Test-Path -Path $PROFILE)) {
      New-Item -ItemType File -Path $PROFILE -Force
    }
    Add-Content -Path $PROFILE -Value '(& uv generate-shell-completion powershell) | Out-String | Invoke-Expression'
    ```

To enable shell autocompletion for uvx, run one of the following:

=== "Bash"

    ```bash
    echo 'eval "$(uvx --generate-shell-completion bash)"' >> ~/.bashrc
    ```

=== "Zsh"

    ```bash
    echo 'eval "$(uvx --generate-shell-completion zsh)"' >> ~/.zshrc
    ```

=== "fish"

    ```bash
    echo 'uvx --generate-shell-completion fish | source' > ~/.config/fish/completions/uvx.fish
    ```

=== "Elvish"

    ```bash
    echo 'eval (uvx --generate-shell-completion elvish | slurp)' >> ~/.elvish/rc.elv
    ```

=== "PowerShell / pwsh"

    ```powershell
    if (!(Test-Path -Path $PROFILE)) {
      New-Item -ItemType File -Path $PROFILE -Force
    }
    Add-Content -Path $PROFILE -Value '(& uvx --generate-shell-completion powershell) | Out-String | Invoke-Expression'
    ```

Then restart your shell or source your shell configuration file.

## Uninstallation

If you need to remove uv from your system, follow these steps:

1. Clean up stored data (optional):

    ```console
    $ uv cache clean
    $ rm -r "$(uv python dir)"
    $ rm -r "$(uv tool dir)"
    ```

    > **Tip**
    >
    > Before removing the binaries, you may want to remove any data stored by uv. For more details on where uv stores data, see the [storage reference](https://docs.astral.sh/uv/reference/storage/).

2. Remove the uv, uvx, and uvw binaries:

    === "macOS and Linux"

        ```console
        $ rm ~/.local/bin/uv ~/.local/bin/uvx
        ```

    === "Windows"

        ```pwsh-session
        PS> rm $HOME\.local\bin\uv.exe
        PS> rm $HOME\.local\bin\uvx.exe
        PS> rm $HOME\.local\bin\uvw.exe
        ```

    > **Note**
    >
    > Prior to 0.5.0, uv was installed to `~/.cargo/bin`. The binaries can be removed from there to uninstall. Upgrading from an older version does not automatically remove the binaries in `~/.cargo/bin`.
