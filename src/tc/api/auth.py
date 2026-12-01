"""Identity, sessions, and roles (T-1.3; SPEC 21.1, TECH-DESIGN 10 and 19, API 1 and 4; decision 0003).

Every request and WebSocket connect carries the identity provider's ID token. `IdentityProvider.verify`
checks it and returns the `Principal` it signs in. There is no server-side session: the token is the session,
and the client renews it before it expires.

- Sign-in needs a passkey, a security key, or a one-time code (FR-17.1). With Google this is read from the
  `amr` claim, which Google sends only when the owner has turned it on (decision 0003).
- Only users registered in `app_user` can sign in. On the free tier that is the owner alone.
- `kill.clear` and every `config.save` need a sign-in no older than `security.reauth_max_age_s` (FR-17.1).
- Roles restrict commands as API.md section 4 says (FR-17.2).
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any, Protocol

import jwt
from jwt.exceptions import PyJWKClientConnectionError, PyJWKClientError
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Engine, text

from tc.api.errors import (
    ForbiddenError,
    InternalError,
    NotFoundError,
    ReauthRequiredError,
    UnauthenticatedError,
    ValidationFailedError,
)
from tc.core.errors import ConfigError
from tc.core.interfaces import Clock
from tc.core.types import UtcDatetime

__all__ = [
    "COMMAND_TYPES",
    "GOOGLE_ISSUERS",
    "GOOGLE_JWKS_URI",
    "REAUTH_COMMANDS",
    "ROLE_COMMANDS",
    "STRONG_AUTH_METHODS",
    "DevIdentityProvider",
    "IdentityProvider",
    "InMemoryUserDirectory",
    "JwksKeys",
    "OidcIdentityProvider",
    "Principal",
    "Role",
    "SigningKeys",
    "SqlUserDirectory",
    "StaticKeys",
    "UserDirectory",
    "UserRecord",
    "authorize",
    "bearer_token",
    "ensure_tenant",
    "google_identity_provider",
    "reauth_is_recent",
]


class Role(StrEnum):
    """`app_user.role` (DATA-MODEL 2). `owner` now; the others when users are added (SPEC 21.1)."""

    OWNER = "owner"
    TRADER = "trader"
    REVIEWER = "reviewer"
    ADMIN = "admin"


class Principal(BaseModel):
    """Who is calling (TECH-DESIGN 22). `reauth_at` is when they last signed in, if the provider says."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    tenant_id: uuid.UUID
    user_id: uuid.UUID
    role: Role
    reauth_at: UtcDatetime | None = None


class IdentityProvider(Protocol):
    async def verify(self, token: str) -> Principal: ...


# ---------------------------------------------------------------- roles (API.md section 4)
COMMAND_TYPES: frozenset[str] = frozenset(
    {
        "rec.approve",
        "rec.dismiss",
        "rec.undismiss",
        "rec.veto",
        "advisory.fill_capture",
        "advisory.not_taken",
        "instruction.ack",
        "position.close",
        "positions.flatten",
        "position.mark",
        "entries.pause",
        "entries.resume",
        "kill.trigger",
        "kill.clear",
        "premarket.confirm",
        "regime.downgrade",
        "config.save",
        "review.resolve",
        "label.save",
        "journal.add",
        "alert.ack",
        "alerts.test",
        "incident.resolve",
    }
)

ROLE_COMMANDS: Mapping[Role, frozenset[str]] = {
    Role.OWNER: COMMAND_TYPES,
    Role.TRADER: COMMAND_TYPES - {"kill.clear", "config.save", "incident.resolve"},
    Role.REVIEWER: frozenset({"review.resolve", "label.save", "journal.add", "alert.ack"}),
    # "admin may send config.save, incident.resolve, and alerts.test, and no trading command": read as the
    # whole list (decision 0003).
    Role.ADMIN: frozenset({"config.save", "incident.resolve", "alerts.test"}),
}

# Every config.save, not only those touching risk or autonomy: SPEC 21.1 asks it for config changes, and this
# also meets API.md section 4 (decision 0003).
REAUTH_COMMANDS: frozenset[str] = frozenset({"kill.clear", "config.save"})


def reauth_is_recent(principal: Principal, now: datetime, max_age: timedelta) -> bool:
    return principal.reauth_at is not None and now - principal.reauth_at <= max_age


def authorize(principal: Principal, command_type: str, *, now: datetime, reauth_max_age: timedelta) -> None:
    """Refuse a command the caller may not send. Checks the type, then the role, then re-authentication."""
    if command_type not in COMMAND_TYPES:
        raise ValidationFailedError(f"unknown command type {command_type!r}", field="type")
    if command_type not in ROLE_COMMANDS[principal.role]:
        raise ForbiddenError(f"role {principal.role} may not send {command_type}")
    if command_type in REAUTH_COMMANDS and not reauth_is_recent(principal, now, reauth_max_age):
        raise ReauthRequiredError(f"{command_type} needs a sign-in within the last {reauth_max_age}")


def ensure_tenant(principal: Principal, tenant_id: uuid.UUID) -> None:
    """Another tenant's object is reported as absent, so its existence is not revealed."""
    if principal.tenant_id != tenant_id:
        raise NotFoundError()


def bearer_token(authorization: str | None) -> str:
    """The token from an `Authorization: Bearer <token>` header (API.md section 1)."""
    scheme, _, token = (authorization or "").strip().partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise UnauthenticatedError("no bearer token")
    return token.strip()


# ---------------------------------------------------------------- users
class UserRecord(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    tenant_id: uuid.UUID
    user_id: uuid.UUID
    role: Role


class UserDirectory(Protocol):
    def by_subject(self, subject: str) -> UserRecord | None: ...


class InMemoryUserDirectory:
    def __init__(self, users: Mapping[str, UserRecord]) -> None:
        self._users = dict(users)

    def by_subject(self, subject: str) -> UserRecord | None:
        return self._users.get(subject)


class SqlUserDirectory:
    """Reads `app_user`. The one query not scoped by tenant: sign-in is how the tenant becomes known."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def by_subject(self, subject: str) -> UserRecord | None:
        with self._engine.connect() as c:
            row = c.execute(
                text("select tenant_id, id, role from app_user where subject = :subject"),
                {"subject": subject},
            ).one_or_none()
        if row is None:
            return None
        return UserRecord(tenant_id=row.tenant_id, user_id=row.id, role=Role(row.role))


# ---------------------------------------------------------------- signing keys
class SigningKeys(Protocol):
    async def key_for(self, kid: str) -> Any: ...


class StaticKeys:
    """Fixed public keys by key id: tests and local development."""

    def __init__(self, keys: Mapping[str, Any]) -> None:
        self._keys = dict(keys)

    async def key_for(self, kid: str) -> Any:
        if kid not in self._keys:
            raise UnauthenticatedError("unknown signing key")
        return self._keys[kid]


class JwksKeys:
    """The provider's published keys, fetched and cached by PyJWT."""

    def __init__(self, uri: str) -> None:
        self._client = jwt.PyJWKClient(uri, cache_keys=True)

    async def key_for(self, kid: str) -> Any:
        try:
            found = await asyncio.to_thread(self._client.get_signing_key, kid)
        except PyJWKClientConnectionError as e:
            raise InternalError("cannot fetch the identity provider's signing keys") from e
        except PyJWKClientError as e:
            raise UnauthenticatedError("unknown signing key") from e
        return found.key


# ---------------------------------------------------------------- OpenID Connect
class OidcIdentityProvider:
    """Verifies an OpenID Connect ID token and maps its subject to a registered user."""

    def __init__(
        self,
        *,
        issuers: frozenset[str],
        audience: str,
        algorithms: tuple[str, ...],
        strong_methods: frozenset[str],
        keys: SigningKeys,
        directory: UserDirectory,
        clock: Clock,
    ) -> None:
        if not audience:
            raise ConfigError("the identity provider's client id is not set")
        self._issuers = issuers
        self._audience = audience
        self._algorithms = algorithms
        self._strong = strong_methods
        self._keys = keys
        self._directory = directory
        self._clock = clock

    async def verify(self, token: str) -> Principal:
        claims = await self._checked_claims(token)
        now = self._clock.now()
        exp = _instant(claims.get("exp"))
        if exp is None:
            raise UnauthenticatedError("token has no valid exp claim")
        if now >= exp:
            raise UnauthenticatedError("token expired")
        nbf = _instant(claims.get("nbf"))
        if nbf is not None and now < nbf:
            raise UnauthenticatedError("token not yet valid")

        amr = claims.get("amr")
        methods = {amr} if isinstance(amr, str) else set(amr) if isinstance(amr, list) else set()
        if not methods & self._strong:
            raise UnauthenticatedError("sign-in must use a passkey, a security key, or a one-time code")

        record = await asyncio.to_thread(self._directory.by_subject, str(claims["sub"]))
        if record is None:
            raise UnauthenticatedError("this account is not registered")
        return Principal(
            tenant_id=record.tenant_id,
            user_id=record.user_id,
            role=record.role,
            reauth_at=_instant(claims.get("auth_time")),
        )

    async def _checked_claims(self, token: str) -> dict[str, Any]:
        """Signature, algorithm, issuer, and audience. Times are checked against our clock by the caller."""
        if not token:
            raise UnauthenticatedError("no token")
        try:
            header = jwt.get_unverified_header(token)
        except jwt.InvalidTokenError as e:
            raise UnauthenticatedError("malformed token") from e
        if header.get("alg") not in self._algorithms:
            raise UnauthenticatedError("unexpected signing algorithm")
        kid = header.get("kid")
        if not isinstance(kid, str):
            raise UnauthenticatedError("token names no signing key")
        key = await self._keys.key_for(kid)
        try:
            return jwt.decode(
                token,
                key,
                algorithms=list(self._algorithms),
                audience=self._audience,
                issuer=self._issuers,
                options={
                    "verify_exp": False,
                    "verify_nbf": False,
                    "verify_iat": False,
                    "require": ["iss", "aud", "sub", "exp"],
                },
            )
        except jwt.MissingRequiredClaimError as e:
            raise UnauthenticatedError(f"token lacks the {e.claim} claim") from e
        except jwt.InvalidAudienceError as e:
            raise UnauthenticatedError("token is for another audience") from e
        except jwt.InvalidIssuerError as e:
            raise UnauthenticatedError("token is from another issuer") from e
        except jwt.InvalidTokenError as e:
            raise UnauthenticatedError("invalid token") from e


def _instant(value: object) -> datetime | None:
    """A NumericDate claim as UTC; None when absent or not a number."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return datetime.fromtimestamp(value, UTC)


# Google: verified 2026-11-30 from developers.google.com/identity/openid-connect/openid-connect,
# accounts.google.com/.well-known/openid-configuration and developers.google.com/identity/siwg/security-bundle
GOOGLE_ISSUERS = frozenset({"https://accounts.google.com", "accounts.google.com"})
GOOGLE_JWKS_URI = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ALGORITHMS = ("RS256",)
# Google's `amr` values: hwk hardware key, swk software key such as a passkey, sms and tel one-time codes,
# mfa multi-factor completed. `pwd` (a password) alone is not enough.
STRONG_AUTH_METHODS = frozenset({"swk", "hwk", "sms", "tel", "mfa"})


def google_identity_provider(
    *, client_id: str, directory: UserDirectory, clock: Clock, keys: SigningKeys | None = None
) -> OidcIdentityProvider:
    """Google sign-in, restricted to registered users (FREE-TIER-PLAN 10)."""
    return OidcIdentityProvider(
        issuers=GOOGLE_ISSUERS,
        audience=client_id,
        algorithms=GOOGLE_ALGORITHMS,
        strong_methods=STRONG_AUTH_METHODS,
        keys=keys or JwksKeys(GOOGLE_JWKS_URI),
        directory=directory,
        clock=clock,
    )


# ---------------------------------------------------------------- local development
DEV_ENVIRONMENT = "dev"


class DevIdentityProvider:
    """Local development only (TECH-DESIGN 17: environment `dev`). Refuses to exist anywhere else.

    Tokens: `dev-owner`, `dev-trader`, `dev-reviewer`, `dev-admin`; add `+reauth` for a sign-in made now.
    """

    def __init__(self, *, tenant_id: uuid.UUID, clock: Clock, environment: str) -> None:
        if environment != DEV_ENVIRONMENT:
            raise ConfigError(f"the development sign-in is refused in environment {environment!r}")
        self._tenant_id = tenant_id
        self._clock = clock

    async def verify(self, token: str) -> Principal:
        name, plus, flag = token.partition("+")
        if not name.startswith("dev-") or (plus and flag != "reauth"):
            raise UnauthenticatedError("unknown development token")
        try:
            role = Role(name.removeprefix("dev-"))
        except ValueError as e:
            raise UnauthenticatedError("unknown development token") from e
        return Principal(
            tenant_id=self._tenant_id,
            user_id=uuid.uuid5(uuid.NAMESPACE_URL, f"tc-dev:{self._tenant_id}:{role}"),
            role=role,
            reauth_at=self._clock.now() if plus else None,
        )
