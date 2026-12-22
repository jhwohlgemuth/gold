# Planning state machine

The formal model behind plan and phase statuses, the `proposed` status, Epics and the portfolio. [rubric.md](rubric.md) maps each rule here to the `PLN-*` check that enforces it. `scripts/state_machine.py` is an executable copy of this model: it explores every reachable configuration up to three phases per plan and checks each invariant, rule and transition below. The proofs cover the unbounded case. `lean/Skill.lean` checks those proofs mechanically, for plans of any size. It covers Theorems 1 to 5 (Theorem 2 for every plan reachable from T1 or T2), D1 to D5, E1 to E3, W2 to W6 and W8 (with W6's acyclicity proved by a ranking), and P1 to P3. To check it, run `make formal`, or run `lean Skill.lean` in that folder. A passing check prints nothing; `#guard_msgs` fails it with a diff if any main theorem gains `sorryAx` or another new axiom. The toolchain is pinned in `lean/lean-toolchain`. The file's header lists where the Lean model differs from the prose: phases are stored newest first, T5's external prerequisites and T9's focused validation are left out, and W7 is only stated for a single plan.

## Alphabets

- Phase statuses, in **urgency order** (most urgent first): Φ = ⟨`in-progress`, `ready`, `blocked`, `waiting-on-validation`, `planned`⟩. Write `u(s)` for a status's position, 0 to 4.
- Plan statuses: Σ = Φ ∪ {`proposed`}. `proposed` is a plan status only, never a phase status.
- A completed phase is **deleted**, not given a status. A finished plan is **retired** (deleted).

## Configurations

A plan is `p = (m, F, R, T)`:

- `m ∈ {proposed, committed}` is the plan's declared mode: `status: proposed` or any other status.
- `F` maps each remaining phase ID to its status in Φ.
- `R ⊆ dom F × IDs` is the prerequisite relation: `(x, y) ∈ R` when phase `x` names phase `y` under `Prerequisites`.
- `T ⊆ dom F` is the set of phases that pass the [phase test](plans.md#phase-test).

An Epic `e` has no phases. Its children `C(e)` are the executable (`execution: phased`) plans it links to.

A portfolio is the set of plans and Epics plus the root index's Order table, a sequence of plan links.

## Derived status

The `status:` front-matter field is a cache. It must always equal the derived status, and every change that alters a phase status rewrites it in the same edit.

**D0 (plan).** `status(p) = proposed` when `m = proposed`. Otherwise it is the most urgent status that any phase holds: `status(p) = argmin_{s ∈ ran F} u(s)`.

That single rule satisfies the owner's rules, read as implications over the statuses a plan's phases hold:

- **D1.** Any phase `in-progress` ⇒ the plan is `in-progress`.
- **D2.** Any phase `blocked`, and none `ready` or `in-progress` ⇒ the plan is `blocked`.
- **D3.** Any phase `waiting-on-validation`, and none `ready` or `in-progress` ⇒ the plan is `waiting-on-validation`. This holds unless a phase is also `blocked`, in which case D2 takes precedence.
- **D4.** Any phase `ready` (and none `in-progress`) ⇒ the plan is `ready`.
- **D5.** Every phase `planned` ⇒ the plan is `planned`.

**Theorem 1 (the rules are consistent and total).** For every non-empty `ran F`, exactly one status satisfies D0, and that status satisfies every one of D1 to D5 whose premise holds.

*Proof.* `u` is a total order on Φ, so a non-empty set has exactly one minimum. For D1: `u(in-progress) = 0`, so it is the minimum whenever present. For D4: with `in-progress` absent, `u(ready) = 1` is the least remaining. For D2: with `in-progress` and `ready` absent, `u(blocked) = 2` is the least. For D3: with those three absent, `u(waiting-on-validation) = 3` is the least. For D5: `{planned}` has minimum `planned`. ∎

As literally stated, the owner's rules overlap when a plan holds both `blocked` and `waiting-on-validation` phases and nothing ready. D0 resolves the overlap by list order: `blocked`. `state_machine.py` checks D1 to D5 against every set of one to three phase statuses, and seeded tests show that swapping either precedence pair is caught.

**E0 (Epic).** Let `S = {status(c) : c ∈ C(e), status(c) ≠ proposed}`. `status(e) = proposed` when `S = ∅`; otherwise `status(e) = argmin_{s ∈ S} u(s)`.

- **E1.** An Epic is `proposed` exactly when it has no child that is not proposed. An Epic with no children yet is therefore a proposal too.
- **E2.** D1 to D5 hold for Epics with "phase" read as "executable child plan", by Theorem 1 applied to `S`.
- **E3.** `status(e) ∈ S` whenever `S ≠ ∅`: an Epic never reports a status that none of its children has.

Epics nest only one level (children are executable plans), so E0 is well-founded.

## Well-formed plans

A configuration is well-formed (W) when:

- **W1 (alphabet).** `status(p) ∈ Σ`, `ran F ⊆ Φ`.
- **W2 (cache).** The declared `status:` equals `status(p)` (D0). For Epics, it equals E0.
- **W3 (proposals hold no work).** `m = proposed ⇒ ran F ⊆ {planned, blocked}`. No phase of a proposed plan is ready, in progress or waiting.
- **W4 (committed plans are executable).** `m = committed ⇒ F ≠ ∅ ∧ T = dom F`. A committed plan has phases, and every one passes the phase test. In a proposed plan, phases are optional and may be sketches.
- **W5 (readiness).** `F(x) ∈ {ready, in-progress, waiting-on-validation} ⇒ ¬∃y. (x, y) ∈ R ∧ y ∈ dom F`. A phase can't be ready while a prerequisite phase remains.
- **W6 (prerequisites).** Every `y` named in `R` exists, and `R` is acyclic.
- **W7 (proposals never block).** No phase of plan `q` names a phase of a different plan `p` with `m_p = proposed`. Another plan may link to a proposal as a consideration, but a real prerequisite uses `blocked` on a committed plan.
- **W8 (identity).** Phase IDs are unique across the wiki and stable. They are never renumbered.

## Transitions

Every transition rewrites `status:` with D0 (and the parent Epics' with E0) in the same change. Guards are on the left.

[plan-status-landscape.pikchr](plan-status-landscape.pikchr) and [plan-status-portrait.pikchr](plan-status-portrait.pikchr) draw how a plan's derived status moves under these transitions, in a wide and a tall layout. The browser workspace shows them on the Skills > Planning page, picking the layout by the space available. Edit both `.pikchr` sources together; nothing else holds a copy.

| ID | Name | Guard | Effect |
| --- | --- | --- | --- |
| T1 | propose | — | New plan with `m = proposed`; phases optional, each `planned` or `blocked`. |
| T2 | create | phase test passes for each phase | New plan with `m = committed`, `F ≠ ∅`, phases `planned` or `blocked`. |
| T3 | refine | `m = proposed` | Edit a sketch phase until it passes the phase test (`x ∈ T`). |
| T4 | promote | `m = proposed`, `F ≠ ∅`, `T = dom F` | `m := committed`. Only the status changes; the document type stays the same and phases keep their statuses. |
| T5 | ready | `m = committed`, `x ∈ T`, no remaining prerequisite, external prerequisites hold | `F(x): planned \| blocked → ready`. |
| T6 | block / unblock | a named missing prerequisite / it no longer applies | `F(x): planned \| ready → blocked` / `blocked → planned`. |
| T7 | start | `F(x) = ready` | `F(x) := in-progress`. |
| T8 | submit / stop | `F(x) = in-progress` | `→ waiting-on-validation` when only external acceptance remains; `→ ready` when work stops with a handoff. |
| T9 | complete | `F(x) ∈ {in-progress, waiting-on-validation}`, focused validation passed | Delete `x`; drop `(·, x)` from `R`. When `F` becomes empty, retire the plan in the same change. |
| T10 | drop | no remaining phase names `x`; `F(x) ∉ {in-progress, waiting-on-validation}`; a committed plan keeps one phase | Delete `x` without completing it (descoped or merged). |
| T11 | add | new ID; prerequisites only on remaining phases | Add a phase (split, repair or new work), `planned` or `blocked`. In a committed plan it must pass the phase test. |
| T12 | shelve | `m = committed`; no phase `in-progress` or `waiting-on-validation`; no other plan names its phases | `m := proposed`; `ready` phases become `planned`. |
| T13 | withdraw | `m = proposed` | Retire the plan without implementing it. |

T12 (shelve) is optional: it is the inverse of promotion, and the model checker includes it. Leaving it out of practice removes a path, so it can't break any invariant below.

## Soundness

**Theorem 2 (invariance).** Every transition from a W configuration yields a W configuration (or a retired plan).

*Proof by cases.* The status rewrite keeps W2 in every case, and W1 holds because D0 and E0 return members of Σ.

- **T1, T2:** W3 and W4 hold by their guards. W5 holds because nothing is ready. W6 holds because new prerequisites name existing phases, and a new phase can't be named yet, so no cycle forms. W7 holds because a new plan's phases are not yet named by anyone.
- **T3:** It only enlarges `T`.
- **T4:** The guard gives `F ≠ ∅ ∧ T = dom F`, which is W4. By W3, phases are `planned`/`blocked`, so W5 holds trivially. For W7: while `p` was proposed, no other plan named its phases, and promotion only allows it to be named in future.
- **T5:** Requires `m = committed`, so W3 holds. Its guard is exactly W5 for `x`.
- **T6:** Moves only to `blocked` or `planned`, which W3 and W5 permit.
- **T7, T8:** Preserve W5 because `ready`, `in-progress` and `waiting-on-validation` share W5's premise. `m` is committed (W3 forbids `ready` otherwise), so W3 holds.
- **T9:** Deleting `x` and its incoming edges can only remove W5 violations and keeps `R` acyclic (W6). When `F` empties, the plan is retired with it, so W4 never sees an empty committed plan.
- **T10:** Same as T9, and its guards keep W4 (`F ≠ ∅`) and W6 (no dangling name).
- **T11:** New edges point from the new phase to existing ones, so no cycle closes (W6).
- **T12:** Sets every executable-work phase to `planned`, giving W3. The guard ensures no other plan names its phases (W7).
- **T13:** Deletes the plan. By W7, no other plan named its phases, so W6 holds for the rest of the wiki. ∎

The model check confirms Theorem 2 on 5,815 reachable plan states and 46,190 transitions.

**Theorem 3 (proposed is inert).** In every reachable configuration, a proposed plan contributes no executable work. It adds nothing to executable counts, effort totals, the top 10 or the phase tracker, and it blocks nothing.

*Proof.* By W3, it holds no ready, in-progress or waiting phase. By W7, no other plan's phase names it, so its state can't enable or disable T5 anywhere else. The portfolio functions are defined over `{p : m_p = committed}` only (P2, P3 below). ∎

**Theorem 4 (promotion is checked).** Every `ready` phase passed the phase test while its plan was committed.

*Proof.* A phase becomes ready only by T5, which requires `m = committed` and `x ∈ T`. T2, T4 and T11 are the only ways to enter or stay committed with new phases, and each requires the phase test. ∎

**Theorem 5 (liveness).** From every reachable configuration, retirement is reachable, assuming external prerequisites eventually hold.

*Proof.* A proposed plan can withdraw (T13). In a committed plan, `R` is acyclic (W6), so some remaining phase `x` has no remaining prerequisite. If `x` is in progress or waiting, T9 completes it. Otherwise T5 (from `planned` or `blocked`), T7 and then T9 complete it. Each completion lowers `|F|` by one, and T9 retires the plan at zero. ∎

The model check confirms Theorem 5 by backward reachability from retired states.

## Portfolio

- **P1 (order).** In the Order table, every proposed plan follows every committed plan. The planning browser lists proposed plans last.
- **P2 (top 10).** The top 10 are the first ten committed executable rows. Proposed plans and Epics never earn a top-10 rank.
- **P3 (counts).** The executable count, effort totals and the phase tracker range over committed `execution: phased` plans only. Epics are already excluded from effort totals (their children carry the estimates).

P1 and P2 are checked by `PLN-PORT-02` and `PLN-PORT-03`, P3's count by `PLN-PORT-01`. The browser's ranking and totals follow the same definitions.
