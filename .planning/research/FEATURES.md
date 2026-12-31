# Feature Research

**Domain:** Friend money ledger / split-expense mobile apps (solo-first pairwise ledger — "FinLedger")
**Researched:** 2026-10-24
**Confidence:** MEDIUM (web evidence, cross-checked across official Splitwise KB + store listings + Google developers docs + Material Design docs; no primary app telemetry available)

## Settled Question: Evidence-Based Home Screen (user-requested differentiator)

**Recommendation: Balances-first home — a per-friend net-balance list under a small "you are owed / you owe" summary header, with one persistent quick-add FAB that fans into "I paid for friend" / "friend paid me back". Always LAND on this screen (deterministic), never reopen the last screen.** Complexity: S.

| Home pattern | Who uses it | Evidence | Fit for solo ledger |
|---|---|---|---|
| **Balances-first list + FAB** | *Splitwise*, *Tricount*, *OkCredit* | Splitwise home = aggregate boxes ("you owe" / "you are owed" / total) that act as filters over the friend+group balance list (Splitwise feedback, 2014); Android landing = total/you-owe/you-are-owed tabs with friend list (product teardown). Tricount (17M users) = list of ledgers with balances + add-expense primary CTA. OkCredit home = list of khata accounts running dues + reminder actions. | **STRONG — this is the category's answer.** Home shows the Core Value directly: correct net balances. OkCredit validates it for the Indian mental model (bahi-khata). |
| Feed-as-home | *Venmo* | PayPal newsroom: "we decided to feature the payment feed as the home screen" (explicit design decision). Works ONLY because Venmo is a payments network — friends are in-app (users open 4–5×/week); 2021 redesign kept feed home; 2026 rebuild keeps it. | **NO.** Feed needs network effects. In a solo-first ledger the friend side is empty → dead screen on first launch. Feed answers "what did we do lately", not "who owes whom". |
| People-first quick pay | *Google Pay (India)* | GPay home = contacts + pay/scan quick actions + rewards + recent transactions. | **NO as landing, YES as pattern.** Validates people-as-first-class list objects (friends, not groups) and the "one tap deeper than everything else" action. We adopt friend-centered-ness, drop money movement. |
| Services/transactions hub | *Paytm* | Home = transactions/services grid (2023–24 revamp). | **NO.** High-frequency *transacting* surface, not debt tracking. |
| Data-insights-first | *ET Money / Walnut*-class | Charts and spending insights as landing. | **NO.** That is the old Django product's goal, explicitly out of scope (PROJECT.md). |

**Decisive evidence:**
1. Splitwise — the global standard for exactly this domain — uses balances-first. Two other category leaders (Tricount, OkCredit) converge on the same shape. MEDIUM.
2. A 2024 Splitwise redesign case study documents a real user pain: the app "always opens the last viewed screen" and lacks a dedicated landing page. We should **not** copy that flaw — deterministic home is a small, free win. MEDIUM.
3. Venmo's feed-home explicitly depends on being a two-sided network; a solo app is one-sided by definition. LOW–MEDIUM.
4. Material Design 3: FAB = the single primary action of a screen, anchored bottom-right, persists while scrolling; FAB menu fans out 2–6 related actions. Two-direction entry (expense vs. payback) maps to a 2-item FAB menu or an extended FAB with direction toggle. HIGH (official docs).

**Home-screen feature requirements distilled:** deterministic landing; signed per-friend balances visible without scrolling far; total-in / total-out summary; friend row tap → history; FAB → ≤10s entry; empty state teaches "add a friend first".

## Feature Landscape

### Table Stakes (Users Expect These)

Features users assume exist. Missing = product feels incomplete. (Evidence base: Splitwise feature list + KB, Tricount listing, Settle Up, OkCredit, Trakio.)

| Feature | Why Expected | Complexity | Solo-v1 Relevance | Notes |
|---------|--------------|------------|-------------------|-------|
| One signed net balance per friend (both directions first-class) | The entire category premise ("who owes who" is Splitwise's tagline) | MEDIUM | YES | Append-only signed entries → sum per friend. No negative hacks; both directions are first-class (PROJECT.md). |
| Per-friend transaction history (date, amount, description) | Tap a balance → verify the entries. Splitwise friendship screen is exactly this | MEDIUM | YES | Required by PROJECT.md. Entries in reverse-chron row list; expense rows vs. payment rows visually distinct (Splitwise marks payments with an icon). |
| Payments as their own entry type alongside expenses | Splitwise stores settle-up "payments" in the same activity stream (verified from Splitwise export docs) | MEDIUM | YES | Simpler and more honest than "expense with payer=friend" modeling. |
| Partial settlement (editable settle amount, pre-filled with balance) | Explicitly standard: Splitwise pre-fills total balance and lets you edit it down to any partial amount (documented answer, 2015) | S | YES | Prefill total; field editable; balance = net after entry. |
| "Fully settled" state marker when balance hits 0 | Splitwise auto-flags "You are fully settled up" with a scale icon; zeroed balances read green/trust | S | YES | Cheap signal; massive psychological value (no awkward follow-ups). |
| Fast entry, <10s: friend picker → amount → direction → save; date defaults to today | Every vendor leads with entry speed ("quickly add before you forget", Tricount "add expenses in seconds"); forgetting is THE failure mode | MEDIUM | YES | Set soft budget: median entry ≤ 10s on 3–4 taps. No keyboardRequired date pickers. |
| Quick-add FAB on every primary screen (FAB menu: add expense / add payback) | MD3 pattern + all category apps dock one | S | YES | One FAB only; FAB menu = 2 items. On friend screen, FAB pre-targets that friend (saves a tap). |
| Friend CRUD: add, rename, delete, optional VPA/photo note | People are first-class objects (GPay validates friend-rows); deleting a friend must be possible | S | YES | Delete = hide + settle-first check (refuse when balance ≠ 0 or sweep balance entry first). |
| Edit history / correction of entries | Splitwise keeps edit history and lets you restore deleted bills — trust feature | MEDIUM | YES (small subset) | v1: edit/delete any entry with a visible "corrected/since" note is enough; no audit-log UI. |
| Offline-first local persistence, instant read | Splitwise supports offline entry; OkCredit bets on offline; a ledger failing offline is disqualifying | MEDIUM | YES | Local DB (e.g., Drift/Isar/Hive — per STACK research). No network requirement for any v1 path. |
| Single currency with INR default | Users with one currency make up 99%; Splitwise multi-currency is a *paid Pro* feature | S | YES | `₹` default, currency stored per entry anyway (one locale cleanup later is cheap). |
| Empty-state guidance (no friends yet / no entries) | First-run friction killer; Splitwise/Tricount both use onboarding screens | S | YES | "Who do you want to track?" → add friend → first entry. |
| Search within entries | Splitwise Pro has expense search; with >20 entries/manual recall, needed | S | YES | Simple substring search on description + amount + friend filter. |

### Differentiators (Competitive Advantage)

| Feature | Value Proposition | Complexity | Solo-v1 Relevance | Notes |
|---------|-------------------|------------|-------------------|-------|
| **Deterministic balances-first home (see top section)** | Direct answer to the user's evidence demand; fixes a documented Splitwise pain (reopens last screen); Core Value = seen on every open | S | YES | The one differentiator settled by this research. |
| Settle via UPI deep-link out (`upi://pay?pa=<friendVPA>&pn=<name>&am=<balance>&cu=INR`) | Pre-fills the UPI app's payment screen with the exact outstanding amount; money never touches us → zero payment processing, zero PSP/KYC compliance (NPCI generic intent is the ecosystem norm; Google's own docs prescribe it) | M | Partial (needs VPA field; dominant value) | Every Indian "settle" flow expects UPI (OkCredit, GPay/Paytm context). Store VPA per friend (optional); button hidden when VPA absent. We do NOT verify payment results — user taps "record payback" after. |
| "Share balance" via OS share sheet (WhatsApp-style text: name + amount + per-friend summary) | Indian norm is reminder+settle via WhatsApp (OkCredit automated WhatsApp/SMS reminders); share sheet = zero-cost, zero-abuse alternative to server-side reminders | S | YES | Mapped to peer-reviewed Splitwise "Send reminder" (email) but using local share instead of a mail provider. No SMS API, no push infra. |
| No usage caps / no ads / no signup wall | Splitwise free tier = ≤3 expenses/day (2024) + $4/mo Pro; users hate caps on their most-used action; Tricount markets "free, no ads, no limits" and won users this way | — (absence = product posture) | YES | Ship as: local-first, account optional (defer to sync milestone), no limits. This IS the wedge. |
| Direction-aware single control ("I paid" ↔ "They paid me back") | Both directions first-class without two separate screens; keeps the data model honest and the entry ≤10s | S | YES | Turn the FAB menu 2 items → one form with a two-segment direction toggle. |
| Friend detail at a glance (direction hint + last-activity relative time on each row) | Venmo/GPay lesson: people-firstness; you instantly see *who* owes *how much* without opening | S | YES | e.g., "You owe ↑ ₹150 · last entry 2d ago". |

### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Groups / multi-party splitting | Splitwise's main pattern | Dragging in group CRUD, split-by-%/shares, member invites, and **simplify-debts NP-ish machinery**; v1 pain is pairwise | Keep pairwise only. Groups = later milestone if demanded. Note: with 2 parties, "simplify debts" is a no-op — the net balance IS the simplified debt. |
| Real-time shared shared-ledger sync (friends see same state) | Feels like "the complete product" | Explicitly Out of Scope in PROJECT.md (later milestone); must never gate solo usefulness; requires accounts, conflict resolution, network | Design entries as an append-only, client-friendly log (timestamps + stable IDs) so sync later can attach without a data migration. |
| In-app payment processing (UPI collect / PSP SDK) | "One-stop settle" | Aggregator/PSP licensing, NPCI onboarding, KYC/compliance, fees — fatal for a solo side project | UPI deep-link out (see differentiator). Tracking-only is the constraint PROJECT.md already decided. |
| Generic anonymous auto-reminders to friends | "Nudge them for me" | Splitwise explicitly rejects: hard to build without abuse; comes off pushy/spammy | Manual "share balance" text; user sends when THEY decide. |
| Personal expense tracking / categories / receipt OCR | Half the old Django app lives there | Explicitly Out of Scope (PROJECT.md); Poisons focus; Splitwise gates these behind Pro for a reason | Keep single-purpose. Categories only as a free-text tag in description. |
| Social feed (comments, likes, reactions) | Venmo envy | Requires friends in-app (network effects we lack); solo mode = empty feed | Per-friend activity = the history screen we already build. |
| Recurring expenses | Rent/flatmate pattern | Thin value for pairwise ad-hoc purchases | Defer to v1.x+ if requested twice. |
| Multi-currency with conversion | Rare travel cases | Conversion history, rates, rounding headaches; Splitwise charges Pro for it | INR-only v1; store currency code per entry.</br>мінимальний cleanup later. |
| PDF statements / fancy reports | Looks professional | Print/pagination/templating sinking time | CSV export (trivial) serves the same recall need in v1.x. |

## Feature Dependencies

```
Friend CRUD
    └──requires──> Signed Net Balance (per friend)
                       └──requires──> Append-only entries (expense type + payment type)
                                          └──requires──> Local persistence layer

Signed Net Balance
    ├──requires──> "Fully settled" marker (balance == 0)
    ├──requires──> Partial settlement (payments pre-filled, editable)
    ├──enhances──> Settle-via-UPI deep link (needs balance + friend VPA)
    └──enhances──> Share-balance text (needs balance)

Quick-add FAB (<10s entry)
    └──requires──> Friend CRUD + Local persistence + Entry form (direction toggle)

[Balances-first home]
    └──requires──> Signed balances + Friend CRUD
    └──enhances──> FAB quick add (FAB lives on home)

[Search entries]  ──requires──> Entry storage (trivial once persistence exists)
[CSV export]      ──requires──> Entry storage
[Shared-ledger sync — LATER] ──conflicts──> nothing in v1, REQUIRES: stable entry IDs / timestamps discipline now
[Groups] — LATER ──conflicts──> pairwise-only net-balance UI; would need simplify-debts
```

### Dependency Notes

- **Entry storage does not depend on network.** Offline-first is load-bearing for sync-later design: an append-only log with ULIDs/timestamps is the same shape a future sync engine needs.
- **Settle-via-UPI enhances but never depends on balances being "current" network-wise** — it just encodes the current local net amount into a URI the friend's UPI app confirms before charging, so staleness is safe.
- **Groups conflict with the net-balance UI in v1** — mixing pairwise and multi-party requires the split/simplify model range, which is a different data model. Do not half-add groups.
- **Payment-processing conflicts with v1 constraint** (tracking-only, solo project budget). UPI deep-link is the compatible middle path.

## MVP Definition

### Launch With (v1)

- [ ] Friend CRUD (local) — balances and history are meaningless without people
- [ ] Two-direction append-only entries ("I paid for friend" / "friend paid me back") — the domain data model
- [ ] Signed per-friend net balance computed automatically — the Core Value
- [ ] Per-friend history screen — verificability and trust
- [ ] Quick-add FAB + <10s entry form with direction toggle — usage statistical mode is adding entries
- [ ] Settle-up payment entry, pre-filled total, editable (partial settlement) — category norm
- [ ] "Fully settled" indicator at zero — psychological close-out
- [ ] Balances-first deterministic home with two-total header — the evidence-based answer to the user's explicit request
- [ ] Edit/delete entry with visible correction note — trust repair path
- [ ] INR default + offline-first local persistence — India-first + reliability
- [ ] Empty states + zero-onboarding (no signup) — first-good-impression

### Add After Validation (v1.x)

- [ ] Settle via UPI deep-link — trigger: user confirms they settle via UPI manually today; needs friend VPA field
- [ ] Share-balance sheet (WhatsApp text) — trigger: user asks to tell the friend what's owed
- [ ] CSV export — trigger: record-keeping/backup request
- [ ] Search with friend filter — trigger: >20 entries of noise
- [ ] Backup & restore (file export/import) — trigger: device-change fear
- [ ] Recurring entries — trigger: two users ask

### Future Consideration (v2+)

- [ ] Real-time shared-ledger sync between two installs — deferred by PROJECT.md; requires account system, conflict resolution; do AFTER solo core validates
- [ ] Groups / multi-party split incl. simplify-debts — different data model; only on strong demand
- [ ] Personal expense analytics — old Django scope; separate product

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Two-direction signed net balances | HIGH | MEDIUM | P1 |
| Quick-add entry (<10s, FAB) | HIGH | MEDIUM | P1 |
| Per-friend history | HIGH | MEDIUM | P1 |
| Balances-first deterministic home | HIGH | LOW | P1 |
| Friend CRUD | HIGH | LOW | P1 |
| Partial settlement | HIGH | LOW | P1 |
| Fully-settled marker | MEDIUM | LOW | P1 |
| Edit/delete entries | MEDIUM | LOW | P1 |
| Empty states / offline / INR | MEDIUM | LOW | P1 |
| Settle via UPI deep-link | HIGH | MEDIUM | P2 |
| Share-balance text | MEDIUM | LOW | P2 |
| CSV export | MEDIUM | LOW | P2 |
| Search | MEDIUM | LOW | P2 |
| Backup/restore | MEDIUM | MEDIUM | P2 |
| Groups + simplify-debts | LOW (v1) | XL | P3 |
| Real-time shared sync | HIGH (later) | XL | P3 |
| Recurring expenses | LOW | MEDIUM | P3 |
| Multi-currency | LOW | MEDIUM | P3 |
| Receipt OCR / categories | LOW (v1) | XL | P3 |

## Competitor Feature Analysis

| Feature | Splitwise | Venmo | Google Pay (IN) | OkCredit / Trakio (IN) | FinLedger v1 |
|---------|-----------|-------|-----------------|------------------------|--------------|
| Signed per-person net balance | ✅ dicts across groups | ✅ balance | ❌ (no ledger state) | ✅ running dues | ✅ (pairwise) |
| Home screen | Balance boxes + friend list; reopens last screen (complained) | Friends feed | People + quick pay + recent txns | Account list + reminder actions | **Balance-first, deterministic** |
| Both-direction entries | ✅ expenses + payments | N/A (payments only) | N/A | ✅ credit/receive | ✅ expenses + paybacks |
| Partial settlement | ✅ editable amount | ❌ | N/A | ✅ partial repayments | ✅ |
| Simplify debts | ✅ (group cross-party) — **no-op for 2 parties** | N/A | N/A | N/A | Out of scope pairwise; add with groups |
| Reminders | Email summary monthly + manual email send | None | N/A | WhatsApp/SMS automated + due-date reminders (Trakio 7/3/1 days) | Share-sheet text (local) |
| Settle via UPI | ❌ (Venmo/US rails) | ✅ in-app | ✅ in-app movement | ✅ UPI collect in-app | ✅ deep-link out, no in-app processing |
| Offline mode | ✅ offline entry + cloud sync | ❌ | ⚠ lite | ✅ offline-first khata | ✅ local-first |
| Usage caps | ⚠ 3 expenses/day free | — | — | Free unlimited | **No caps, no ads, no signup** |
| Groups | ✅ | ❌ | ❌ | ❌ | ❌ v1 |
| Recurring | ✅ | ❌ | ❌ | ❌ | ❌ v1 |
| Multi-currency | 💰 Pro | N/A | ❌ | ❌ | ❌ v1 (INR) |

## Modeling Notes (Splitwise mechanisms, for requirements)

- **Simplify debts**: net-cash-change per person; relocate who pays whom to minimize #payments; never changes total balances. **For a 2-party ledger this is exactly "one net balance" — no algorithm needed in v1.** (Confidence MEDIUM, cross-checked Splitwise KB 2024 + blog 2012 + 3 algorithm writeups.)
- **Payments are entries, not mutations**: a settle-up does NOT edit past entries; it appends a payment record. History stays honest; balances = f(entries). (HIGH for design; MEDIUM confidence on prior art.)
- **Fully-settled synthesis**: when net hits zero, show the marker; old entries collapse behind a fold, never vanish (Splitwise behavior). v1: keep them visible with a subtle "settled" divider instead.
- **Partial settlement**: always record the *actual* movement; balance self-corrects via net. Prefill = current balance, user types what actually moved. (Splitwise support explicitly documents prefilled-total-editable.)
</br>
## MVP Recommendation

Prioritize:
1. Signed net-balance engine over append-only entries (vertical slice: add friend → 2 basic entries → correct balance) — Phase 1
2. Balances-first home + quick-add FAB + ≤10s entry form with direction toggle — Phase 2
3. Per-friend history + settle-up (partial, prefilled) + fully-settled marker + edit/delete — Phase 2–3
4. Settle via UPI deep-link + share-balance text — Phase 3 (India hardening)

Defer: **Groups/simplify-debts (XL, wrong v1), real-time shared sync (XL, PROJECT.md), in-app payments (anti-feature), recurring/multi-currency (P3)**.

## Sources

- Splitwise: splitwise.com feature pages & Pro page; kb.splitwise.com (How do I use Splitwise / What is Simplify Debts / fully settled / recurring); feedback.splitwise.com (partial settlements 2015; Send reminder; SMS requests; anonymous-reminder rejection; dashboard organisation 2014); splitwise.com/l/sdv "simplify debts" explainer; blog.splitwise.com "Debts Made Simple" (2012); dev.splitwise.com API (group types, simplify_by_default); Play Store listing (Activity tab, edit history, restore, IOUs/loans use case); App Store listing.
- Venmo: newsroom.paypal-corp.com (feed-as-home decision; 2021 redesign removing global feed; 2026 "Venmo Reimagines Its App"); TechCrunch 2021 + 2026 redesigns; Business Insider 2015 network-effect interview.
- Google Pay / Paytm: pay.google.com/en_in; Google Pay India developers docs (UPI intent guidance, NPCI generic intent mandate); Wikipedia (Tez → GPay, UPI infrastructure); Paytm Play Store listing; Livemint Paytm home-screen revamp.
- Tricount / Settle Up / competitive comparisons: tricount.com + Play Store listing; Voyspark May 2026 comparison (Splitwise 3/day cap, Settle Up algorithm, Tricount UX; $4/mo pricing).
- India context: okcredit.in (30M merchants, WhatsApp/SMS reminders, personal udhar khata); Trakio loan tracker (direction flags, partial repayments, 7/3/1-day reminders); Splitkaro (bank-SMS import as concept proof).
- UPI deep linking: developers.google.com/pay/india (generic UPI intent, `upi://pay` URI), docs.payu.in UPI intent references, NPCI `upi://pay?pa=..&am=..&cu=INR` structure (via Google/PayU docs), deep-link-abuse security note (2025, only relevant if resolving inbound links — we only construct outbound).
- Home-screen pattern: m3.material.io FAB / FAB-menu guidance; developer.android.com Compose FAB guides.

---
*Feature research for: friend money ledger (solo-first pairwise split-expense) — FinLedger*
*Researched: 2026-10-24*
