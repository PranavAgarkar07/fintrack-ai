# Requirements: FinLedger (fintrack-ai)

**Defined:** 2026-10-24
**Core Value:** At any moment, opening the app shows the correct amount owed to/by each friend — no mental arithmetic, no forgetting.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Friends

- [ ] **FRI-01**: User can add a friend with a name and optional UPI VPA
- [ ] **FRI-02**: User can rename a friend
- [ ] **FRI-03**: User can delete (archive) a friend; app refuses while balance is non-zero, or offers to record a settling entry first
- [ ] **FRI-04**: First-run empty state tells the user to add a friend, then guides to a first entry

### Entries

- [ ] **ENT-01**: User can record "I paid for friend X" with amount, description, date defaulting to today
- [ ] **ENT-02**: User can record "friend X paid me back" as its own entry type (payback ≠ expense option)
- [ ] **ENT-03**: User can edit or delete an entry; balance recomputes; correction is visible in history (original stays auditable)
- [ ] **ENT-04**: Entries work fully offline and never require network

### Balances

- [ ] **BAL-01**: Each friend row on home shows their signed net balance instantly (derived from entries, both directions, never stored-mutable)
- [ ] **BAL-02**: Header on home shows totals: total you are owed, total you owe
- [ ] **BAL-03**: A "fully settled" indicator appears when a friend's net balance is zero
- [ ] **BAL-04**: Each friend row shows direction hint and last-activity relative time (e.g., "they owe ₹150 · 2d ago")

### Screens

- [ ] **SCR-01**: Deterministic balances-first home screen — app always lands there, per-friend balance list under totals header (evidence-based choice)
- [ ] **SCR-02**: Quick-add FAB on primary screens with a 2-item fan (expense / payback); on a friend's screen it pre-targets that friend
- [ ] **SCR-03**: Entry takes ≤10s median: friend, amount, direction — 3–4 taps, date defaults today, no keyboard-date blocking
- [ ] **SCR-04**: Per-friend history screen lists all entries reverse-chronologically with expense vs payback rows visually distinct

### Conveniences

- [ ] **CON-01**: "Settle via UPI" generates a `upi://pay` deep link with the friend's VPA and current balance (hidden when VPA absent; user records the payback manually after)
- [ ] **CON-02**: "Share balance" sends a readable text summary via the OS share sheet (WhatsApp-friendly)
- [ ] **CON-03**: User can search entries by description/amount substring and filter by friend
- [ ] **CON-04**: User can export all data (entries + friends) as CSV via share sheet

### Reliability

- [ ] **REL-01**: Amounts are paise-exact in display and total (integer minor units — no floating-point drift)
- [ ] **REL-02**: App requires no signup and no account for any v1 feature
- [ ] **REL-03**: A backup/restore path exists and is verified (uninstall → reinstall → restore → balances correct) before release
- [ ] **REL-04**: App behaves identically after device restart (data persists; no hot-path-only state)

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Synch

- **SYN-01**: Two installs (user + friend) can see the same shared ledger in real time
- **SYN-02**: Friend accounts exist; sync never breaks solo usage

### Groups

- **GRP-01**: Multi-party groups with split allocation
- **GRP-02**: Cross-party debt simplification ("simplify debts")

### Other

- **CUR-01**: Multi-currency with conversion
- **REC-01**: Recurring entries
- **CAT-01**: Personal expense categories / analytics (old Django product scope)

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| In-app payment processing (PSP/UPI collect) | PSP licensing, NPCI onboarding, KYC — fatal for solo side project; UPI deep-link out covers the real need |
| Anonymous auto-reminders to friends | Splitwise itself rejects as abuse-prone; pushy/spammy; share-sheet replaces it |
| DataInsights dashboards / category analytics | Old Django product's goal; explicitly out of scope in PROJECT.md |
| Real-time shared sync in v1 | PROJECT.md defers to later milestone; must never gate solo usefulness |
| Receipt OCR | XL complexity, thin pairwise value |
| PDF statements | Print/templating sink time; CSV serves recall |
| Multi-currency | Conversion/rounding headaches; Splitwise charges Pro; INR-only v1 |
| iOS in v1 | Apple $99/yr + Mac requirement; Android-first for solo dev in India |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| REL-01 | Phase 1 | Pending |
| ENT-04 | Phase 1 | Pending |
| BAL-01 | Phase 1 | Pending |
| REL-04 | Phase 1 | Pending |
| REL-02 | Phase 1 | Pending |
| SCR-01 | Phase 2 | Pending |
| BAL-02 | Phase 2 | Pending |
| BAL-04 | Phase 2 | Pending |
| SCR-02 | Phase 2 | Pending |
| SCR-03 | Phase 2 | Pending |
| ENT-01 | Phase 2 | Pending |
| ENT-02 | Phase 2 | Pending |
| FRI-01 | Phase 2 | Pending |
| FRI-02 | Phase 2 | Pending |
| FRI-04 | Phase 2 | Pending |
| SCR-04 | Phase 3 | Pending |
| ENT-03 | Phase 3 | Pending |
| BAL-03 | Phase 3 | Pending |
| FRI-03 | Phase 3 | Pending |
| CON-01 | Phase 4 | Pending |
| CON-02 | Phase 4 | Pending |
| CON-03 | Phase 4 | Pending |
| CON-04 | Phase 4 | Pending |
| REL-03 | Phase 5 | Pending |

**Coverage:**
- v1 requirements: 24 total *(count corrected from 19 during roadmap mapping — 24 requirement IDs are enumerated above; header line was stale)*
- Mapped to phases: 24
- Unmapped: 0 ✓

Mapping rationale: data-model invariants anchor in Phase 1 (paise math, offline, derived balances, persistence, no-accounts); Phase 2 carries the home screen + quick entry statistical mode including friend creation and row polish; Phase 3 completes trust (history, corrections, settle-up, archive protection); Phase 4 groups the four no-network India conveniences; Phase 5 owns the release-time verification gate (uninstall → reinstall → restore). Each requirement maps to exactly one phase.

---
*Requirements defined: 2026-10-24*
*Last updated: 2026-10-24 — traceability filled by roadmap (24/24 v1 mapped)*
