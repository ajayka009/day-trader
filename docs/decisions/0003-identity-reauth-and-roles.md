# 0003 — Sign-in, re-authentication, and roles (T-1.3)

- Status: `needs-owner-review`
- Date: 2026-11-30
- Task: T-1.3
- Affects: `src/tc/api/auth.py`, `src/tc/api/errors.py`, `config/defaults.yaml` (new `security` section),
  `API.md` §6, `INTEGRATIONS.md` §12, `QUESTIONS.md` (three agent questions)

## What Google's documentation says

Read on 2026-11-30 from Google's OpenID Connect guide, its discovery document, and its "security bundle"
page. The details are in `INTEGRATIONS.md` §12. Three facts shape this task:

1. An ID token can say how the user signed in. The `amr` claim lists methods: `swk` (a passkey), `hwk` (a
   security key), `sms` and `tel` (one-time codes), `mfa`, and `pwd` (a password). It is sent only when the
   app asks for it, and only after the app is published, verified by Google, and has *Authentication
   strength claims* turned on. Even then it "may not be present".
2. The `auth_time` claim says when the user last signed in to their Google Account on that device or
   browser. It needs *Session age claims* turned on.
3. Google does not support re-authentication requests. An app cannot make Google ask for the passkey again.

## Choices

### 1. The server checks for a passkey or one-time code

The spec requires passkeys or one-time codes at sign-in (`SPEC.md` §21.1, FR-17.1). `FREE-TIER-PLAN.md`
§10 meets that with two-step verification on the Google account, which the server cannot see.

- **Options:** (a) trust the account setting; (b) require `amr` to contain `swk`, `hwk`, `sms`, `tel`, or
  `mfa`, and refuse sign-in otherwise.
- **Chosen:** (b), the conservative option. A token without `amr`, or with only `pwd`, is refused with
  `unauthenticated`.
- **Cost:** until the owner's Google setup is finished, Google sign-in fails. If Google leaves `amr` out
  even when asked, the owner cannot sign in. The owner decides whether to keep this strict (agent question
  in `QUESTIONS.md`). The development sign-in is unaffected.

### 2. "Recent re-authentication" is a sign-in within `security.reauth_max_age_s`

The spec asks for a recent re-authentication (`API.md` §4, `TECH-DESIGN.md` §19) but gives no time.

- **Chosen:** a new setting, `security.reauth_max_age_s: 300` (5 minutes), tagged ⟨Q-44⟩ as part of the
  sign-in question. It is not a bundle section, so it does not change a strategy version.
- **How the check works:** `Principal.reauth_at` is the token's `auth_time`. A sensitive command needs
  `now - reauth_at <= reauth_max_age_s`. A token without `auth_time` never counts as recent.
- **With Google**, "sign in again" means signing out of Google and back in, because Google cannot be asked to
  re-authenticate. The alternative is the app's own passkey check for sensitive actions, a WebAuthn step a
  later task would build. The owner chooses (agent question).

### 3. Every `config.save` needs re-authentication

`SPEC.md` §21.1 asks for re-authentication "for config changes". `API.md` §4 and `TECH-DESIGN.md` §19 ask
for it "when risk or autonomy changes". Requiring it for every `config.save` satisfies all three, so this is
not a conflict that blocks the task. It is the stricter reading. Narrowing it later changes only
`REAUTH_COMMANDS`, and the payload check that narrowing needs would then come with the `config.save` handler.

### 4. The admin role may send exactly three commands

`API.md` §4: "`admin` may send `config.save`, `incident.resolve`, and `alerts.test`, and no trading command."
This is read as the whole list. Admin cannot send `alert.ack`, `journal.add`, `review.resolve`, or
`label.save`. That is the narrower reading, and widening it is a one-line change.

### 5. A missing or invalid token gets a new code, `unauthenticated` (401)

`API.md` §6 had no code for "not signed in". `reauth_required` means a valid sign-in that is too old, so it
is kept for that. Added to `API.md` §6: `unauthenticated`, 401, for no token, an invalid or expired token, a
sign-in without a passkey or one-time code, or an unregistered user.

### 6. Another tenant's object is `not_found`

`ensure_tenant` reports another tenant's object as absent (404), so its existence is not revealed.

### 7. Where the code lives

- `TECH-DESIGN.md` §10 lists `IdentityProvider` among the provider protocols "in `tc.data.providers.base`".
  The task's Build line puts `Principal` in `src/tc/api/auth.py`, and the protocol returns a `Principal`.
  Both live in `tc.api.auth`, because only the API uses them and `tc.data` sits below `tc.api` in the
  module order, so it should not know about users and roles.
- The other provider rules (`health()`, `capabilities()`) are not added yet. Their types arrive with T-1.6
  and the capability work. Identity has no data capability.
- Sign-in looks a user up by `subject` without a tenant filter. It is the one query that cannot be scoped
  by tenant (`TECH-DESIGN.md` §19), because the tenant is what it finds.
- There is no server-side session. The ID token is sent with every request. Renewing it before it expires is
  the web app's job (T-1.4, T-5.5).

### 8. The development sign-in refuses to exist outside `dev`

`DevIdentityProvider` accepts `dev-owner`, `dev-trader`, `dev-reviewer`, and `dev-admin`, with `+reauth` for
a fresh sign-in. Its constructor raises unless the environment is exactly `dev` (`TECH-DESIGN.md` §17).
Which variable carries the environment is decided when the API is wired up (T-5.5).

## Owner steps

1. In Google Auth Platform (`console.cloud.google.com/auth`), create the sign-in client for the project.
   Set the app's publishing status to *In production* and complete Google's verification. Then, under
   Settings → Advanced Settings, turn on *Authentication strength claims* and *Session age claims*.
2. Add a passkey to the Google account you will sign in with.
3. Answer ⟨Q-44⟩ and the three T-1.3 agent questions in `QUESTIONS.md`.
4. At deployment (T-10.8) the client id goes into the deployment configuration, and your Google `sub` is
   registered as `owner` in `app_user`.
