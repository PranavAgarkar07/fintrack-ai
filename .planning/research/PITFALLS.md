# Pitfalls Research

**Domain:** Friend money ledger — offline-first mobile app (Flutter), solo-first usage, later optional shared sync
**Researched:** 2026-10-24
**Confidence:** MEDIUM (cross-verified across independent sources: fintech ledger engineering writeups [Modern Treasury, Square, interview-prep playbooks], Drift official docs + real migration post-mortems, official Android backup docs, Flutter perf docs, SO canonical answers. Weak spot: almost no public post-mortems exist for *friend-ledger apps specifically*, so adjacent-domain evidence carries the weight — flagged inline where relevant)

---

## Critical Pitfalls

### Pitfall 1: Float / double for money amounts (rounding drift)

**What goes wrong:**
Balances drift by 1–2 paise. `0.1 + 0.2 = 0.30000000000000004` is not a joke in a ledger: every "I paid ₹X" entry stored as a `double` accumulates base-2 rounding error on every add, and a net balance summed across a semester of entries can be visibly wrong (₹1250.00 shows as ₹1249.99). Worse, comparisons (`balance == 0` for "fully settled") fail intermittently, so settle-up states flicker between "settled" and "₹0.01 remaining."

**Why it happens:**
Naturally: user input is "₹450.75", which reads as a decimal number, and Dart's naive reflex is `double amount = 450.75`. Currency *displays* as decimal, so people model it as decimal. Also ₹450.75 is "exact enough" for one value — the drift only shows up in the sum, which is exactly what this app exists to compute. Classic discovery-in-production.

**How to avoid:**
- Never allow `double`/`float` in the money path. Store and compute in **64-bit integer minor units (paise)**: `450.75` → `45075`. This is the industry default (Modern Treasury, Stripe, Vendure all use integer minor units). Sign convention lives in the direction column, not in the amount (see Pitfall 10).
- Use a single `Money` value type (int paise + implicit INR scale) at the domain layer; Drift column type `int64`/integer.
- **Parse input as text, not as double**: from the keyboard string `"450.75"`, split on `.` and compute `rupees * 100 + paise` in integers. NEVER `double.parse("450.75") * 100` → `45074.999999999996` → truncated to `45074` (user saves ₹450.74!). This parse bug is the most common way even *careful* integer-amount apps surface drift at the input edge.
- Integer math only: `entrySum = paidByMe - repaidToMe`; sign gives direction for the *sum*. No division needed unless splitting a purchase among people (none in v1 — each entry is one friend's full IOU).
- Round *once*, deliberately, only at the "split one purchase among N friends" edge if that feature is ever added — not mid-chain.

**Warning signs:**
- Any occurrence of `double` in model/DAO files.
- Balance shown with trailing noise (`1234.560000000001`).
- A "correct the balance" button appearing as a band-aid feature.
- `0.01` mismatches during a manual re-entry test.

**Phase to address:** Phase 1 (data model + ledger core). Must be locked in before any entry-writing UI exists, because retrofitting double→int means migrating every stored row.

---

### Pitfall 2: Storing a mutable "current balance" as the source of truth (cumulative-balance column drift)

**What goes wrong:**
This is the **generalized form of the user's own failure mode** and the number-one ledger-architecture mistake. Three variants:

1. **Balance column updated on each insert** ("friend.balance += 500"). Any code path that forgets to update it (new entry types, backfills, bug fixes, batch imports) corrupts state permanently — there is no way to know what the *true* balance is, because the truth is no longer computable.
2. **Running-balance column stored per transaction row** ("balance after this entry"). Any re-edit/re-delete reorder of history makes all later rows wrong; the dba.stackexchange running-balance discussions note that stored running-balance rows assume a strict chronological ordering that sorting and paging break.
3. **Two-step derive-and-cache** ("compute SUM → write back to balance table") done outside a single DB transaction. On crash between the two writes, the cache silently diverges.

**Why it happens:**
Balance-as-stored-column feels simpler and is justified in high-scale fintech (techinterview notes denormalized balance caches are the norm *at bank scale*, with explicit reconciliation jobs). A solo dev copies the pattern without the reconciliation discipline — or worse, implements "last known balance + new delta" because it avoids one `SUM` query.

**How to avoid:**
- **Entries are the source of truth; balance is always derived**: `balance = SUM(direction-adjusted amount) WHERE friend = X`. With a per-friend index this is sub-millisecond at v1 scale (a semester ≈ ≤200 entries/friend).
- If a materialized per-friend balance row exists (fine for fast home-screen reads), it is a *cache only*: (a) updated inside the same Drift transaction as the entry insert, and (b) trivially rebuildable via a "recompute from entries" path — and run that reconcile check in debug builds (`debugPrint` mismatch = assertion failure).
- Never store a per-entry running balance column. Render history's running balance at *paint time* from the derived list.
- All entry writes go through one repository function, inside `db.transaction(() { ... })`, entry-insert + cache-update in the same atomic step. This kills local "concurrent update" bugs too — Flutter isolate is single-threaded so double-spend is rare, but two write paths (UI action + any future background recompute) racing without a transaction is a real lost-update vector.

**Warning signs:**
- `UPDATE friends SET balance = ...` anywhere in the codebase.
- A migration plan that includes "we'll have to touch the balance column" for a new entry feature.
- Balance that stops matching `SUM()` in SQLite CLI against the raw table — check this once, cheaply, in a test.

**Phase to address:** Phase 1 (data model). Re-verify at every phase that touches entries.

---

### Pitfall 3: Mutable-entry design — editing/deleting entries that already "happened" (ghost balances)

**What goes wrong:**
User realizes they fat-fingered ₹580 as ₹85 or that an entry was recorded against the wrong friend. Naive designs offer direct `UPDATE amount` / `DELETE row`. Consequences:

- **Edit**: silently unbalances any ledger view already shown or any manifest the user mentally "settled" — their ₹₹ memory of "we were even" now quietly changed.
- **Delete with cascade**: destroys the friend's history; the *record of money actually exchanged* vanishes (this isn't an app-account artifact; it's the user's real-world memory).
- **Delete without cascade**: FK failure at runtime, or orphaned amounts (see Pitfall 4).

**Why it happens:**
CRUD habits. Regular apps are databases; ledgers aren't. Financial-domain consensus is unambiguous (Modern Treasury *How to Scale a Ledger*, Square's Immutable Books, systemdesignsandbox's double-entry guide): mutating an immutable ledger is the named anti-pattern; a correction is a **new reversing entry**, and history is preserved.

**How to avoid:**
- **Append-only ledger, full stop**. No `UPDATE`/`DELETE` on the entries table in product code paths.
- **Voids/edits as reversal entries**: "Edit entry X" UI actually (a) inserts a reversal row referencing `reverses_entry_id = X` with the impact of flipping X's signed amount, then (b) inserts a replacement row; or, simpler for v1, a single "void" toggle + fresh entry. Set reversal-once enforcement (a partial unique index on `reverses_entry_id WHERE NOT NULL`) if SQLite is used directly.
- **Distinguish pending vs posted**: entries created < 1 minute ago may offer true delete (typo-guard window); after that, reversal only. Modern Treasury's model: "Only pending Entries can be replaced; posted and archived Entries are permanent."
- History view always shows both the original and the reversal (with "voided" badge) — users must see their money history, not a magic shrink.

**Warning signs:**
- Any `UPDATE`/`DELETE` SQL against the entries table.
- UI shows a plain trash-can icon on old entries with no void semantics.
- Tests written only against happy-path inserts — no reversal/void tests exist.

**Phase to address:** Phase 1 (schema + write API design). Editing UX itself lands in Phase 2.

---

### Pitfall 4: Delete-friend semantics wrong (orphaned amounts / forced full purge)

**What goes wrong:**
User wants to remove an old roommate/contact from the list. Two naive behaviors:

1. **Cascade-delete friend + entries**: friend disappears but the *money* disappeared too — dozens of historical rupees vaporize. Terrible for a ledger whose whole point is remembering.
2. **Block deletion while entries exist** ("Cannot delete, has history"): user's only escape is clearing app data or reinstalling — losing *all* friends' data — or dragging the dead friend around forever.

Both destroy the app's core value proposition (never forgetting what's owed) and push the user to abandon the app.

**Why it happens:**
Delete is reflexively modeled as "row removal," and solo fresh-start apps rarely spec the friendship-lifecycle edge until a user (the developer, week 2) hits it.

**How to avoid:**
- **No true delete for friends with history.** Model it as *archive* (boolean `archivedAt`): hidden from the balances list by default, entries and balance fully intact, restorable via search/settings.
- **Hard delete allowed only when zero (or all-zero/voided) entries exist** — e.g., an accidentally-created duplicate contact.
- For a friend with outstanding balance being archived: show "(archived, ₹X outstanding)" ghost row so the amount never silently vanishes; a "settled & archived" convenience flow is a reasonable variant.
- Enforce at the DB level: SQLite FK `entries.friend_id → friends.id` (Drift makes this type-safe), which also sets up correctly when sync later makes friends first-class records.

**Warning signs:**
- UI has "Delete" where it should say "Archive / hide".
- Migration or DAO code contains cascading delete on friends.
- balances list ever silently loses a row the user didn't ask to settle.

**Phase to address:** Phase 2 (friends management UX) — but the `archivedAt` column and the no-cascade FK should exist in Phase 1 schema.

---

### Pitfall 5: Modeling settlement as a second, parallel accounting system ("cleared / un-cleared" tracking)

**What goes wrong:**
The tempting data model: entries each carry a `fullySettled` flag, or the friend row gets both `totalOwed` and `remaining` columns, or there's a separate `settlements` semantics distinct from ordinary ledger entries. This *duplicates* state, and duplication drifts:

- ₹75 owed → ₹50 back → now the silly question: is the friend 50% "settled" and ₹25 "partially owed"? With per-entry flags you need per-entry payment allocation logic; with two aggregate columns they diverge the first time any code path updates only one.
- Partial settlement becomes special-case spaghetti while, arithmetically, it is just "subtract."

**Why it happens:**
People intuit "debt has a state" rather than "debt is a sum." The Splitwise literature (settle-up docs, splitceipt breakdowns, the math.SE analysis of their algorithm) shows the correct reduction: **a settlement is an ordinary ledger entry in the opposite direction, and the net is just one signed sum**. Partial settlements reduce the balance by exactly the amount moved: ₹75 − ₹50 = ₹25. Full stop. There is no per-entry allocation to model.

**How to avoid:**
- One entry table, two flavors of row: IOUs (I paid for friend → they owe me) and repayments/settlements (friend paid me back). Direction is a column/enum with the encoding specified in Pitfall 10, not a separate table.
- Net balance = sum. Settled state (balance == 0) is merely a *derived view*, not stored state.
- History view naturally shows the coexistence of settle-ups in time order — users see "you paid me ₹50 on Aug 3" as its own row. That matches how people actually recall money: events, not flags.
- Never let settlement logic touch `fullySettled` booleans or `remaining` columns; if such a column ever appears, treat it as a bug.

**Warning signs:**
- Two aggregates (`totalOwed` / `remaining`) or an `isSettled` column appear in the schema.
- Functions named `allocateSettlement` / `applyPartialPayment` doing per-entry matching.
- The settle-up flow requires special UI math beyond "amount = whatever was actually exchanged."

**Phase to address:** Phase 1 (data model + ledger core).

---

### Pitfall 6: Drift/SQLite schema migrations bricking existing installs

**What goes wrong:**
v1.1 ships a schema change. Two failure patterns caught repeatedly in the wild (Drift docs: "manual migrations are error-prone and can lead to data loss"; the Medium "I pushed a drift migration at 2am" post-mortem; the r/FlutterDev "migration bricked older installs" post-mortem):

1. **Migration code that assumes the current schema** — e.g., using generated Drift data classes whose SELECT includes columns added in a *later* version. Installs migrating from two versions back hit a SQL error mid-migration → half-migrated DB → app black-screens on open → user reinstalls → **all ledger data gone**.
2. **Destructive fallback** shipped as "migration" (some defaults call onCreate on failure): silently wipes the friend ledger — the append-only record of real-world money. For a money app this is the single worst outcome short of fraud.
3. **Incremental `if (from < N)` chains collide** when two migrations add columns to the same table (simolus3/drift#2426): steps must compose, not assume empty tables.

**Why it happens:**
Dev-mode testing only ever exercises fresh-install (onCreate) and latest-path migrations, never the "I installed 3 versions ago and skipped two releases" path. Schema version bumping discipline decays on side projects.

**How to avoid:**
- Use Drift's **guided migrations** from day one: `dart run drift_dev make-migrations`, which snapshots every schema version to JSON and generates migration steps + migration unit tests. Don't hand-roll.
- **Record the schema snapshot every time `schemaVersion` changes**, before shipping. Bump for every structural change that reaches production.
- **Test every supported upgrade path on-device/CI**: v1→latest, v2→latest, fresh install. Drift's testing package lets you simulate a DB at schema vN.
- Never use generated data classes inside migration SQL; project explicit columns (the post-mortem's written rule).
- Back up the DB file before any destructive migration step (see Pitfall 7 tooling), and never ship a migration that maps to "drop and recreate" without an explicit graveyard backup.
- Wrap the migration flow so a failure at least surfaces a local export-what-survives prompt rather than a black screen.

**Warning signs:**
- `schemaVersion` still 1 after a released update.
- No migration tests in CI.
- Any migration step that starts `await m.deleteTable(`.

**Phase to address:** Phase 1 (schema + migration harness setup; every later schema-touching phase inherits the discipline).

---

### Pitfall 7: Data loss on uninstall / device change — local-only data with no backup discipline

**What goes wrong:**
All ledger data is on-device SQLite. The user (this *is* the primary user) upgrades phones or the phone dies: friend balances — months of history — gone. Android specifics that trip up Flutter devs:

- **Auto Backup is enabled by default** (apps targeting 6.0+), file-based, includes `app/databases/`, capped at **25 MB per app** and stored on the user's Google Drive. It *should* cover a small ledger DB — but:
  - **WAL-mode SQLite** (Drift default) backs up badly unless checkpointed: the `-wal` side files are separate files, and naive backups can restore an inconsistent or partially stale DB. Checkpoint (`PRAGMA wal_checkpoint`) before backup windows or verify restore behavior.
  - On Android 12+ (target API 31+) the manifest switches from `fullBackupContent` to **`dataExtractionRules`** XML; `android:allowBackup="false"` disables Drive backup but does **not** disable device-to-device (D2D) transfer, which needs separate `<device-transfer>` rules. Getting the rules wrong either leaks the ledger to the cloud (privacy choice — money data is sensitive per PROJECT.md) or silently loses it on migration.
  - Backup timing is system-controlled; the most recent entries can be missing on restore.
- No alternative path exists (in-app export) when Auto Backup is disabled/fails — and backup transports themselves error out mystically ("Transport rejected", "Size quota exceeded" even under the cap, per SO reports).

**Why it happens:**
"Offline-first, local-only, zero infra" (PROJECT.md constraint) reads as "no server, no worries." But a ledger is *append-only long-memory data*, one of the most valuable things on the phone, yet one users never think to back up until it's gone.

**How to avoid:**
- Decide the backup posture explicitly in Phase 1 — this is a product decision, not an implementation detail:
  - Option A: keep Auto Backup on (default, zero code), add `dataExtractionRules` ensuring the DB + shared prefs are both cloud-backed-up and D2D-transferable, checkpoint WAL on app pause. Privacy note in Data Safety declaration.
  - Option B: privacy-hard (`allowBackup=false` + device-transfer excluded) *but mandatory* in-app export: one-tap export of the ledger to CSV/JSON via share sheet, plus periodic local export reminders. Boring and bulletproof.
  - Never do neither.
- Add a **self-rollback safety**: `balance = SUM(entries)` property is itself a recovery mechanism — if any non-entry state (cache, prefs) is lost, it can be rebuilt from the entries table alone. Ensure exports contain full entries, not just balances.
- Test restore on a real device (uninstall → reinstall → restore from backup) — not just in the emulator.

**Warning signs:**
- No `dataExtractionRules` in the manifest at all (every Android 12+ app needs it to be deliberate).
- App keeps working after uninstall/delete-reinstall *silently erased everything* — nobody noticed because nobody tested.
- No export button anywhere, while the "no accounts needed" claim is used as a selling point.

**Phase to address:** Phase 3 (harden/release phase) — manifest decision in Phase 1, tested restore before first store release.

---

### Pitfall 8: Building for sync in v1 — scope creep that breaks solo usefulness AND future sync

**What goes wrong:**
Two opposite failure modes, both rooted in not committing hard to "solo-first":

1. **Sync implemented in v1**: accounts, auth, a server, and (the hidden part) conflict resolution. Per the local-first literature (HN notes, Turso guide, tonsky.me), sync engines are a multi-quarter project: LWW merges *silently lose entries* ("I paid X" recorded on two devices, loser vanishes); CRDTs reshape the whole data model and still can't enforce "no money created/destroyed" domain invariants; old clients with old schemas must be refused-to-sync or version-mapped. For a solo side project this is months of unbudgeted work gating the v1 that the user actually needs.
2. **No groundwork at all**: later, adding sync reveals the whole app keys friends by integer auto-increment rowid, so the same real-world friend exists with different IDs on two phones, timestamps are device-local with no UTC discipline, and there's no author concept — the sync retrofit touches every table.

**Why it happens:**
Either Splitwise-in-the-head ambition creep or the opposite — "we'll just do local forever" with no thought to what a later sync *requires the data to say*.

**How to avoid:**
- **Solo-only v1, sync-milestone later (PROJECT.md Out of Scope is correct) — but design the Phase-1 schema to be *sync-ready at zero cost***:
  - **UUIDs** (e.g., `TEXT` primary key with the `uuid` package) instead of integer auto-increment rowids for friends and entries — integer rowids collide across devices for the "same" friend/entry.
  - `createdAt`/`updatedAt` stored in **UTC ISO-8601 or epoch milliseconds**, never local-time strings (which break when the device changes time zones or countries).
  - An optional `authorDeviceId`/`createdBy` field (can just be a fixed "me" constant in v1) — a no-cost hook for shared-ledger authorship later.
  - Reversal entries already reference `reverses_entry_id` (Pitfall 3) — that's the sync-friendly shape; deletes-as-voids sync trivially.
- Keep the entry API surface single-tenanted: no auth and no accounts in v1, permanently optional; nothing in the v1 UI or build depends on a network. If a cloud choice is made later, the repository layer absorbs it, never the UI.
- Budget gate: if any pre-MVP work item names "sync", "server", "account", or "shared ledger" — cut it from the milestone.

**Warning signs:**
- Design discussions asking "whose device is the source of truth?" before the solo app even works.
- An `isSynced` flag flicker appearing in v1 models (dead code that grows tentacles).
- Use of `int auto_increment` PKs whose semantics you'd have to untangle later — or device-local timestamps (naive "IST" strings) in the schema.

**Phase to address:** Phase 1 (schema decisions only); sync milestone itself deferred (PROJECT.md already lists it Out of Scope — hold that line).

---

### Pitfall 9: Flutter UI traps — rebuild storms, setState-in-build, hot-reload false confidence

**What goes wrong:**
Three recurring Flutter failure modes, all likely in a Drift-watched UI:

1. **Rebuild storm**: a `watch()` on the *entire* entries table feeding the home screen makes every insert tear down/rebuild the whole balances list; a `Timer.periodic` (or clock "ago" labels) recreated inside `build()` on every rebuild multiplies timers exponentially — the classic documented SO bug (timer-per-rebuild → exponential growth).
2. **setState()/async hazards**: "setState() called during build" (wall-clock "2 days ago" recompute inside build), missing `mounted` guard after an async await (deleting a friend, awaiting the DB call, then setState on a disposed screen), heavy work (full SUM recompute) inside `build()` for every friend card.
3. **Hot-reload mask**: hot reload preserves runtime state, so an in-memory balance cache, a pile of stale `late` controllers, or a mutated singleton keeps showing *stale values while code semantics changed*. The developer believes the new logic works; it never re-ran. Worse, after schema changes the native SQLite state survives even hot *restart* — silently validating against the old database.

**Why it happens:**
Flutter's whole-tree default rebuild is invisible at hello-world scale; Drift's watch streams are seductive and unscoped by default. And on a side project, the dev loop is hot reload — so reload-masked bugs compound.

**How to avoid:**
- **Scope Drift watches per-friend** (`select(entries).watch(where: friendId == X)`) so one entry write notifies one friend's stream — with Drift this is the difference between "one card updates" and "entire app re-renders".
- Localize setState to the smallest widget; use `const` constructors; keys/`==`-identical widget instances where Flutter can short-circuit (per the official perf best-practices).
- Long-running widgets (timers/clock-driven labels): create in `initState`/`dispose`, never in `build`.
- Every `await` followed by `setState` gets a `if (!mounted) return;` guard.
- **Rule: app restart (not hot reload) validates anything stateful** — balance math, migrations, DB schema. Keep a debug habit: cold-start-then-verify before trusting a UI change.

**Warning signs:**
- DevTools "Show widget rebuild information" shows the whole app lighting up per tap (Flutter's own recommended detector).
- Animated "smart" timers and "2 days ago" strings recreated during every frame.
- A `LateInitializationError` or `setState after dispose` in logs — symptoms of the async hazard already present.

**Phase to address:** Phase 2 (screens/UI). Watch-scope pattern belongs in Phase 2 code review criteria.

---

### Pitfall 10: Direction/sign modeling is ad-hoc (signed-int amounts + implicit direction hacks)

**What goes wrong:**
The both-direction requirement (PROJECT.md: "both owe directions... not modeled as negative hacks") gets violated by convenient shortcuts: amounts stored unsigned with a bare "type" string, *or* amounts stored signed with no direction field, *or* direction inferred from `amount >= 0` at display time. Each variant produces:

- Sign bugs: a settlement "friend paid me ₹500" encodable as −₹500·theyOweMe or +₹500·iOweFriend — two equally plausible rows for the same real event (and typo'd duplicates of which both exist).
- Validation gaps: nothing stops a negative-number settlement (`-500`) typed as signed, silently meaning "I paid them ₹500".
- UI logic: "who owes whom" text rendered from `amount > 0 ? ... : ...` — flips silently whenever a modeling choice changes.

**Why it happens:**
A two-person ledger is placed at the X-axis of every modeling discussion: with only one counterparty, "signed int" feels sufficient. Documentation/examples lean abstract-double-entry (debits/credits with directions), while the dev's instinct is single-column convenience. The result is neither discipline.

**How to avoid:**
- Pick ONE canonical encoding and enforce it in the DB:
  `amount INTEGER NOT NULL CHECK(amount > 0)` (always positive) + `direction TEXT/direction enum NOT NULL` (`friendOwesMe` | `iOweFriend`) — the DB CHECK makes the sign-bug class impossible.
- Map to UI direction strictly from the stored direction field, never from sign arithmetic.
- "I paid for friend X" and "friend X paid me back" are *different semantic rows* with the same friend and opposite direction — keep them distinguishable semantically (an IOU is not a settlement of another IOU, even when the maths coincide); history grouping (e.g., factoring several purchases into one later repay event) can render over this, but storage stays honest.
- Currency: assume INR/paise (2-decimal scale) everywhere for v1; keep a `currency`/scale constant in one place so a multi-currency future is a migration, not a rewrite.

**Warning signs:**
- `CHECK` constraints or value-object validation missing on `amount`.
- Anywhere in UI code: `amount < 0`, or `signedAmount` and `direction` both computed in the same expression.
- Docs/comments saying "negative means they paid" (sign-as-semantics).

**Phase to address:** Phase 1 (data model + write-path validation).

---

## Technical Debt Patterns

Shortcuts that seem reasonable in a solo/finance context. Some are genuinely fine — noted.

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Materialized `balance` column on friend row (not derived-on-read) | O(1) home-screen read, one SELECT | Must be updated transactionally everywhere; drifts on bug paths | Acceptable **if** derived-balance reconcile check exists; rebuildable anytime |
| `int` rupee amounts only (ignore paise UI) | Simpler input, no decimals | Real settlements are ₹50.50; retrofit paise touches every row | Acceptable for a throwaway day-1 experiment; **not** for v1 |
| String direction labels ("paid"/"received") rendered case-by-case | No enum plumbing | Silent display bugs; no DB CHECK enforcement | Never — use enum + CHECK from day 1 (cheap) |
| `sqflite` raw SQL instead of Drift | 10 minutes less setup | Loses type-safe queries, watch streams, migration tooling — the exact tools preventing Pitfalls 2/6 | Never for this project; Drift is the deliberate pick |
| Skipping schema snapshots in v1 ("we have no users") | Fast iteration | v2 migration can't ship without them; data loss risk on *your own* data | Never once a schema ships to a store |
| Friends keyed by name string | No lookup friction | Duplicates ("Pramod" vs "Pranav "); impossible to re-key for sync | Never |
| No tests on ledger math ("it's simple arithmetic") | Faster start | This app IS the arithmetic; pitfalls 1–5 are all math bugs testable in 20 lines | Only acceptable if a manual spreadsheet cross-check ritual is adopted (fragile) |

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Android backup (Auto Backup / dataExtractionRules) | Assuming default backup is sufficient; missing `dataExtractionRules` on target 31+; unaware WAL files may restore torn | Explicit `dataExtractionRules` covering DB dir; WAL checkpoint on pause; real-device uninstall/reinstall restore test before release |
| SQLite via Drift | Using generated data classes inside migration SQL (breaks two-versions-back installs); `if (from < N)` chains that collide | Guided `make-migrations`, versioned schema snapshots, migration unit tests per bump |
| Inventory of "balance" consumers | Display code reading the friend.balance cache while ledger code reads `SUM()`; two truths | One repository function `getNetBalance(friendId)` consumed everywhere; debug-build assert(cache == sum) |
| Store release (Play) | New personal dev accounts face a 14-day / 12-tester closed-testing gate before production rollout (Google tightened this in late 2023, still active for new personal accounts) | Plan closed testing early; don't debut at the store the week you need it; keep 3+ testers handy |
| Amount input + parsing | `double.parse("450.75") * 100` → floor → ₹450.74 (rounding at parse edge); locale decimal comma confusion | Regex-validate text `^\d{0,7}(\.\d{0,2})?$`; integer math from parts; ICU decimal parser as belt |
| Share-intents / chat-level "tell friend what's owed" | Vague "you owe me" text without amounts/direction | Copy intent includes friend name + exact net (₹450.75 I owe you / you owe me) — cheap differentiator, no network needed |

## Performance Traps

Scale reality check first: this is a solo-first ledger — realistically dozens of entries per month, ≤30 friends, under ~2k entries/year. Nearly every classical perf trap is harmless at that scale *if the entry table is indexed by friend*. Don't over-engineer; do avoid the two structural ones.

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Unscoped `watch()` on the whole entries table feeding multiple screens | Every insert rebuilds every list; jank on scroll while a settle dialog animates | Watch per-friend; let friend screens subscribe to their own stream | Visible from ~10 friends/50 entries with animations; annoying earlier |
| Balance-cache recomputed on every keystroke (search box driving DB reads) | Typing in the friend-name filter lags | Filter in memory; only friend-filtered *search*, not per-stroke SQL | Immediate with debounce solving it; memory filter is enough at this scale |
| History list built as `Column` with all rows (no `ListView.builder`) | Opening a 300-entry history lags/allocates wildly | `ListView.builder` + pagination (50/page) is trivial effort | From a semester of entries (~100–500) |
| Missing index on `entries(friend_id, occurred_at)` | `SUM()` and history scans slowly degrade as table grows | Composite index at schema creation | Only at many thousands of entries — but it's free now |
| Deriving "messy" display strings (dates, currency) inside `build()` with heavy APIs (`DateFormat` per call, no memoization) | Frame budget spikes during scrolls (~16ms budget) | Preformat in the model / memoize per item | Only perceptible with lists; cheap to do right |

## Security Mistakes

This is a local-first money tracker: no server, no auth in v1 (PROJECT.md constraint "keep it local or well-protected"). Domain-specific issues, beyond generic app security:

| Mistake | Risk | Prevention |
|---------|------|------------|
| Publishing with privacy-irrelevant backup rules (sensitive-money-data pushed to any holder of the Google account, incl. shared/family Google accounts common in India) | Ledger exposed to a non-consenting account holder; Data Safety declaration inaccurate | Choose Pitfall-7 Option A or B deliberately; if backup on, reflect it in Play Data Safety; consider allowBackup=false + manual export |
| `adb backup` naivety (fixed since Android 12 but still toy-exploitable path on older phones) | Ledger DB readable on a rooted/loaned device | Non-issue for v1 personal use; note it in a future "sensitive data" hardening phase (SQLCipher is a later milestone, not v1) |
| Logs printing friend names/amounts in release builds (`debugPrint` stays) | Privacy leak in Play pre-launch reports / shared logs | Strip logging in release; keep debug-only |
| Future import/sync surfaces accepting crafted data (over-long friend names, malformed amounts pasted in) | Display breakage; invariant violations sneaking into the ledger | Validate at every boundary even before any import exists: name length cap, amount rules enforced by construction (CHECK + value object) |
| Trusting the friend-row `name` as identity forever | Two different people collide on name; a rename silently mismatches all references | Friend PK = UUID; name is display-only |

## UX Pitfalls

These are where friend-ledger apps usually fail *usability*, not correctness — and the domain (remembering money owed) makes each one sharper than usual:

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Balance shown as a bare signed number ("-₹450.75") without direction | The #1 comprehension failure: users misread "you owe ₹450.75" vs "friend owes you". Exact parity with the original pain ("after 15–20 days I forget what's owed") | Two explicit states: "They owe you ₹450.75" / "You owe ₹450.75" + ₹0 → "Settled"; never a bare negative |
| Fresh balances screen behind a loading spinner waiting on DB watch cold-start | "I just want to check what Arun owes" — 500ms spinner erodes the whole value prop | Render instantly from cache/stream (Drift watch emits immediately after schema check); first frame = data |
| Editing a historical entry *silently* rewrites reality (the friend has already agreed "settle ₹580") | Broken trust with the app itself; the "settled" memory contradicts the app | Void + replace (Pitfall 3), show voided rows in history; the narrative is event-accurate |
| Adding a friend demands full details (phone/email/relationship) up front | Blocks the 5-second grab (asked to buy coffee NOW, record it NOW) | Name-only friend creation; enrich later |
| Delete as the primary "I no longer ride together anymore" gesture | Cascade nukes or blocks (Pitfall 4) | Archive as primary action; delete only for empty friends |
| Fat-fingered amounts in the keypad UI (₹450 typed as 45 on reflex, no review step) | User notices days later; undo path is a void+replace (correctly) but the *memory* of the balance is corrupt in between | Numeric keypad with explicit "₹450.75" echo preview + confirm; quick-amount chips (₹100 / ₹200 / ₹500) |

## "Looks Done But Isn't" Checklist

Things that *appear* complete in a demo but are commonly broken in a friend-ledger app. Run all of these before calling any phase done:

- [ ] **Net balances:** Verified for zero-entries friend, exact-zero-after-settle friend, and both directions (I owe / they owe) — not just the happy "they owe me" case.
- [ ] **Partial settlement:** ₹75 owed; ₹50 settle → ₹25 remains in same direction. ₹100 settle against ₹75 owed must be impossible or handled intentionally (overpayment = reverse-direction entry).
- [ ] **History pagination + running balance:** 300-entry friend loads fast; per-row "balance after entry" reads correctly when scrolled and when re-sorted.
- [ ] **Void/reversal flows:** voided entry appears in history with badge; replacing its amount yields the correct net; reversal-once is enforced (no double-void).
- [ ] **Migration matrix:** schema v1 → current, v2 → current, fresh install — all tested on a real device, not only emulator.
- [ ] **Backup restore:** uninstall → reinstall → data restored (or in-app export → reinstall → import); WAL checkpoint verified; D2D tested or explicitly excluded in `dataExtractionRules`.
- [ ] **Cold restart check:** every balance/ledger UI change verified after *app restart* (not hot reload).
- [ ] **Archive semantics:** archived friend with outstanding balance is hidden from list but discoverable; their entries/balance intact; unarchive restores exactly.
- [ ] **Over-amount guard:** input rejects >2 decimals, negative amounts, empty amount; ₹450.75 displays as ₹450.75 not ₹45,075 (unit bug).
- [ ] **Timestamps:** entries created near midnight or during a DST/timezone change keep correct UTC instants.
- [ ] **Zero-dependency offline:** airplane mode start → all flows usable; no UI silently disabled by a later-added network call.

## Recovery Strategies

When a pitfall happens despite prevention (almost all are recoverable *because of* one design choice: the append-only entry log):

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Balance cache diverged (Pitfall 2) | LOW | Recompute from `SUM(entries)` — the one command that always exists; make reconcile a first-class test |
| Float amounts already shipped (Pitfall 1) | MEDIUM | One migration script: read each row, round-half-up to paise, `ALTER` column to int. Risky mid-history; do it *before* data grows, while it's your own data |
| Bad migration bricked a device (Pitfall 6) | HIGH | Without backup: re-enter ledger history manually from chat screenshots/WhatsApp history (real but painful). With backup: restore. Make the reconcile job the safety net for *schema* recovery too |
| Data loss, no backup (Pitfall 7) | HIGH | Re-entry from external memory (chat screenshots, UPI history, receipts). This is *the* case where "package the pain before it happens" (export button) pays for itself in one scare |
| Sync shipped early, conflicts ate entries (Pitfall 8) | HIGH | Halt sync; treat both devices as branch points; manual merge session comparing entry UUIDs. This is why sync stays out of v1 |
| Direction encoding changed mid-build (Pitfall 10 re-model) | MEDIUM | One migration converting direction fields; entries remain, semantics re-tagged. Cheap if caught early |

**Meta-recovery principle:** every mistake above except Pitfall 7 is *cheap to recover from precisely because entries are append-only and immutable* — that single decision is the whole theory of this research.

## Pitfall-to-Phase Mapping

Phase labels assume the canonical roadmap the orchestrator is about to draft; adjust labels, keep the *order-ness* (data model before UI before polish before sync):

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| 1. Float money (Paise drift) | Phase 1 (data model) | Code search: no `double` near money; int CHECKs; sample app data sums to sheet |
| 2. Mutable balance as truth | Phase 1 (data model) | Reconcile test (SUM == cache) in CI; no direct `balance` UPDATE code path |
| 3. Mutable entries | Phase 1 (schema) + Phase 2 (edit UX) | Only void/reversal flows in entry history; unit tests for reversal math |
| 4. Delete-friend semantics | Phase 2 (friends UX) | Archive/unarchive round-trip test; no `DELETE` cascade on friends |
| 5. Parallel-settlement modeling | Phase 1 (data model) | Schema review: no `isSettled`/`remaining` columns; settle-up = ordinary entry test |
| 6. Drift migrations | Phase 1 (schema harness) + every schema-touching phase | Migration tests v1→N run in CI; on-device upgrade path in release checklist |
| 7. Data loss / no backup | Phase 3 (harden & release) | Uninstall/reinstall restore test on real device; export button exists; Data Safety declaration matches |
| 8. Sync creeper | Phase 1 (schema decisions) + milestone gate (sync milestone later) | No server/auth code in the repo pre-sync; UUID/UTC discipline in schema review |
| 9. Flutter UI traps | Phase 2 (screens) | DevTools rebuild tracing; cold-restart verification rule; watch-per-friend pattern enforced in review |
| 10. Direction encoding | Phase 1 (data model) | DB Check (amount > 0) + NOT NULL direction enum; display tests for "who owes whom" strings |

## Sources

**Money representation (Pitfalls 1, 5):**
- Modern Treasury — "Floats Don't Work For Storing Cents" (2025-08): https://www.moderntreasury.com/journal/floats-dont-work-for-storing-cents
- Stack Overflow canonical: "Which datatype should be used for currency?" — https://stackoverflow.com/questions/15726535/which-datatype-should-be-used-for-currency ; and "downsides to storing money as cents/minor-units" — https://stackoverflow.com/questions/18934774/
- Finance-101 "Money as Data" (DEV) — https://dev.to/timiadesoji/finance-101-part-1-money-as-data-1e2d
- TechEarl "Store Money in PostgreSQL" (2026-05) — https://techearl.com/store-money-postgresql

**Settlement / balance math (Pitfalls 2, 5):**
- Splitwise KB "What is Simplify Debts?" — https://kb.splitwise.com/balances-and-expenses/what-is-simplify-debts
- Splitceipt "What does settle up mean" (2026-07) — https://splitceipt.com/blog/what-does-settle-up-mean
- Math.SE "How does the splitwise algorithm work" (2026-07) — https://math.stackexchange.com/questions/5142554/
- Medium "Designing Splitwise" (2026-01, partial settlements → update net balances note) — https://medium.com/@anuragkumbhare2043/designing-splitwise-how-expense-apps-minimize-money-flow-using-graph-algorithms-481826e96e9f

**Append-only ledger canonical (Pitfalls 3, 4):**
- Modern Treasury "How to Scale a Ledger" + Part II — https://www.moderntreasury.com/ebooks/how-to-scale-a-ledger ; https://www.moderntreasury.com/journal/how-to-scale-a-ledger-part-ii
- Square dev blog "Books, an immutable double-entry accounting database" (2019-10) — https://developer.squareup.com/blog/books-an-immutable-double-entry-accounting-database-service
- System Design Sandbox "Double-Entry Bookkeeping" — https://www.systemdesignsandbox.com/learn/double-entry
- Scale Interview "Design a Digital Wallet (Ledger & Balance)" (2026-07) — https://scaleinterview.ai/learn/system-design/digital-wallet
- Patriot Software "Void, Delete or Edit Transactions" — https://help.patriotsoftware.com/en/articles/15383397-void-delete-or-edit-transactions-what-s-the-difference

**Deleting friends / orphans (Pitfall 4):**
- DEV "Implementing Soft Deletes ... without orphaning foreign keys" (2026-06) — https://dev.to/uaslimcreate/implementing-soft-deletes-in-sqlalchemy-keeping-audit-trails-without-orphaning-foreign-keys-in-33g5
- MS Learn FK constraints — https://learn.microsoft.com/en-us/dotnet/api/microsoft.entityframeworkcore.deletebehavior?view=efcore-10.0
- SQL Studies "Dealing with foreign keys when deleting rows" — https://sqlstudies.com/2021/10/07/dealing-with-foreign-keys-when-deleting-rows/

**Running-balance drift + denormalization failure modes (Pitfall 2):**
- DBA.SE "Calculating a running balance to store with transactions" — https://dba.stackexchange.com/questions/75432/
- SystemOverflow "Failure Modes When Denormalization Goes Wrong" — https://www.systemoverflow.com/learn/data-modeling-schema/normalization-denormalization/failure-modes-when-denormalization-goes-wrong
- Techinterview "Digital Wallet LLD" (denormalized balance caveat) — https://www.techinterview.org/post/3233469716/lld-wallet-service

**Drift migrations (Pitfall 6):**
- Drift official docs "Migrations" — https://drift.simonbinder.eu/migrations/
- Drift issue #2426 "Best practices for incremental migrations?" — https://github.com/simolus3/drift/issues/2426
- Real post-mortems: Medium "I pushed a Flutter DB migration at 2am" (2025-12) — https://medium.com/@tiger.chirag/i-pushed-a-flutter-db-migration-at-2-am-7349306535e7 ; Reddit r/FlutterDev "I shipped a drift migration that bricked older installs" — https://www.reddit.com/r/FlutterDev/comments/1uzstkt/
- Drift MigrationStrategy API — https://pub.dev/documentation/drift/latest/drift/MigrationStrategy-class.html

**Flutter perf / setState (Pitfall 9):**
- Flutter perf best practices — https://docs.flutter.dev/perf/best-practices
- setState docs (TreeDirty cost, mounted guard) — https://api.flutter.dev/flutter/widgets/State/setState.html
- Stack Overflow "Timer.periodic does not work correctly with provider" — https://stackoverflow.com/questions/71502006/
- Medium "Flutter performance best practices" (2025-11) — https://medium.com/%40ImAmmarYasser/flutter-performance-best-practices-a-comprehensive-guide-070b3e93aab9

**Android backup / data loss (Pitfall 7):**
- Official: Auto Backup — https://developer.android.com/identity/data/autobackup ; Data backup overview — https://developer.android.com/guide/topics/data/backup ; Backup best practices — https://developer.android.com/privacy-and-security/risks/backup-best-practices
- OWASP MASTG on backups — https://mas.owasp.org/MASTG/knowledge/android/MASVS-STORAGE/MASTG-KNOW-0050
- SO "Transport rejected package" size-quota reports — https://stackoverflow.com/questions/62433820/

**Local-first / sync-too-early (Pitfall 8):**
- Turso "Building local-first apps: complete guide" — https://turso.tech/blog/building-local-first-apps-the-complete-guide-to-offline-first-database-sync
- HN "Some notes on local-first development" — https://news.ycombinator.com/item?id=37488034
- tonsky.me "Local, first, forever" (2024-06) — https://tonsky.me/blog/crdt-filesync/

**Android-first vs iOS for a solo dev in India (context, not a numbered pitfall):**
- Code With Andrea "How to Release Your Flutter App on the Google Play Store" (2025-01) — https://codewithandrea.com/articles/how-to-release-flutter-google-play-store/
- Reddit Habstick post-mortem (solo Flutter, iOS review friction) — https://www.reddit.com/r/SideProject/comments/1sctqtt/
- Official deployment guides: https://docs.flutter.dev/deployment/android ; https://docs.flutter.dev/deployment/ios

---
*Pitfalls research for: FinLedger — friend money ledger (offline-first Flutter, solo-first, sync-later)*
*Researched: 2026-10-24*




