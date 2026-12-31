# Project Research Summary

**Project:** FinLedger (fintrack-ai)
**Domain:** Offline-first pairwise friend money ledger — Flutter mobile app, Android-first, India, solo dev, zero-infra v1
**Researched:** 2026-10-24
**Confidence:** MEDIUM-HIGH

## Executive Summary

FinLedger is a pairwise friend money ledger — the Splitwise settle-up model scoped to one friend at a time, India-first (INR/UPI), built solo with zero infrastructure in v1. The research converges on a clear pattern that every serious product in this category (Splitwise, Tricount, OkCredit) plus the offline-first engineering literature agrees on: **the local database is the single source of truth, entries are append-only immutable events, and the net balance is always derived (`SUM`), never stored.** Overwriting or caching a "current balance" is the generalized form of the user's own forgetting-pain and the #1 ledger architecture mistake. Flutter is validated on evidence, not just preference: ~46% cross-platform share, a Drift-grade streaming SQLite ORM (strongest in class for offline relational tooling), and Google Pay itself is Flutter-built.

The recommended stack is Flutter 3.47 + Drift 2.35 (SQLite ORM with reactive `watch()` queries) + Riverpod 3 (providers wrap Drift streams 1:1) + money2 (INR, fixed-decimal, mandates integer minor units) + go_router. Architecture is 4 layers with pure-Dart money math, one `LedgerRepository` as the only read/write path (all invariants + transactions live there), and a reserved sync slot **behind** the repository for a future milestone. The evidence-settled home screen is **balances-first and deterministic**: a per-friend net-balance list under a "you are owed / you owe" summary, with a single quick-add FAB — always landing here, never reopening the last screen (a documented Splitwise flaw we deliberately avoid).

The dominant risks are all *data-model* risks that must be locked in Phase 1, before any UI: (1) floats/doubles for money → silent paise drift; (2) stored mutable balances → irreconcilable corruption; (3) mutable entries (naive edit/delete) → broken trust and ghost balances; (4) retrofitting sync-shape later (UUID keys, UTC timestamps, tombstones) → data migration disaster across every device; (5) Drift migration bricking installs. Every pitfall except data loss is cheap to recover from precisely because entries stay append-only — that single decision is the theory of this research. The "build sync now" temptation is explicitly rejected: sync is a later milestone, and the Phase 1 schema makes it near-free *later* without any sync code in v1.

## Key Findings

### Recommended Stack

All versions verified live on pub.dev/official pages on the research date. Full detail in `.planning/research/STACK.md`.

**Core technologies:**
- **Flutter 3.47.0 (stable)** — app framework; ~46% cross-platform share, best-in-class offline relational tooling, free future iOS path
- **Drift 2.35.3** — local SQLite ORM, the heart of v1; reactive stream queries mean balances auto-update on write; built-in migrations + migration tests
- **flutter_riverpod 3.4.3** — state management; consensus default 2026; providers wrap Drift streams 1:1
- **money2 6.3.0** — money parse/format/settle math; INR, fixed-decimal, banker's rounding; docs mandate integer minor units at rest
- **go_router 18.1.1** — navigation; ShellRoute fits bottom-nav phone-first app
- **Supporting:** sqlite3_flutter_libs, drift_dev (pinned to drift's minor), uuid (UUIDv7, time-ordered — sync-merge foresight), share_plus; optionally sqflite_sqlcipher deferred post-v1

**Stack-level data-model decisions (from day one, zero cost now, priceless later):**
1. Append-only entry table — both pay directions are rows; adjustments are new rows
2. INTEGER paise columns — never `double`/REAL; money2's own storage mandate
3. UUIDv7 primary keys — NOT autoincrement ints; later device merge without ID remap
4. Derived balances only — signed net always from `SUM`; no stored balance column

**Deliberately rejected:** Isar/Hive (abandoned/stalled), raw sqflite, React Native (no Drift-grade ORM; ecosystem/hiring irrelevant for solo), native Kotlin (zero iOS path), GetX, ANY backend in v1, Firestore as future sync store (NoSQL fights signed-ledger aggregation). Future sync sketch (do NOT design now): Supabase (Postgres+RLS) + PowerSync (first-party `powersync_drift` integration), or Firebase only if Google's lowest-friction realtime path is desired with lock-in accepted.

### Expected Features

Full evidence tables in `.planning/research/FEATURES.md`.

**Settled question — home screen:** *Balances-first deterministic home* wins on converging evidence (Splitwise, Tricount 17M users, OkCredit's Indian khata model all use it; Venmo's feed-home requires network effects a solo app lacks; GPay validates people-as-first-class rows). One persistent FAB fanning into the two entry directions. Complexity: S. The one differentiator explicitly demanded by the user is thereby decided.

**Must have (v1 table stakes):**
- Signed per-friend net balance, both directions first-class (not negative hacks)
- Per-friend history (expense vs payment rows visually distinct)
- Payments/settlements as their own entry type along expenses
- Partial settlement: pre-filled with balance, editable; "fully settled" marker at zero
- Quick-add FAB + ≤10s entry form with a direction toggle ("I paid" ↔ "They paid me back")
- Friend CRUD (name-only creation; archive-not-delete), edit/delete entry with visible correction note
- Offline-first local persistence, INR default, empty-state guidance, no signup/caps/ads

**Should have (v1.x differentiators):**
- Settle via UPI deep-link out (`upi://pay?pa=…&am=…`) — pre-fills friend's UPI app; zero payment processing/compliance
- Share-balance text via OS share sheet (WhatsApp norm, replaces server reminders)
- CSV export / backup-restore, search with friend filter

**Defer (v2+, explicit anti-features):** real-time shared-ledger sync (later milestone, PROJECT.md out of scope), groups/multi-party + simplify-debts (different data model; simplify is a no-op for 2 parties), in-app payment processing (PSP/KYC fatal for solo), auto-reminders to friends (abuse-prone), personal expense analytics (old Django scope — separate product), recurring expenses, multi-currency, receipt OCR/Categories, PDF statements, social feed.

### Architecture Approach

Offline-first ledger apps converge on one shape, prescribed identically by Flutter's official offline-first docs and Android's data-layer guide: **local DB is the SSOT, the UI never bypasses it, and later capabilities (sync, backup, export) attach around the repository boundary.** v1 omits the network data source entirely — the pattern collapses to its happy case. Full detail in `.planning/research/ARCHITECTURE.md`.

**Major components:**
1. **Presentation** (Flutter screens) — render data, dispatch intents; never touch Drift
2. **State** (Riverpod providers) — `StreamProvider` wrapping Drift `watch()` for data; `Notifier` for commands only
3. **Domain** (pure Dart, zero Flutter deps) — `Money` (int paise), `EntryDirection`, `LedgerMath`; where floats die and arithmetic is unit-tested
4. **Data** (`LedgerRepository`, a Drift DAO) — THE single read/write path; invariants (positive amounts, timestamps, tombstones) enforced in one transaction; the future SyncEngine becomes just another caller of the same methods

**Core patterns:** (a) DB-as-SSOT with reactive read pipeline — Drift `.watch()` → StreamProvider, zero cache invalidation, balances are a pure function of entries; (b) single-writer repository with transactional invariants; (c) append-only event rows + soft-delete tombstones + client-generated UUIDs + UTC timestamps — a sync-shaped schema at zero serverless cost (validated by the same-domain hisab open-source tracker).

**Key anti-patterns to avoid:** network-first mental model; materialized balance column in v1 (cache only if ever, structurally); floats or sign-smuggled amounts for money; hard deletes/auto-increment PKs; screens reading Drift directly or duplicating write logic.

### Critical Pitfalls

Full catalog (10 critical + debt/integration/UX tables + "looks done but isn't" checklist) in `.planning/research/PITFALLS.md`.

1. **Float money (paise drift)** — the archetypal silent ₹-corruption; parse input from text as integer parts, never `double.parse` ×100 (₹450.75 → 45074 bug). Lock in Phase 1 before any UI; retrofit means migrating every row.
2. **Stored mutable balance as source of truth** — balance column/running-balance rows/derive-and-cache out of transaction all silently diverge, and the diverged number is money. Balance is always `SUM(direction-adjusted paise)`; if a cache ever exists, it must be same-transaction updated and reconcile-tested.
3. **Mutable entries** — financial-domain consensus (Modern Treasury, Square's Immutable Books): a correction is a void/reversal entry, history stays visible; only pending (<~1min) entries allow true delete.
4. **Sync creeper** — both failure modes (building sync in v1; zero sync-shape groundwork) lose; the middle path is cheap: UUIDv7 PKs, UTC timestamps, tombstones, `updated_at` from row #1, no server/auth code. Cut any pre-MVP item naming "sync/server/account".
5. **Drift migration bricking installs** — guided migrations (`make-migrations`), schema snapshots every bump, migration tests for every supported upgrade path, never destructive fallbacks. Also: data loss on device change — make an explicit backup-posture decision (Auto Backup w/ `dataExtractionRules` vs privacy-hard + mandatory in-app export); never neither.

Also load-bearing: archive-not-delete for friends with history; settlement as an ordinary opposite-direction entry (no `isSettled`/`remaining` columns ever); Phase 2 Flutter traps (scope Drift watches per-friend, `mounted` guards, cold-restart-not-hot-reload validates money math).

## Implications for Roadmap

Research converges on 5 phases. The FEATURES.md "MVP Recommendation" ordering and the PITFALLS pitfall-to-phase mapping agree almost exactly — data model before UI, UI before India hardening, hardening before release.

### Phase 1: Foundation & Ledger Core
**Rationale:** Every critical data-model pitfall (floats, stored balances, mutable entries, sync-shape, migration harness, backup manifest decision) must be locked before any entry-writing UI exists. This is the schema gravity phase — the only phase where a wrong choice causes cross-device migrations later.
**Delivers:** Drift schema (friends + append-only entries with direction enum, positive integer paise, UUIDv7 PKs, timestamps, tombstones), migration harness + schema snapshots, pure-Dart `Money`/`LedgerMath`, `LedgerRepository` as SSOT with transactional invariants, minimal friend CRUD + two-direction entry writes through the repository — a vertical slice proving *add friend → add entries → correct signed net balance*.
**Addresses:** FEATURE core: signed net balance engine + storage; STACK: all stack choices + day-one data-model discipline.
**Avoids:** Pitfalls 1, 2, 5, 10 fully; schema halves of 3, 4, 6, 7, 8.

### Phase 2: Core Screens — Home + Quick Entry
**Rationale:** The balances-first home is structurally the cheapest landing screen (one aggregate watch query), but it's useless until the ledger core exists. Entry speed (≤10s) is the usage statistical mode — it belongs with the home screen it lives on.
**Delivers:** Deterministic balances-first home (per-friend signed list + "you are owed / you owe" header, instant render from stream), quick-add FAB (2-item fan), ≤10s entry form with direction toggle and keypad echo-preview, empty states, name-only friend creation.
**Uses:** Drift `watch` → StreamProvider pipeline; go_router shell; Riverpod commands.
**Implements:** Architecture Pattern 1 + scoped per-friend watches.
**Avoids:** Pitfall 9 (Flutter rebuild storms, timer/hot-reload traps — watch-scope and cold-restart rules become review criteria here).

### Phase 3: History, Settle-Up & Corrections
**Rationale:** History and settlement complete the Core Value loop ("verify what's owed"), and the correction UX depends on the void/reversal semantics already designed in Phase 1 schema. Features research maps this to its own phase; it's where trust lives.
**Delivers:** Per-friend history (ListView.builder rows, expense vs payment distinct, `deleted_at` filtered), settle-up entry pre-filled with balance and editable (partial settlement), "fully settled" marker with divider, edit/void-and-replace entry UX with visible badges, friend archive/unarchive semantics.
**Implements:** Pitfall 3's void/reversal flows + Pitfall 4's archive UX; "Looks Done But Isn't" checklist items for balances, partial settlement, reversal, pagination.
**Avoids:** Pitfall 3 (UX half), Pitfall 4 (UX half), overpayment/silent-rewrite trust bugs.

### Phase 4: India Hardening & Conveniences (v1.x)
**Rationale:** P2 differentiators are standalone adds, each trigger-gated in FEATURES.md. UPI deep-link integrates the real Indian settle expectation without payment processing; share-balance/export/search/backup are the no-network conveniences.
**Delivers:** UPI deep-link settle out (per-friend VPA field, button hidden when absent), share-balance sheet, CSV export + `.db` backup via share sheet (WAL checkpoint before backup), search with friend filter, backup/restore path.
**Addresses:** FEATURES v1.x list; becomes the "money at rest" insurance the stack research prescribes.
**Avoids:** Pitfall 7's in-app export half; amount-parsing edge bugs (regex text parse).

### Phase 5: Release Hardening & Play Launch
**Rationale:** PITFALLS Phase 3 — data loss, migration matrix, and store mechanics are release-time risks, and new personal Play accounts face a 14-day/12-tester closed-testing gate that must be *planned*, not discovered.
**Delivers:** Final backup posture (explicit `dataExtractionRules`, WAL checkpoint verified, Data Safety declaration matching reality), migration matrix (v1→latest, v2→latest, fresh) tested on a real device, uninstall/reinstall restore test, release logging stripped, Play closed-testing runway + launch.
**Addresses:** Pitfalls 6, 7 fully; Play-release integration gotchas.
**Avoids:** silent data loss on device change; migration bricks.

### Phase Ordering Rationale

- **Data before UI:** pitfalls 1/2/5/8/10 are schema decisions; retrofitting any of them onto live data is the documented disaster path. Phase 1 exists to make these impossible.
- **Entry UX before history/settlement:** the statistical-mode action (quick entry) is why the app gets used daily; history/settlement complete verification. Both depend only on Phase 1.
- **India hardening after core validates:** UPI/share/export each has an explicit trigger (user confirms flow). Keeping them separate prevents them from leaking into Phases 2–3 scope.
- **Release last but *decided* first:** the manifest backup posture is decided in Phase 1; the restore test and migration matrix physically execute in Phase 5 on a real device.
- **Sync never appears:** budget gate enforced — no phase work item may name "sync/server/account". The Phase 1 schema is what makes this deferral free.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 4:** UPI `upi://pay` intent parameter handling varies across Indian UPI apps (GPay/Paytm/PhonePe); construction-only evidence currently. A scoped research pass during phase planning is warranted. Share-sheet-file and CSV edge cases are standard.
- **Phase 5:** Android release mechanics — current `dataExtractionRules` behavior, WAL-checkpoint/restore consistency, and the live Play closed-testing policy for new personal accounts need verification at planning time (policy dated late-2023 in sources; confirm currency).

Phases with standard patterns (skip research-phase):
- **Phase 1:** stack versions verified live; Drift/Riverpod patterns covered exhaustively by official docs + this research — well-documented.
- **Phase 2 & 3:** standard Flutter/Riverpod/Material-3 CRUD and list patterns; M3 FAB guidance is official. Planning can proceed from existing research.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | MEDIUM-HIGH | All package versions verified live on pub.dev/official pages on research date; framework comparison cross-checked across multiple independent 2026 sources; money-tooling mandate first-party. |
| Features | MEDIUM | Splitwise KB + official Venmo/PayPal + Google/Android docs + India khata products converge; no primary app telemetry exists; home-screen question explicitly settled by cited evidence. |
| Architecture | MEDIUM | Fluent alignment with official Flutter + Android offline-first docs [HIGH]; schema/sync-shape validated by practitioner implementations converging; scale claims rests on reasoned projections. |
| Pitfalls | MEDIUM | Cross-verified across fintech ledger engineering (Modern Treasury, Square), Drift docs + real migration post-mortems, official Android backup docs; weak spot: almost no public post-mortems for friend-ledger apps specifically. |

**Overall confidence:** MEDIUM-HIGH — stack decisions are strongly grounded; domain modeling conclusions rest on converging authoritative-adjacent sources rather than domain-specific telemetry.

### Gaps to Address

- **UPI deep-link real-device behavior:** `upi://pay` params are construction-documented (Google/PayU/NPCI refs), not device-validated across major UPI apps. Validate on real devices in Phase 4; the design (outbound-only, no result verification) is deliberately staleness-safe.
- **Auto Backup × WAL restore consistency:** official docs note WAL backup hazards; actual behavior with this exact DB must be tested on a physical device in Phase 5 (checkpoint-on-pause strategy sketched but unproven here).
- **Play closed-testing gate currency:** 14-day/12-tester requirement is from late-2023-era sources for new personal accounts; verify live policy when Phase 5 is planned.
- **Future sync economics:** Supabase+PowerSync sketch is deliberately un-costed (FSL license, hosted component); revisit only when the sync milestone is actually scoped — do not spend v1 attention on it.
- **≤10s entry budget:** soft target from category evidence; measure with real usage in Phase 2 and tune keypad/form accordingly.
- **Friends-as-users product shape:** solo-first is settled; the *later* shared-ledger milestone (friends see same state) is suppressed by design and will need its own research cycle if/when triggered.

## Sources

Research synthesizes four documents; full per-file source lists: `.planning/research/STACK.md`, `FEATURES.md`, `ARCHITECTURE.md`, `PITFALLS.md`.

### Primary (HIGH confidence)
- pub.dev verified package pages — drift 2.35.3, flutter_riverpod 3.4.3, go_router 18.1.1, money2 6.3.0, sqlite3_flutter_libs (versions, publishers, live-verified on research date)
- Drift official docs (drift.simonbinder.eu) — migrations, testing, encryption, schema watchdog patterns
- Flutter official app-architecture docs — Offline-first support; docs.flutter.dev/perf best-practices
- Android Developers official — data layer/offline-first, Auto Backup, dataExtractionRules
- Material Design 3 (m3.material.io) — FAB/FAB-menu guidance for home pattern
- Splitwise KB + feedback pages — settle-up model, partial settlement, simplify-debts, anonymous-reminder rejection

### Secondary (MEDIUM confidence)
- tech-insider.org, primocys.com, sharpskill.dev — Flutter ~46% vs RN ~35% share, converging
- Modern Treasury — "Floats Don't Work For Storing Cents," "How to Scale a Ledger"; Square Books — Immutable Books: settlements are entries, corrections are reversals
- releases.powersync.com + docs.powersync.com + supabase.com/partners — future sync sketch only
- stackpicks.dev, techinterview, math.SE — Splitwise grading/settlement math and denormalization caveats
- Google Pay India developer docs + PayU/NPCI references — UPI generic intent structure
- hisab (RagedPanda/hisab) — same-domain practitioner Drift + tombstone/LWW sync plan

### Tertiary (LOW confidence)
- Reddit/SO app-store fee pages and release post-mortems — Play account gates, migration war stories (multiple independent converging; still anecdotal)
- sqflite_sqlcipher publisher page — unverified publisher (deferred post-v1 anyway)

---
*Research completed: 2026-10-24*
*Ready for roadmap: yes*
