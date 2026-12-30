"""Request/worker ownership. None is privileged; absent public scope denies data."""

from contextlib import contextmanager
from contextvars import ContextVar

from . import config

DENY = "__missing_public_scope__"
owner = ContextVar("artifact_owner", default=DENY)


@contextmanager
def scope(value):
    token = owner.set(value)
    try:
        yield
    finally:
        owner.reset(token)


def condition():
    value = owner.get()
    if not config.PUBLIC or value is None:
        return "1", []
    if value == DENY:
        return "0", []
    return "id IN (SELECT artifact FROM public_ownership WHERE owner=?)", [value]


def namespace(request):
    if config.PUBLIC and owner.get() is not None:
        return "public:" + owner.get() + ":" + request
    return request
