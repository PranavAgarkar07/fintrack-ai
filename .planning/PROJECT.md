# FinLedger (fintrack-ai)

## What This Is

A phone-first app that tracks money exchanged between friends. The user (and optionally their friends) record every purchase made on a friend's behalf and every pay-back, and the app maintains **one net balance per friend** so nobody has to re-memorize running totals. The existing Django backend in this repo is being set aside — this is a fresh start for the friend-ledger product.

## Core Value

At any moment, opening the app shows the correct amount owed to/by each friend — no mental arithmetic, no forgetting, no "which friend was that again."

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Friend ledger: record "I paid for friend X" and "friend X paid me back" transactions in both directions
- [ ] Per-friend net balance computed automatically (signed entries, both owe directions)
- [ ] Per-friend transaction history (tap a friend to see every entry with date, amount, description)
- [ ] Solo-first usage: fully usable by one person with no account linking required
- [ ] Mobile app UX usable one-handed, on a phone, on the go

### Out of Scope

- Real-time multi-user sync of a shared ledger (friends see the *same* data) — later milestone; solo mode must never depend on it
- Personal expense analysis / CSV upload / auto-categorization from the old Django backend — not part of the friend-ledger core value; may return as a later milestone
- Payment processing (UPI, cards, wallets) — tracking only, moving money stays outside the app

## Context

- **The problem (user's words):** "I know my own expenses really well, but friends ask me to buy something and I cannot track from which friend how much I should take. After 15–20 days I forget the previous remaining amount and only the new one is remembered."
- **Insight:** This is a running-net-balance ledger problem. Overwriting/partially recalling amounts is the failure mode; the fix is append-only entries + automatic net computation (like Splitwise's settle-up model, scoped to a ledger of two people).
- **Money flow is bidirectional:** sometimes friends owe the user (they asked him to buy), sometimes the user owes friends; both directions must be first-class, not modeled as negative hacks.
- **Friend participation:** friends may install the app and should ideally see the same state, but graceful degradation to individual/solo usage is acceptable and required — sync is optional for v1 usefulness.
- **Repo state:** existing `backend/` Django code (transactions, CSV parser, auto-categorize) is a prior experiment — user chose **fresh start**; it stays in the repo untouched but out of product scope.
- **Landing screen:** user explicitly wants an evidence-based answer for the best home screen (balances overview vs. other patterns) — is deferred to research; not pre-decided.
- **Portfolio visibility:** the user cares that the project is impressive "to a recruiter or an industry expert" — clean architecture, evidence-based decisions, and working vertical slices are part of the definition of quality, not just functional goals.

## Constraints

- **Tech stack**: Phone-first client (Flutter mentioned in original README; final choice validated in research/planning)
- **Starting point**: Fresh start — do not carry over Django backend assumptions
- **Budget**: Solo developer, side project — prefer zero/cheap infrastructure and boring, maintainable choices
- **Privacy**: Money data between friends is sensitive; keep it local or well-protected where possible

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Fresh start, ignore existing Django backend | Existing code serves a different product goal (expense analysis); friend-ledger is the real need | — Pending |
| v1 = friend-ledger only (no personal expense tracking) | Core pain is friend balances; smaller v1 ships faster and validates the core value | — Pending |
| Net-balance ledger model (append-only entries, signed computation) | Matches the forgetting failure mode; industry-proven (Splitwise-style settle-up model) | — Pending |
| Friends may use the app individually; sync is later | User: friends "should also see the same but no problem if it is not in sync; they also should be able to use it individually like me" | — Pending |
| Landing screen decided by research, not assumption | User explicitly requested evidence-based landing-screen choice | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-10-24 after initialization*
