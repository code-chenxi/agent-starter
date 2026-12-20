"""Command-line entry point: ``python -m app.persistence``.

Subcommands ``backup``, ``verify``, and ``restore`` live in
:mod:`app.persistence.backup`, which documents the overwrite and
path-safety policies.
"""

from app.persistence.backup import main

if __name__ == "__main__":
    raise SystemExit(main())
