/-!
# Planning state machine

A Lean 4 formalization of `references/states.md`.
It uses core Lean only (no Mathlib), so `lean Skill.lean` checks every proof below.
Nothing here uses `sorry`, and the `#guard_msgs` checks at the end pin the axioms each main theorem depends on,
so a clean check prints nothing.

`scripts/state_machine.py` checks the same model up to three phases per plan. These proofs cover plans of any size.

Modeling choices that differ from the prose:

* A plan stores its phases **newest first**. T11 (add) conses a phase, so W6 (acyclic
  prerequisites) is stated as `Ordered`: every prerequisite names an *older* remaining phase.
  That ordering is a topological order, so it implies acyclicity, and it is what reachable plans
  satisfy because T11 is the only way prerequisites appear.
* A transition that targets phase `x` is guarded on *every* remaining phase with ID `x`. W8 keeps
  IDs unique, so this means the same as guarding the one phase with that ID.
* External prerequisites (the side condition on T5) and "focused validation passed" (the guard
  on T9) are left out. Both are free choices, so leaving them out only adds behaviors, and every
  invariant still holds. Liveness (Theorem 5) assumes they eventually hold.
* W7 and T12's "no other plan names its phases" guard are about several plans at once. This file
  models one plan, so it states W7 only as the portfolio's inertness of proposals (Theorem 3).
-/

namespace Planning

/-! ## Alphabets -/
/-- Phase statuses, declared in urgency order (most urgent first). -/
inductive Phase where
  | inProgress
  | ready
  | blocked
  | waiting
  | planned
  deriving DecidableEq, Repr

/-- `u(s)`: a status's position in urgency order. -/
def Phase.u : Phase → Nat
  | .inProgress => 0
  | .ready => 1
  | .blocked => 2
  | .waiting => 3
  | .planned => 4

/-- Statuses that count as executable work (W3, W5). -/
def Phase.isWork : Phase → Bool
  | .inProgress => true
  | .ready => true
  | .waiting => true
  | .blocked => false
  | .planned => false

/-- Plan statuses: Σ = Φ ∪ {proposed}. -/
inductive PlanStatus where
  | phase (s : Phase)
  | proposed
  deriving DecidableEq, Repr

theorem Phase.u_injective {a b : Phase} (h : a.u = b.u) : a = b := by
  cases a <;> cases b <;> simp_all [Phase.u]

theorem Phase.u_le_planned (s : Phase) : s.u ≤ Phase.planned.u := by
  cases s <;> simp [Phase.u]

/-! ## Derived status (D0 to D5) -/
/-- The more urgent of two statuses. -/
def Phase.min (a b : Phase) : Phase := if a.u ≤ b.u then a else b

/-- D0 for committed plans: the most urgent status held. An empty list gives `planned`, the least urgent status, which is the identity for `Phase.min`. -/
def urgent : List Phase → Phase
  | [] => .planned
  | s :: rest => Phase.min s (urgent rest)

theorem urgent_le : ∀ {held : List Phase} {s : Phase}, s ∈ held → (urgent held).u ≤ s.u
  | a :: rest, s, h => by
    simp only [urgent, Phase.min]
    cases List.mem_cons.mp h with
    | inl hs =>
      subst hs
      split <;> omega
    | inr hs =>
      have ih := urgent_le hs
      split <;> omega

theorem urgent_mem : ∀ {held : List Phase}, held ≠ [] → urgent held ∈ held
  | a :: rest, _ => by
    show Phase.min a (urgent rest) ∈ a :: rest
    unfold Phase.min
    split
    · exact List.mem_cons_self
    · rename_i hlt
      cases rest with
      | nil => exact absurd (Phase.u_le_planned a) hlt
      | cons b more => exact List.mem_cons_of_mem a (urgent_mem (by simp))

/-- Theorem 1, first half: D0 picks exactly one status, the unique minimum by urgency. -/
theorem urgent_unique {held : List Phase} {t : Phase}
    (mem : t ∈ held) (least : ∀ s ∈ held, t.u ≤ s.u) : t = urgent held := by
  have h1 := least _ (urgent_mem (List.ne_nil_of_mem mem))
  have h2 := urgent_le mem
  exact Phase.u_injective (by omega)

/-- D1. Any phase in progress ⇒ the plan is in progress. -/
theorem d1 {held : List Phase} (h : Phase.inProgress ∈ held) : urgent held = .inProgress := by
  have := urgent_le h
  cases hs : urgent held <;> simp_all [Phase.u]

/-- D4. Any phase ready and none in progress ⇒ the plan is ready. -/
theorem d4 {held : List Phase} (hr : Phase.ready ∈ held) (hi : Phase.inProgress ∉ held) :
    urgent held = .ready := by
  have hle := urgent_le hr
  have hm := urgent_mem (List.ne_nil_of_mem hr)
  cases hs : urgent held <;> simp_all [Phase.u]

/-- D2. Any phase blocked and none ready or in progress ⇒ the plan is blocked. -/
theorem d2 {held : List Phase} (hb : Phase.blocked ∈ held) (hr : Phase.ready ∉ held)
    (hi : Phase.inProgress ∉ held) : urgent held = .blocked := by
  have hle := urgent_le hb
  have hm := urgent_mem (List.ne_nil_of_mem hb)
  cases hs : urgent held <;> simp_all [Phase.u]

/-- D3. Any phase waiting, none ready or in progress, and none blocked (D2 takes precedence) ⇒
the plan is waiting on validation. -/
theorem d3 {held : List Phase} (hw : Phase.waiting ∈ held) (hb : Phase.blocked ∉ held)
    (hr : Phase.ready ∉ held) (hi : Phase.inProgress ∉ held) : urgent held = .waiting := by
  have hle := urgent_le hw
  have hm := urgent_mem (List.ne_nil_of_mem hw)
  cases hs : urgent held <;> simp_all [Phase.u]

/-- D5. Every phase planned (and at least one phase) ⇒ the plan is planned. -/
theorem d5 {held : List Phase} (ne : held ≠ []) (all : ∀ s ∈ held, s = .planned) :
    urgent held = .planned :=
  all _ (urgent_mem ne)

/-- D0 for a whole plan: `proposed` is declared, everything else is derived. -/
def derive (proposed : Bool) (held : List Phase) : PlanStatus :=
  if proposed then .proposed else .phase (urgent held)

/-! ### Seeded defects
The model check's tests swap each precedence pair and expect a failure.
Here the same swaps are shown to break the owner's rules on a concrete set of phase statuses. -/

/-- `urgent` with an arbitrary urgency function. -/
def urgentBy (u : Phase → Nat) : List Phase → Phase
  | [] => .planned
  | s :: rest => let t := urgentBy u rest; if u s ≤ u t then s else t

/-- Ready ranked above in progress. -/
def readyFirst : Phase → Nat
  | .ready => 0
  | .inProgress => 1
  | .blocked => 2
  | .waiting => 3
  | .planned => 4

/-- Waiting ranked above blocked. -/
def waitingFirst : Phase → Nat
  | .inProgress => 0
  | .ready => 1
  | .waiting => 2
  | .blocked => 3
  | .planned => 4

theorem urgentBy_u : urgentBy Phase.u = urgent := by
  funext held
  induction held with
  | nil => rfl
  | cons s rest ih => simp [urgentBy, urgent, Phase.min, ih]

/-- Swapping ready and in progress breaks D1. -/
example : urgentBy readyFirst [.inProgress, .ready] ≠ .inProgress := by decide

/-- Swapping waiting and blocked breaks D2. -/
example : urgentBy waitingFirst [.blocked, .waiting] ≠ .blocked := by decide

/-! ## Epics (E0 to E3) -/
/-- The statuses of an Epic's children that are not proposed. -/
def committedStatuses : List PlanStatus → List Phase
  | [] => []
  | .proposed :: rest => committedStatuses rest
  | .phase s :: rest => s :: committedStatuses rest

/-- E0. -/
def epicStatus (children : List PlanStatus) : PlanStatus :=
  match committedStatuses children with
  | [] => .proposed
  | s :: rest => .phase (urgent (s :: rest))

theorem mem_committedStatuses {children : List PlanStatus} {s : Phase} :
    s ∈ committedStatuses children ↔ PlanStatus.phase s ∈ children := by
  induction children with
  | nil => simp [committedStatuses]
  | cons c rest ih => cases c <;> simp [committedStatuses, ih]

/-- E1. An Epic is proposed exactly when no child is committed. -/
theorem e1 (children : List PlanStatus) :
    epicStatus children = .proposed ↔ ∀ c ∈ children, c = .proposed := by
  constructor
  · intro h c hc
    cases c with
    | proposed => rfl
    | phase s =>
      have hm := mem_committedStatuses.mpr hc
      unfold epicStatus at h
      split at h
      · simp_all
      · cases h
  · intro h
    have : committedStatuses children = [] := by
      cases hs : committedStatuses children with
      | nil => rfl
      | cons s rest =>
        have hm := mem_committedStatuses.mp (hs ▸ List.mem_cons_self)
        cases h _ hm
    simp [epicStatus, this]

/-- E2 and E3. With at least one committed child, the Epic's status is the most urgent committed
child status, so D1 to D5 apply to it unchanged, and it is a status that some child holds. -/
theorem e2_e3 {children : List PlanStatus} (ne : committedStatuses children ≠ []) :
    epicStatus children = .phase (urgent (committedStatuses children)) ∧
      PlanStatus.phase (urgent (committedStatuses children)) ∈ children := by
  refine ⟨?_, mem_committedStatuses.mp (urgent_mem ne)⟩
  unfold epicStatus
  split
  · contradiction
  · simp_all

/-! ## Configurations -/
/-- A remaining phase: its ID, status, whether it passes the phase test (`x ∈ T`), and the IDs it names under `Prerequisites` (its row of `R`). -/
structure PhaseRec where
  id : Nat
  status : Phase
  tested : Bool
  requires : List Nat

/-- A plan `(m, F, R, T)` plus its declared `status:` field, which is a cache. `phases` is newest first. -/
structure Plan where
  proposed : Bool
  phases : List PhaseRec
  status : PlanStatus

/-- A plan, or a plan that has been retired. -/
inductive State where
  | live (p : Plan)
  | retired

/-- The IDs of the remaining phases (`dom F`). -/
def ids (ps : List PhaseRec) : List Nat := ps.map (·.id)

/-- The status D0 derives for a plan. -/
def Plan.derived (p : Plan) : PlanStatus := derive p.proposed (p.phases.map (·.status))

/-- Every transition rewrites `status:` in the same change. -/
def settle (proposed : Bool) (ps : List PhaseRec) : Plan :=
  { proposed, phases := ps, status := derive proposed (ps.map (·.status)) }

/-- Give every phase with ID `x` status `s`. -/
def setStatus (x : Nat) (s : Phase) (ps : List PhaseRec) : List PhaseRec :=
  ps.map fun q => if q.id = x then { q with status := s } else q

/-- Mark every phase with ID `x` as passing the phase test. -/
def setTested (x : Nat) (ps : List PhaseRec) : List PhaseRec :=
  ps.map fun q => if q.id = x then { q with tested := true } else q

/-- T12's demotion: ready phases become planned. -/
def demote (ps : List PhaseRec) : List PhaseRec :=
  ps.map fun q => if q.status = .ready then { q with status := .planned } else q

/-- Delete phase `x` and drop `(·, x)` from `R`. -/
def removePhase (x : Nat) (ps : List PhaseRec) : List PhaseRec :=
  (ps.filter fun q => q.id != x).map fun q => { q with requires := q.requires.filter (· != x) }

/-- W6 as reachable plans satisfy it: each phase names only older remaining phases. -/
def Ordered : List PhaseRec → Prop
  | [] => True
  | q :: older => (∀ r ∈ q.requires, r ∈ ids older) ∧ Ordered older

/-! ## Well-formed plans
W1 holds by construction: `Phase` and `PlanStatus` are the alphabets.
W5 is stored in the stronger form "work phases have no prerequisites left"; `w5` below recovers the literal form. -/

/-- The invariant W. -/
structure WellFormed (p : Plan) : Prop where
  /-- W2: the `status:` field equals D0. -/
  cache : p.status = p.derived
  /-- W3: proposals hold no work. -/
  idle : p.proposed = true → ∀ q ∈ p.phases, q.status = .planned ∨ q.status = .blocked
  /-- W4: committed plans have phases, and every phase passes the phase test. -/
  executable : p.proposed = false → p.phases ≠ [] ∧ ∀ q ∈ p.phases, q.tested = true
  /-- W5: a ready, started or waiting phase has no prerequisite left. -/
  readiness : ∀ q ∈ p.phases, q.status.isWork = true → q.requires = []
  /-- W6: prerequisites name older remaining phases. -/
  ordered : Ordered p.phases
  /-- W8: phase IDs are unique. -/
  unique : (ids p.phases).Nodup

/-- `State.ok s`: `s` is well formed or retired. -/
def State.ok : State → Prop
  | .live p => WellFormed p
  | .retired => True

/-! ## Transitions -/
/-- Phase `x` remains, and every phase with ID `x` satisfies `P`. -/
def allWith (ps : List PhaseRec) (x : Nat) (P : PhaseRec → Prop) : Prop :=
  (∃ q ∈ ps, q.id = x) ∧ ∀ q ∈ ps, q.id = x → P q

/-- No prerequisite of `q` remains. -/
def noneLeft (ps : List PhaseRec) (q : PhaseRec) : Prop := ∀ r ∈ q.requires, r ∉ ids ps

/-- T3 to T13. T1 and T2 are `Initial`. -/
inductive Step (p : Plan) : State → Prop where
  /-- T3 refine. -/
  | refine (x : Nat) : p.proposed = true →
      Step p (.live (settle true (setTested x p.phases)))
  /-- T4 promote. -/
  | promote : p.proposed = true → p.phases ≠ [] → (∀ q ∈ p.phases, q.tested = true) →
      Step p (.live (settle false p.phases))
  /-- T5 ready. -/
  | ready (x : Nat) : p.proposed = false →
      allWith p.phases x (fun q => q.tested = true ∧ noneLeft p.phases q ∧
        (q.status = .planned ∨ q.status = .blocked)) →
      Step p (.live (settle false (setStatus x .ready p.phases)))
  /-- T6 block. -/
  | block (x : Nat) : allWith p.phases x (fun q => q.status = .planned ∨ q.status = .ready) →
      Step p (.live (settle p.proposed (setStatus x .blocked p.phases)))
  /-- T6 unblock. -/
  | unblock (x : Nat) : allWith p.phases x (fun q => q.status = .blocked) →
      Step p (.live (settle p.proposed (setStatus x .planned p.phases)))
  /-- T7 start. -/
  | start (x : Nat) : allWith p.phases x (fun q => q.status = .ready) →
      Step p (.live (settle p.proposed (setStatus x .inProgress p.phases)))
  /-- T8 submit. -/
  | submit (x : Nat) : allWith p.phases x (fun q => q.status = .inProgress) →
      Step p (.live (settle p.proposed (setStatus x .waiting p.phases)))
  /-- T8 stop. -/
  | stop (x : Nat) : allWith p.phases x (fun q => q.status = .inProgress) →
      Step p (.live (settle p.proposed (setStatus x .ready p.phases)))
  /-- T9 complete, with phases left. -/
  | complete (x : Nat) :
      allWith p.phases x (fun q => q.status = .inProgress ∨ q.status = .waiting) →
      removePhase x p.phases ≠ [] →
      Step p (.live (settle p.proposed (removePhase x p.phases)))
  /-- T9 complete the last phase: the plan retires in the same change. -/
  | completeLast (x : Nat) :
      allWith p.phases x (fun q => q.status = .inProgress ∨ q.status = .waiting) →
      removePhase x p.phases = [] → Step p .retired
  /-- T10 drop. -/
  | drop (x : Nat) : (∃ q ∈ p.phases, q.id = x) → (∀ q ∈ p.phases, x ∉ q.requires) →
      (∀ q ∈ p.phases, q.id = x → q.status = .planned ∨ q.status = .blocked ∨ q.status = .ready) →
      (p.proposed = true ∨ removePhase x p.phases ≠ []) →
      Step p (.live (settle p.proposed (removePhase x p.phases)))
  /-- T11 add. -/
  | add (q : PhaseRec) : q.id ∉ ids p.phases → (∀ r ∈ q.requires, r ∈ ids p.phases) →
      (q.status = .planned ∨ q.status = .blocked) → (p.proposed = false → q.tested = true) →
      Step p (.live (settle p.proposed (q :: p.phases)))
  /-- T12 shelve. -/
  | shelve : p.proposed = false →
      (∀ q ∈ p.phases, q.status ≠ .inProgress ∧ q.status ≠ .waiting) →
      Step p (.live (settle true (demote p.phases)))
  /-- T13 withdraw. -/
  | withdraw : p.proposed = true → Step p .retired

/-- T1 propose and T2 create. -/
def Initial (p : Plan) : Prop :=
  p.status = p.derived ∧ (∀ q ∈ p.phases, q.status = .planned ∨ q.status = .blocked) ∧
    (p.proposed = false → p.phases ≠ [] ∧ ∀ q ∈ p.phases, q.tested = true) ∧
    Ordered p.phases ∧ (ids p.phases).Nodup

/-- Reflexive, transitive closure of `Step`. -/
inductive Reach : State → State → Prop where
  | refl (s : State) : Reach s s
  | step {p : Plan} {s t : State} : Step p s → Reach s t → Reach (.live p) t

/-! ## List lemmas -/

theorem ids_map {f : PhaseRec → PhaseRec} (hid : ∀ q, (f q).id = q.id) (ps : List PhaseRec) :
    ids (ps.map f) = ids ps := by
  induction ps with
  | nil => rfl
  | cons q ps ih => simp_all [ids]

theorem ordered_map {f : PhaseRec → PhaseRec} (hid : ∀ q, (f q).id = q.id)
    (hreq : ∀ q, (f q).requires = q.requires) :
    ∀ {ps : List PhaseRec}, Ordered ps → Ordered (ps.map f)
  | [], _ => trivial
  | q :: older, ⟨hq, ho⟩ => by
    refine ⟨?_, ordered_map hid hreq ho⟩
    rw [hreq, ids_map hid]
    exact hq

theorem requires_mem_ids : ∀ {ps : List PhaseRec}, Ordered ps →
    ∀ {q : PhaseRec}, q ∈ ps → ∀ r ∈ q.requires, r ∈ ids ps
  | a :: older, ⟨ha, ho⟩, q, hq, r, hr => by
    cases List.mem_cons.mp hq with
    | inl h =>
      subst h
      exact List.mem_cons_of_mem _ (ha r hr)
    | inr h => exact List.mem_cons_of_mem _ (requires_mem_ids ho h r hr)

theorem ids_removePhase (x : Nat) (ps : List PhaseRec) :
    ids (removePhase x ps) = (ids ps).filter (· != x) := by
  induction ps with
  | nil => rfl
  | cons q ps ih =>
    by_cases h : q.id = x
    · simp_all [removePhase, ids]
    · simp_all [removePhase, ids]

theorem mem_removePhase {x : Nat} {ps : List PhaseRec} {r : PhaseRec} (h : r ∈ removePhase x ps) :
    ∃ q ∈ ps, q.id ≠ x ∧ r = { q with requires := q.requires.filter (· != x) } := by
  simp only [removePhase, List.mem_map, List.mem_filter] at h
  obtain ⟨q, ⟨hq, hx⟩, rfl⟩ := h
  exact ⟨q, hq, by simpa using hx, rfl⟩

theorem ordered_removePhase (x : Nat) :
    ∀ {ps : List PhaseRec}, Ordered ps → Ordered (removePhase x ps)
  | [], _ => trivial
  | q :: older, ⟨hq, ho⟩ => by
    have ih := ordered_removePhase x ho
    by_cases h : q.id = x
    · simpa [removePhase, h] using ih
    · have hrest : removePhase x (q :: older) =
          { q with requires := q.requires.filter (· != x) } :: removePhase x older := by
        simp [removePhase, h]
      rw [hrest]
      refine ⟨?_, ih⟩
      intro r hr
      rw [ids_removePhase]
      simp only [List.mem_filter] at hr ⊢
      exact ⟨hq r hr.1, hr.2⟩

theorem nodup_removePhase (x : Nat) {ps : List PhaseRec} (h : (ids ps).Nodup) :
    (ids (removePhase x ps)).Nodup := by
  rw [ids_removePhase]
  exact h.sublist List.filter_sublist

theorem length_removePhase_lt {x : Nat} :
    ∀ {ps : List PhaseRec}, x ∈ ids ps → (removePhase x ps).length < ps.length
  | q :: older, h => by
    by_cases hx : q.id = x
    · have hrest : removePhase x (q :: older) = removePhase x older := by simp [removePhase, hx]
      have hle : (removePhase x older).length ≤ older.length := by
        simp only [removePhase, List.length_map]
        exact List.length_filter_le _ _
      rw [hrest, List.length_cons]
      omega
    · have hm : x ∈ ids older := by
        simp only [ids, List.map_cons, List.mem_cons] at h
        cases h with
        | inl h => exact absurd h.symm hx
        | inr h => exact h
      have hrest : removePhase x (q :: older) =
          { q with requires := q.requires.filter (· != x) } :: removePhase x older := by
        simp [removePhase, hx]
      have ih := length_removePhase_lt hm
      rw [hrest, List.length_cons, List.length_cons]
      omega

/-- With unique IDs, a phase is determined by its ID. -/
theorem eq_of_id_eq : ∀ {ps : List PhaseRec}, (ids ps).Nodup →
    ∀ {a b : PhaseRec}, a ∈ ps → b ∈ ps → a.id = b.id → a = b
  | c :: rest, hn, a, b, ha, hb, hab => by
    rw [ids, List.map_cons, List.nodup_cons] at hn
    have fresh : ∀ d ∈ rest, d.id ≠ c.id := fun d hd he =>
      hn.1 (he ▸ List.mem_map_of_mem hd)
    cases List.mem_cons.mp ha with
    | inl ha' =>
      cases List.mem_cons.mp hb with
      | inl hb' => rw [ha', hb']
      | inr hb' => exact absurd (hab ▸ ha' ▸ rfl) (fresh b hb')
    | inr ha' =>
      cases List.mem_cons.mp hb with
      | inl hb' => exact absurd (hb' ▸ hab) (fresh a ha')
      | inr hb' => exact eq_of_id_eq hn.2 ha' hb' hab

/-! ## Theorem 2 (invariance) -/

/-- Preservation for any transition that rewrites phases in place without touching IDs or
prerequisites. Each hypothesis is the obligation one transition must discharge. -/
theorem wf_map {p : Plan} (wf : WellFormed p) (b : Bool) (f : PhaseRec → PhaseRec)
    (hid : ∀ q, (f q).id = q.id) (hreq : ∀ q, (f q).requires = q.requires)
    (hidle : b = true → ∀ q ∈ p.phases, (f q).status = .planned ∨ (f q).status = .blocked)
    (hexec : b = false → p.phases ≠ [] ∧ ∀ q ∈ p.phases, (f q).tested = true)
    (hwork : ∀ q ∈ p.phases, (f q).status.isWork = true → q.requires = []) :
    WellFormed (settle b (p.phases.map f)) where
  cache := rfl
  idle h q hq := by
    obtain ⟨q', hq', rfl⟩ := List.mem_map.mp hq
    exact hidle h q' hq'
  executable h := by
    obtain ⟨ne, ht⟩ := hexec h
    refine ⟨by simpa [settle] using ne, ?_⟩
    intro q hq
    obtain ⟨q', hq', rfl⟩ := List.mem_map.mp hq
    exact ht q' hq'
  readiness q hq hw := by
    obtain ⟨q', hq', rfl⟩ := List.mem_map.mp hq
    rw [hreq]
    exact hwork q' hq' hw
  ordered := ordered_map hid hreq wf.ordered
  unique := by
    show (ids (p.phases.map f)).Nodup
    rw [ids_map hid]
    exact wf.unique

/-- A plan whose phase `x` holds a work status is committed. -/
theorem committed_of_work {p : Plan} (wf : WellFormed p) {q : PhaseRec} (hq : q ∈ p.phases)
    (hw : q.status.isWork = true) : p.proposed = false := by
  cases h : p.proposed with
  | false => rfl
  | true =>
    cases wf.idle h q hq with
    | inl hs => simp [hs, Phase.isWork] at hw
    | inr hs => simp [hs, Phase.isWork] at hw

/-- Preservation for a status change on phase `x` whose old status is work, or whose new status
is not. This covers T6, T7 and T8. -/
theorem wf_setStatus {p : Plan} (wf : WellFormed p) (x : Nat) (s : Phase)
    (hidle : p.proposed = true → s = .planned ∨ s = .blocked)
    (hwork : s.isWork = true → ∀ q ∈ p.phases, q.id = x → q.requires = []) :
    WellFormed (settle p.proposed (setStatus x s p.phases)) := by
  apply wf_map wf p.proposed _ (fun q => by split <;> rfl)
    (fun q => by split <;> rfl)
  · intro h q hq
    split
    · exact hidle h
    · exact wf.idle h q hq
  · intro h
    obtain ⟨ne, ht⟩ := wf.executable h
    refine ⟨ne, fun q hq => ?_⟩
    split
    · exact ht q hq
    · exact ht q hq
  · intro q hq hw
    split at hw
    · rename_i hx
      exact hwork hw q hq hx
    · exact wf.readiness q hq hw

/-- Preservation for removing phase `x` (T9, T10). -/
theorem wf_removePhase {p : Plan} (wf : WellFormed p) (x : Nat)
    (hexec : p.proposed = false → removePhase x p.phases ≠ []) :
    WellFormed (settle p.proposed (removePhase x p.phases)) where
  cache := rfl
  idle h q hq := by
    obtain ⟨q', hq', _, rfl⟩ := mem_removePhase hq
    exact wf.idle h q' hq'
  executable h := by
    refine ⟨hexec h, fun q hq => ?_⟩
    obtain ⟨q', hq', _, rfl⟩ := mem_removePhase hq
    exact (wf.executable h).2 q' hq'
  readiness q hq hw := by
    obtain ⟨q', hq', _, rfl⟩ := mem_removePhase hq
    show q'.requires.filter (· != x) = []
    rw [wf.readiness q' hq' hw]
    rfl
  ordered := ordered_removePhase x wf.ordered
  unique := nodup_removePhase x wf.unique

/-- **Theorem 2.** Every transition from a well-formed plan yields a well-formed plan or a
retired one. -/
theorem invariance {p : Plan} {s : State} (wf : WellFormed p) (step : Step p s) : s.ok := by
  cases step with
  | refine x hp =>
    show WellFormed (settle true (setTested x p.phases))
    apply wf_map wf true _ (fun q => by split <;> rfl)
      (fun q => by split <;> rfl)
    · intro _ q hq
      split
      · exact wf.idle hp q hq
      · exact wf.idle hp q hq
    · intro h
      cases h
    · intro q hq hw
      split at hw
      · exact wf.readiness q hq hw
      · exact wf.readiness q hq hw
  | promote hp ne ht =>
    have h := wf_map wf false id (fun _ => rfl) (fun _ => rfl) (fun h => by cases h)
      (fun _ => ⟨ne, ht⟩) wf.readiness
    rw [List.map_id] at h
    exact h
  | ready x hp hall =>
    show WellFormed (settle false (setStatus x .ready p.phases))
    have h := wf_setStatus wf x .ready (fun h => by rw [hp] at h; cases h) (fun _ q hq hx => by
      obtain ⟨_, left, _⟩ := hall.2 q hq hx
      cases hr : q.requires with
      | nil => rfl
      | cons r rest =>
        have hr' : r ∈ q.requires := by rw [hr]; exact List.mem_cons_self
        exact absurd (requires_mem_ids wf.ordered hq r hr') (left r hr'))
    rwa [hp] at h
  | block x hall =>
    exact wf_setStatus wf x .blocked (fun _ => .inr rfl) (fun h => by cases h)
  | unblock x hall =>
    exact wf_setStatus wf x .planned (fun _ => .inl rfl) (fun h => by cases h)
  | start x hall =>
    obtain ⟨⟨q, hq, hx⟩, hs⟩ := hall
    have hc := committed_of_work wf hq (by rw [hs q hq hx]; rfl)
    exact wf_setStatus wf x .inProgress (fun h => by rw [hc] at h; cases h)
      (fun _ q' hq' hx' => wf.readiness q' hq' (by rw [hs q' hq' hx']; rfl))
  | submit x hall =>
    obtain ⟨⟨q, hq, hx⟩, hs⟩ := hall
    have hc := committed_of_work wf hq (by rw [hs q hq hx]; rfl)
    exact wf_setStatus wf x .waiting (fun h => by rw [hc] at h; cases h)
      (fun _ q' hq' hx' => wf.readiness q' hq' (by rw [hs q' hq' hx']; rfl))
  | stop x hall =>
    obtain ⟨⟨q, hq, hx⟩, hs⟩ := hall
    have hc := committed_of_work wf hq (by rw [hs q hq hx]; rfl)
    exact wf_setStatus wf x .ready (fun h => by rw [hc] at h; cases h)
      (fun _ q' hq' hx' => wf.readiness q' hq' (by rw [hs q' hq' hx']; rfl))
  | complete x _ ne => exact wf_removePhase wf x (fun _ => ne)
  | completeLast => trivial
  | drop x _ _ _ hkeep =>
    exact wf_removePhase wf x (fun h => by
      cases hkeep with
      | inl hp => rw [hp] at h; cases h
      | inr ne => exact ne)
  | add q fresh hreq hs ht =>
    exact {
      cache := rfl
      idle := fun h r hr => by
        cases List.mem_cons.mp hr with
        | inl e => rw [e]; exact hs
        | inr e => exact wf.idle h r e
      executable := fun h => by
        refine ⟨List.cons_ne_nil _ _, fun r hr => ?_⟩
        cases List.mem_cons.mp hr with
        | inl e => rw [e]; exact ht h
        | inr e => exact (wf.executable h).2 r e
      readiness := fun r hr hw => by
        cases List.mem_cons.mp hr with
        | inl e =>
          rw [e] at hw
          cases hs with
          | inl h => rw [h] at hw; cases hw
          | inr h => rw [h] at hw; cases hw
        | inr e => exact wf.readiness r e hw
      ordered := ⟨hreq, wf.ordered⟩
      unique := List.nodup_cons.mpr ⟨fresh, wf.unique⟩ }
  | shelve hp hidle =>
    show WellFormed (settle true (demote p.phases))
    apply wf_map wf true _ (fun q => by split <;> rfl)
      (fun q => by split <;> rfl)
    · intro _ q hq
      split
      · exact .inl rfl
      · rename_i hr
        obtain ⟨hi, hw⟩ := hidle q hq
        cases hs : q.status <;> simp_all
    · intro h
      cases h
    · intro q hq hw
      split at hw
      · cases hw
      · exact wf.readiness q hq hw
  | withdraw => trivial

/-- T1 and T2 produce well-formed plans. -/
theorem initial_wf {p : Plan} (h : Initial p) : WellFormed p where
  cache := h.1
  idle _ := h.2.1
  executable := h.2.2.1
  readiness q hq hw := by
    cases h.2.1 q hq with
    | inl hs => rw [hs] at hw; cases hw
    | inr hs => rw [hs] at hw; cases hw
  ordered := h.2.2.2.1
  unique := h.2.2.2.2

/-- Every reachable state is well formed. -/
theorem reachable_ok {s t : State} (hs : s.ok) (r : Reach s t) : t.ok := by
  induction r with
  | refl => exact hs
  | step st _ ih => exact ih (invariance hs st)

/-- **Theorem 2**, as `states.md` states it: every plan reachable from T1 or T2 is well formed. -/
theorem reachable_wf {p q : Plan} (h : Initial p) (r : Reach (.live p) (.live q)) :
    WellFormed q :=
  reachable_ok (s := .live p) (initial_wf h) r

/-- W5 as `states.md` states it: no prerequisite of a ready, started or waiting phase remains. -/
theorem w5 {p : Plan} (wf : WellFormed p) {q : PhaseRec} (hq : q ∈ p.phases)
    (hw : q.status.isWork = true) : noneLeft p.phases q := by
  intro r hr
  rw [wf.readiness q hq hw] at hr
  cases hr

/-! ### W6: prerequisites are acyclic -/

/-- `(a, b) ∈ R`: phase `a` names phase `b`. -/
def Requires (ps : List PhaseRec) (a b : Nat) : Prop := ∃ q ∈ ps, q.id = a ∧ b ∈ q.requires

/-- A rank: the number of phases older than the newest phase with ID `a`. -/
def rank : List PhaseRec → Nat → Nat
  | [], _ => 0
  | q :: older, a => if q.id = a then older.length else rank older a

theorem rank_lt : ∀ {ps : List PhaseRec} {a : Nat}, a ∈ ids ps → rank ps a < ps.length
  | q :: older, a, h => by
    simp only [rank]
    split
    · simp
    · rename_i hx
      have hm : a ∈ ids older := by
        simp only [ids, List.map_cons, List.mem_cons] at h
        cases h with
        | inl h => exact absurd h.symm hx
        | inr h => exact h
      have := rank_lt hm
      simp
      omega

/-- Every edge of `R` points to a phase of strictly lower rank. -/
theorem rank_decreases : ∀ {ps : List PhaseRec}, Ordered ps → (ids ps).Nodup →
    ∀ {a b : Nat}, Requires ps a b → rank ps b < rank ps a
  | c :: older, ⟨hc, ho⟩, hn, a, b, ⟨q, hq, hqa, hb⟩ => by
    have hn' := hn
    rw [ids, List.map_cons, List.nodup_cons] at hn'
    obtain ⟨fresh, hn2⟩ := hn'
    cases List.mem_cons.mp hq with
    | inl e =>
      subst e
      have hbo : b ∈ ids older := hc b hb
      have hcb : q.id ≠ b := fun h => fresh (h ▸ hbo)
      have hab : a ≠ b := hqa ▸ hcb
      rw [show rank (q :: older) a = older.length by simp [rank, hqa],
        show rank (q :: older) b = rank older b by simp [rank, hqa, hab]]
      exact rank_lt hbo
    | inr e =>
      have hbo : b ∈ ids older := requires_mem_ids ho e b hb
      have hca : c.id ≠ a := fun h => fresh (h ▸ hqa ▸ List.mem_map_of_mem e)
      have hcb : c.id ≠ b := fun h => fresh (h ▸ hbo)
      rw [show rank (c :: older) a = rank older a by simp [rank, hca],
        show rank (c :: older) b = rank older b by simp [rank, hcb]]
      exact rank_decreases ho hn2 ⟨q, e, hqa, hb⟩

/-- Paths in `R` of length at least one. -/
inductive Path (ps : List PhaseRec) : Nat → Nat → Prop where
  | edge {a b : Nat} : Requires ps a b → Path ps a b
  | cons {a b c : Nat} : Requires ps a b → Path ps b c → Path ps a c

/-- **W6.** In a well-formed plan, `R` has no cycle. -/
theorem acyclic {p : Plan} (wf : WellFormed p) {a : Nat} : ¬ Path p.phases a a := by
  have down : ∀ {x y}, Path p.phases x y → rank p.phases y < rank p.phases x := by
    intro x y path
    induction path with
    | edge h => exact rank_decreases wf.ordered wf.unique h
    | cons h _ ih => exact Nat.lt_trans ih (rank_decreases wf.ordered wf.unique h)
  exact fun path => Nat.lt_irrefl _ (down path)

/-! ## Theorems 3 and 4 -/

/-- **Theorem 3**, single-plan part: a proposed plan holds no executable work. -/
theorem proposed_inert {p : Plan} (wf : WellFormed p) (hp : p.proposed = true) :
    ∀ q ∈ p.phases, q.status.isWork = false := by
  intro q hq
  cases wf.idle hp q hq with
  | inl h => rw [h]; rfl
  | inr h => rw [h]; rfl

/-- **Theorem 4.** Every ready phase belongs to a committed plan and passed the phase test. -/
theorem ready_checked {p : Plan} (wf : WellFormed p) {q : PhaseRec} (hq : q ∈ p.phases)
    (hr : q.status = .ready) : p.proposed = false ∧ q.tested = true := by
  have hc := committed_of_work wf hq (by rw [hr]; rfl)
  exact ⟨hc, (wf.executable hc).2 q hq⟩

/-! ## Theorem 5 (liveness) -/

/-- In a nonempty plan, the oldest phase has no prerequisites. -/
theorem exists_free : ∀ {ps : List PhaseRec}, Ordered ps → ps ≠ [] →
    ∃ q ∈ ps, q.requires = []
  | [q], ⟨hq, _⟩, _ => by
    refine ⟨q, List.mem_cons_self, ?_⟩
    cases hr : q.requires with
    | nil => rfl
    | cons r rest =>
      have := hq r (by rw [hr]; exact List.mem_cons_self)
      cases this
  | _ :: b :: rest, ⟨_, ho⟩, _ => by
    obtain ⟨q, hq, hr⟩ := exists_free ho (List.cons_ne_nil b rest)
    exact ⟨q, List.mem_cons_of_mem _ hq, hr⟩

theorem setStatus_all (x : Nat) (s : Phase) (ps : List PhaseRec) :
    ∀ r ∈ setStatus x s ps, r.id = x → r.status = s := by
  intro r hr hx
  obtain ⟨q, _, rfl⟩ := List.mem_map.mp hr
  by_cases h : q.id = x
  · simp [h]
  · simp [h] at hx

theorem setStatus_has (x : Nat) (s : Phase) {ps : List PhaseRec} {q : PhaseRec} (hq : q ∈ ps)
    (hx : q.id = x) : ∃ r ∈ setStatus x s ps, r.id = x :=
  ⟨{ q with status := s }, List.mem_map.mpr ⟨q, hq, by simp [hx]⟩, hx⟩

theorem length_setStatus (x : Nat) (s : Phase) (ps : List PhaseRec) :
    (setStatus x s ps).length = ps.length := List.length_map _

/-- Complete phase `x`, then continue from the smaller plan. -/
theorem finish {n : Nat}
    (ih : ∀ p : Plan, p.phases.length ≤ n → WellFormed p → Reach (.live p) .retired)
    {p : Plan} (wf : WellFormed p) (hlen : p.phases.length ≤ n + 1) (x : Nat)
    (hall : allWith p.phases x (fun q => q.status = .inProgress ∨ q.status = .waiting)) :
    Reach (.live p) .retired := by
  by_cases h : removePhase x p.phases = []
  · exact .step (.completeLast x hall h) (.refl _)
  · have st := Step.complete x hall h
    obtain ⟨q, hq, hx⟩ := hall.1
    have hm : x ∈ ids p.phases := hx ▸ List.mem_map_of_mem hq
    have hlt := length_removePhase_lt hm
    exact .step st (ih _ (by show (removePhase x p.phases).length ≤ n; omega)
      (invariance wf st))

/-- Start phase `x`, then complete it. -/
theorem startFinish {n : Nat}
    (ih : ∀ p : Plan, p.phases.length ≤ n → WellFormed p → Reach (.live p) .retired)
    {p : Plan} (wf : WellFormed p) (hlen : p.phases.length ≤ n + 1) (x : Nat)
    (hall : allWith p.phases x (fun q => q.status = .ready)) : Reach (.live p) .retired := by
  have st := Step.start x hall
  obtain ⟨q, hq, hx⟩ := hall.1
  refine .step st (finish ih (invariance wf st) ?_ x ⟨setStatus_has x _ hq hx, ?_⟩)
  · show (setStatus x .inProgress p.phases).length ≤ n + 1
    rw [length_setStatus]
    exact hlen
  · intro r hr hrx
    exact .inl (setStatus_all x _ _ r hr hrx)

/-- **Theorem 5.** From every well-formed plan, retirement is reachable. -/
theorem retirement_reachable : ∀ (n : Nat) (p : Plan), p.phases.length ≤ n → WellFormed p →
    Reach (.live p) .retired := by
  intro n
  induction n with
  | zero =>
    intro p hlen wf
    cases hp : p.proposed with
    | true => exact .step (.withdraw hp) (.refl _)
    | false =>
      have := (wf.executable hp).1
      have : p.phases = [] := List.eq_nil_of_length_eq_zero (by omega)
      contradiction
  | succ n ih =>
    intro p hlen wf
    cases hp : p.proposed with
    | true => exact .step (.withdraw hp) (.refl _)
    | false =>
      obtain ⟨ne, tested⟩ := wf.executable hp
      obtain ⟨q, hq, hfree⟩ := exists_free wf.ordered ne
      have only : ∀ q' ∈ p.phases, q'.id = q.id → q' = q :=
        fun q' hq' he => eq_of_id_eq wf.unique hq' hq he
      have mine : ∃ r ∈ p.phases, r.id = q.id := ⟨q, hq, rfl⟩
      cases hs : q.status with
      | inProgress =>
        exact finish ih wf hlen q.id
          ⟨mine, fun q' hq' he => by rw [only q' hq' he]; exact .inl hs⟩
      | waiting =>
        exact finish ih wf hlen q.id
          ⟨mine, fun q' hq' he => by rw [only q' hq' he]; exact .inr hs⟩
      | ready =>
        exact startFinish ih wf hlen q.id ⟨mine, fun q' hq' he => by rw [only q' hq' he]; exact hs⟩
      | planned | blocked =>
        have guard : allWith p.phases q.id (fun r => r.tested = true ∧ noneLeft p.phases r ∧
            (r.status = .planned ∨ r.status = .blocked)) := by
          refine ⟨mine, fun q' hq' he => ?_⟩
          rw [only q' hq' he]
          refine ⟨tested q hq, (fun r hr => by rw [hfree] at hr; cases hr), ?_⟩
          rw [hs]
          first | exact .inl rfl | exact .inr rfl
        have st := Step.ready q.id hp guard
        have wf1 := invariance wf st
        refine .step st (startFinish ih wf1 ?_ q.id ⟨setStatus_has q.id _ hq rfl, ?_⟩)
        · show (setStatus q.id .ready p.phases).length ≤ n + 1
          rw [length_setStatus]
          exact hlen
        · exact setStatus_all q.id _ _

/-! ## Portfolio (P1 to P3) -/
/-- An Order table row: a plan link and whether that plan is proposed. -/
structure Row where
  name : String
  proposed : Bool

/-- P1: the Order table lists committed plans first, then proposed ones, each in order. -/
def order (rows : List Row) : List Row :=
  rows.filter (fun r => !r.proposed) ++ rows.filter (·.proposed)

/-- P2: the top 10 are the first ten committed rows of the Order table. -/
def top10 (rows : List Row) : List Row := ((order rows).take 10).filter (fun r => !r.proposed)

/-- P3: the executable count ranges over committed plans only. -/
def executableCount (rows : List Row) : Nat := (rows.filter (fun r => !r.proposed)).length

/-- **P1.** Every proposed plan follows every committed plan, and no row is lost or added.
The first half holds by the definition of `order`.
The second half is the substantive part: reordering keeps exactly the rows of the Order table. -/
theorem p1 (rows : List Row) :
    (∃ front back, order rows = front ++ back ∧ (∀ r ∈ front, r.proposed = false) ∧
      ∀ r ∈ back, r.proposed = true) ∧ ∀ r, r ∈ order rows ↔ r ∈ rows := by
  refine ⟨⟨_, _, rfl, fun r hr => by simpa using (List.mem_filter.mp hr).2,
    fun r hr => (List.mem_filter.mp hr).2⟩, fun r => ?_⟩
  cases h : r.proposed <;> simp [order, List.mem_filter, h]

theorem take_filter_split (n : Nat) :
    ∀ (front back : List Row), (∀ r ∈ front, r.proposed = false) →
      (∀ r ∈ back, r.proposed = true) →
      ((front ++ back).take n).filter (fun r => !r.proposed) = front.take n := by
  induction n with
  | zero => intros; simp
  | succ n ih =>
    intro front back hf hb
    cases front with
    | nil =>
      simp only [List.nil_append, List.take_nil]
      apply List.filter_eq_nil_iff.mpr
      intro r hr
      simp [hb r (List.mem_of_mem_take hr)]
    | cons a rest =>
      have ha := hf a List.mem_cons_self
      simp only [List.cons_append, List.take_succ_cons, List.filter_cons, ha]
      simp only [Bool.not_false, ite_true]
      rw [ih rest back (fun r hr => hf r (List.mem_cons_of_mem a hr)) hb]

/-- **P2.** The top 10 are exactly the first ten committed plans, so proposed plans never rank. -/
theorem p2 (rows : List Row) : top10 rows = (rows.filter (fun r => !r.proposed)).take 10 := by
  apply take_filter_split
  · intro r hr
    simpa using (List.mem_filter.mp hr).2
  · intro r hr
    exact (List.mem_filter.mp hr).2

/-- **P2**, corollary: no proposed plan earns a top-10 rank. -/
theorem p2_no_proposed (rows : List Row) : ∀ r ∈ top10 rows, r.proposed = false := by
  intro r hr
  simpa using (List.mem_filter.mp hr).2

/-- **P3.** Adding proposed plans changes neither the executable count nor the top 10. -/
theorem p3 (rows extra : List Row) (h : ∀ r ∈ extra, r.proposed = true) :
    executableCount (rows ++ extra) = executableCount rows ∧ top10 (rows ++ extra) = top10 rows := by
  have none : extra.filter (fun r => !r.proposed) = [] :=
    List.filter_eq_nil_iff.mpr fun r hr => by simp [h r hr]
  constructor
  · simp [executableCount, List.filter_append, none]
  · rw [p2, p2, List.filter_append, none, List.append_nil]

end Planning

/-! ## Axioms
`#guard_msgs` pins each main theorem's axioms, so checking the file prints nothing when they match and fails when they
change: a `sorry` adds `sorryAx`, and any axiom beyond `propext`, `Classical.choice` and `Quot.sound` is new. A proof
edit that legitimately changes this list updates the expected text in the same change. -/

/-- info: 'Planning.urgent_unique' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Planning.urgent_unique
/-- info: 'Planning.e1' depends on axioms: [propext] -/
#guard_msgs in
#print axioms Planning.e1
/-- info: 'Planning.invariance' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Planning.invariance
/-- info: 'Planning.reachable_wf' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Planning.reachable_wf
/-- info: 'Planning.acyclic' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Planning.acyclic
/-- info: 'Planning.ready_checked' depends on axioms: [propext] -/
#guard_msgs in
#print axioms Planning.ready_checked
/-- info: 'Planning.retirement_reachable' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Planning.retirement_reachable
/-- info: 'Planning.p2' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Planning.p2
/-- info: 'Planning.p3' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms Planning.p3
