"""
Sealed programs: store a Karel program in a notebook without showing its source.

A course notebook can carry a reference solution as an opaque token and still
animate it (e.g. to show students a goal). This is obfuscation, not security:
the key ships with the library, so anyone who goes looking can recover the code.

    token = seal_program(source)          # author side
    main = load_sealed_main(token)        # notebook side
    run_sealed_program(token, world_text=...)
"""

from __future__ import annotations

import base64
import hashlib
import secrets
import sys
import types
from typing import TYPE_CHECKING, Any

from .karel_constants import ICON_RASTER_SEED
from .stanfordkarel import run_karel_program

if TYPE_CHECKING:
    from collections.abc import Callable

_PREFIX = "KS1."
_NONCE_BYTES = 8
_CHECK_BYTES = 4


def _key() -> bytes:
    return hashlib.sha256(b"karel-icon:" + bytes.fromhex(ICON_RASTER_SEED)).digest()


def _keystream(nonce: bytes, length: int) -> bytes:
    key, out, counter = _key(), bytearray(), 0
    while len(out) < length:
        out += hashlib.sha256(key + nonce + counter.to_bytes(4, "big")).digest()
        counter += 1
    return bytes(out[:length])


def _xor(data: bytes, stream: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(data, stream, strict=True))


def seal_program(source: str) -> str:
    """Return an opaque token for a program's source code."""
    plain = source.encode("utf-8")
    check = hashlib.sha256(plain).digest()[:_CHECK_BYTES]
    nonce = secrets.token_bytes(_NONCE_BYTES)
    body = _xor(check + plain, _keystream(nonce, len(plain) + _CHECK_BYTES))
    return _PREFIX + base64.urlsafe_b64encode(nonce + body).decode("ascii")


def unseal_program(token: str) -> str:
    """Recover the source code from a token made by seal_program()."""
    if not token.startswith(_PREFIX):
        raise ValueError("Not a sealed Karel program.")
    raw = base64.urlsafe_b64decode(token[len(_PREFIX) :].encode("ascii"))
    nonce, body = raw[:_NONCE_BYTES], raw[_NONCE_BYTES:]
    data = _xor(body, _keystream(nonce, len(body)))
    check, plain = data[:_CHECK_BYTES], data[_CHECK_BYTES:]
    if hashlib.sha256(plain).digest()[:_CHECK_BYTES] != check:
        raise ValueError(
            "Sealed Karel program is damaged or was sealed with another key."
        )
    return plain.decode("utf-8")


def load_sealed_main(token: str, name: str = "main") -> Callable[[], None]:
    """Define the sealed program in a fresh module and return its main()."""
    module_name = "_karel_sealed_" + hashlib.sha256(token.encode()).hexdigest()[:12]
    module = types.ModuleType(module_name)
    sys.modules[module_name] = module  # run_karel_program finds main's module by name
    namespace: dict[str, Any] = module.__dict__
    exec("from stanfordkarel import *", namespace)  # noqa: S102
    exec(compile(unseal_program(token), "<sealed program>", "exec"), namespace)  # noqa: S102
    main: Callable[[], None] = namespace[name]
    return main


def run_sealed_program(token: str, **kwargs: Any) -> None:
    """run_karel_program() for a sealed program (same keyword arguments)."""
    run_karel_program(main_func=load_sealed_main(token), **kwargs)
