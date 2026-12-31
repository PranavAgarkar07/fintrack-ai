# Stack Research

**Domain:** Offline-first personal-finance friend-ledger mobile app (solo dev, Android-first, India, zero-infra v1)
**Researched:** 2026-10-24
**Confidence:** MEDIUM-HIGH (all package versions verified live on pub.dev/official pages on research date; framework comparisons cross-checked across multiple independent 2026 sources)

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Flutter (stable channel) | 3.47.0 (Aug 12, 2026) | App framework | Evidence-validates the user's Flutter inclination: ~46% cross-platform share vs React Native ~35% in 2026 [MEDIUM]; offline-local relational tooling (below) is best-in-class in the Flutter ecosystem; single codebase gives a free path to iOS later if friends install; Google Pay — an India-relevant finance app — is itself built in Flutter. Impeller is the default renderer on both mobile platforms. Release cadence ~quarterly; stable channel is the production default. |
| Dart (bundled SDK) | Pairs with Flutter 3.47 | Language | Sound null-safety, AOT release builds, hot-reload dev loop. One solo dev = learn one language well; Dart's learning curve is reported as shallow for experienced devs. |
| Drift | ^2.35.3 | Local SQLite ORM (the heart of v1) | v2.35.3 published on pub.dev one day before research date; verified publisher (simonbinder.eu); pub.dev Flutter Favorite; ~1.74M weekly downloads [HIGH, first-party]. Reactive stream queries mean the per-friend net balance and history screens auto-update when a row is written — exactly the append-only ledger pattern. Built-in transactions, schema migrations + migration tests, DAOs, isolate threading. Relational (SQL) fits net-balance aggregation (`SUM WHERE friend_id = ?`) naturally. Official docs: drift.simonbinder.eu. |
| flutter_riverpod | ^3.4.3 | State management | Riverpod 3.x is the consensus default for new Flutter apps in 2026 across multiple independent sources (gigson.co Jul 2026, sagnikbhattacharya.com, foresightmobile Jan 2026, dev.to comparisons) [MEDIUM]; verified publisher dash-overflow.net, Flutter Favorite, ~3.98M weekly downloads. Compile-time safe, logic lives outside the widget tree, `AsyncValue` handles load/error states for the screens that aggregate net balances. Riverpod providers wrap Drift's stream queries 1:1 (`ref.watch` a Drift stream = reactive UI). |
| money2 | ^6.3.0 | Money parsing / formatting / settle math | Verified publisher onepub.dev, MIT, ships INR; fixed-decimal arithmetic with banker's rounding (half-even), immutable values [MEDIUM, first-party README]. Designed exactly against the common failure mode: `Money` stores minor units and its README explicitly instructs "avoid double for storage or transport — always prefer integer minor units when persisting data." |
| go_router | ^18.1.1 | Navigation | Verified flutter.dev publisher (Flutter team maintained), feature-complete, 5.7k likes; declarative URL-based routing with ShellRoute (bottom-nav shell fits a phone-first one-handed app) [MEDIUM, first-party]. |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| sqlite3_flutter_libs | current | Bundles proper SQLite on Android/iOS for Drift's native executor | Always (required dependency for Drift native use on Android) |
| drift_dev + build_runner | matches drift 2.35.x | Code generation for typed Drift API | Always (dev dependency; pin drift_dev to same minor as drift) |
| flutter_lints | current (default in `flutter create`) | Official lint set | Always; enforced from day one |
| uuid | current | Friend/entity IDs | Always — generate UUIDv7 (time-ordered) now so later per-device sync can merge rows without ID collisions [architectural foresight below] |
| sqflite_sqlcipher (optional) | ^3.4.1 | SQLCipher-encrypted SQLite | Only if you decide DB-at-rest should be encrypted beyond OS sandbox; note publisher is unverified (MIT, 92k weekly dl, active) [LOW-MEDIUM] — see "Money at rest" section; defer to post-v1 unless trivial |
| shared_preferences | current | Tiny non-ledger prefs (e.g., last-used sort) | Optional; never for money data |
| share_plus | current | Share an export (CSV/JSON backup) out of the app | v1 backup story — cheap insurance for "money at rest" (see backups below) |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| `flutter create` + `flutter pub add` | Scaffolding | Start from stable; do NOT add phase-appropriate packages early |
| Drift DevTools extension | Inspect live DB during dev | First-class in drift; huge debugging win for ledger sums |
| `flutter test` | Unit tests | Drift docs have a dedicated testing page — use the in-memory test DB pattern; drive ledger arithmetic tests (net-balance math) at high coverage; money math is the highest-risk logic in the app |
| `flutter test integration_test` | E2E smoke tests | Built into Flutter; one happy-path test (add entry → balance updates) is enough in v1 |
| Android Emulator / adb | Primary target | Android-first per user; one physical Indian-market device covered by emulator profiles |

## Framework Decision (the evidence-based answer)

**Verdict: Flutter, and the evidence actually supports it rather than merely tolerating the user's preference.**

| Criterion | Flutter 3.47 | React Native 0.86 | Native Android (Kotlin) |
|-----------|--------------|--------------------|--------------------------|
| Cross-platform share 2026 | ~46% [M] | ~35% [M] | separate codebases |
| Local/offline relational DB tooling | **Drift** (streaming, migrations, tests, encryptable) — strongest in class [M] | WatermelonDB/SQLite wrappers — good but more glue, no first-party equivalent | Room (excellent, but Kotlin-only) |
| Later same-thesis options | Desktop + web from one codebase | Web sharing needs React Native Web (partial) | none of the above |
| Dev velocity for solo | Hot reload; Material 3 widgets out of the box | Hot reload; JS/TS ecosystem breadth | hot changes fast; compose |
| India relevance | Google Pay itself is Flutter-built [HIGH, official showcase] | — | default platform stack |
| Publishing cost given Android-first | identical ($25 one-time Play account) | identical | identical |

Why each loser loses for THIS project:
- **React Native** wins on bigger JS ecosystem/hiring pool and shared React web code — both irrelevant for a solo North India personal project with no React web app and no hiring plan. Losing the Drift-grade streaming ORM makes offline-first harder.
- **Native Kotlin (Room)** is technically the "purest Android" choice and Room is great — but it forgoes any later iOS path for friends, and the user's stated affinity plus the Flutter ecosystem fit make Flutter the better-reasoned default. If the user later grows to only-ever-Android native, Room-on-Kotlin remains a sane rewrite-free option only if they enjoy Kotlin more than Dart.

### The data model is a stack decision (do this from day one)

The v1→sync milestone transition is the biggest hidden risk in this plan. These conventions cost nothing now and make later sync walk-in-easy:

1. **Append-only entry table** — never mutate a past entry; both pay directions are signed rows (or a `direction` column + positive amounts). Adjustments = new rows, not updates. This is Splitwise's proven settle-up model.
2. **INTEGER paise columns** for all amounts. Flutter/SQLite doubles will eventually corrupt ₹-tracking via floating-point drift; money2's own docs mandate integer minor units at rest.
3. **UUID primary keys** (uuidv7, time-sortable) on entries/friends — NOT autoincrement integers — so a later sync layer can merge per-device writes without remapping IDs. FK references still work locally in SQLite via uniqueness.
4. **No computed "balance" column on friends** — the signed net balance is always derived (`SELECT SUM(...)`), not stored. Race-free and rewrite-proof.

## Money-at-rest strategy (v1-wise, cheap)

| Layer | Measure | Cost |
|-------|---------|------|
| First line | OS sandbox: app-private storage on Android; no internet permission needed in v1 at all (an offline app with no network permission is the strongest privacy posture possible) | free |
| Backups | In-app "export all data" → share CSV/JSON to wherever the user wants (share_plus) + optional import. Rationale: a ledger you can't recover after a broken phone is worse than an unencrypted one; users own their data | ~1 dev day |
| SQLCipher (optional) | Drift supports encryption natively (drift.simonbinder.eu/platforms/encryption); sqflite_sqlcipher 3.4.1 wraps SQLCipher 4.x for mobile | small; defer unless a friend demands it |

**Honest note:** for a solo personal ledger stored in app-private storage with no network access, database-level encryption is defense-in-depth, not a requirement. Ship v1 without SQLCipher; revisit only if sync (network) arrives.

## Installation

```bash
# Scaffold
flutter create finledger --org in.yourname.finledger
cd finledger

# Core
flutter pub add flutter_riverpod drift drift_dev@same:drift go_router money2 uuid sqlite3_flutter_libs share_plus

# Optional primitives (add only when a need appears)
# flutter pub add shared_preferences sqflite_sqlcipher

# Dev dependencies (usually present by default; confirm)
flutter pub add --dev build_runner flutter_lints
```

Pin `drift_dev` to the same minor version as `drift` (paired releases).

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| Flutter | React Native 0.86 (New Arch default) | If you were already a React/web dev or planned a shared React web product. Larger ecosystem + hiring pool; but no Drift-grade offline ORM and Dart learning was explicitly acceptable to you. |
| Flutter | Native Android (Kotlin + Room + Compose) | If friends would stay Android-only forever and you prefer Kotlin; Room is excellent. Pay: zero iOS path, single-platform trap for later. |
| Drift | Raw sqflite (+ hand-written SQL) | Never for new solo work — you lose type-safety, stream queries, migration testing that Drift gives for free. |
| Drift | Isar · Hive · ObjectBox | Isar: abandoned (repo warns "V4 NOT READY FOR PRODUCTION", v3.1 no longer builds with Dart 3) [MEDIUM]; Hive: author abandoned it (same author), forks are stopgaps; ObjectBox: fine commercial product but closed-source sync costs money and NoSQL doesn't fit net-balance aggregation. |
| Riverpod 3 | BLoC / Cubit | Only if you already know BLoC and love enterprise ceremony; consensus sources consistently prefer Riverpod for new apps [MEDIUM]. Never GetX. |
| go_router | plain Material `Navigator.push` | Only if the app somehow becomes 2 screens; ShellRoute + deep-links already pay for themselves. |
| money2 | plain int paise + hand-rolled parsing/format | Only if you accept writing (and testing) your own parsing, formatting, and rounding rules; money2 gives INR + fixed-decimal + banker's rounding for free. |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| Isar (or its forks) | Original abandoned; v4 explicitly not production-ready; forks are community stopgaps on a database engine you'd trust with money history | Drift |
| Hive / SharedPreferences as primary store | Author-abandoned / non-relational; can't express "sum of signed entries per friend" sanely | Drift (SQLite) |
| `double` or SQLite `REAL` for amounts | Binary floating-point drift on money = silent ₹-corruption; explicitly warned against by money2 docs | INTEGER paise columns |
| Any backend in v1 (Firebase, Supabase, Django REST) | v1 must be excellent solo and zero-infra; a sync layer before the ledger model is stable creates migration debt for a solo dev | local-only Drift; keep offline-first invariants |
| Firestore as a later sync datastore | NoSQL fights signed-ledger aggregation and per-friend history; proprietary lock-in; per-op billing | Supabase (Postgres) if/when sync arrives |
| GetX | Polarized, hides control flow, poor testability track record vs Riverpod/BLoC | Riverpod |
| Provider as primary state solution for a growing app | Legacy path beyond trivial scopes; consensus moved to Riverpod (same author's successor) | Riverpod 3 |
| Building real-time sync now "just in case" | Multi-user sync is explicitly a later milestone; designing upload queues amid an unsettled data model = churn | offline-first local app; UUID PKs make later sync cheap |

## Future Sync Milestone (recommended shape — DO NOT design now)

Evidence-based sketch of what "later" looks like, so the roadmap can name it without engineering it in v1:

- **Recommended: Supabase (Postgres) + PowerSync** [MEDIUM]
  - The ledger is relational; Postgres + RLS gives per-user/friend-group access control declaratively. Multiple 2026 independent comparisons converge on Supabase as the indie default when data is relational and you want portable ownership (free tier: 500MB DB, 50k MAU auth, 2 projects; ~$25/mo Pro; DB pauses after 1-week inactivity on free tier).
  - PowerSync is the mature SQLite↔Postgres sync layer for Flutter in 2026: official Dart SDK v2.5.0 (Oct 2026), partial sync via sync streams, upload-queue offline writes, JWT auth, **and a first-party `powersync_drift` integration** (both vendors document the pairing) — meaning the v1 Drift schema can graduate to synced with modest glue rather than a rewrite.
  - Honest caveats: PowerSync service is FSL-licensed (client packages MIT/Apache-2.0); adds a hosted/op component; validate costs when this milestone is actually scoped.
- **Alternative: Firebase** — easier first-sync (Firestore offline persistence works great on mobile), but NoSQL shape fights the ledger aggregation and it's per-op billed/proprietary. Consider only if you specifically want Google's lowest-friction realtime path and accept lock-in.
- **Alternative: Django REST (reuse your Python skills)** — full control, no BaaS; you become the sole ops engineer (deploys, backups, uptime). Only pick this if maintaining a server is itself a source of enjoyment; it's the most work with the fewest batteries.
- The geometry above is why adjacent recommendations matter: if v1 keeps **append-only rows + UUIDv7 PKs + integer paise**, the*v1→sync* transition is mostly "point PowerSync at Supabase" + a small upload API, not a data-model migration.

Direct v1-flavored summary: **v1 is a local app; every architectural decision above anticipates, but does not implement, sync.**

## Version Compatibility

| Package | Compatible With | Notes |
|---------|-----------------|-------|
| drift 2.35.x | drift_dev same minor | Pin both together; codegen is generated per version |
| flutter_riverpod 3.4.x | Flutter 3.44+ | Riverpod 3 requires modern Flutter; you'll be on 3.47 stable — fine |
| go_router 18.x | Flutter latest | go_router majors bump ~3-4x/year; pin and review changelog on upgrade |
| money2 6.x | Dart 3.x | `Fixed`-based; stable; 8 months old = mature, not stale |
| sqlite3_flutter_libs | drift native executor | Required on Android/iOS for drift's native path |
| sqflite_sqlcipher 3.4.1 | drift via custom executor | Only if encryption chosen; check `native.sqlcipher` support when validating |

All versions above verified live from first-party pages on the research date; re-verify at scaffold time (fast — `flutter pub outdated`).

## Sources

- pub.dev/packages/drift — version 2.35.3, verified publisher, Flutter Favorite badge, docs link [HIGH, first-party]
- drift.simonbinder.eu — features, encryption page (/platforms/encryption), testing guide [HIGH, first-party docs]
- pub.dev/packages/flutter_riverpod — 3.4.3, verified dash-overflow.net, Flutter Favorite [MEDIUM-HIGH, first-party]
- pub.dev/packages/money2 — 6.3.0, verified onepub.dev; integer-minor-unit storage mandate, banker's rounding, INR support [MEDIUM, first-party README]
- pub.dev/packages/go_router — 18.1.1, verified flutter.dev publisher, feature-complete [MEDIUM, first-party]
- pub.dev/packages/sqflite_sqlcipher — 3.4.1, SQLCipher 4.x, unverified publisher [LOW-MEDIUM]
- Wikipedia Flutter (software) + GitHub release tag — stable 3.47.0, 12 Aug 2026 [MEDIUM, cross-checked]
- tech-insider.org (Mar/Aug 2026), primocys.com (Jun 2026), sharpskill.dev (Aug 2026) — Flutter ~46% vs RN ~35%, Impeller, RN New Arch default [MEDIUM, converging]
- flutter.dev/showcase/google-pay — Google Pay built with Flutter [HIGH, official]
- stackpicks.dev (Jun 2026), devtoolpicks (Apr 2026), solodevstack (Feb 2026), androiddocs (Jul 2026), bytebase.com — Supabase vs Firebase 2026 consensus [MEDIUM, converging]
- releases.powersync.com (Oct 2026), docs.powersync.com Flutter SDK, supabase.com/partners/powersync — PowerSync v2.5.0 + powersync_drift + Supabase integration [MEDIUM, converging first-party-side]
- isar/isar GitHub (#1689 "Isar is dead…", README warning), isar_community, bidev.dev Jul 2026 — Isar/Hive abandonment [MEDIUM, converging + primary source]
- Google Play Console Help + Apple developer.apple.com/programs via multiple independent fee-page verifications (newly.app, appdevelopmentcostcalculator, primetestlab, magora) — $25 one-time / $99/yr [MEDIUM, converging on official docs]

---
*Stack research for: offline-first friend money ledger (FinLedger / fintrack-ai)*
*Researched: 2026-10-24*
