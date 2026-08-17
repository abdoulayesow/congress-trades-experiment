# CapTrader Dashboard — Design Doc

Authored 2026-06-04. Locks the decisions made in conversation before any code lands in `dashboard/`. Subsequent changes go through normal CH-style discussion, not silent edits to this doc.

---

## Purpose

A small, glanceable, read-only mirror of the CapTrader bot — for the operator (you) to check on the bot from phone or laptop without wading through Alpaca's UI.

Non-goals:
- **No trade actions.** Dashboard exposes zero write paths to Alpaca. Only the bot touches the broker. (Per the full-automation principle.)
- **Not multi-user.** Single operator. No invites, no roles.
- **Not a charting platform.** A sparkline is enough. If we want real charts later, that's its own decision.

---

## Decisions (locked 2026-06-04)

| Thread | Choice | Rejected |
|---|---|---|
| **Repo** | `trader/dashboard/` subdir | Separate `~/projects/captrader-dashboard` (no second remote to manage) |
| **Visual** | Terminal / Mono — JetBrains Mono throughout | Editorial serif (Fraunces+Inter), Modern Geometric (Geist) |
| **Hierarchy** | Dense above-fold: status + last event + equity/today + cash/invested + 30d sparkline + positions | "Pick one focal point" framings |
| **Auth** | Magic link via Resend; allowlist of one email | Single password, Telegram OTP, Passkey/WebAuthn |
| **Storage** | Vercel KV. Bot pushes from Omen after each scan. Zero Alpaca keys in Vercel. | Bundled JSON, Cloudflare Tunnel to Omen, dashboard-fetches-Alpaca-directly |

The standalone `~/projects/captrader-dashboard/` v0 scaffold (commit `3bf596e`) will be **discarded** once the rebuild lands. Don't try to port it — visual + auth + storage all differ enough that a clean rebuild is faster than refactoring.

---

## Architecture

```
  ┌──────────────────────┐
  │  Omen (Python bot)   │
  │  - SQLite captrader  │
  │  - Alpaca paper API  │
  │  - scripts/push_state.py
  └──────────┬───────────┘
             │  HMAC-signed POST   (≤10× per day)
             ▼
  ┌──────────────────────┐    write    ┌──────────────────────┐
  │  /api/state          │ ──────────▶ │  Vercel KV (Upstash) │
  │  on Vercel           │             │  key: captrader:state│
  └──────────────────────┘             └──────────┬───────────┘
                                                  │ read (revalidate 5s)
                                                  ▼
  ┌──────────────────────┐                ┌──────────────────────┐
  │  Operator (you)      │  magic link    │  Next.js on Vercel   │
  │  Email client        │ ◀────────────▶ │  captrader.          │
  │                      │   click+cookie │  example.com         │
  └──────────────────────┘                └──────────────────────┘
                              ▲
                              │ Resend
                              │ transactional email
```

**Key invariants:**
- Bot is the single source of truth. Vercel just renders what the bot pushed.
- Alpaca credentials live ONLY on the Omen. Vercel has zero Alpaca exposure.
- If the bot stops pushing, the dashboard shows last-known state + a stale-data warning. No silent freshness lies.

---

## Visual system

- **Font:** `JetBrains Mono`, weights 400/500/600/700. Used for everything — headers, body, numerals, labels. Loaded via `next/font/google`.
- **Color tokens (Tailwind names):**
  - `gold-500` `#d4af37` — accents, highlights, key brand moments
  - `mint-400` `#7fb685` — positive deltas, PASS states
  - `coral-400` `#e0876b` — negative deltas, FAIL/WARN states
  - `slate-400` `#6b7a8f` — neutral / informational
  - `ink-50…950` — grayscale text/background ramp (warm-cool neutral)
  - Background: layered dark gradient (`#070706 → #14140f → #1a1a14`) with subtle gold radial in upper left + 3.5% noise grain
- **Separators:** unicode box-drawing chars `─ │ ┌ ┐ └ ┘ ═ ╔ ╗ ╚ ╝`. Used liberally — they're the visual rhythm of a terminal layout.
- **Tabular alignment:** all numeric data uses `font-variant-numeric: tabular-nums` so columns line up.
- **Spacing:** 4px grid. Generous vertical whitespace between sections but tight inside.
- **Motion:** intentionally minimal. One subtle cursor-blink on the equity number (cursor "█" after the value). No card-hover lifts, no shimmer skeletons, no fade-ins. Loading uses an ASCII spinner (`⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏`). Errors flash once in coral, then settle.
- **Cursor:** custom block cursor `█` element on the most prominent live number, blinking 1.2s.
- **Width:** `max-w-4xl` desktop, full-width phone. 80-char line target.

The aesthetic is "private quant terminal" — feels intentional, has character, doesn't look like a generic SaaS dashboard.

---

## Page composition

### Above the fold (~14 lines, fits on phone)

```
> CAPTRADER · paper · sync 4s              [⎋]
═════════════════════════════════════════════
STATUS  [OK] active · 0 restarts · GATE_B PASS
LAST    MRVL stop @ $286.33  +$8,852    2h ago
─────────────────────────────────────────────
EQUITY  $117,340.85    TODAY  +$2,107  +1.83%
CASH    $117,340.85    INVESTED  $0.00  (flat)
        ▁▁▂▂▃▃▄▄▅▅▆▆▇▇█▇█▇▇█▇▇█▇▇█▇▇█▇█
        cumulative +20.4% · 30d equity curve
─────────────────────────────────────────────
POSITIONS  0 (flat)
─────────────────────────────────────────────
```

When positions exist, the POSITIONS row inlines a one-line per-position summary with a 14-bar sparkline of unrealized P&L:

```
POSITIONS  1 open
  MRVL  146 @ $167.39 → $283.10  +$17,022  ▁▂▃▅▇█  trail 10.28%
```

### Below the fold

In order:
1. **Activity feed** — last 14 days of fills. Each row: timestamp · symbol · direction · qty · avg price · realized P&L (if exit). Collapsible details (order ID, type, reflection link).
2. **Change Hypotheses** — `[OPEN]` `[CONFIRMED]` `[REJECTED]` status pill + id + title + verdict-due + one-line note.
3. **Status detail** — config hash, service uptime, NRestarts, last scan duration, test count, next scheduled scan ETA.
4. **Equity history detail** — larger (24-col) sparkline + table of last 30 daily closes.

### Empty states (terminal-appropriate)
- No positions: `POSITIONS  0  (flat — bot scanning)`
- No activity: `ACTIVITY  (no fills in last 14 days)`
- All CH closed: `CH        (none open)`

### Error states
- KV unreachable: red banner at top: `! state stale — last sync 14m ago`
- Bot push hasn't fired in >2× expected interval: amber: `! bot may be down — last push 4h ago`

---

## Auth flow — magic link

```
1.  Operator types email at /login
    POST /api/auth/magic  { email }

2.  Server-side:
    - if email NOT in ALLOWED_EMAILS → return 200 anyway (avoid email enumeration)
    - else: generate one-time token (jose JWT, 5min expiry, sub=email, jti=uuid)
    - rate-limit by email via KV: if <60s since last → 200 (silent)
    - else: store jti in KV with TTL=5min (so token can be invalidated on use)
    - send Resend email:
        "Sign in to CapTrader"
        "Click within 5 minutes: https://captrader.example.com/api/auth/verify?token=..."
    - return 200 { ok: true } (always)

3.  Operator clicks link → /api/auth/verify?token=...
    - verify JWT signature + expiry
    - check jti still in KV (single-use)
    - delete jti from KV (consume)
    - sign 7-day session JWT, set httpOnly secure SameSite=lax cookie
    - 302 redirect to /

4.  Subsequent requests: middleware.ts checks cookie. Valid → through. Invalid → /login.

5.  Logout: POST /api/auth/logout → cookie cleared (maxAge=0).
```

**Why allowlist + silent-on-failure:** prevents email enumeration. Random people can request links but learn nothing about whether your email is registered. Operator gets emails; nobody else does.

**Token lifetimes:**
- Magic link token: 5 min (one-shot, JTI tracked in KV)
- Session cookie: 7 days
- `JWT_SECRET` rotation invalidates all in-flight sessions.

**Rate limiting:** 1 magic link per email per 60s, via KV counter.

---

## Storage flow — bot push to KV

**Schema in KV** (single key `captrader:state`):

```json
{
  "schema_version": 1,
  "pushed_at": "2026-06-04T22:00:03.412Z",
  "pushed_by": "captrader-omen",
  "mode": "paper",
  "phase": "Phase 1-extended · Gate B cleared",
  "config_hash": "6a44f4aa185a93df",
  "tests": { "passed": 397, "total": 397 },
  "service": {
    "status": "active",
    "pid": 1811956,
    "restarts": 0,
    "started_at": "2026-06-01T19:35:54Z",
    "uptime_seconds": 268_889
  },
  "account": {
    "equity": 117340.85,
    "last_equity": 115233.35,
    "cash": 117340.85,
    "buying_power": 234681.70,
    "currency": "USD"
  },
  "positions": [],
  "open_orders": [],
  "recent_fills": [ /* last 14 days */ ],
  "gate_a": { "passed": true, "missing": [] },
  "gate_b": { "passed": true, "completed": 2, "required": 1 },
  "scans": { "times": ["09:35 ET", "13:00 ET"], "next_run": "2026-06-05T13:35:00Z" },
  "ch": [ /* CH-005, 018, 019, ... */ ],
  "equity_history": [ /* 30 daily closes: [iso_date, equity_usd] */ ]
}
```

**Bot side** (`scripts/push_state.py`, invoked by the scheduler):
- Loads SQLite + queries Alpaca via existing modules (no new broker code)
- Builds the JSON above
- Computes HMAC-SHA256 over body using `PUSH_SECRET` (env)
- POST `https://captrader.example.com/api/state` with `X-Captrader-Signature: <hmac>` header
- 200 → INFO log; non-200 or timeout → WARN log, do NOT block the scan. The dashboard will surface staleness on its own.

**Push triggers** (from `main.py`):
- On bot startup (right after scheduler arms)
- After each scan completes (success or fail — we want failures visible too)
- After each order place / fill detected via reconciler
- On graceful shutdown (`mode: shutting-down` so dashboard shows it)

Expected push rate: 4–10/day. KV free tier covers 30k commands/day → 3000× headroom.

**Vercel side** (`/api/state`):
- Validates HMAC header against `PUSH_SECRET`
- Validates schema (Zod or hand-rolled)
- Writes to KV under `captrader:state`
- 200 `{ ok: true }` or 4xx with reason

Dashboard reads with `revalidate: 5`. Fresh data within ~5s of a push.

---

## Repo layout (subdir migration)

```
trader/
├── main.py · core/ · data/ · strategy/ · ai/ · execution/ · monitoring/  (existing bot)
├── tests/                                                                  (existing)
├── docs/
│   ├── DASHBOARD_DESIGN.md       ← this file
│   └── … other docs
├── scripts/
│   └── push_state.py             ← NEW: bot-side push to Vercel
└── dashboard/                    ← NEW subdir, Vercel Root Directory
    ├── package.json
    ├── next.config.ts
    ├── tsconfig.json
    ├── tailwind.config.ts
    ├── middleware.ts
    ├── app/
    │   ├── layout.tsx · globals.css · page.tsx
    │   ├── login/page.tsx
    │   ├── api/auth/magic/route.ts
    │   ├── api/auth/verify/route.ts
    │   ├── api/auth/logout/route.ts
    │   └── api/state/route.ts            (HMAC-validated POST)
    ├── components/                       (terminal-style)
    ├── lib/
    │   ├── auth.ts (magic link helpers)
    │   ├── kv.ts (Vercel KV client wrapper)
    │   ├── state.ts (read state from KV + types)
    │   ├── email.ts (Resend client)
    │   └── format.ts
    └── README.md
```

`.gitignore` additions at trader root: `dashboard/node_modules` `dashboard/.next` `dashboard/.vercel`.

---

## External setup required BEFORE we build

You'll need to do these in browser/CLI; I can't:

1. **Sign up for Resend** at https://resend.com → grab API key. Free tier (3k emails/month) covers our ~10/month easily.
2. **Create a GitHub repo** is no longer needed — pushing to your existing trader repo handles it.
3. **Vercel project** — at https://vercel.com → Import → pick your trader repo. Set **Root Directory** = `dashboard/`. Don't deploy yet.
4. **Vercel KV** — Vercel dashboard → Storage → Create Database → KV → link to the project. Vercel auto-injects `KV_REST_API_URL` + `KV_REST_API_TOKEN`.
5. **DNS** — when Vercel project exists, add domain `captrader.example.com`. Vercel will show a CNAME (probably `cname.vercel-dns.com`). Add it at your DNS provider for `example.com`.

These can wait until I'm ready to deploy. Steps 1–2 only need to happen before the first deploy.

**Env vars** (set in Vercel project → Settings → Environment Variables):

| Var | Where it comes from |
|---|---|
| `JWT_SECRET` | `openssl rand -base64 48` |
| `PUSH_SECRET` | `openssl rand -base64 48` (also set on Omen) |
| `RESEND_API_KEY` | resend.com dashboard |
| `RESEND_FROM` | e.g. `CapTrader <noreply@example.com>` (must verify domain in Resend) |
| `ALLOWED_EMAILS` | `operator@example.com` |
| `KV_REST_API_URL` | auto-injected by Vercel KV |
| `KV_REST_API_TOKEN` | auto-injected by Vercel KV |
| `NEXT_PUBLIC_APP_URL` | `https://captrader.example.com` |

On Omen (`trader/.env`):

| Var | |
|---|---|
| `DASHBOARD_PUSH_URL` | `https://captrader.example.com/api/state` |
| `DASHBOARD_PUSH_SECRET` | same value as Vercel's `PUSH_SECRET` |

---

## Implementation order

1. Add `dashboard/` subdir scaffold (fresh — don't port v0). Tailwind, fonts, base styles, ink/gold tokens.
2. `lib/kv.ts` + `lib/state.ts` — KV client + state types.
3. `lib/auth.ts` + `lib/email.ts` — magic link sign/verify, Resend wrapper.
4. `middleware.ts` — cookie gate.
5. Auth pages + routes: `/login`, `/api/auth/magic`, `/api/auth/verify`, `/api/auth/logout`.
6. `/api/state` ingestion route (HMAC validate, schema validate, write to KV).
7. Dashboard page: terminal-style components — Header, StatusLastRow, EquityRow, SparklineRow, PositionsRow, ActivityFeed, CHList, StatusDetail.
8. `scripts/push_state.py` on the bot side + wire into `main.py` scheduler (post-scan + startup + on-fill + on-shutdown).
9. Local smoke test: typecheck, build, run `next start`, simulate a push via curl with valid HMAC, verify dashboard renders.
10. Deploy to Vercel + DNS + verify magic link delivery + verify bot push lands.
11. Delete `~/projects/captrader-dashboard/` standalone.

---

## Open questions — resolved 2026-06-05

| Question | Resolution |
|---|---|
| Allowlisted email | `operator@example.com` only. Non-allowlisted requests return 200 silently (no enumeration). |
| Resend sender | `noreply@example.com` — SPF/DKIM/DMARC TXT records added by operator at DNS provider. |
| PWA manifest | **Yes** — `public/manifest.json`, favicon + PWA icon share the same `favicon.svg` asset rendered at multiple sizes. |
| Light theme | **Skip** — terminal/mono is dark-only. Can flip later. |
| Timezone | **ET for absolute trading times** ("09:35 ET", "13:00 ET"), **"X ago" for relative recency**. |
| Equity history | **NEW SQLite table** `equity_snapshots(date PK, equity, created_at)`. Populated `INSERT OR IGNORE` on each `cycle_end`. Bot pushes the last **90 daily closes** (operator-confirmed) so the dashboard can render 7/30/90d toggles client-side. |

## Added 2026-06-05 — new operator requirements

### Logo

Operator will provide a logo asset (deferred — fallback in place).

- **Header** — `components/Header.tsx` has a logo slot. Renders the asset if present; falls back to the text mark `> CAPTRADER` so build never blocks on the asset arrival.
- **Favicon** — `public/favicon.svg` placeholder ships now (a gold `>` glyph on dark). Replace when logo is ready.
- **PWA icon** — same asset as favicon, referenced in `public/manifest.json`.
- **iOS apple-touch-icon** — 180×180 PNG; not bundled (would 404 with placeholder). Re-add `apple-touch-icon.png` + the manifest entry + the `apple` icon in `app/layout.tsx` when the logo is ready. See `dashboard/public/README.md`.

### Duration filter

Range toggle row `[ 7d ] [ 30d ] [ 90d ]` applies to BOTH the activity feed AND the equity sparkline.

- Bot pushes a **90-day slice** of recent fills + equity history.
- Dashboard filters client-side via `lib/range.ts` (`parseRange` + `filterByRange`).
- State persisted to URL as `?range=Nd`, so a bookmarked view restores.
- Default: 30d. Allowed values: 7, 30, 90.
- See `components/RangeToggle.tsx`.

### Paper vs live differentiation (mode-flip palette)

Server-rendered from `state.mode`:

| Mode | Palette | Header badge | Warning stripe |
|---|---|---|---|
| `paper` | gold accent · mint positive · coral negative | small `paper` text | none |
| `live` | crimson accent · mint positive · crimson-light negative | persistent `[LIVE · real money]` badge bordered in crimson | 45°-stripe band at top of viewport |

Implementation: `<html data-mode={state.mode}>` set in `app/layout.tsx`; CSS variables flipped in `app/globals.css` under `[data-mode="live"]`. The warning-stripe band is a `body::before` pseudo-element using `repeating-linear-gradient`.

## Resolved deviations from this doc

- **Revalidate cadence:** raised from 5s to **15s** to stay safely under Vercel KV free-tier (30k reads/day) with always-on tabs. Documented in CH-020. Bot push rate unchanged.
- **CH parser:** the `docs/CHANGE_HYPOTHESIS.md` is freeform markdown; parsed defensively (`### CH-NNN:` headers + look-ahead for bolded `Status:` / `Date:` metadata). Entries that fail to parse are skipped, not fatal.
- **Test count source:** `scripts/push_state.py` reads `tests_passed` / `tests_total` from `system_state` with fallback constants. Operator bumps the constants (or sets via `set_system_state`) when adding tests.

## Original 6 open questions (now resolved above)

Retained for traceability — see "Open questions — resolved 2026-06-05" above.

- ~~Allowlisted email~~ — answered.
- ~~Sender domain for Resend~~ — answered.
- ~~PWA / Add-to-Home-Screen~~ — answered (yes).
- ~~Light theme~~ — answered (skip).
- ~~Timezone in UI~~ — answered (ET + relative).
- ~~Equity history granularity~~ — answered (30d → 90d daily, dashboard filters).

---

## Cost

- Vercel Hobby: $0
- Vercel KV: $0 (free tier 30k commands/day; we use <50)
- Resend: $0 (free tier 3k emails/month; we use <50)
- DNS: whatever `example.com` already costs you

Total ongoing: $0/month.
