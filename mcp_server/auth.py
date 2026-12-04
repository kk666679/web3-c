"""MCP auth helpers.

The public FastMCP HTTP endpoint is currently mounted without auth; this module
provides lightweight bearer-token context for internal/gated tool dispatch.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from mcp_server.errors import AuthError


@dataclass(frozen=True)
class AuthContext:
    subject: str
    scopes: frozenset[str] = field(default_factory=frozenset)
    raw_token: str | None = None

    def has_scope(self, scope: str) -> bool:
        return "admin" in self.scopes or scope in self.scopes


def authenticate(headers: dict[str, str] | None) -> AuthContext:
    """Validate bearer token and return an AuthContext.

    Behavior:
    - If WEB3CODERS_MCP_AUTH_TOKEN is unset: allow local/dev requests as admin.
    - If set: require matching bearer token.
    """
    expected = (os.getenv("WEB3CODERS_MCP_AUTH_TOKEN") or "").strip()
    headers = {k.lower(): v for k, v in (headers or {}).items()}
    auth = headers.get("authorization", "")
    token = auth.removeprefix("Bearer ").removeprefix("bearer ").strip()

    if not expected:
        return AuthContext(subject="local-dev", scopes=frozenset({"admin"}), raw_token=token or None)
    if not token:
        raise AuthError("missing bearer token")
    if token != expected:
        raise AuthError("invalid bearer token")
    return AuthContext(subject="bearer", scopes=frozenset({"admin"}), raw_token=token)
