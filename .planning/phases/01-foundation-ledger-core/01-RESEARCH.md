# Phase 1: Foundation & Ledger Core — Research

**Researched:** 2026-10-24
**Domain:** Flutter/Dart offline ledger engine — Drift (SQLite) schema + pure-Dart money domain + repository/balances
**Mode:** mvp · Solo dev · Android-first · Zero-infra, no network in v1
**Confidence:** HIGH for stack/APIs (all versions + API shapes verified on pub.dev and official drift/Flutter docs this session) · MEDIUM for environment/toolchain (local machine probed; Flutter SDK Absent, install step outstanding)

## Summary

- **Stack confirmed at exact versions this session:** drift 2.35.3 + drift_dev 2.35.2 (published ~19h before this research; verified publisher simonbinder.eu), build_runner ^2.16.1, drift_flutter 0.3.1, flutter_riverpod 3.4.3, uuid 4.6.0 (RFC 9562 v7), money2 6.3.0 (UI phases only), on Flutter 3.47.0 stable (12 Aug 2026; current patch 3.47.8 / Dart 3.13.7). All pub.dev-verified-publisher pages. [CITED: pub.dev/packages/*, flutter.dev blog 3.47]
- **The ledger core design** (mirrors `research/ARCHITECTURE.md` verbatim): append-only `entries` table — `id` TEXT uuid v7 PK, `friend_id` FK (no cascade), `direction` intEnum (iPaid=0 first!), `amount_minor` INTEGER with `CHECK(amount_minor > 0)`, `currency` 'INR', UTC timestamps + tombstones + `reverses_entry_id` nullable self-FK; balances are **derived** (`net = Σ(iPaid) − Σ(theyPaid)`, tombstone-filtered) via reactive stream queries — a stored mutable balance column must never exist. Paise-exactness enforced at every wall: DB CHECK, domain `LedgerMath`, no `double` anywhere, parse from text at the edge.
- **Machine readiness:** Android SDK (platforms 36.1/37.0 + build-tools 36.0.0), adb, and OpenJDK 25.0.4 are present; **Flutter + Dart SDKs are absent** → Wave 0 must install Flutter stable before any scaffold/codegen runs. Java 25 exceeds Flutter 3.47's Java-17 minimum but may exceed Gradle 9.3.1's tested range (fallback: point `org.gradle.java.home` at JDK 21). [VERIFIED: local machine this session]
- **Two STACK.md corrections surfaced this session:** `sqlite3_flutter_libs` is **EOL** (0.6.0+eol is a documented no-op; sqlite3 3.x bundles SQLite via Dart hooks), and `sqflite_sqlcipher` is **no longer functional** (superseded by pubspec `hooks.user_defines.sqlite3.source`). `drift_flutter` 0.3.1 already depends on `sqlite3 ^3.0.0` — never add those two legacy packages. [CITED: UPGRADING_TO_V3.md, official sqlite3.dart repo]

**Primary recommendation:** Wave 0 installs Flutter 3.47 stable; scaffold via `flutter create --platforms android`; pin the dependency set above; build the Drift schema exactly per ARCHITECTURE.md; run `dart run drift_dev make-migrations` immediately after v1 schema (before any UI), and keep table-definition files Flutter-free — the migration harness plus verified phase-1 pitfalls (floats/mutable-balance/append-only/tombstones) constitute this phase's real deliverable.

---

## User Constraints (from PROJECT.md / ROADMAP.md — no CONTEXT.md exists for this phase)

- **Fresh start; no Django carryover.** The old backend in this repo is set aside.
- **Stack:** Flutter was validated in prior research (`research/STACK.md`); this phase implements it.
- **Budget:** solo, side project — zero/cheap infra, boring maintainable choices.
- **Privacy:** money data sensitive → local-first; strongest v1 posture = an app with **no INTERNET permission at all**.
- **Classified:** mvp mode; Android-first; no signup/onboarding (REL-02); sync is a later milestone — zero sync code, but the schema must be sync-shaped from day one (PITFALLS.md Pitfall 8).

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| REL-01 | Paise-exact, append-only ledger | Integer paise everywhere; `CHECK(amount_minor > 0)`; text-parse-at-edge (never `double.parse`); Q2, Q5 |
| ENT-04 | Fully offline, persistent | drift_flutter file-backed DB in app docs dir; no network dependency; Q6, Q8 |
| BAL-01 | Signed net balance derived, never stored | Reactive SUM-with-sign stream queries; Q6; tests Q7 |
| REL-04 | Survives restart | On-disk SQLite + migration harness; restart-persistence test; Q3, Q7 |
| REL-02 | No signup/onboarding | Zero auth code; friend rows created directly |
| PIT-6 (Pitfall 6) | Migration harness from day one | make-migrations workflow + schema snapshots; Q3 |

---

## Scope Corrections to Earlier Research (STACK.md deltas)

These supersede rows in `.planning/research/STACK.md` (both verified against the official sqlite3.dart repo upgrade guide and pub.dev this session). Treating them as locked would break the build two ways (missing/obsolete deps, deprecated encryption path).

| STACK.md said | Verified reality this session | Disposition |
|---|---|---|
| `sqlite3_flutter_libs`: "required dependency for Drift native use on Android — always" | `sqlite3_flutter_libs` is **EOL**: current 0.6.0+eol is an explicit no-op ("Not used anymore, update to version 3.x of package:sqlite3 instead"; "Starting from version 0.6.0, this package no longer does anything"; repo path is `legacy/`). sqlite3 3.x bundles prebuilt SQLite via Dart **hooks** (binaries fetched from GitHub releases at build time). `drift_flutter` 0.3.1 already depends on `sqlite3 ^3.0.0`. | **Do NOT add.** Never list it in pubspec. [CITED: github.com/simolus3/sqlite3.dart/blob/main/UPGRADING_TO_V3.md + pub.dev/packages/sqlite3_flutter_libs] |
| Optional encryption via `sqflite_sqlcipher ^3.4.1` | `sqlcipher_flutter_libs` is "no longer functional"; encryption now = pubspec hooks: `hooks: { user_defines: { sqlite3: { source: sqlcipher } } }` (or `sqlite3mc`). | **Post-v1 option, new mechanism.** Phase 1: plain sqlite3. [CITED: UPGRADING_TO_V3.md §Encryption] |
| sqlite3 version linkage | `old executor pattern` / `open.overrideFor` / `applyWorkaroundToOpenSqlite3OnOldAndroidVersions` are removed in the 3.x world ("that needs to be removed. The package exclusively uses hooks now"). | Never write glue code for these. [CITED: UPGRADING_TO_V3.md] |

## Standard Stack

### Core

| Library | Version (verified this session) | Publisher | Purpose |
|---|---|---|---|
| Flutter (stable) | 3.47.0 (12 Aug 2026); current patch 3.47.8 / Dart 3.13.7 per release tables | flutter.dev | App framework. Android matrix for 3.47: Java ≥17, KGP 2.4.0, AGP 9.1.0, Gradle 9.3.1, minSdk API 24, target/compileSdk API 36. [CITED: flutter.dev blog "What's new in Flutter 3.47" + docs.flutter.dev release notes; patch pairing 3.47.8/3.13.7 from awesomeflutter release table — cross-checked with api.dart.dev/stable/3.13.5 host — tag [ASSUMED] on exact patch number] |
| drift | ^2.35.3 (current 2.35.3, published 2026-10-23) | simonbinder.eu (verified) | SSOT SQLite ORM — reactive watch queries, transactions, codegen, migrations |
| drift_flutter | ^0.3.1 (published ~2026-07) | simonbinder.eu (verified) | One-call per-platform DB open (`driftDatabase(name: 'app_db')`); carries sqlite3 ^3.0.0 + path_provider transitively |
| flutter_riverpod | ^3.4.3 (published ~2026-09) | dash-overflow.net (verified) | State layer: StreamProviders wrap Drift watches; Notifier for commands |
| uuid | ^4.6.0 (~2026-07) | yuli.dev (verified) | UUIDv7 time-ordered IDs (RFC 9562) for friend/entry PKs |
| money2 | ^6.3.0 (~2026-02) | onepub.dev (verified) | **UI parse/format only** — NOT in Phase-1 domain (Q5) |

### Supporting / Dev

| Library | Version | Purpose |
|---|---|---|
| drift_dev (dev) | ^2.35.2 (published 2026-10-23) | Codegen + `make-migrations`; pin to same minor as drift (2.35.x ✔) |
| build_runner (dev) | ^2.16.1 | Codegen driver [CITED: drift /setup] |
| drift `NativeDatabase.createInBackground(file)` | built into drift | App executor on a background isolate — NOT `DriftIsolate` (Q6) [CITED: drift /isolates] |
| sqlite3 | ^3.0.0 (transitive via drift_flutter) | Hooks-bundled prebuilt SQLite; keep pinned for reproducible builds |

**Install (after `flutter create`):**
```bash
flutter pub add drift drift_flutter flutter_riverpod uuid
flutter pub add dev:drift_dev dev:build_runner
# money2 added in a LATER phase (UI parse/format), not now.
# NEVER add: sqlite3_flutter_libs, sqflite_sqlcipher (both EOL — see corrections).
```

## Package Legitimacy Audit

> The package-legitimacy seam supports only `npm|pypi|crates` ecosystems — **not pub/Dart**. Verification therefore ran manually: every name below was opened on pub.dev this session, publisher verified-publisher badge + publish date recorded. Names originate from `research/STACK.md` (not WebSearch) and were independently re-confirmed current.

| Package | Registry | Verified publisher | Last published | Verdict | Disposition |
|---|---|---|---|---|---|
| drift | pub.dev | simonbinder.eu ✔ | 2026-10-23 | OK | Approved |
| drift_dev | pub.dev | simonbinder.eu ✔ | 2026-10-23 | OK | Approved |
| drift_flutter | pub.dev | simonbinder.eu ✔ | ~2026-07 | OK | Approved |
| flutter_riverpod | pub.dev | dash-overflow.net ✔ | ~2026-09 | OK | Approved |
| uuid | pub.dev | yuli.dev ✔ | ~2026-07 | OK | Approved |
| money2 | pub.dev | onepub.dev ✔ | ~2026-02 | OK | Approved (later phase) |
| build_runner | pub.dev | dart.dev/tooling (pub-verified badge not recorded this session — [ASSUMED] official Dart tool) | current ^2.16.1 | OK | Approved |
| sqlite3_flutter_libs | pub.dev | simonbinder.eu ✔ | EOL no-op | — | **Do not install** |
| sqlcipher_flutter_libs | pub.dev | simonbinder.eu ✔ | EOL non-functional | — | **Do not install** |

**Packages removed due to [SLOP] verdict:** none. **Packages flagged [SUS]:** none — no checkpoint:human-verify inserts needed; all are first-party-ecosystem packages (drift family by the same author, Flutter team adjacent, onepub.dev).

---

## Core Research Answers

### Q1. Toolchain & environment readiness — what must Wave 0 install?

**Probed this session on the target machine** [VERIFIED: local environment]:

| Dependency | Required by | Available | Detail |
|---|---|---|---|
| Flutter SDK | scaffold, tests, build | ✗ **MISSING** | No binary on PATH; no `~/flutter`, `~/fvm`, `/opt/flutter`, snap, puro → **Wave 0 blocker** |
| Dart SDK | `dart run build_runner/make-migrations` | ✗ standalone absent — ships inside Flutter | Becomes available after Flutter install |
| JDK | Gradle/Android builds | ✓ **OpenJDK 25.0.4** (Red Hat) | ≥ Flutter 3.47's required Java 17 [CITED: flutter.dev 3.47 blog]. Caveat: Gradle 9.3.1's tested max may be below 25 — if the daemon fails, pin `org.gradle.java.home` to a JDK 21 [ASSUMED: not yet exercised — fails fast at first build] |
| Android SDK | emulator/device builds | ✓ `~/Android/Sdk` | platforms: `android-36.1`, `android-37.0`; build-tools `36.0.0`; licenses dir present; **matches Flutter 3.47 defaults (compileSdk/targetSdk API 36)** [CITED: flutter.dev blog] |
| adb / platform-tools | device mgmt | ✓ | adb 1.0.41 |
| Emulator AVD | integration smoke test | ? | `emulator` dir exists; no AVD confirmed — verify at Wave 0 (`emulator -list-avds`) |
| git | everything | ✓ | repo present |

**Wave 0 resolution:** install Flutter stable (official Linux tarball per docs.flutter.dev/get-started/install/linux, or `puro`), then `flutter doctor --android-licenses` + `flutter doctor -v` green gate. Some install paths need sudo for system packages → potentially interactive; the tarball-in-`$HOME` path needs no sudo. [ASSUMED: interactive risk — plan a checkpoint:human-verify on SDK install only if the sudo path is chosen]

### Q2. Drift schema for the ledger — exact mirror of ARCHITECTURE.md

Schema copied verbatim in structure from `.planning/research/ARCHITECTURE.md` ("The data model this architecture implies", lines 60–87) — that document is the locked design; the mapping below is how Drift expresses it. Sign convention (ARCHITECTURE.md line 87, quote): "`net = Σ(amount WHERE direction=i_paid) − Σ(amount WHERE direction=they_paid)`. **Positive net = friend owes the user**".

```dart
// lib/db/tables.dart — MUST STAY FLUTTER-FREE (import package:flutter → make-migrations breaks; see Q3)
// Source: drift.simonbinder.eu/dart_api/tables, /dart_api/transactions, /migrations/exports [CITED]
import 'package:drift/drift.dart';

/// APPEND-ONLY BY CONTRACT: never reorder/insert members later —
/// intEnum stores the member's 0-based index; reordering silently remaps stored values.
/// ARCHITECTURE.md's SQL uses `CASE e.direction WHEN 0` → iPaid MUST be index 0.
enum EntryDirection { iPaid, theyPaid } // [CITED: ARCHITECTURE.md line 87 + drift intEnum converter]

@DataClassName('FriendsRow')
class Friends extends Table {
  TextColumn get id => text()();                          // uuid v7, 36 chars (Q4)
  TextColumn get displayName => text().withLength(min: 1, max: 64)(); // name is display-only (Pitfall: "Friends keyed by name string — Never")
  DateTimeColumn get createdAt => dateTime()();           // write DateTime.now().toUtc()
  DateTimeColumn get deletedAt => dateTime().nullable()(); // tombstone; NULL = live

  // UUID PK overrides Drift's default rowid:
  @override
  Set<Column> get primaryKey => {id}; // [CITED: drift tables docs]
}

@DataClassName('EntriesRow')
@TableIndex(name: 'idx_entries_friend', columns: {#friendId, #occurredAt}) // [CITED: drift tables docs @TableIndex]
@TableIndex(name: 'idx_entries_updated_at', columns: {#updatedAt})        // future sync delta reads
class Entries extends Table {
  TextColumn get id => text()();                           // client-generated uuid v7
  TextColumn get friendId => text().references(Friends, #id)(); // NO cascade delete (Pitfall 4)
  IntColumn get direction => intEnum<EntryDirection>()();  // sign lives HERE, never in amount (Pitfall 10)
  IntColumn get amountMinor => integer().check(amountMinor.isBiggerOrEqualValue(1))(); // paise, > 0, never float
  TextColumn get currency => text().clientDefault(() => 'INR')(); // one column now, saves a migration later (ARCHITECTURE.md)
  DateTimeColumn get occurredAt => dateTime()();           // user-visible date
  TextColumn get note => text().nullable()();
  DateTimeColumn get createdAt => dateTime()();
  DateTimeColumn get updatedAt => dateTime()();            // sync-shaped from row #1
  DateTimeColumn get deletedAt => dateTime().nullable()(); // tombstone (Pitfall 3/4)
  /// Void linkage, sync-shaped (PITFALLS.md Pitfall 3 "reverses_entry_id = X" / Pitfall 8).
  /// v1 UI flow stays "tombstone + re-add"; the column costs nothing now, a migration later.
  TextColumn get reversesEntryId => text().nullable().references(Entries, #id)();

  @override
  Set<Column> get primaryKey => {id};
}
```

**Key verified mechanics behind those lines:**

- `intEnum`/`textEnum` are implicit enum converters; SQLite stores plain `int`. [CITED: drift /dart_api/tables]
- `check(...)` emits a real SQLite CHECK constraint — the DB itself rejects non-positive amounts (Pitfall 10: "`CHECK` constraints... makes the sign-bug class impossible"). Helper name `isBiggerOrEqualValue(1)` per drift comparison predicates — re-verify exact spelling against `/dart_api/expressions` at implementation time [ASSUMED on exact symbol name; the generated SQL is what matters, and it is visible in codegen output].
- `references(Friends, #id)` defaults to `NO ACTION` on delete — exactly the no-cascade FK Pitfall 4 mandates ("Migration or DAO code contains cascading delete on friends" is a listed warning sign). **Never pass `onDelete: KeyAction.cascade`.** [CITED: drift tables docs + PITFALLS.md]
- `dateTime()` uses Drift's default epoch-based storage; Drift converts on read. Keep drift's default mode and record it consistently in `build.yaml` (see Q3) so schema snapshots are deterministic. If the mode flag `store_date_time_values_as_text` is set anywhere, it must be set from day one and never changed (snapshot history would mix modes). [CITED: flag exists in drift build options; default value [ASSUMED] — epoch seconds]
- Append-only reality: no `updated_at` mutations exist in product code paths except tombstone writes (`deleted_at` + `updated_at` bump together, inside one transaction — ARCHITECTURE.md Pattern 2 example, verbatim behavior).
- **Expected generated shape sanity-check:** strict-nullable text PK produces `CREATE TABLE ... id TEXT NOT NULL PRIMARY KEY` [ASSUMED: verify in first codegen run].

### Q3. Migration harness from day one — `make-migrations`, not hand-rolled SQL

Drift's guided workflow (Pitfall 6's named cure: "Use Drift's guided migrations from day one: `dart run drift_dev make-migrations`"). Verified building blocks: [CITED: drift.simonbinder.eu/migrations, /migrations/step_by_step, /migrations/exports, /migrations/tests]

**Sequence for Phase 1 (the exact order matters):**

1. Write `tables.dart` (Q2) WITHOUT importing Flutter anywhere in table files.
2. Add `build.yaml` with the schema-generator `databases` option naming a schema JSON path for this DB (e.g. `drift_schemas/app_db_schema_v1.json`) and set `schemaVersion: 1` on the database class. [ASSUMED on exact YAML keys — re-read `/migrations/step_by_step` when writing the task; the page I sampled showed the `databases: <name>: <output>` mapping under schema generator options]
3. Run `dart run drift_dev make-migrations` while on v1 → **snapshots v1 to JSON** and registers it. This snapshot-early discipline is what makes every later bump generatable.
4. Later schema bumps (v1→v2 in some later phase): edit tables → bump `schemaVersion` → run `make-migrations` again → it auto-generates the step file (e.g. `app_db.steps.dart` with per-version migration functions, checking `schemaVersion` differences and emits step + migration-test scaffolding). [CITED: /migrations/step_by_step mechanics sampled this session]
5. Export snapshots for the repo: `dart run drift_dev schema dump lib/database/database.dart drift_schemas/` — commit the JSONs (Pitfall 6 tech-debt table: "Skipping schema snapshots in v1 — Never once a schema ships"). [CITED: /migrations/exports]

**Two verified gotchas that will brick the workflow if the plan ignores them:**

- **Table-definition files must stay Flutter-free.** The schema export runs schema Dart code; any `package:flutter` import inside the file defining tables breaks `make-migrations`/schema dump. Importing `drift_flutter` inside `app_database.dart` (NOT the tables file) is fine. [CITED: drift /migrations/exports + /dart_api/tables]
- **Run make-migrations BEFORE bumping** a version to snapshot the current state; then again after bumping to generate the step. Running it only post-bump leaves v1 unsnapshotted — the classic failure the tool exists to prevent. [CITED: /migrations/step_by_step order-of-operations]

**Migration tests (part of the permanent suite):** generated migration test stubs exercise `context.createSchemaAt(version)` (from `package:drift_dev/api/migration_schema.dart`) and `schema.intoLowerVersions(...)`; each bump's test runs v(N−1)→v(N) with **sample data rows intact after migration** (data-integrity assertion pattern from /migrations/tests). Phase 1 needs: v1 snapshot committed + the migration test file present and running green (proving the harness itself works) — not a migration matrix yet (matrix begins when v2 exists). [CITED: /migrations/tests; sample-data pattern [ASSUMED-detail]]

### Q4. Client-generated UUIDv7 keys — exact API

`uuid` 4.6.0 (verified, yuli.dev) implements RFC 9562 including v7 (time-ordered). APIs confirmed from the package's example + `pub.dev/documentation/uuid` API reference this session:

```dart
// Source: pub.dev/packages/uuid/example + uuid API docs [CITED]
import 'package:uuid/uuid.dart';

final uuid = Uuid();
final id = uuid.v7();      // → 36-char String, time-ordered, offline-computable
final idObj = uuid.v7obj(); // → UuidValue, optional typed form

// Boundary validation (parse/restore paths, later phases):
Uuid.isValidUUID(fromString: id); // optional mode via UuidMode... (strictRFC9562) — verify exact enum name at use site
```

**Why v7 specifically (sync-shape at zero cost, Pitfall 8):** time-ordered values cluster in the index like rowids (better locality than v4) while remaining client-generated — "No column is ever a *server-assigned* identity" (ARCHITECTURE.md Pattern 3). SQLite stores them as `TEXT` (36 chars).

**Enforcement:** friend + entry rows never use Dart/SQLite default int rowids: the `primaryKey => {id}` override (Q2) replaces it. IDs are always minted in Dart before insert (a future outbox can mint them offline). [CITED: ARCHITECTURE.md anti-pattern 4]

### Q5. Money typing — int paise in domain+DB; money2 deferred to UI phases

**Phase-1 domain layer = pure Dart ints. No money2 dependency yet.** Sources:

- PITFALLS.md Pitfall 1: "**Never allow `double`/`float` in the money path. Store and compute in 64-bit integer minor units (paise)**: 450.75 → 45075", and "**Parse input as text, not as double**: ...NEVER `double.parse("450.75") * 100` → 45074.999999999996" — that parse bug is the commonest way integer-amount apps leak float semantics at the edge. Input validation regex (PITFALLS.md): `^\d{0,7}(\.\d{0,2})?$`. (This phase is headless — it never parses strings; that arrives with UI phases.)
- money2 6.3.0's later role: parse/format the INR boundary; fixed-decimal + banker's rounding. INR verified present in its generated currency table — row quoted verbatim from `common_currencies.md`: `| INR | inr | Yes | Indian Rupee | Indian | Rupee | ₹ | S##,###.00 | , | . | 2 |` [CITED: github.com/onepub-dev/money.dart common_currencies.md] → `CommonCurrencies().inr`, 2 decimal digits, ₹ symbol.
- APIs captured from its README this session ([CITED pub.dev/packages/money2], re-verify exact names when implementing): `CommonCurrencies()` → `.inr`, `Money.fromIntWithCurrency(minor, currency)`, `Money.fromNum('1.25', isoCode: 'INR')`, `Money.parse('...', isoCode: 'INR')`, minor-units-from constructors for storage. [ASSUMED on exact optional-arg names]

**What Phase 1 still builds in-domain (money2 cannot carry these):**
- `LedgerMath` signed-delta aggregation: `net = Σ(iPaid) − Σ(theyPaid)` (ARCHITECTURE.md line 87) — integer-only, unit-testable with zero Flutter/db deps.
- The canonical encoding invariant (Pitfall 10): "`amount INTEGER NOT NULL CHECK(amount > 0)` (always positive) + `direction ... NOT NULL`" — enforced twice: DB CHECK + domain-constructor guard.
- A single scale constant (₹ 2-decimal paise) defined once so a multi-currency future is a migration, not a rewrite (Pitfall 10).

### Q6. LedgerRepository + provider wiring — single write path, signed-SUM read stream

**Executor choice (verified):** `NativeDatabase.createInBackground(file)` — drift's built-in background-isolate executor; `DriftIsolate` is for multi-isolate sharing (WorkManager-style cases) and is overkill for v1 single-UI-user. [CITED: drift.simonbinder.eu/isolates] Simplest app wiring is `drift_flutter` (README shape verified):

```dart
// lib/db/app_database.dart — MAY import Flutter packages (tables.dart must NOT)
// Source: pub.dev/packages/drift_flutter README [CITED]
import 'package:drift/drift.dart';
import 'package:drift_flutter/drift_flutter.dart';
import 'tables.dart';

@DriftDatabase(tables: [Friends, Entries], daos: [])
final class AppDatabase extends _$AppDatabase {
  AppDatabase(super.e);                       // custom ctor: unit tests open in-memory db
  AppDatabase.defaults() : super(driftDatabase(name: 'app_db')); // prod: path_provider docs dir, `$name.sqlite`

  @override
  int get schemaVersion => 1; // bump ONLY with make-migrations discipline (Q3)
}
```

**Write path — one transaction, one place** (ARCHITECTURE.md Pattern 2; verified semantics in /dart_api/transactions): `transaction(() async {...})` rolls back on exception; every mutation funnels through `LedgerRepository` methods (`insertEntry`, `deleteEntry`-as-tombstone, `addFriend`). Streamed queries emit only after the transaction completes (watchers deferred to commit — verified). Invariants live exactly here: positive amount, live friend, `updated_at` bump, tombstone write.

**Read path — signed net as a reactive stream (BAL-01).** Two verified-API options; pick ONE, keep the other as fallback:

```dart
// Option A — single SQL identical to ARCHITECTURE.md's own aggregate.
// [ASSUMED on customSelect spellings — re-check /dart_api/custom + /dart_api/select at execution]
Stream<List<FriendBalance>> watchBalances(AppDatabase db) => db
    .customSelect('''
      SELECT f.id, f.display_name,
        COALESCE(SUM(CASE e.direction
          WHEN 0 THEN e.amount_minor      -- iPaid     → friend owes user
          ELSE -e.amount_minor END), 0)   -- theyPaid  → user owes friend
        AS net_minor
      FROM entries e
      JOIN friends f ON f.id = e.friend_id
      WHERE e.deleted_at IS NULL AND f.deleted_at IS NULL
      GROUP BY f.id;
    ''', readsFrom: {db.entries, db.friends}) // BOTH tables listed → watchers fire on friend AND entry writes
    .watch()
    .map((rows) => rows.map((row) => FriendBalance(
          row.read<String>('id'), row.read<String>('display_name'), row.read<int>('net_minor'),
        )).toList());
```

Option B — typed primitives only (each piece verified): two `selectOnly(...)` group sums (one per direction) via `addColumns([amountMinor.sum()])` + `groupBy([friendId])`, zipped in Dart. With custom aggregates, don't `map()` generated row classes — project explicitly (required by selectOnly). [CITED: drift /dart_api/select]

Both satisfy BAL-01: computed at read time from append-only rows, sign derived from `direction`, tombstones filtered in-query. Optionally wire an INNER JOIN on friends so `f.deleted_at IS NULL` keeps tombstoned friends out of the overview (showing archived-with-balance rows is a later-UX decision per Pitfall 4; Phase 1 returns live rows only — note in plan).

**Riverpod wiring** (ARCHITECTURE.md verbatim pattern; flutter_riverpod 3.4.3): [CITED: pub.dev/packages/flutter_riverpod]

```dart
// state/providers.dart — bridging, zero duplicated state
final repoProvider = Provider<AppDatabase>((_) => AppDatabase.defaults());
final balancesProvider = StreamProvider.autoDispose(
    (ref) => ref.watch(repoProvider).watchBalances());
```

Also expose per-friend scoped streams from day one — `watchHistory(friendId)` (Pitfall 9 prevention lives in the API surface: per-friend watch scope instead of whole-table watches).

### Q7. Testing strategy — in-memory Drift + pure-Dart LedgerMath + migration harness test

Drift ships a dedicated testing story (docs: /testing; verified nav + sections sampled this session):

1. **Pure-Dart `LedgerMath` unit tests** (`flutter test test/domain/ledger_math_test.dart`) — the app IS arithmetic (PITFALLS.md tech-debt: "No tests on ledger math... pitfalls 1–5 are all math bugs testable in 20 lines"). Cover: empty → 0 correct, single-direction sums, offsetting entries → 0 exactly (`== 0` works predictably with ints — a float ledger cannot guarantee this), paise no-overflow at int64, "₹450.75 → 45075" parse-of-parts helper (text-in, int-out — the float-death edge).
2. **In-memory DB tests:** `NativeDatabase.memory()` opens a throwaway DB per test (no file, no cleanup) → constraint tests (insert `amount_minor: 0` / negative / empty-name friend → expect DB exception due to CHECK/NOT NULL) and repository-level write/read round-trips. Verified available with an optional third argument in attached isolates — memory db is enough. [CITED: drift /testing + /isolates]
3. **File-backed persistence test (REL-04):** point `NativeDatabase(file)` at a temp file, insert, close, re-open, assert rows survive — cheap deterministic restart-persistence proof without an emulator. For Android-file-like semantics in tests, drift docs describe using sqlite3's test VFS (`TestSqliteFileSystem` from sqlite3_test) for deterministic file-time behavior. [CITED: /testing]
4. **Migration harness test (Pitfall 6):** generated by make-migrations (Q3) — v1 snapshot loads + verifies. In CI: run the migration test as part of the suite; the full device-matrix (v1→N, v2→N, fresh install) applies only after real v2 exists.
5. **Integration smoke (REL-04 device-level, Wave 2):** `integration_test` (Flutter SDK package, dev dep with `sdk: flutter`) — one happy-path: open app → seed roster/entry via repo (or UI) → cold-restart the app process → balances still there. Needs a connected emulator/AVD — verify Wave 0 (`emulator -list-avds`).
6. **Reconcile test (Pitfall 2):** debug-invariant that per-friend cached/derived balance equals raw `SUM()` — one test comparing repository output against a direct table scan; PITFALLS.md recovery table: "make reconcile a first-class test".

Framework: `flutter test` (bundled; no setup beyond Flutter install). No coverage config imposed — planned per-task commands are plain `flutter test test/...`.

### Q8. Scaffold & dependency pins (plan 01-01 shape)

```bash
# [CITED: flutter create documented semantics; org/project-name are the agent's discretion to confirm with planner]
cd fintrack-ai/  # repo root — scaffold INSIDE this path (app dir name: fintrack_ai | finledger — decide at plan time)
flutter create --org in.finledger --platforms android <app_dir>   # Android-first; iOS/etc. added later by re-adding platforms
flutter pub add drift drift_flutter flutter_riverpod uuid
flutter pub add dev:drift_dev dev:build_runner
```

**pubspec pin set (verify at scaffold time against pub.dev — drift/drift_dev moved ~19h before research; caret ranges absorb patch moves):** drift ^2.35.3 · drift_flutter ^0.3.1 · flutter_riverpod ^3.4.3 · uuid ^4.6.0 · dev: drift_dev ^2.35.2 · build_runner ^2.16.1. Never add: sqlite3_flutter_libs, sqlcipher_flutter_libs. (money2, shared_preferences, share_plus, csv: later phases.) [CITED: pub.dev package pages this session]

**Flutter 3.47 build env expectations** (cross-check @flutter doctor, first build): Java ≥ 17 ✓ (25 present); Gradle 9.3.1 + AGP 9.1.0 + KGP 2.4.0 in the new template; minSdk 24 / targetSdk+compileSdk 36 — Android SDK has platform 36.1 ✓. If the Gradle daemon refuses JDK 25, set `org.gradle.java.home` in `gradle.properties` to a JDK 21. [CITED matrix: flutter.dev blog; JDK-fallback [ASSUMED]]

**Manifest posture (Phase-1 decision, owned by plan 01-01):**
- **No INTERNET permission in v1** — strongest privacy posture possible (PROJECT.md). Debug builds add INTERNET via the debug-only manifest (hot-reload tooling); the MAIN manifest must not declare it. [ASSUMED: template manifest — instrument: `grep -r "INTERNET" android/app/src/main` in a plan verification step → must be empty]
- **Backup posture (Pitfall 7 — flagged here, decided in plan):** Android 12+ needs explicit `dataExtractionRules`. Option A (auto-backup ON + rules + WAL checkpoint on pause) vs Option B (`allowBackup=false` + mandatory in-app export in Phase 3). Phase 1 = make the manifest choice deliberately; full discipline tested in Phase 3. [CITED: PITFALLS.md Pitfall 7]
- **App label**: "FinLedger" (or matching product name) — discretion.

---

## Pitfalls Walkthrough (PITFALLS.md → concrete plan coverage)

Every Phase-1-relevant pitfall from `.planning/research/PITFALLS.md` mapped to what the plans must contain — this is the section the checker probes ("what would the plan MISS?"). Paraphrases keep the numbering (quotes marked).

| Pitfall | Phase-1 requirement | Implementation source (this research) | Plan verification step (instrumented) |
|---|---|---|---|
| 1 Float money | int paise only in `domain/` + `db/`; text-parse-of-parts helper exists even if unused by UI yet; `CHECK(amount_minor > 0)` | Q2 schema, Q5 | `grep -rn "double" lib/db lib/domain` → no hits in money files; test insert `amountMinor: 0` → throws (constraint test in Q7-2) |
| 2 Mutable balance as truth | **No `balance` column anywhere.** Never `UPDATE friends SET balance`. Balances = derived streams only (Option A or B, Q6). Materialized cache is a later measured upgrade with same-transaction discipline + rebuild — never a starting column (Pitfall 2's "fine... as *cache only*", with a reconcile check) | Q6 architecture verbatim | test asserting repository net == raw SUM over table (reconcile, Q7-6); `grep -rn "balance" lib/db/tables.dart` → no column named balance |
| 3 Mutable entries | Append-only: NO product-code `UPDATE amount`/`DELETE FROM entries`. Tombstone via `deleted_at` + `updated_at` bump inside one transaction (ARCHITECTURE.md Pattern 2 verbatim). `reverses_entry_id` column exists in Phase-1 schema for later reversal linkage | Q2 + Q3 | repo code review: only `deleted_at/updated_at` in `.write(...)` on entries; a "void test" (Q7): tombstone then re-query → balance excludes row |
| 4 Delete-friend semantics | Tombstone on friends too (`deleted_at` — ARCHITECTURE.md friends model line 65). FK with NO cascade (Pitfall 4 warning sign: "Migration or DAO code contains cascading delete on friends"). Hard delete only for zero-entry friends — later UX; Phase 1 = schema + repository honors FK | Q2 | `grep -rn "cascade" lib/db/tables.dart` → none; test: deleting entry-friend FK row with live children throws (integrity check) |
| 5 Settlement as parallel system | Schema contains NO `isSettled`/`remaining`/`fullySettled` columns; settle-up = ordinary direction-flipped entry later | Q2 schema literally lacks them; ARCHITECTURE.md | schema review in checker; test: two opposite-direction entries net to exact 0 |
| 6 Migration brick | make-migrations BEFORE any UI; v1 snapshot committed to `drift_schemas/`; migration test in permanent suite; Flutter-free table files | Q3 (full sequence) | plan 01-01 ends with: `drift_schemas/*.json` in git + migration test green |
| 7 Backup posture | Manifest decision MADE in Phase 1 (`dataExtractionRules` for Android 32+ targets; allowBackup choice A/B), full discipline tested Phase 3 | Q8 manifest | plan includes the manifest edit + a note to revisit in Phase 3 checklist |
| 8 Sync creep | Sync-shaped schema only (UUIDv7, UTC timestamps, tombstones, `updated_at`, `reverses_entry_id`); ZERO server/auth/sync code; keep ledger single-tenanted | Q2/Q4 + PROJECT.md | `grep -rn -i "http\\|server\\|todo.\"sync\"" lib/` → nothing beyond comments; end-to-end app works in airplane mode (REL-04 smoke) |
| 9 UI traps | Not Phase 1 (UI = Phase 2+), but API surface must ENABLE the cure: per-friend scoped `watchHistory(friendId)` exists from day one | Q6 | repository exposes per-friend stream; plan notes Phase-2 watch-scope discipline |
| 10 Direction encoding | Canonical encoding enforced at DB: `CHECK(amount > 0)` + NOT NULL `direction` enum (iPaid=0, theyPaid=1 — index 0 semantics matter for the CASE SQL, ARCHITECTURE.md line 87) | Q2 | enum has exactly 2 members; insert with amount 0 → constraint error (Q7-2); sign theorem in LedgerMath tests |

**What plans would otherwise miss (highest-risk omissions, criterion "instrumentedChecklist"):**
1. **make-migrations ordering** — the tool must run at v1 BEFORE the first schema bump to snapshot that state; missing step = unfixable history hole (whole reason Pitfall 6 exists).
2. **Flutter-free tables.dart** — importing Flutter in that file bricks schema export/make-migrations; no codegen error hints at the cause.
3. **`drift_schemas/` committed** — without the JSON snapshots in git, `make-migrations` and migration tests cannot reconstruct history on a fresh clone.
4. **No-cascade FK discipline** — the default `references()` is fine; the failure mode is ADDING `KeyAction.cascade` reflexively.
5. **Device-level restart smoke** — unit tests prove persistence at file level; REL-04 needs one cold-restart on a real AVD in plan 01-03 (Wave 2).

---

## Assumptions Log

| # | Claim | Section | Risk if wrong | Mitigation |
|---|---|---|---|---|
| A1 | Exact `build.yaml` keys for make-migrations schema-generator (`databases: <name>: <path>`) | Q3 | Codegen fails at first run | Re-read drift.simonbinder.eu/migrations/step_by_step while implementing; 2-min fix |
| A2 | `store_date_time_values_as_text` default = epoch seconds in drift 2.35 | Q2 | Mixed timestamp storage across schema snapshots | Machine-readable either way; settle BEFORE v1 snapshot; verify in `pubspec.lock`/codegen output |
| A3 | Flutter template main manifest lacks INTERNET permission | Q8 | Privacy posture claim broken | grep check in plan (cheap, self-verifying) |
| A4 | Gradle 9.3.1 may reject JDK 25 daemon | Q1 | First build error | `org.gradle.java.home` → JDK 21; fails fast, fix known |
| A5 | Flutter install may be interactive/sudo on some Linux paths | Q1 | Wave-0 stall | tarball-in-$HOME path needs no sudo; checkpoint if the human gate is chosen |
| A6 | `customSelect`/`caseMatch` exact spellings | Q6 Option A | Code fails to compile | Option B is fully-verified fallback (two grouped sums); drift docs check at execution |
| A7 | 3.47.8/Dart 3.13.7 patch pairing (from third-party release table) | Stack | Cosmetic — 3.47.0 widely cited | 3.47.0 official; `flutter --version` at Wave 0 settles it |
| A8 | `isBiggerOrEqualValue` helper spelling | Q2 | Codegen error | drift comparison predicates page check at implementation |

## Open Questions

1. **App directory + org identifier:** `fintrack_ai` vs `finledger`, `in.finledger` — PRODUCT.md gives project name "FinLedger (fintrack-ai)". Recommend `finledger` dir + `in.finledger` org; planner confirms.
2. **Balances query option A vs B:** Option A (single SQL, matches ARCHITECTURE.md exactly) vs Option B (two typed grouped sums). Either satisfies BAL-01. Recommend A (one canonical query), with B as verified fallback.
3. **WAL checkpoint timing (Pitfall 7):** drift's default journal mode on Android (WAL assumed) [ASSUMED] — decide at Phase-1 manifest/backups decision or Phase 3; verify then; does not block Phase 1 build.
4. **`reverses_entry_id` now vs. at reversal feature:** recommended now (schema-only, zero behavior); planner may defer it for a minimal v1 schema — deferring means an immediate v1→v2 column-add migration in a later phase; PITFALLS.md Pitfalls 3/8 both assume the linkage exists.
5. **Flutter install path:** official tarball vs puro — planner/user pick at Wave 0; tarball is the no-sudo default recommendation.

---

## Validation Architecture

> `workflow.nyquist_validation` is enabled (config.json) — phase work must test each criterion, instrument the highest-risk verifications, and keep runs fast per task.

### Test Framework

| Property | Value |
|---|---|
| Framework | `flutter test` (bundled with Flutter 3.47; Dart test infra) + `integration_test` (SDK package) for the device smoke |
| Config file | none needed — default `test/` layout from `flutter create`; Wave-0 scaffold creates it |
| Quick run command | `flutter test` (unit battery, seconds once SDK installed) |
| Full suite command | `flutter test` + `flutter test integration_test/smoke_test.dart` (needs connected AVD) |
| Framework install | Wave 0: install Flutter stable → `flutter doctor -v` green gate (see Q1) |

### Phase Requirements → Test Map

| Req | Behavior under test | Test type | Automated command (per task) | Exists after |
|---|---|---|---|---|
| REL-01 | paise-exact math, no float drift; parse-of-parts | unit (pure Dart) | `flutter test test/domain/ledger_math_test.dart` | plan 01-02 |
| REL-01 | DB rejects amount ≤ 0, oversized/empty names | unit (memory db) | `flutter test test/db/constraints_test.dart` | plan 01-01 |
| BAL-01 | signed net = Σ(iPaid) − Σ(theyPaid), tombstones excluded, settle→0 exact | unit (memory db) | `flutter test test/repo/balances_test.dart` | plan 01-02 |
| REL-04 (file-level) | rows survive close/reopen of a file-backed db | unit (temp file) | `flutter test test/db/persistence_test.dart` | plan 01-01/01-02 |
| REL-04 (device-level) | cold-restart keeps balances | integration smoke | `flutter test integration_test/smoke_test.dart` (AVD) | plan 01-03, Wave 2 |
| PIT-6 | make-migrations harness: v1 snapshot loads; migration test green | unit | `flutter test test/db/migration_test.dart` | plan 01-01 |
| ENT-04 | no `INTERNET` permission in MAIN manifest | static check (instrumented) | `grep -r "INTERNET" android/app/src/main` → empty | plan 01-01 |
| PIT-8 | zero network/auth code | static check (instrumented) | `grep -rniE "http|firebase|supabase" lib/` → nothing real | plan gate |
| Q4 | UUIDv7 → `Uuid.isValidUUID` strict | unit | `flutter test test/domain/uuid_test.dart` | plan 01-02 |

### Sampling Rate

- **Per task commit:** quick unit battery (`flutter test`, seconds) + the task's targeted file.
- **Per wave merge:** full `flutter test` + instrumented greps above.
- **Phase gate:** full suite green + one integration smoke on an AVD + `dart run drift_dev make-migrations` idempotence (re-run produces no diff on `drift_schemas/`).

### Wave 0 Gaps (must be created first)

- [ ] Flutter SDK install + `flutter doctor` green (Q1)
- [ ] `flutter create` scaffold + dependency set verified on pub.dev
- [ ] `build.yaml` (+ first `make-migrations` run producing `drift_schemas/`)
- [ ] test helpers: in-memory `AppDatabase(super.e)` ctor (already in design), `test/db/` files above
- [ ] AVD sanity (`emulator -list-avds`) — device smoke needs it in Wave 2

**Manual-only:** none — even the device smoke is automatable via `integration_test` with an attached AVD; AVD availability is the only environment gate.

---

## Sources

### Primary (HIGH confidence — official)
- pub.dev verified-publisher package pages (versions, dates, dependency graphs): drift, drift_dev, drift_flutter, flutter_riverpod, uuid (+ example + `Uuid` API reference), money2, sqlite3_flutter_libs [all fetched this session]
- drift.simonbinder.eu: `/dart_api/tables`, `/dart_api/select`, `/dart_api/expressions`, `/dart_api/transactions`, `/migrations`, `/migrations/step_by_step`, `/migrations/exports`, `/migrations/tests`, `/setup`, `/isolates`, `/testing` [several pages' exact clauses quoted above]
- github.com/simolus3/sqlite3.dart `UPGRADING_TO_V3.md` — sqlite3 3.x hooks migration + encryption hook options
- flutter.dev "What's new in Flutter 3.47" + docs.flutter.dev/release/release-notes — 3.47.0, Android dependency matrix (Java 17/KGP 2.4.0/AGP 9.1.0/Gradle 9.3.1/minSdk 24/target+compile SDK 36)
- github.com/onepub-dev/money.dart `common_currencies.md` — INR row (₹, S##,###.00, 2 decimals, 191 currencies total)
- `.planning/research/{STACK,ARCHITECTURE,PITFALLS}.md` — in-repo locked decisions this research implements/corrects

### Secondary (MEDIUM)
- awesomeflutter.com release history table — Flutter/Dart patch-pairing dates (3.47.8/3.13.7, 23 Oct 2026); cross-checked against api.dart.dev stable host (3.13.5) and CHANGELOG headlines
- Drift changelog release timing (drift_dev 2.35.2 vs drift 2.35.3 same-day — pin-to-minor practice)

### Local (VERIFIED this session)
- Machine environment probe: Flutter/Dart absent; OpenJDK 25.0.4; `~/Android/Sdk` platforms 36.1/37.0, build-tools 36.0.0, adb 1.0.41

## Metadata

**Confidence breakdown:**
- Stack/versions: HIGH — every pin opened on pub.dev this session; publishers verified
- Schema/APIs: HIGH (core) — mechanics verified from drift's official docs pages; exact symbols in 3 spots (A1, A2, A6/A8) flagged [ASSUMED] with cheap re-checks
- Architecture fit: HIGH — this research transcribes ARCHITECTURE.md + PITFALLS.md, which were themselves multi-source verified
- Environment: MEDIUM — probed locally; Flutter install + Gradle/JDK interplay not yet exercised

**Research date:** 2026-10-24
**Valid until:** 2026-11-07 (drift released <24h before research — fast-moving project; re-verify drift/drift_dev/build_runner pins if plans execute beyond ~2 weeks; caret ranges protect patch-level moves anyway)

**Committed files this research depends on:** `.planning/research/STACK.md` (superseded in 2 rows — see Scope Corrections), `.planning/research/ARCHITECTURE.md` (schema/boundary law), `.planning/research/PITFALLS.md` (verification law)
