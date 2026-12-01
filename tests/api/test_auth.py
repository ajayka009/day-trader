"""Identity, sessions, and roles (T-1.3; SPEC 21.1, TECH-DESIGN 19, API 1, 4 and 6; decision 0003).

Tokens are signed with a key made here, so no test reaches Google.
"""

from __future__ import annotations

import asyncio
import re
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from tc.api import auth
from tc.api.auth import (
    COMMAND_TYPES,
    DevIdentityProvider,
    InMemoryUserDirectory,
    Principal,
    Role,
    StaticKeys,
    UserRecord,
    authorize,
    bearer_token,
    ensure_tenant,
    google_identity_provider,
)
from tc.api.errors import (
    ApiError,
    ForbiddenError,
    NotFoundError,
    ReauthRequiredError,
    UnauthenticatedError,
    ValidationFailedError,
)
from tc.core.clock import FrozenClock
from tc.core.config import load_settings
from tc.core.errors import ConfigError

ROOT = Path(__file__).resolve().parents[2]
API_MD = (ROOT / "docs" / "spec" / "API.md").read_text()

T0 = datetime(2026, 11, 30, 15, 0, tzinfo=UTC)
MAX_AGE = timedelta(seconds=load_settings().security.reauth_max_age_s)
TENANT_A = uuid.UUID("00000000-0000-7000-8000-00000000000a")
TENANT_B = uuid.UUID("00000000-0000-7000-8000-00000000000b")
OWNER_ID = uuid.UUID("00000000-0000-7000-8000-000000000001")
CLIENT_ID = "test-client.apps.googleusercontent.com"
OWNER_SUB = "109876543210987654321"

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _section(md: str, number: int) -> str:
    start = md.index(f"\n## {number}. ")
    return md[start : md.index(f"\n## {number + 1}. ", start)]


def api_command_types() -> set[str]:
    """Every command type in the API.md section 4 table, read from the spec."""
    rows = [ln for ln in _section(API_MD, 4).splitlines() if ln.startswith("| `")]
    return {t for row in rows for t in re.findall(r"`([a-z_.]+)`", row.split("|")[1])}


ALL = api_command_types()
# The role rules of API.md section 4, restated here independently of the code.
EXPECTED = {
    Role.OWNER: ALL,
    Role.TRADER: ALL - {"kill.clear", "config.save", "incident.resolve"},
    Role.REVIEWER: {"review.resolve", "label.save", "journal.add", "alert.ack"},
    Role.ADMIN: {"config.save", "incident.resolve", "alerts.test"},
}


def principal(role: Role, *, reauth_at: datetime | None = None, tenant: uuid.UUID = TENANT_A) -> Principal:
    return Principal(tenant_id=tenant, user_id=OWNER_ID, role=role, reauth_at=reauth_at)


# ---------------------------------------------------------------- roles (FR-17.2)
def test_command_types_match_api_md() -> None:
    assert len(ALL) == 23
    assert set(COMMAND_TYPES) == ALL


@pytest.mark.fr("FR-17.2")
@pytest.mark.parametrize("role", list(Role))
@pytest.mark.parametrize("command", sorted(ALL))
def test_each_role_against_each_command_type(role: Role, command: str) -> None:
    p = principal(role, reauth_at=T0)  # a fresh sign-in, so only the role decides
    if command in EXPECTED[role]:
        authorize(p, command, now=T0, reauth_max_age=MAX_AGE)
    else:
        with pytest.raises(ForbiddenError) as e:
            authorize(p, command, now=T0, reauth_max_age=MAX_AGE)
        assert e.value.code == "forbidden"


@pytest.mark.fr("FR-17.2")
def test_reviewer_cannot_approve() -> None:
    with pytest.raises(ForbiddenError):
        authorize(principal(Role.REVIEWER, reauth_at=T0), "rec.approve", now=T0, reauth_max_age=MAX_AGE)


def test_unknown_command_type_is_refused() -> None:
    with pytest.raises(ValidationFailedError) as e:
        authorize(principal(Role.OWNER, reauth_at=T0), "orders.submit_live", now=T0, reauth_max_age=MAX_AGE)
    assert e.value.field == "type"


# ---------------------------------------------------------------- re-authentication (FR-17.1)
@pytest.mark.fr("FR-17.1")
def test_kill_clear_requires_recent_reauthentication() -> None:
    for stale in (None, T0 - MAX_AGE - timedelta(seconds=1), T0 - timedelta(days=3)):
        with pytest.raises(ReauthRequiredError) as e:
            authorize(principal(Role.OWNER, reauth_at=stale), "kill.clear", now=T0, reauth_max_age=MAX_AGE)
        assert e.value.code == "reauth_required"
    for fresh in (T0, T0 - timedelta(seconds=30), T0 - MAX_AGE):
        authorize(principal(Role.OWNER, reauth_at=fresh), "kill.clear", now=T0, reauth_max_age=MAX_AGE)


@pytest.mark.fr("FR-17.1")
@pytest.mark.parametrize("role", [Role.OWNER, Role.ADMIN])
def test_every_config_save_requires_recent_reauthentication(role: Role) -> None:
    with pytest.raises(ReauthRequiredError):
        authorize(principal(role), "config.save", now=T0, reauth_max_age=MAX_AGE)
    authorize(principal(role, reauth_at=T0), "config.save", now=T0, reauth_max_age=MAX_AGE)


def test_role_is_checked_before_reauthentication() -> None:
    with pytest.raises(ForbiddenError):  # a trader learns it may not, not that it should sign in again
        authorize(principal(Role.TRADER), "kill.clear", now=T0, reauth_max_age=MAX_AGE)


def test_ordinary_commands_do_not_need_reauthentication() -> None:
    for command in ALL - {"kill.clear", "config.save"}:
        authorize(principal(Role.OWNER), command, now=T0, reauth_max_age=MAX_AGE)


# ---------------------------------------------------------------- tokens and tenants
@pytest.mark.parametrize("header", [None, "", "Bearer", "Bearer ", "Basic abc", "bearer"])
def test_missing_token_is_unauthenticated(header: str | None) -> None:
    with pytest.raises(UnauthenticatedError) as e:
        bearer_token(header)
    assert e.value.code == "unauthenticated"


def test_bearer_token_is_read() -> None:
    assert bearer_token("Bearer abc.def.ghi") == "abc.def.ghi"
    assert bearer_token("bearer abc.def.ghi") == "abc.def.ghi"


def test_wrong_tenant_is_not_found() -> None:
    ensure_tenant(principal(Role.OWNER), TENANT_A)
    with pytest.raises(NotFoundError) as e:  # another tenant's object is reported as absent, not as forbidden
        ensure_tenant(principal(Role.OWNER), TENANT_B)
    assert e.value.code == "not_found"


def test_error_codes_and_statuses_are_in_api_md() -> None:
    table = dict(re.findall(r"^\| `([a-z_]+)` \| (\d{3}) \|", _section(API_MD, 6), re.M))
    for cls in (
        UnauthenticatedError,
        ReauthRequiredError,
        ForbiddenError,
        NotFoundError,
        ValidationFailedError,
    ):
        assert issubclass(cls, ApiError)
        assert table.get(cls.code) == str(cls.status), (
            f"{cls.code} is not in API.md section 6 as {cls.status}"
        )


# ---------------------------------------------------------------- Google sign-in (FR-17.1)
DIRECTORY = InMemoryUserDirectory(
    {OWNER_SUB: UserRecord(tenant_id=TENANT_A, user_id=OWNER_ID, role=Role.OWNER)}
)


def claims(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "iss": "https://accounts.google.com",
        "aud": CLIENT_ID,
        "sub": OWNER_SUB,
        "iat": int((T0 - timedelta(minutes=5)).timestamp()),
        "exp": int((T0 + timedelta(minutes=55)).timestamp()),
        "auth_time": int((T0 - timedelta(minutes=1)).timestamp()),
        "amr": ["pwd", "swk"],
    }
    base.update(over)
    return {k: v for k, v in base.items() if v is not None}


def sign(payload: dict[str, Any], *, key: Any = KEY, kid: str = "k1", alg: str = "RS256") -> str:
    return jwt.encode(payload, key, algorithm=alg, headers={"kid": kid})


def verify(token: str, *, now: datetime = T0) -> Principal:
    provider = google_identity_provider(
        client_id=CLIENT_ID,
        directory=DIRECTORY,
        clock=FrozenClock(now),
        keys=StaticKeys({"k1": KEY.public_key()}),
    )
    return asyncio.run(provider.verify(token))


def test_google_sign_in_maps_the_registered_user() -> None:
    p = verify(sign(claims()))
    assert (p.tenant_id, p.user_id, p.role) == (TENANT_A, OWNER_ID, Role.OWNER)
    assert p.reauth_at == T0 - timedelta(minutes=1)


@pytest.mark.fr("FR-17.1")
@pytest.mark.parametrize("amr", [["pwd"], [], None, "pwd"])
def test_sign_in_without_passkey_or_one_time_code_is_refused(amr: Any) -> None:
    with pytest.raises(UnauthenticatedError, match="passkey"):
        verify(sign(claims(amr=amr)))


@pytest.mark.fr("FR-17.1")
@pytest.mark.parametrize("method", ["swk", "hwk", "sms", "tel", "mfa"])
def test_sign_in_with_a_strong_method_is_accepted(method: str) -> None:
    assert verify(sign(claims(amr=["pwd", method]))).role is Role.OWNER


def test_sign_in_is_restricted_to_registered_users() -> None:
    with pytest.raises(UnauthenticatedError, match="not registered"):
        verify(sign(claims(sub="someone-else")))


@pytest.mark.parametrize("issuer", ["https://accounts.google.com", "accounts.google.com"])
def test_both_google_issuers_are_accepted(issuer: str) -> None:
    assert verify(sign(claims(iss=issuer))).user_id == OWNER_ID


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"aud": "another-app.apps.googleusercontent.com"}, "audience"),
        ({"iss": "https://evil.example"}, "issuer"),
        ({"exp": int(T0.timestamp())}, "expired"),
        ({"exp": None}, "exp"),
        ({"sub": None}, "sub"),
        ({"nbf": int((T0 + timedelta(minutes=1)).timestamp())}, "not yet valid"),
    ],
)
def test_bad_claims_are_refused(change: dict[str, Any], why: str) -> None:
    with pytest.raises(UnauthenticatedError, match=why):
        verify(sign(claims(**change)))


def test_tampered_or_foreign_tokens_are_refused() -> None:
    good = sign(claims())
    head, body, sig = good.split(".")
    forged_body = jwt.utils.base64url_encode(
        jwt.utils.base64url_decode(body).replace(OWNER_SUB.encode(), b"999999999999999999999")
    ).decode()
    for token in (
        f"{head}.{forged_body}.{sig}",  # changed payload
        sign(claims(), key=OTHER_KEY),  # someone else's key under our key id
        sign(claims(), kid="unknown"),  # a key id Google never published
        sign(claims(), key="shared-secret-shared-secret-1234", alg="HS256"),  # algorithm swap
        "not-a-jwt",
        "",
    ):
        with pytest.raises(UnauthenticatedError):
            verify(token)


@pytest.mark.fr("FR-17.1")
def test_signed_in_owner_must_sign_in_again_before_clearing_the_kill_switch() -> None:
    old = verify(sign(claims(auth_time=int((T0 - timedelta(hours=8)).timestamp()))))
    with pytest.raises(ReauthRequiredError):
        authorize(old, "kill.clear", now=T0, reauth_max_age=MAX_AGE)
    without = verify(sign(claims(auth_time=None)))
    with pytest.raises(ReauthRequiredError):
        authorize(without, "kill.clear", now=T0, reauth_max_age=MAX_AGE)
    fresh = verify(sign(claims(auth_time=int((T0 - timedelta(seconds=20)).timestamp()))))
    authorize(fresh, "kill.clear", now=T0, reauth_max_age=MAX_AGE)


def test_google_endpoints_are_the_verified_ones() -> None:
    assert frozenset({"https://accounts.google.com", "accounts.google.com"}) == auth.GOOGLE_ISSUERS
    assert auth.GOOGLE_JWKS_URI == "https://www.googleapis.com/oauth2/v3/certs"
    assert frozenset({"swk", "hwk", "sms", "tel", "mfa"}) == auth.STRONG_AUTH_METHODS


# ---------------------------------------------------------------- local development stub
def test_dev_stub_refuses_outside_dev() -> None:
    for env in ("staging", "prod", "", "DEV "):
        with pytest.raises(ConfigError):
            DevIdentityProvider(tenant_id=TENANT_A, clock=FrozenClock(T0), environment=env)


def test_dev_stub_tokens() -> None:
    stub = DevIdentityProvider(tenant_id=TENANT_A, clock=FrozenClock(T0), environment="dev")
    reviewer = asyncio.run(stub.verify("dev-reviewer"))
    assert (reviewer.tenant_id, reviewer.role, reviewer.reauth_at) == (TENANT_A, Role.REVIEWER, None)
    owner = asyncio.run(stub.verify("dev-owner+reauth"))
    assert (owner.role, owner.reauth_at) == (Role.OWNER, T0)
    assert asyncio.run(stub.verify("dev-owner")).user_id == owner.user_id
    for bad in ("", "dev-root", "owner", "dev-owner+sudo"):
        with pytest.raises(UnauthenticatedError):
            asyncio.run(stub.verify(bad))
