# QUESTIONS v3 — Decisions Made and Questions Open

- Status: draft v3.0, 2026-11-29. Part of the v3 spec set.
- How this works: wherever the spec needed a value that is yours to choose, it uses a **provisional default** and tags it `⟨Q-nn⟩`. The default is there only so the spec is complete. It is not a decision. Write your answer in the last column; the tagged values in the other files are then updated.
- A question with an entry in the last column is **answered and binding**. Its tag in the other files then reads `⟨Q-nn ✓⟩`.
- ★ marks a question that must be answered before any real-money use (`SPEC.md` §17.6).
- "Needed by" is the milestone that cannot finish without the answer (`SPEC.md` §24).

## Decisions already made

| ID | Decision | When |
|---|---|---|
| A-1 | Rules plus fitted quant models | 2026-11-29 |
| A-2 | No leverage; total exposure up to 100% of equity; one position up to 25% | 2026-11-29 |
| A-3 | Universe is the liquid subset of the S&P 500 | 2026-11-29 |
| A-4 | Single user, hosted, production quality; later a few users | 2026-11-29 |
| A-5 | Capital basis $100,000 | 2026-11-29 |
| A-6 | Human-in-the-loop or automated approval is configurable | 2026-11-29 |
| A-7 | You will trade real money on the recommendations | 2026-11-29 |
| A-8 | UI is the top priority and must be world class | 2026-11-29 |
| A-9 | Adopt the pre-screen, shock-day test, written prediction with challenge review, and scheduled re-test | 2026-11-29 |
| A-10 | Build on free data and open-source software first, research first; add paid data step by step | 2026-11-30 |
| A-11 | Two products: the Intraday Catalyst Watchlist and Daily Picks, which may hold overnight | 2026-11-30 |
| A-12 | Real-money recommendations allowed on free data, with permanent warnings, once the gates pass on that data | 2026-11-30 |
| A-13 | Deployed on Google Cloud for your own use, on the free tier where it fits | 2026-11-30 |

## 1. Product and legal

| ID | Question | Recommended | Provisional default in the spec | Needed by | Your answer |
|---|---|---|---|---|---|
| Q-01 ★ | Should the system ever place real orders itself, or only advise while you place them? | Advise only. Automated live routing would need its own spec and gates | Advise only | M0 | **Automate later.** Advise only in this version. Automated live orders are a separate, gated project after v1.0 with its own spec. (2026-11-29) |
| Q-02 ★ | Which broker holds the real account? | — (no recommendation; it is your account) | Unknown, so fills are captured by hand | M7 | |
| Q-03 ★ | Is the real account a margin account or a cash account? | Confirm with your broker how each treats repeated same-day trades without leverage | Not assumed; no leverage is used either way | M7 | |
| Q-04 ★ | Is $100,000 the real account's equity, and should limits follow actual equity each day or stay fixed? | Follow actual equity, re-based at each session's start | Re-based each session | M4 | |
| Q-05 ★ | Are short positions allowed in the real account? | Test both directions on paper; enable real shorts only after your broker confirms availability | Long and short in SIM and paper; real shorts off until answered | M4 | |
| Q-06 | In the later multi-user phase, who are the users, and would they act on recommendations with their own money? | Decide before M9; get legal advice first | Single user only | M9 | |
| Q-07 ★ | For market-data licensing, are you a non-professional subscriber, and in which country are you based? | — (a fact about you) | Not assumed | M0 | **Non-professional subscriber, based in the United States.** (2026-11-29) |

## 2. Capital and risk

| ID | Question | Recommended | Provisional default in the spec | Needed by | Your answer |
|---|---|---|---|---|---|
| Q-08 ★ | Keep the per-trade risk ceiling at 0.5% ($500) and total open risk at 1.5% ($1,500)? Note that the 25% position cap will usually hold real risk to roughly $75–$475 a trade | Keep both, then revisit with the measured distribution at G3 | 0.5% and 1.5% | M4 | |
| Q-09 | Maximum open positions: 4 (what your exposure answer implies), 3, or v2's 2? | 4 | 4 | M4 | |
| Q-10 | Maximum entries a session: 5, with the 4th and 5th only while the day is not negative? | Yes | As stated | M4 | |
| Q-11 ★ | Keep the daily loss halt at −2% (−$2,000), and add a halt after 3 consecutive losing trades? | Yes to both; the streak rule is the one likely to bind at these sizes | Both on | M4 | |
| Q-12 ★ | Keep the daily profit lock (+1.5%) and give-back guard, or decide after seeing their measured effect? | Decide after the ablation report at G4 | Both on, as in v2 | M4 | |
| Q-13 | Keep the weekly (−4%) and 20-session (−8%) breakers? | Yes | Both on | M4 | |
| Q-14 | Concentration limits: at most 2 positions per sector, 1 per industry group, and net market exposure within ±75%? | Yes, then calibrate | As stated | M4 | |
| Q-15 ★ | End-of-day buffers: exits-only at 30 minutes before the close, forced exit at 15, hard check at 5. Enough time for you to exit by hand? | Start here; adjust after the shadow-advisory period | As stated | M5 | |

## 3. Strategy and models

| ID | Question | Recommended | Provisional default in the spec | Needed by | Your answer |
|---|---|---|---|---|---|
| Q-16 | How much history to acquire: 3 years (minimum) or 5? | 5, where the vendor provides it | Target 5, minimum 3 | M1 | |
| Q-17 | Liquidity filters: price ≥ $10, median daily dollar volume ≥ $50M, median spread ≤ 5 basis points? | Start here; calibrate at G1 | As stated | M1 | |
| Q-18 | May a language model extract fields from filings and news? If so, which model tier, and are there limits on sending document text to a vendor? | Yes, with stored outputs and a gold-set gate; default model per `INTEGRATIONS.md` §11 | Allowed for fields the parsers cannot fill | M2 | |
| Q-19 | Who labels the gold sets, and how much time is available? About 150 documents per event family to start | You, using the labeling tool, a family at a time | 150 rising to 300 | M2 | |
| Q-20 | Any other strategy ideas you want registered as hypotheses now? | None until one of the three clears its gates | Three playbooks only | M3 | |
| Q-21 ★ | During which hours will you actually be at the screen? Real-money recommendations are produced only then | — (your schedule) | None set, so ADVISORY produces nothing until answered | M7 | |
| Q-22 | Refit the models monthly? | Yes | Monthly | M4 | |
| Q-23 | Earnings avoidance: block entries after 14:00 on the last session before a print, or block that whole session? | After 14:00 | After 14:00 | M2 | |
| Q-24 | FOMC decision days: stop entries at 12:00, flat by 13:45, nothing after? | Yes | As stated | M3 | |

## 4. Data and vendors

| ID | Question | Recommended | Provisional default in the spec | Needed by | Your answer |
|---|---|---|---|---|---|
| Q-25 | Monthly budget for data? Tiers are about $267, $763, and $1,011 (`INTEGRATIONS.md` §13), before hosting and language-model usage | The $763 tier, starting at $466 until M2 | None chosen | M0 | **The $763 tier, after a one-to-two-week evaluation first** (`INTEGRATIONS.md` §13). (2026-11-29) **Superseded 2026-11-30:** start at $0 on the free tier; add paid sources step by step (`FREE-TIER-PLAN.md` §12). |
| Q-26 | Do you already hold accounts with any data vendor or broker that should be preferred? | — | None assumed | M0 | **No existing accounts** with Alpaca, Interactive Brokers, or Massive. (2026-11-29) |
| Q-27 ★ | Pay for real-time consolidated market data, not delayed or single-exchange? | Yes; real-money decisions need it | Required | M0 | **Yes, real-time consolidated data.** (2026-11-29) **Superseded 2026-11-30:** free tier first; consolidated real-time is upgrade step U1. |
| Q-28 ★ | Run a second independent market-data feed? | Yes | Required from G8 | M0 | **Yes, two feeds.** (2026-11-29) **Superseded 2026-11-30:** one feed on the free tier; the second is upgrade step U4. |
| Q-29 | Buy real-time licensed news at the start, or begin with filings only? | Begin with filings; add news at M2 | News added at M2 | M2 | |
| Q-30 | Pay for real-time VIX ($99 a month as checked), or use SPY-based triggers only? | Pay for it | Real-time VIX | M3 | |

## 5. Autonomy and operations

| ID | Question | Recommended | Provisional default in the spec | Needed by | Your answer |
|---|---|---|---|---|---|
| Q-31 ★ | Starting approval mode per venue, the veto window, and the escalator list in `SPEC.md` §14.2 | SIM and paper automatic; real money always manual; 20-second veto window; optional escalators off to start | As recommended | M5 | |
| Q-32 ★ | Must you confirm the morning brief before entries are allowed? | Required for real money; automatic on paper | As recommended | M5 | |
| Q-33 ★ | Which alert channels: phone push, text message, voice call, chat app, email? Who else, if anyone, is an escalation contact? | Push for everything; text then voice call for critical alerts | Push, text, voice | M5 | |
| Q-34 ★ | Will you place a broker-side bracket order (entry with attached stop and target) on every real trade? | Yes, always. It is the only protection that works when you or the system are offline | Ticket always specifies a bracket | M7 | |
| Q-35 | Who responds to a system incident during market hours, and when may maintenance happen? | You, alerted by the external heartbeat monitor; maintenance outside market hours | As recommended | M5 | |

## 6. UI

| ID | Question | Recommended | Provisional default in the spec | Needed by | Your answer |
|---|---|---|---|---|---|
| Q-36 | Main device during market hours, and is a phone companion (web app, no app-store app) acceptable? | Desktop or laptop as main; phone companion as an installable web app | As recommended | M0 | **Desktop or laptop as main, with a phone companion as an installable web app.** (2026-11-29) |
| Q-37 | Visual direction: a product name, dark or light by default, any products whose look and feel you like? | Settle in the M0 discovery session | Dark and light both built; no brand yet | M0 | **A · Terminal** — dark, dense, monospaced figures. Chosen from three prepared directions; tokens in `DESIGN-SYSTEM.md`. (2026-11-29) |
| Q-38 | Built-in charts, or links out to a charting product you already use? | Built-in, so levels are drawn exactly | Built-in | M1 | |
| Q-39 | Your local time zone, and any colour-vision or other accessibility needs? | Eastern time shown, local on hover | As recommended | M1 | |
| Q-40 | Do you want a trade journal with notes and tags? | Yes | Included | M5 | |

## 7. Infrastructure and security

| ID | Question | Recommended | Provisional default in the spec | Needed by | Your answer |
|---|---|---|---|---|---|
| Q-41 | Cloud provider and region preference? | Any major provider, US East | Not chosen | M0 | **Google Cloud**, a US East region. (2026-11-29) |
| Q-42 | Who builds and operates this: you alone with AI assistance, or a team? | — (decides the schedule) | Not assumed; no build-time estimate is given | M0 | **You, with AI assistance.** No other engineers. (2026-11-29) |
| Q-43 ★ | Availability target: 99.9% of market minutes (about 98 minutes of downtime a year)? It costs more to run than 99.5% | 99.9% | 99.9% | M1 | |
| Q-44 ★ | Sign-in: which identity provider, and are passkeys or one-time codes mandatory? | A managed provider; passkeys mandatory | As recommended | M1 | |
| Q-45 | How long to keep raw data and audit logs? | Raw data indefinitely; audit logs at least 7 years | As recommended | M1 | |
| Q-46 | Where should the source code and build pipeline live? | — (your preference) | Not chosen | M0 | **GitHub**, private repository. (2026-11-29) |
| Q-47 | Use a third-party hosted backtest tool to cross-check pre-screens (`INTEGRATIONS.md` §10)? | Not needed; own daily data is enough | Not used | M0 | **Not used.** (2026-11-29) |

## 8. Free tier and Daily Picks

| ID | Question | Recommended | Provisional default in the spec | Needed by | Your answer |
|---|---|---|---|---|---|
| Q-48 ★ | How should the account be split between the two products, and how large may one Daily Pick be? | Half each; one pick at most 10% of equity | Daily Picks up to 50%, intraday up to 50%, one pick up to 10%, open planned risk up to 1.5% for each product | F2 | |
| Q-49 ★ | How long may a Daily Pick be held, and how many at once? | Up to 5 sessions; up to 5 open | 5 sessions, 5 open | F2 | |
| Q-50 ★ | Should Daily Picks be long only? | Yes on the free tier; revisit after U1 | Long only | F2 | |
| Q-51 | What web address should the Google Cloud deployment use: a domain you own, or a free hostname? | A domain you own, for a stable certificate | Not chosen | F2 | |
| Q-52 | Use a language model for document extraction on the free tier? | No to start: parsers only. An open-source model on your own machine is upgrade step U7 | None | F1 | |
| Q-53 | If the always-free virtual machine is too small for the whole stack, pay for a slightly larger one, or cut scope to fit? | Decide when task T-10.8 has measured it | Stay free | F2 | |

## Agent questions

A coding agent adds a row here when it meets a choice that belongs to the owner (`AGENTS.md` §6).

| Date | Task | Question | Provisional choice made | Your answer |
|---|---|---|---|---|
| 2026-11-30 | T-1.3 | How recent must your sign-in be before you can clear the kill switch or save configuration? (Part of ⟨Q-44⟩; decision 0003) | 5 minutes (`security.reauth_max_age_s: 300`) | |
| 2026-11-30 | T-1.3 | Google cannot be asked to re-authenticate you, so "sign in again" means signing out of Google and back in with your passkey. Accept that, or add the app's own passkey check for sensitive actions (a later task)? (decision 0003) | Sign out of Google and back in | |
| 2026-11-30 | T-1.3 | Sign-in is refused unless Google's `amr` claim shows a passkey, security key, or one-time code. Google sends it only after your sign-in app is published, verified, and has the claim turned on, and "may not" send it even then. Keep this strict (you could be locked out until it is set up), or allow password-only sign-in with a permanent warning? (decision 0003) | Strict: refused without it | |
