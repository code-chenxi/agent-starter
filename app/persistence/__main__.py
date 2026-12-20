"""Command-line entry point: ``python -m app.persistence``.

Subcommands ``backup``, ``verify``, ``restore``, and ``prune``
live in :mod:`app.persistence.cli`, which documents the exit
codes and JSON reports; the implementations are in
:mod:`app.persistence.backup` and
:mod:`app.persistence.retention`.
"""

from app.persistence.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
