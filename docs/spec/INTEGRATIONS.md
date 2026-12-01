# INTEGRATIONS v3 — Recommended External Services

- Status: draft v3.0, 2026-11-29. Part of the v3 spec set. Labels mean what `SPEC.md` §0 says.

## 1. How to read this

- These are **recommendations, not purchases**. Nothing here has been bought, connected, or tested.
- `[web-checked 2026-11-29: page]` means the fact was read on that vendor's or regulator's own page by a research pass on that date. Prices and plan contents change. Each must be re-read and marked `[verified]` at milestone M0 before money is spent or the spec relies on it.
- `[needs-check]` means it was not confirmed from a primary source.
- Every vendor sits behind an adapter (`SPEC.md` §23), so any choice here can be replaced.
- Where two candidates fit, the final choice is made by a **bake-off**: both run for 10 sessions and are compared on completeness, latency, and agreement with each other.
- Decided so far: the $763 tier after an evaluation ⟨Q-25 ✓⟩; no existing vendor accounts ⟨Q-26 ✓⟩; non-professional subscriber in the United States ⟨Q-07 ✓⟩; Google Cloud ⟨Q-41 ✓⟩; GitHub ⟨Q-46 ✓⟩.
- Still open and affecting choices here: your real broker ⟨Q-02⟩.

## 2. Summary

| Need | Recommended | Second source or fallback | Monthly price as checked |
|---|---|---|---|
| Real-time and historical bars, quotes, halts | Alpaca Algo Trader Plus **and** Massive Stocks Advanced (formerly Polygon); primary decided by bake-off | Databento Standard as a third, independent feed | $99 + $199 |
| Timestamped news | Benzinga News via Massive | Alpaca's included news feed as cross-check | $99 |
| Earnings dates, estimates, actuals | Benzinga Earnings via Massive | Financial Modeling Prep Premium | $99 (+ $69) |
| Company guidance | Benzinga Corporate Guidance via Massive | Language-model extraction from the filing (`SPEC.md` §8) | $99 |
| SEC filings | SEC EDGAR directly | sec-api.io as an optional faster alert | Free (+ $49) |
| Macro release schedule and values | BLS and Federal Reserve calendars | Financial Modeling Prep economic calendar | Free (in FMP plan) |
| S&P 500 membership, current and historical | Financial Modeling Prep | SPY and IVV daily holdings files | In FMP plan |
| VIX | Massive Indices Advanced | — | $99 |
| Market breadth | Computed in-house from the universe's bars | — | — |
| Paper broker | Alpaca Paper | Interactive Brokers paper, if your real account is there | Free |
| Language model for extraction | Claude API | — | Usage-based |
| Charts in the UI | TradingView Lightweight Charts | — | Free, with attribution |

## 3. Market data

**Recommendation:** run two independent feeds from day one — Alpaca Algo Trader Plus and Massive Stocks Advanced — and let the bake-off pick the primary. The two-feed rule exists because you will act on this with real money ⟨A-7⟩: one feed cannot tell you when it is wrong.

| Vendor | What was checked | Source |
|---|---|---|
| Alpaca | Free tier is IEX-only, 30 streaming symbols, and excludes the latest 15 minutes of history. **Algo Trader Plus, $99/month:** all US exchanges, unlimited symbols, 10,000 calls a minute. Historical bars, quotes, and trades since 2016. Streams include halt and resume `statuses` and limit-up/limit-down bands. Minute bars include pre-market trades. | `[web-checked 2026-11-29: docs.alpaca.markets/docs/about-market-data-api and /docs/real-time-stock-pricing-data]` |
| Massive (Polygon renamed 2025-10-30) | Stocks plans: Starter $29 (15-minute delayed, 5 years), Developer $79 (delayed, 10 years), **Advanced $199 (real-time, 20+ years, the only tier with quotes)**. Limit-band stream needs Advanced. Halt and resume indicators cover Nasdaq-listed names only. | `[web-checked 2026-11-29: massive.com/stocks, massive.com/docs/websocket/stocks/luld, massive.com/blog/polygon-is-now-massive]` |
| Databento | Historical is usage-priced. Live needs a subscription: **Standard $199/month** with 8+ years of minute bars, 1 year of top-of-book quotes; Plus $1,500/month. | `[web-checked 2026-11-29: databento.com/catalog/us-equities]` |

Why this pair:

- Alpaca is the cheaper real-time consolidated feed, covers halts on all exchanges, and is also the paper broker (§7).
- Massive has the longest history with quotes, and is the one place that also sells the index and Benzinga datasets used below.
- Their halt coverage differs (all exchanges against Nasdaq-only), so halts should come from Alpaca whichever feed is primary.

Limits to know: Alpaca history starts in 2016, which is enough for the 5-year target ⟨Q-16⟩. Massive pre-market coverage was not confirmed `[needs-check]`.

## 4. News

**Recommendation:** Benzinga News through Massive as the primary timestamped news source, with Alpaca's included news as a cross-check.

| Vendor | What was checked | Source |
|---|---|---|
| Benzinga via Massive | $99/month per dataset. News is real-time with history from 2009. | `[web-checked 2026-11-29: massive.com/partners/benzinga]` |
| Benzinga direct | No public price; licensing by contact only. | `[web-checked 2026-11-29: benzinga.com/apis]` |
| Alpaca news | REST and streaming, timestamps to the second, listed as included. Current documentation no longer names the provider or the history depth. | `[web-checked 2026-11-29: docs.alpaca.markets/reference/news-3]` |
| Massive bundled news | In every Stocks plan, history from mid-2016, but **updated hourly**. Not usable for intraday event timing. | `[web-checked 2026-11-29: massive.com/docs/rest/stocks/news]` |
| Finnhub | Free tier has 1 year of news. The only paid plan is $3,500/month. | `[web-checked 2026-11-29: finnhub.io/pricing]` |

If news is deferred ⟨Q-29⟩, PB2 can start on filing-based families alone, which need only EDGAR.

## 5. Earnings, estimates, and guidance

**Recommendation:** Benzinga Earnings and Benzinga Corporate Guidance through Massive, cross-checked against Financial Modeling Prep.

| Vendor | What was checked | Source |
|---|---|---|
| Benzinga Earnings via Massive | $99/month, history from 2011. | `[web-checked 2026-11-29: massive.com/partners/benzinga]` |
| Benzinga Corporate Guidance via Massive | $99/month, history from 2012. The guidance endpoint returns EPS and revenue ranges, prior ranges, announcement date and time, and an `updated` timestamp. | `[web-checked 2026-11-29: massive.com/partners/benzinga, docs.benzinga.com/api-reference/calendar-api/get-guidance.md]` |
| Financial Modeling Prep | Premium $69/month, Ultimate $139. Earnings calendar returns actual and estimated EPS and revenue with a last-updated field, 90-day range per call. **No guidance endpoint found.** | `[web-checked 2026-11-29: site.financialmodelingprep.com/pricing-plans]` |
| EODHD | Earnings calendar with before-open or after-close timing in the $59.99 plan. No guidance. | `[web-checked 2026-11-29: eodhd.com/pricing]` |

The structured guidance dataset matters: it gives PB1's key fact (guidance direction) from a parser instead of a language model. The model then only covers what the dataset misses.

Open risk: whether any of these keeps **point-in-time** history of estimates (what consensus was on the day, not as later revised) was not confirmed `[needs-check]`. It must be settled at M0, because a backtest on revised estimates overstates surprise signals.

## 6. SEC filings

**Recommendation:** EDGAR directly, as the text of record. Add sec-api.io only if measured detection delay misses the 60-second target (`SPEC.md` §20.1).

| Item | What was checked | Source |
|---|---|---|
| APIs | `data.sec.gov` submissions and XBRL endpoints need no key. Submissions update in under a second. | `[web-checked 2026-11-29: sec.gov/search-filings/edgar-application-programming-interfaces]` |
| Fair access | Maximum 10 requests a second. A User-Agent naming the requester and a contact address is required. | `[web-checked 2026-11-29: sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data]` |
| Fastest detection | The "latest filings" Atom feed, filterable by form type. | `[web-checked 2026-11-29: sec.gov/cgi-bin/browse-edgar?action=getcurrent]` |
| sec-api.io | Personal $49/month with a real-time stream; Business $199 adds full-text search. | `[web-checked 2026-11-29: sec-api.io/pricing]` |

The User-Agent needs a contact address. Which address to use is your decision at M0; it is sent to the SEC with every request.

## 7. Paper broker and real-broker connection

**Recommendation:** Alpaca Paper for the `BROKER_PAPER` venue.

| Broker | What was checked | Source |
|---|---|---|
| Alpaca Paper | Separate host and separate keys from live: paper trading is `paper-api.alpaca.markets`; the live trading and live broker hosts are listed in `config/forbidden_hosts.txt` `[verified 2026-11-30: docs.alpaca.markets/us/docs/authentication]`. Balance can be reset to any amount, so $100,000 is possible. Short selling supported. **Simulation limits:** ignores market impact, queue position, and fees; fills partially at random about 10% of the time. Paper-only accounts receive IEX data unless a data plan is added. | `[web-checked 2026-11-29: docs.alpaca.markets/docs/paper-trading]` |
| Interactive Brokers paper | The API needs a funded IBKR Pro account and the desktop gateway running. Paper fills are simulated from the top of the book. | `[web-checked 2026-11-29: interactivebrokers.com/docs/tws-api]` |
| Tradier sandbox | Data is delayed 15 minutes and paper fills use it. **Not suitable for intraday.** | `[web-checked 2026-11-29: docs.tradier.com/brokerage-api/overview]` |

- Read-only or scoped API keys at Alpaca are not documented `[needs-check]`. `SPEC.md` §15.3 therefore relies on a paper-host allow-list and a build scan, not on key scopes.
- **Your real broker** ⟨Q-02⟩ decides whether fills in the `ADVISORY` venue can be captured automatically. Until it is known, fill capture is manual. A connection is made only if that broker offers read-only access.
- **Day-trading rule.** FINRA replaced the pattern-day-trader designation and the $25,000 minimum with an intraday-margin standard effective 2026-06-04 `[web-checked 2026-11-29: finra.org/rules-guidance/notices/26-10]`. Whether Alpaca's paper account simulates the new standard is `[needs-check]`. v3 uses no leverage ⟨A-2⟩, so this affects only what your broker's own house rules require ⟨Q-03⟩.

## 8. Macro calendar

**Recommendation:** schedules from the publishing agencies; values and consensus from one vendor calendar.

| Source | What was checked | Source page |
|---|---|---|
| Bureau of Labor Statistics | A calendar file with release times in Eastern time. | `[web-checked 2026-11-29: bls.gov/schedule/news_release/bls.ics]` |
| Federal Reserve | FOMC calendar as a web page. A JSON file with times exists but is undocumented, so it cannot be the only source. | `[web-checked 2026-11-29: federalreserve.gov/monetarypolicy/fomccalendars.htm]` |
| FRED | Release dates through an API with a key; **dates only, no time of day**. | `[web-checked 2026-11-29: fred.stlouisfed.org/docs/api/fred/releases_dates.html]` |
| ISM | No feed found. Dates follow a rule (manufacturing on the 1st business day, services on the 3rd, 10:00 ET). | `[web-checked 2026-11-29: ismworld.org]` |
| Financial Modeling Prep | Economic calendar with previous, estimate, and actual values; access is limited below Premium. | `[web-checked 2026-11-29: site.financialmodelingprep.com]` |
| Trading Economics | $199/month with only 500 API requests a month. Not recommended. | `[web-checked 2026-11-29: tradingeconomics.com/api/pricing.aspx]` |

## 9. Constituents, VIX, and breadth

- **S&P 500 membership:** Financial Modeling Prep provides the current list and a history of dated additions and removals, from which point-in-time membership is rebuilt `[web-checked 2026-11-29: site.financialmodelingprep.com/developer/docs/stable/historical-sp-500]`. Cross-check daily against the published holdings files of the SPY and IVV funds.
- **Licensing:** S&P Dow Jones Indices' terms could not be read `[needs-check]`. Treat every constituent list as for internal use only and not for redistribution. This matters again when users are added.
- **VIX:** Massive Indices Advanced, $99/month, real-time. The cheaper $49 tier is 15 minutes delayed and too slow for an intraday trigger. **Both tiers list only "1+ year" of history** `[web-checked 2026-11-29: massive.com/pricing?product=indices]`. Backtests therefore use the prior-close VIX percentile and SPY-based triggers (`SPEC.md` §9.7). A source of longer daily VIX history is `[needs-check]`.
- **Breadth:** no vendor feed was found. It is computed in-house from the universe's own bars (`SPEC.md` §6.4), which needs no extra data.

## 10. Research cross-check tool (optional)

Hosted backtest services that an AI assistant can query exist; the article reviewed on 2026-11-29 described one (QuantGPT, $49/month, daily prices with delisted companies from 1998, by its own account). `[needs-check: only a promotional article was read; the product was not tested]`

- **Permitted use:** cross-checking a daily-horizon premise pre-screen (`SPEC.md` §9.8).
- **Not permitted:** its output is never gate evidence, since the engine cannot be audited and it has no intraday data as far as was shown. It is never connected to a broker from this system.
- The article itself lists data caveats that matter for earnings tests: some fundamentals rows carry the quarter-end date instead of the filing date, and restated figures replace the originals.
- Decided ⟨Q-47 ✓⟩: not used. Daily bars from §3 are enough for the pre-screen. The limits above are kept on record in case that changes.

## 11. Language model for extraction

**Recommendation:** the Claude API, behind the language-model adapter, for Tier C extraction (`SPEC.md` §8).

- **Model:** `claude-opus-5-5` as the default. A cheaper tier (`claude-sonnet-5-5`, `claude-haiku-5-5`) is a cost decision for you ⟨Q-18⟩, and any change of model must re-pass the gold-set gate before its output is used.
- **Prices** from a reference table dated 2026-11-03, per million input and output tokens: Opus 5.5 $4 / $20; Sonnet 5.5 $2 / $10; Haiku 5.5 $0.10 / $0.50 `[needs-check: confirm on the current pricing page]`.
- **Structured outputs** constrain each response to the extraction schema.
- **Batch processing** for the historical backfill is asynchronous and half price.
- **Prompt caching** suits this work, because the instructions and schema repeat on every call.
- **Two design consequences already in the spec:**
  - Current models do not accept sampling settings such as temperature, so identical reruns cannot be assumed. `SPEC.md` §8.2 gets determinism from storing each output once.
  - A response can be declined. A declined response is treated as an abstain.
- Evidence quotes are ordinary schema fields checked by this system's own code against the document text.
- Data-handling and retention terms for filings and news text sent to the model are `[needs-check]` ⟨Q-18⟩.

Monthly usage cost depends on document volume and is estimated at M2 from a measured sample.

## 12. Platform services

The cloud is decided: Google Cloud ⟨Q-41 ✓⟩. The other services were not part of the 2026-11-29 research pass, so each is given as criteria, not a product `[needs-check]`, and the choices are yours ⟨Q-44⟩ ⟨Q-33⟩.

| Need | Criteria |
|---|---|
| Cloud | **Google Cloud**, a US East region. Needed from it: managed PostgreSQL with multi-zone failover and point-in-time recovery, object storage, and a secrets manager `[needs-check: confirm the specific services and their limits at M0]` |
| Identity | A managed OpenID Connect provider supporting passkeys and one-time codes. Free tier: **Google sign-in** (`FREE-TIER-PLAN.md` §10). Verified facts: issuer `https://accounts.google.com` or `accounts.google.com`; keys at `https://www.googleapis.com/oauth2/v3/certs`; signing algorithm RS256; `sub` is the stable user id. The `amr` claim (values `hwk`, `swk` such as a passkey, `sms`, `tel`, `mfa`, `pwd`) and the `auth_time` claim are sent only when requested and turned on: the app must be published and verified, then *Authentication strength claims* and *Session age claims* turned on under Google Auth Platform → Settings → Advanced Settings. `amr` "may not be present even when requested". Google does not support re-authentication requests; `auth_time` is the user's last sign-in to their Google Account on that device or browser (decision 0003) `[verified 2026-11-30: developers.google.com/identity/openid-connect/openid-connect, accounts.google.com/.well-known/openid-configuration, developers.google.com/identity/siwg/security-bundle]` |
| Alerts | Web push from the application itself; a text-and-voice provider for P1 escalation; an optional chat webhook |
| Monitoring | Error tracking, metrics and logs, and an **external** heartbeat monitor that is independent of the main cloud account |
| Charts | TradingView Lightweight Charts, version 5.3.0, Apache-2.0 licence. The licence notice and a link to tradingview.com must be shown; the library's `attributionLogo` option satisfies the link `[web-checked 2026-11-29: github.com/tradingview/lightweight-charts]` |

## 13. Budget tiers

Data subscriptions only, at the prices checked above ⟨Q-25 ✓⟩. Cloud hosting, identity, text and voice alerts, monitoring, and language-model usage are extra and are not priced here `[needs-check]`.

| Tier | Contents | Per month | Fit |
|---|---|---|---|
| Lean | Alpaca Algo Trader Plus $99; FMP Premium $69; Massive Indices Advanced $99 | **$267** | Research and build only. It has one market-data feed, so it does **not** meet the two-feed rule and cannot be used from G8 onward. News comes from Alpaca's feed; guidance comes from extraction only |
| Recommended | Alpaca Algo Trader Plus $99; Massive Stocks Advanced $199; Massive Indices Advanced $99; Benzinga News $99, Earnings $99, Guidance $99; FMP Premium $69 | **$763** | Meets every rule in the spec |
| Resilient | Recommended, plus sec-api.io Personal $49 and Databento Standard $199 | **$1,011** | A third independent feed and faster filing alerts |

**Chosen (revised 2026-11-30):** start on the free tier and add paid sources step by step ⟨Q-25 ✓⟩ ⟨A-10⟩. The free sources are in `FREE-TIER-PLAN.md` §5 and the upgrade ladder in §12 there. The tiers above remain the reference for what each paid step costs.

### Evaluating before committing

No vendor here offers a free trial of its paid plan, and none refunds or prorates. All bill month to month and can be cancelled. So an evaluation is **one paid month**, and it is not refundable.

| Vendor | Trial of the paid plan | Billing and cancellation | Free tier for a first look | Source |
|---|---|---|---|---|
| Alpaca | None found `[needs-check]` | Monthly in advance, renews automatically, cancel any time; no obligation to refund | IEX-only real-time, 30 streaming symbols, no latest 15 minutes of history | `[web-checked 2026-11-29: files.alpaca.markets/disclosures/library/TermsAndConditions.pdf (file dated 2021), docs.alpaca.markets/docs/about-market-data-api]` |
| Massive | None on individual plans | Monthly, no minimum term, cancel any time, access runs to the period end; non-refundable. Annual billing is 20% cheaper but locks the term | End-of-day only, 2 years, 5 calls a minute; no quotes or streaming | `[web-checked 2026-11-29: massive.com/knowledge-base/article/does-massive-offer-free-trials, massive.com/legal/individuals-terms-of-service]` |
| Financial Modeling Prep | None listed | Monthly, cancel any time, effective at the period end; non-refundable | 250 calls a day, end-of-day, 5 years | `[web-checked 2026-11-29: site.financialmodelingprep.com/pricing-plans, site.financialmodelingprep.com/terms-of-service]` |
| Databento (Resilient tier only) | None; a $125 signup credit valid for 6 months | Monthly; non-refundable and not prorated | None for live data | `[web-checked 2026-11-29: databento.com/pricing, databento.com/docs/faqs/usage-pricing-and-data-credits]` |

Evaluation plan:

1. **Free look, a few days, no cost.** Open the free tiers of Alpaca, Massive, and Financial Modeling Prep to check the API shape, data formats, and documentation. These tiers have no real-time consolidated data and no quotes, so they cannot judge feed quality.
2. **One paid month on monthly billing, $466.** Alpaca Algo Trader Plus, Massive Stocks Advanced, Massive Indices Advanced, and FMP Premium. The 10-session bake-off fits inside the month. Cancel any plan that fails before it renews.
3. **No annual billing during evaluation.**
4. The news, earnings, and guidance datasets ($297 together) are added at M2, each for a single month first.

## 14. Not verified — settle at M0

1. Point-in-time history of earnings estimates at any vendor (§5).
2. S&P Dow Jones Indices licensing terms for constituent data (§9).
3. Read-only or scoped API keys at Alpaca (§7).
4. Whether Alpaca's paper account simulates the intraday-margin standard (§7).
5. Alpaca's news provider and history depth (§4).
6. Massive pre-market coverage (§3).
7. A source of long daily VIX history (§9).
8. A machine-readable ISM calendar (§8).
9. Current Claude API prices and data-retention terms (§11).
10. Every platform service in §12.
11. Each vendor's non-professional subscriber agreement, now that your status is known ⟨Q-07 ✓⟩.
12. Whether Alpaca offers any trial of its paid data plan, and whether its 2021 terms document is still current (§13).
