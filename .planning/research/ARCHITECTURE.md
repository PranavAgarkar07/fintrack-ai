# Architecture Research

**Domain:** Offline-first personal-finance ledger mobile app (Flutter, solo-user friendly-money tracking)
**Researched:** 2026-10-24
**Confidence:** MEDIUM (offline-first layering verified against official Flutter/Android docs; storage versions verified on pub.dev; ledger/sync patterns cross-referenced across multiple independent practitioner implementations)

## Standard Architecture

Offline-first ledger apps converge on one extremely consistent shape: **the local database is the single source of truth (SSOT)**, the UI never bypasses it, and every later capability (sync, backup, export) attaches *around* the repository boundary, never inside a screen. Flutter's official app-architecture guidance (docs.flutter.dev → Design patterns → Offline-first) prescribes exactly this: repositories combine local and remote data sources and are the only place data is modified; higher layers read only from the repository. Android's data-layer guide (offline-first) says the same in stronger words — the local data source "must be the exclusive source of any data that higher layers read."

For FinLedger v1, the network data source is *omitted entirely* (no backend), which collapses the pattern to its happy case: 4 layers, one of them reserved for the future.

### System Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                     PRESENTATION (Flutter widgets)                    │
│   ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐   │
│   │ BalancesOverview │  │ FriendHistory    │  │ AddEntry form    │   │
│   │ (home/landing)   │  │ (per friend)     │  │ (both directions)│   │
│   └────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘   │
├────────────┴──────────────────────┴──────────────────────┴────────────┤
│                     STATE (Riverpod providers)                        │
│   friendsWithBalancesProvider  friendEntriesProvider(friendId)        │
│   entryControllerProvider        ← commands only, no data state      │
├───────────────────────────────────────────────────────────────────────┤
│                     DOMAIN (pure Dart, no Flutter)                    │
│   Money(int minor, currency)   EntryDirection   LedgerMath            │
├───────────────────────────────────────────────────────────────────────┤
│                     DATA (repository = SSOT boundary)                 │
│    ┌───────────────────────────────┐  ┌─────────────────────────┐    │
│    │ LedgerRepository (Drift DAO)  │  │ ExportService (CSV/.db) │    │
│    │ single read/write path        │  │ BackupService           │    │
│    └──────────────┬────────────────┘  └────────────┬────────────┘    │
├───────────────────┴─────────────────────────────────┴─────────────────┤
│                     PERSISTENCE (Drift over SQLite) — SOURCE OF TRUTH │
│   ┌──────────────┐  ┌────────────────────────────────────────────┐   │
│   │ friends      │  │ entries (append-only, signed, sync-shaped) │   │
│   └──────────────┘  └────────────────────────────────────────────┘   │
├───────────────────────────────────────────────────────────────────────┤
│   ~ FUTURE MILESTONE SLOT ~  SyncEngine (outbox/pull-push) plugged    │
│   in BEHIND the repository — v1 dependencies must not touch this row  │
└───────────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|------------------------|
| Screens (presentation) | Render data, dispatch user intents (add entry, delete entry, export). Never touch Drift directly | Plain Flutter widgets + Riverpod `Consumer` |
| Riverpod providers | Bridge Drift's reactive streams to widgets; own command flow with loading/error state | `StreamProvider` (wrapping Drift `.watch()`) + `Notifier` for commands |
| Domain (`Money`, `LedgerMath`) | Money arithmetic in minor units, sign-interpretation rules, input parsing/formatting | Pure Dart classes, zero Flutter deps, fully unit-testable |
| `LedgerRepository` | THE single read/write path to the DB. Enforces invariants (positive amounts, tombstones, timestamps) inside one transaction | Drift DAO wrapping generated database |
| Drift database | Persistence SSOT. Schema, migrations, reactive `watch()` queries | Drift 2.35.x (verified maintained pub.dev, 1.74M weekly downloads, Flutter Favorite) |
| `ExportService` | Serialize entries to CSV, share via OS sheet; full DB backup | `csv` + `path_provider` + `share_plus`; `VACUUM INTO` for .db backup |
| SyncEngine (reserved) | Not built in v1. Plugs in behind the repository; v1 just shapes the schema for it | (future) outbox/pull-push, LWW merge |

### The data model this architecture implies

```
friends
├── id           TEXT PK    -- client-generated UUID (NOT autoincrement)
├── display_name TEXT
├── created_at   DATETIME
└── deleted_at   DATETIME NULL   -- tombstone; NULL = live

entries   (append-only: INSERT + tombstone-delete; no in-place amount edits in v1)
├── id            TEXT PK   -- client-generated UUID
├── friend_id     TEXT FK → friends.id
├── direction     ENUM(i_paid | they_paid)
│                            -- direction stores WHO MOVED money;
│                            -- amount is ALWAYS a positive int
├── amount_minor  INTEGER    -- paise (INR minor units), never float
├── currency      TEXT DEFAULT 'INR'
├── occurred_at   DATETIME   -- user-visible date
├── note          TEXT NULL
├── created_at    DATETIME
├── updated_at    DATETIME   -- present from day one (sync-shaped)
└── deleted_at    DATETIME NULL  -- tombstone; NULL = live

Indexes:
  idx_entries_friend      ON entries(friend_id, occurred_at)
  idx_entries_updated_at  ON entries(updated_at)     -- future sync delta reads
  idx_friends_deleted     ON friends(deleted_at)
```

Sign convention (pick once, enforce in domain): `net = Σ(amount WHERE direction=i_paid) − Σ(amount WHERE direction=they_paid)`. **Positive net = friend owes the user**; negative = user owes the friend. The sign is interpreted at presentation time, never stored as a negative amount — this keeps both debt directions first-class, as PROJECT.md requires.

## Recommended Project Structure

```
lib/
├── db/                       # Drift — generated code quarantine
│   ├── tables.dart           # Friends, Entries table definitions
│   ├── app_database.dart     # DriftDatabase open, migrations, DAOs
│   └── app_database.g.dart   # (generated)
├── domain/                   # Pure Dart, no Flutter/db imports
│   ├── money.dart            # int minor units + format/parse
│   ├── entry_direction.dart  # the two directions, sign rules
│   └── friend_balance.dart   # projection type for overview
├── repo/
│   └── ledger_repository.dart     # ONLY code importing both db/ and domain/
├── state/
│   ├── providers.dart        # StreamProviders over repository watches
│   └── entry_controller.dart # Notifier: add/delete entry intents
├── services/
│   ├── export_service.dart   # CSV via csv package + share sheet
│   └── backup_service.dart   # VACUUM INTO .db backup
└── screens/
    ├── balances_overview/    # landing: friends + net balances
    ├── friend_history/       # per-friend entries
    └── add_entry/            # both-direction entry form
```

### Structure Rationale

- **`db/` isolated:** Drift codegen noise (`.g.dart`) and table classes stay quarantined; nothing outside `repo/` imports from here. When a sync engine arrives later, it also accesses the DB only *through* the repository or a sibling DAO — not scattered through screens.
- **`domain/` dependency-free:** Money rules (the one place arithmetic bugs become real money bugs) are pure and testable. This is the file where floats die.
- **Flat `repo/`, `state/` split:** For a solo dev, one repository class over two tables is right; premature multi-package layering (melos, packages/) is ceremony without payoff at this size, but the *boundary* is still kept — only `repo/` may import `db/`.

## Architectural Patterns

### Pattern 1: Local-DB-as-SSOT with reactive read pipeline (Drift `watch` → Riverpod stream provider)

**What:** All reads are Drift queries marked `.watch()`, which emit a new `Stream` value whenever any underlying table row changes. Riverpod wraps these streams; widgets rebuild from them. There is no hand-rolled cache, no state duplication of DB content — the DB event directly drives UI state.

**When to use:** Any offline-first app whose state is *derived from persisted data* — exactly a ledger's situation. This is why query-time balance aggregation is nearly free here: recomputation happens only on write events, and Drift does the watching.

**Trade-offs:** (+) One source of truth, zero cache-invalidation code, works identically when sync arrives (server rows land in the same tables → same streams refresh). (−) Every insert recomputes whole watch queries — matters only at large scale (see Scaling). Runtime `watch()` originally had a per-stream `Stream` one-table limitation; modern Drift supports multi-table watch without `Stream` pitfalls at realistic scale.

**Example:**
```dart
// repo/ledger_repository.dart
class LedgerRepository {
  LedgerRepository(this._db) {
    _db = AppDb.instance;
  }
  final AppDb _db;

  /// Balances overview = ONE SQL query. Positive result => friend owes user.
  Stream<List<FriendBalance>> watchBalances() {
    return _db.entries
        .selectOnly()
        .join([
          innerJoin(_db.friends, _db.friends.id.equalsExp(_db.entries.friendId)),
        ])
        .addColumns([_db.entries.amountMinor.sum()])
        // SUM with direction-aware sign; amount_minor stored always positive
        ...
        .watch()             // reactive: re-emits on every insert/delete
        .map(_friendBalanceFromRows);
  }
}
```
```dart
// state/providers.dart — bridging, zero extra state
final balancesProvider =
    StreamProvider.autoDispose((ref) => ref.watch(repoProvider).watchBalances());
```

### Pattern 2: Single-writer repository with transactional invariants (all writes funnel through one path)

**What:** Every mutation — insert entry, tombstone-delete, (later) sync upsert — goes through `LedgerRepository`, always inside a Drift transaction. Invariants live in one place: amount must be a positive int, `updatedAt` must be advanced, friend must be live, etc.

**When to use:** Always. The specific value here: when the future SyncEngine lands, it is just *another caller* of the same repository methods — it cannot fork the write path, clobber timestamps, or skip invariants because they already exist.

**Trade-offs:** (+) One place to audit correctness; invariants can't drift between call sites; trivial to test with an in-memory Drift DB. (−) Slightly more indirection for what looks like trivial CRUD — worth it, this file *is* the product's correctness core.

**Example:**
```dart
Future<void> insertEntry(EntryDraft draft) {
  final now = DateTime.now().toUtc();
  return _db.transaction(() async {
    assert(draft.amountMinor > 0);          // guard: positivity invariant
    await _db.into(_db.entries).insert(
      EntriesCompanion.insert(
        friendId: draft.friendId,
        direction: draft.direction,         // sign lives HERE, not in amount
        amountMinor: draft.amountMinor,     // paise, int, always positive
        currency: 'INR',
        occurredAt: draft.occurredAt,
        createdAt: now,
        updatedAt: now,                     // sync-shaped from row #1
      ),
    );
  });
}

Future<void> deleteEntry(String entryId) {
  // Tombstone, never hard DELETE (resurrection + sync). v1 = visual delete.
  return _db.transaction(() async {
    await (_db.update(_db.entries)
          ..where((e) => e.id.equals(entryId) & e.deletedAt.isNull()))
        .write(EntriesCompanion(deletedAt: Value(DateTime.now().toUtc()),
                                updatedAt: Value(DateTime.now().toUtc())));
  });
}
```

### Pattern 3: Append-only event rows + soft-delete tombstones (sync-shaped schema without a server)

**What:** Entries are immutable events keyed by client-generated UUIDs. Corrections are expressed as new events (v1: tombstone + re-add; later milestone: encoded reversal entries). No column is ever a *server-assigned* identity; `updated_at`/`deleted_at` exist from day one.

**When to use:** Any local-first app that *might* gain multi-device or multi-party sync later. Ledger entries are ideal event-sourcing material because they are already immutable; the hisab open-source expense tracker (same domain, Drift-based) validates this exact schema shape as its sync foundation (`updatedAt > lastSync` push, LWW merge, `deletedAt` tombstones). Literature on local-first sync is unanimous on the three prerequisites: client-generated IDs, soft deletes, change timestamps.

**Trade-offs:** (+) v1 stays 100% serverless; the future sync milestone becomes additive (schema already merge-ready); history remains auditable — an entry survives as a row even when "deleted." (−) Slightly more code than raw CRUD (timestamps, tombstone filtering everywhere: every live-data query gains `WHERE deleted_at IS NULL`). Do not skip tombstones "temporarily" — retrofitting them onto live hard-deleted data is the classic sync-enablement disaster: deletion is precisely the operation that cannot ship without them.

**Example:**
```sql
-- Live balances: aggregate query-time, tombstones filtered here
SELECT f.id, f.display_name,
       COALESCE(SUM(CASE e.direction
         WHEN 0 THEN e.amount_minor      -- i_paid  → friend owes user
         ELSE -e.amount_minor END), 0)   -- they_paid → user owes friend
FROM entries e
JOIN friends f ON f.id = e.friend_id
WHERE e.deleted_at IS NULL AND f.deleted_at IS NULL
GROUP BY f.id;
```

## Data Flow

### Write path (record a purchase the user paid for a friend)

```
[User fills AddEntry form]
     ↓  (intent)
entryControllerProvider (Riverpod Notifier)
     ↓  (validate via Money parse → int paise)
LedgerRepository.insertEntry()          ← invariants live here
     ↓  (single transaction)
Drift → SQLite INSERT (entries row, uuid, direction, amount_minor)
     ↓  (Drift watcher fires automatically)
StreamProvider emits updated List<FriendBalance> / List<Entry>
     ↓
BalancesOverview / FriendHistory screens rebuild
```

Note the write path has **no network and no round trip**: UUID generated client-side means offline creation is identical to online creation. Amount conversion (₹ string input like "250.50") → `25050` paise happens once, at the domain `Money.parse` boundary — everything downstream is integer arithmetic.

### Read path (the landing question, answered structurally)

```
SQLite (entries + friends) → Drift watch query (GROUP BY, signed SUM)
     → StreamProvider → BalancesOverview
```

Because the *entire* home screen is derivable from ONE aggregate query, the balances-overview pattern is structurally the cheapest landing screen in this architecture — one reactive stream to subscribe, no fan-out rebuild cascade. (The product-level landing-screen decision remains a separate research question for later, but architecture-wise this screen costs almost nothing.)

### Export / backup flow

```
[User taps Export] → ExportService
     → Drift SELECT (all live entries ordered by occurred_at)
     → csv package: List<List> → CSV string (escape commas/quotes)
     → path_provider temp dir → File write
     → share_plus → native share sheet (WhatsApp/Drive/Files/email)
[Backup variant] → backup_service: raw `VACUUM INTO 'backup.db'`
     → consistent snapshot even while app writes (races WAL; File.copy does not)
```

### Key Data Flows

1. **Entry → balance:** No separate "balance update" step exists. Balances are always a pure function of entries; the reactive query is the "update." This eliminates an entire class of consistency bugs (cache vs entries disagreeing).
2. **Local rows ↔ future sync:** When the later milestone lands, the flow inserts are: SQLite rows with `updated_at > last_sync_cursor` are pushed; pulled rows upsert by UUID with LWW on `updated_at`; tombstones propagate deletes. v1 code needs zero changes for this — only the new SyncEngine is added and it calls the same repository.
3. **App data → user's pocket (backup):** Export flows outward through files + share sheet; import (restore) is read-only-validated insert through the same repository. Keeping backup as a repository consumer means a future "restore on new device" works even before sync exists.

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| 0–1k entries (≈ 2–7 years of one solo user) | Nothing. SUM-per-read with `idx_entries_friend` is effectively instant; balance-as-query wins |
| 1k–50k entries / friends become app users themselves | Still aggregate queries (SQLite handles this trivially); sync milestone arrives here — outbox + LWW pull/push *behind* the repository; add `sync_state` cursor table |
| 50k+ entries (unlikely for personal ledger) | First optimization, only if measured: `friend_balances` materialized projection maintained in the same transaction as entry writes (practitioner ADRs make it explicitly an upgrade path, not a starting point) |

### Scaling Priorities

1. **First bottleneck (real-world): not query speed — schema gravity.** The mistake to avoid is architecture that hard-codes "one device, one user" identity: auto-increment PKs, server-issued ids, no timestamps, no tombstones. Those choices would force a data migration + merge-code rewrite at the first sync milestone. Prevented by Patterns 2–3.
2. **Second bottleneck: balance recompute fan-out.** At large entry counts, one UI write cascading full re-aggregations would show up. The answer is a transaction-maintained balance projection — but only after profiling says so.

## Anti-Patterns

### Anti-Pattern 1: Network-first mental model (server as source of truth)

**What people do:** Build UI that calls an API and stores its response in local state; treat SQLite as a mere cache; make the offline experience a special case.
**Why it's wrong:** For a money app it's existential — the user is on a phone, mid-conversation with the friend they just paid for. Any "loading/failed" state blocks the event they want captured the second it happens. Official offline-first guidance is unambiguous that this inverts reliability and consistency.
**Do this instead:** Local DB is SSOT for both reads and writes; there is simply no network in v1. The UI never "goes offline" because it was never online.

### Anti-Pattern 2: Derived state stored as a second truth (materialized balance column in v1)

**What people do:** Store `balance` on the friends row and update it on every entry insert (or via trigger), because "reads must be O(1)".
**Why it's wrong:** Two representations of the same fact across years of solo development = eventual divergence, and the diverged number is *money*. Every bug class in both representations becomes user-visible. At ledger scale the aggregate query is microseconds.
**Do this instead:** Balance is always computed by the reactive SUM query. Keep the materialized column documented as a measured, later optimization with a same-transaction invariant (per the referenced practitioner ADR: "add a cached balance column maintained in the same transaction... as new ADR" — an *upgrade path*, not a starting point).

### Anti-Pattern 3: Floats/decimals for money, signs smuggled into amounts

**What people do:** Store `amount` as `double` rupees (or add signed negative values: -400 for the pay-back).
**Why it's wrong:** IEEE-754 drift is silent and accumulates (the archetypal 0.1+0.2 failure); a ledger whose sums are off by a whisper loses all credibility. Negative amounts everywhere also make every query and export need sign-decoding, and make the "who owes whom" story hidden data instead of explicit data. Industry consensus (Modern Treasury, Stripe-style accounting, multiple ledger libraries) is integer minor units only, and ledger libraries additionally enforce "no floats anywhere." PROJECT.md explicitly demands both directions be first-class — explicit `direction` column does that; negative hacks don't.
**Do this instead:** `amount_minor INTEGER` always positive (paise), `direction` enum carries the sign, currency string rides along (`'INR'` even though single-currency v1 — it costs one column and removes a later migration).

### Anti-Pattern 4: Hard deletes and integer auto-increment PKs

**What people do:** `DELETE FROM entries WHERE id = ?`, `INTEGER PRIMARY KEY AUTOINCREMENT`.
**Why it's wrong:** A hard-deleted row cannot be told apart from a never-existed row by any future sync engine — the delete resurrects on the next pull (documented failure mode in offline-sync testing literature; Couchbase built entire tombstone machinery for this reason). Auto-increment ints collide across devices — two phones both mint entry #42.
**Do this instead:** UUID text PKs (client-generated; computable offline), `deleted_at` tombstones, every live query filters `deleted_at IS NULL`. Cost today: ~zero. Cost if retrofit later: data migration across every device, merge logic redesign.

### Anti-Pattern 5: Screens/DAO bypass (UI reading Drift directly, write logic in widgets)

**What people do:** Widgets open Drift queries inline; two screens each implement "add an entry" slightly differently.
**Why it's wrong:** Invariants (positivity, timestamps, tombstones, friend liveness) get implemented N times and drift apart — the #1 source of silent data corruption in hobby Flutter apps, and the boundary future sync would sit behind dissolves.
**Do this instead:** One repository, one write path, providers as the only presentation→data bridge.

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| None (network) | — deliberately absent in v1 | The absence is the architecture; sync milestone will add it *below* the repository |
| OS share sheet | `share_plus` (`SharePlus.instance.share(ShareParams(files: [XFile]))`) | Write a real temp `File` via `path_provider` rather than `XFile.fromData` — attachment-reliability gotcha with `fromData` in several mail clients |
| Device filesystem | `path_provider` (`getApplicationDocumentsDirectory`) | Temp dir purges; documents dir persists for backups |
| Device storage | Drift 2.35.x over SQLite (bundled sqlite3) | Enable WAL mode; Drift `watch()` + migrations; isolate-friendly |
| Platform UI | Flutter Material 3, phone-first layout | Landing screen = balances overview (structurally cheapest; product choice confirmed separately) |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| Screens ↔ State | Riverpod providers only (`ref.watch` for data, `ref.read` for commands) | Screens never import `db/` |
| State ↔ Data | Repository interface (`watchBalances`, `insertEntry`, `deleteEntry`, `watchHistory`) | State layer holds zero DB truth |
| Repository ↔ Domain | Domain types in, domain types out (`EntryDraft`, `FriendBalance`) | `Money` conversions happen here and nowhere else |
| Domain ↔ everything | No imports from db/state/screens | Pure; the arithmetic audit surface |
| Services ↔ Repository | Export/backup read via repository (or Drift directly, read-only) | Backup bypasses tombstone filtering (exports include deleted rows for auditability — a deliberate choice to log at plan time) |
| Future SyncEngine ↔ Repository | Calls the same public methods + reads delta queries | v1 constraint: repository must expose everything needed so the engine needs no seat at tables |

## Sources

- **Flutter official app-architecture docs — Offline-first support** (docs.flutter.dev/app-architecture/design-patterns/offline-first) — repository-as-SSOT, local+remote source combination. [HIGH confidence, official docs]
- **Android Developers — App architecture: Data layer / offline-first** (developer.android.com) — same layering and SSOT principle; schema hints: synced flag, `lastModified`, `operationType`. [HIGH confidence, official docs]
- **pub.dev verified package pages (cross-check):** drift 2.35.3 (published 2026-10, 1.74M weekly downloads, Flutter Favorite, all 6 platforms) — actively maintained; isar 3.1.0+1 stable last published ~3 years ago with v4 stuck at dev prerelease — stalled maintenance. [HIGH confidence, official package registry]
- **riverpod.dev** (official) — reactive caching/data-binding framing; provider composition idioms. [HIGH confidence, official docs]
- **Modern Treasury — "Floats Don't Work For Storing Cents"** (2025) — int64 minor-units rationale. [MEDIUM]
- **open-ledger, zerobook, pluts, inventory-ledger ledger implementations** (GitHub) — converging on append-only immutable entries, integer minor units, balance = SUM-with-sign, corrections via reversal entries, cached-balance-as-upgrade-path. [MEDIUM – multiple independent implementations agree]
- **proxy-library ADR 0004 (append-only ledger)** — SUM-per-read accepted at small scale; materialized balance as same-transaction upgrade. [MEDIUM]
- **hisab PLAN.md (RagedPanda/hisab)** — same-domain open-source expense tracker already planning Drift + `updatedAt`-LWW push + `deletedAt` tombstone sync. [MEDIUM – practitioner, nearly identical domain]
- **Offline-first sync testing literature & Couchbase tombstone docs (2026)** — resurrection-of-hard-deletes failure mode; clock-skew caveats for LWW. [MEDIUM]
- **db_exporter (pub.dev), offline_storage reference app, share_plus docs** — CSV/.db export patterns; `VACUUM INTO` vs `File.copy` correctness under WAL. [MEDIUM]

---
*Architecture research for: offline-first friend-money ledger mobile app (FinLedger v1)*
*Researched: 2026-10-24*
