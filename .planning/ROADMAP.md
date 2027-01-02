# Roadmap: FinLedger (fintrack-ai)

## Overview

FinLedger v1 ships a paise-exact, offline-first friend money ledger: append-only entries in both payment directions, signed net balances always derived (never stored), and an India-specific settle path that never touches payment processing. The journey runs schema-first: Phase 1 locks every data-model pitfall (floats, stored balances, mutable entries, migration bricking) *before* any UI exists; Phase 2 delivers the evidence-settled balances-first home and the ≤10-second entry flow — the app's statistical mode of use; Phase 3 completes the trust loop with history, corrections, and settle-up; Phase 4 adds the Indian conveniences (UPI deep-link out, share text, search, export/backup); Phase 5 hardens release mechanics and launches on Google Play. Synchronized shared ledgers are deliberately absent — every phase keeps solo usage self-sufficient, and no work item may name "sync/server/account".

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Foundation & Ledger Core** - Paise-exact append-only engine: Drift schema, pure-Dart money math, LedgerRepository SSOT, vertical slice proving correct signed net
- [ ] **Phase 2: Core Screens — Home + Quick Entry** - Deterministic balances-first home with the ≤10s two-direction entry flow and first-run friend onboarding
- [ ] **Phase 3: History, Settle-Up & Corrections** - Per-friend history, editable/correctable entries with auditable corrections, partial settle-up, "fully settled" marker
- [ ] **Phase 4: India Hardening & Conveniences** - UPI settle deep-link out, share-balance text, search/filter, CSV export + database backup via share sheet
- [ ] **Phase 5: Release Hardening & Play Launch** - Backup/restore verified uninstall→reinstall on device, migration matrix, release posture, Play closed-testing launch

## Phase Details

### Phase 1: Foundation & Ledger Core
**Goal**: The ledger engine exists and is provably correct: paise-exact, append-only, offline-persistent — signed net balances derived from entries, never stored.
**Mode:** mvp
**Depends on**: Nothing (first phase)
**Requirements**: REL-01, ENT-04, BAL-01, REL-04, REL-02
**Success Criteria** (what must be TRUE):
  1. From the vertical slice, recording "I paid for friend X" and "friend X paid me back" (both directions as first-class entry types) yields the exact correct signed net balance for that friend — down to the paise, with zero floating-point drift (₹450.75 stays ₹450.75 through every read and recomputation).
  2. There is no stored balance to corrupt: balances are always recomputed from entries; a correction at the data layer adds a new row instead of overwriting, so pre-correction data remains auditable.
  3. Force-killing the app and reopening shows exactly the same friends, entries, and balances — no hot-path-only state, everything persisted on disk.
  4. Every ledger operation succeeds with the network fully disabled, and the app contains no signup, login, or account requirement anywhere.
  5. The migration harness is proven (schema snapshots + migration tests pass), so future schema changes can never brick an existing install.
**Plans**: 4 plans (refined at planning from 3 provisional — environment gate split out, vertical slice kept last)

Plans:
- [ ] 01-01-PLAN.md — Wave 0: install Flutter 3.47 stable (doctor-green gate) + `flutter create` scaffold at `app/` with pinned deps + placeholder root + manifest privacy/backup posture (no network permission, Option-B backup)
- [ ] 01-02-PLAN.md — Drift schema — friends + append-only entries (iPaid=0 enum order, positive integer paise CHECK, UUIDv7 PKs, UTC timestamps, tombstones, `reverses_entry_id`) + make-migrations v1 snapshot + DB test battery (constraints/FK/file-persistence/migration harness)
- [ ] 01-03-PLAN.md — Pure-Dart domain (parseAmountMinor, LedgerMath sign theorem, FriendBalance/EntryDraft) + LedgerRepository as the single read/write path with transactional invariants + watchBalances/watchHistory + Riverpod providers + domain/repo test battery
- [ ] 01-04-PLAN.md — Vertical slice (tracer): debug balances home rendering exact paise from the live stream + two-run AVD smoke (seed → cold process → verify net 32550 → tombstone → 45075, network cut) + phase static gates (no-INTERNET-permission, no EOL packages, no binary float, migration idempotence, full suite green)

### Phase 2: Core Screens — Home + Quick Entry
**Goal**: Opening the app lands on a deterministic balances-first home, and recording any entry takes ≤10 seconds one-handed on a phone.
**Mode:** mvp
**Depends on**: Phase 1
**Requirements**: SCR-01, BAL-02, BAL-04, SCR-02, SCR-03, ENT-01, ENT-02, FRI-01, FRI-02, FRI-04
**Success Criteria** (what must be TRUE):
  1. Launching the app always lands on the same home screen: a "you are owed ₹X / you owe ₹Y" totals header above a per-friend signed-balance list — never the last-visited screen.
  2. Each friend row instantly reflects reality after any entry: direction hint ("they owe me ₹150"), amount, and last-activity relative time ("2d ago"), and the header totals update in the same instant — no manual refresh.
  3. Tapping the quick-add FAB opens a 2-item fan (expense / payback); opening it from a friend's screen pre-targets that friend.
  4. A median entry takes ≤10s: friend, amount, direction in 3–4 taps — date defaults to today with no keyboard-date step blocking the flow, and a payback is recorded as its own entry type, never a negative expense.
  5. First launch shows an empty state that guides add-a-friend → first entry; a friend can be added with just a name (with optional UPI VPA field) and renamed later.
**Plans**: 3 plans (provisional)

Plans:
- [ ] 02-01: App shell + go_router + deterministic balances-first home — totals header, per-friend balance rows (Drift watch → Riverpod StreamProvider), instant updates
- [ ] 02-02: Quick-add FAB with 2-item fan + ≤10s entry flow — direction toggle, keypad-echo amount input, date-defaults-today, friend pre-targeting
- [ ] 02-03: Friend add/rename forms (name + optional VPA field) + first-run empty-state guidance flow
**UI hint**: yes

### Phase 3: History, Settle-Up & Corrections
**Goal**: Users can verify and repair trust: full per-friend history, painless corrections, and settle-up (partial or full) ending in a visible "fully settled" state.
**Mode:** mvp
**Depends on**: Phase 1 (executes after Phase 2; rides on its app shell)
**Requirements**: SCR-04, ENT-03, BAL-03, FRI-03
**Success Criteria** (what must be TRUE):
  1. Tapping a friend opens their entire entry history in reverse-chronological order — every entry with date, amount, and description — with expense and payback rows visually distinct.
  2. Editing or deleting an entry recomputes the friend's balance instantly, and the correction is visible in history (the original remains auditable, never silently rewritten).
  3. From a friend's screen the user can record a settle-up entry pre-filled with the current balance and editable down to a partial amount; when the friend's net reaches zero a "fully settled" indicator appears.
  4. A friend with a non-zero balance cannot be deleted — the app refuses or offers to record a settling entry first; zero-balance friends can be archived cleanly (unarchive supported).
**Plans**: 3 plans (provisional)

Plans:
- [ ] 03-01: Per-friend history screen — reverse-chronological, expense/payback visual distinction, tombstone-filtered, scope-limited Drift watch
- [ ] 03-02: Edit/void-and-replace entry UX with visible correction badges + instant balance recompute
- [ ] 03-03: Settle-up flow (pre-filled, partial-editable) + "fully settled" marker + friend archive/unarchive with non-zero-balance protection
**UI hint**: yes

### Phase 4: India Hardening & Conveniences
**Goal**: Indian settle context plus no-network conveniences: UPI deep-link out, shareable balance text, search/filter, and CLI-free data export/backup — no payment processing anywhere.
**Mode:** mvp
**Depends on**: Phases 1–3 (consumes the friend VPA field and settled-state semantics)
**Requirements**: CON-01, CON-02, CON-03, CON-04
**Success Criteria** (what must be TRUE):
  1. On a friend's screen where a VPA is stored, "Settle via UPI" sends them to the device's UPI apps pre-filled with their VPA and the current balance; the button is hidden when no VPA exists, and recording the actual payback remains a manual entry step.
  2. "Share balance" sends a readable, WhatsApp-friendly text summary of what is owed to/by each friend via the OS share sheet.
  3. Entries can be searched by description or amount substring and filtered by friend, from wherever entries are listed.
  4. All data (entries + friends) exports as CSV via the OS share sheet, and a database backup can be produced the same way (WAL-checkpointed for consistency) so a fresh install can be restored later.
**Plans**: 3 plans (provisional)

Plans:
- [ ] 04-01: UPI settle deep-link out — `upi://pay` intent construction, VPA validation, real-device validation across major UPI apps (scoped research at planning)
- [ ] 04-02: Share-balance text via OS share sheet, WhatsApp-friendly formatting
- [ ] 04-03: Search/filter + CSV export + WAL-checkpointed .db backup via share sheet
**UI hint**: yes

### Phase 5: Release Hardening & Play Launch
**Goal**: Data survives device loss and upgrades, and the app ships on Google Play closed testing with a truthful privacy posture.
**Mode:** mvp
**Depends on**: Phases 1–4
**Requirements**: REL-03
**Success Criteria** (what must be TRUE):
  1. Uninstall → reinstall → restore (executed on a real Android device) brings back identical friends, entries, and balances — the backup/restore path is verified end-to-end before release.
  2. Every supported install path (fresh install and any in-place schema upgrade) is covered by passing migration tests, so no schema bump can brick an existing install or silently drop data.
  3. The release build behaves identically across device-restart cycles, carries no debug logging in the hot path, and the Play Data Safety declaration matches the app's genuinely offline, no-account behavior.
  4. The app is live on Play closed testing (internal → staged closed track), following the current new-personal-account policy (14-day/12-tester runway) verified live at planning time.
**Plans**: 3 plans (provisional)

Plans:
- [ ] 05-01: Final backup posture on device — explicit `dataExtractionRules`, WAL-checkpoint-on-pause strategy validated, uninstall→reinstall→restore test
- [ ] 05-02: Migration/upgrade matrix + release hardening (logging stripped, ProGuard/release checks)
- [ ] 05-03: Play closed-testing runway — Data Safety declaration, app listing, staged closed-track launch

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation & Ledger Core | 0/4 | Not started | - |
| 2. Core Screens — Home + Quick Entry | 0/3 | Not started | - |
| 3. History, Settle-Up & Corrections | 0/3 | Not started | - |
| 4. India Hardening & Conveniences | 0/3 | Not started | - |
| 5. Release Hardening & Play Launch | 0/3 | Not started | - |
