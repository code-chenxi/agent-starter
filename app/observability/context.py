"""Context-local request/task correlation identifiers.

``request_id`` identifies one inbound request (or one programmatic
agent run); ``task_id`` identifies the persisted agent task a turn
or an approval decision belongs to.  Both are bound with
:class:`~contextvars.ContextVar` so downstream model, tool, and
approval code can correlate its structured logs without every
signature threading the ids through.  Binding is scoped: the
``bind_*`` context managers restore the previous value on exit,
including on cancellation, so ids never bleed into the next
request handled by the same task.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar, Token
from uuid import uuid4

REQUEST_ID_HEADER = "X-Request-ID"
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")
_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
_task_id: ContextVar[str | None] = ContextVar("task_id", default=None)


def normalize_request_id(value: str | None) -> str:
    candidate = (value or "").strip()
    if _SAFE_REQUEST_ID.fullmatch(candidate):
        return candidate
    return uuid4().hex


def set_request_id(request_id: str) -> Token[str | None]:
    return _request_id.set(request_id)


def reset_request_id(token: Token[str | None]) -> None:
    _request_id.reset(token)


def get_request_id() -> str | None:
    return _request_id.get()


def set_task_id(task_id: str) -> Token[str | None]:
    return _task_id.set(task_id)


def reset_task_id(token: Token[str | None]) -> None:
    _task_id.reset(token)


def get_task_id() -> str | None:
    return _task_id.get()


def _reset(var: ContextVar[str | None], token: Token[str | None]) -> None:
    try:
        var.reset(token)
    except ValueError:
        # An async generator may be resumed (and closed or
        # cancelled) from a different task than the one that
        # first advanced it, i.e. in a copy of the context the
        # token was created in.  Restoring the token's previous
        # value in the current context is the same net effect
        # without raising into the cancellation path.
        old = token.old_value
        var.set(None if old is Token.MISSING else old)


@contextmanager
def bind_request_id(request_id: str | None) -> Iterator[None]:
    """Bind ``request_id`` for the block, restoring the prior value.

    ``None``/empty binds nothing: an ambient id (for example the
    HTTP middleware's) stays in effect instead of being cleared.
    """
    if not request_id:
        yield
        return
    token = _request_id.set(request_id)
    try:
        yield
    finally:
        _reset(_request_id, token)


@contextmanager
def bind_task_id(task_id: str | None) -> Iterator[None]:
    """Bind ``task_id`` for the block, restoring the prior value."""
    if not task_id:
        yield
        return
    token = _task_id.set(task_id)
    try:
        yield
    finally:
        _reset(_task_id, token)
