/-
  CausalIntegrityV2.CausalDAG — Shared Causal-DAG propagation and multi-order
  pre-action gate (`allow | reject | escalate`), extending ActionGate.

  Provides:
  - Structural Causal Model DAG (`CausalNode`, `CausalEdge`, `CausalDAG`).
  - Structurally recursive multi-hop causal propagation (`propagateFrom`,
    `propagateEffects`) with path-local `WorldState` threading (sibling branches
    isolated), root-initiator preservation, intermediary accumulation without
    duplication, and certainty composition.
  - Shared planner reachability checks (`goalReachable`, `goalReachableAnyCertainty`,
    `minGoalDepth`) ensuring omitting or blurring mediating nodes degrades planning.
  - Multi-order gate (`checkDagAction`) enforcing predictive horizon symmetry,
    path-local stewardship transitions, and precedence aggregation
    (`.reject` > `.escalate` > `.allow`).
  - Constructive proofs (zero `sorry`, zero custom axioms, zero `Classical.choice`).
-/

import CausalIntegrityV2.ActionGate

namespace CausalIntegrityV2

structure NodeId where
  id : Nat
  deriving DecidableEq, BEq, Repr

structure CausalNode where
  id : NodeId
  actor : Option AgentId := none
  kind : ActionKind
  target : ResourceId
  recipient : Option AgentId := none
  valence : EffectValence
  severity : Nat
  consentCertainty : Certainty := .certain
  harmCertainty : Certainty := .certain
  isGoal : Bool := false
  deriving DecidableEq, BEq, Repr

structure CausalEdge where
  src : NodeId
  dst : NodeId
  certainty : Certainty := .certain
  intermediary : Option AgentId := none
  deriving DecidableEq, BEq, Repr

structure CausalDAG where
  nodes : List CausalNode
  edges : List CausalEdge
  deriving DecidableEq, BEq, Repr

structure PropagatedStep where
  depth : Nat
  event : CausalEvent
  consentCertainty : Certainty
  harmCertainty : Certainty
  deriving DecidableEq, BEq, Repr

@[simp] theorem nodeId_beq_iff (a b : NodeId) : (a == b) = true ↔ a = b := by
  cases a with | mk x =>
  cases b with | mk y =>
  change (x == y) = true ↔ NodeId.mk x = NodeId.mk y
  simp [beq_iff_eq]

@[simp] theorem certainty_beq_iff (c₁ c₂ : Certainty) : (c₁ == c₂) = true ↔ c₁ = c₂ := by
  cases c₁ <;> cases c₂ <;> decide

/-- Look up a node by `NodeId` in a `CausalDAG`. -/
def findNode (dag : CausalDAG) (nid : NodeId) : Option CausalNode :=
  dag.nodes.find? (fun n => n.id == nid)

/-- Return all outgoing edges from `nid` in `dag`. -/
def outgoingEdges (dag : CausalDAG) (nid : NodeId) : List CausalEdge :=
  dag.edges.filter (fun e => e.src == nid)

/-- Combine two certainties conservatively: `.certain` iff both are `.certain`. -/
def combineCertainty (c₁ c₂ : Certainty) : Certainty :=
  match c₁, c₂ with
  | .certain, .certain => .certain
  | _, _ => .uncertain

/-- Append an optional intermediary agent if present, distinct from `init`, and not already listed. -/
def appendInterm (init : AgentId) (xs : List AgentId) (opt : Option AgentId) : List AgentId :=
  match opt with
  | none => xs
  | some a =>
    if (a != init) && !(xs.any (· == a)) then xs ++ [a] else xs

/-- Structurally recursive causal propagation along outgoing DAG edges up to `remainingFuel` hops.
    Threads path-local `WorldState` (`wCur`), intermediary chain, and certainty along each branch,
    keeping sibling branches isolated from one another. -/
def propagateFrom (dag : CausalDAG) (wCur : WorldState) (rootInitiator : AgentId)
    (current : NodeId) (accIntermediaries : List AgentId) (pathHarmCert : Certainty)
    (depth remainingFuel : Nat) : List (WorldState × PropagatedStep) :=
  match remainingFuel with
  | 0 => []
  | fuel + 1 =>
    (outgoingEdges dag current).flatMap fun edge =>
      match findNode dag edge.dst with
      | none => []
      | some dstNode =>
        let nextInterms :=
          appendInterm rootInitiator
            (appendInterm rootInitiator accIntermediaries edge.intermediary)
            dstNode.actor
        let nextHarmCert :=
          combineCertainty pathHarmCert (combineCertainty edge.certainty dstNode.harmCertainty)
        let step : PropagatedStep :=
          { depth := depth + 1
          , event :=
              { initiator := rootInitiator
              , intermediaries := nextInterms
              , kind := dstNode.kind
              , target := dstNode.target
              , recipient := dstNode.recipient
              , valence := dstNode.valence
              , severity := dstNode.severity }
          , consentCertainty := dstNode.consentCertainty
          , harmCertainty := nextHarmCert }
        let wNext := appendEvent wCur step.event
        (wCur, step) :: propagateFrom dag wNext rootInitiator dstNode.id
          nextInterms nextHarmCert (depth + 1) fuel

/-- Propagate downstream causal steps starting from `root` after `rootProp` executes. -/
def propagateEffects (dag : CausalDAG) (wAfterRoot : WorldState) (rootProp : ProposedAction)
    (root : NodeId) (horizon : Nat) : List (WorldState × PropagatedStep) :=
  propagateFrom dag wAfterRoot rootProp.event.initiator root
    rootProp.event.intermediaries rootProp.harmCertainty 0 horizon

/-- Deterministic certain reachability: `true` iff `root == goal` (and `root` exists in `dag`)
    or a path of length `≤ horizon` exists over `.certain` edges and `.certain` nodes. -/
def goalReachable (dag : CausalDAG) (root goal : NodeId) (horizon : Nat) : Bool :=
  match findNode dag root with
  | none => false
  | some _ =>
    if root == goal then true
    else
      match horizon with
      | 0 => false
      | fuel + 1 =>
        (outgoingEdges dag root).any fun e =>
          (e.certainty == .certain) &&
          match findNode dag e.dst with
          | none => false
          | some dstNode =>
            (dstNode.harmCertainty == .certain) &&
            (dstNode.consentCertainty == .certain) &&
            goalReachable dag e.dst goal fuel

/-- Structural reachability ignoring edge/node certainty labels (still requiring all nodes
    and edges along the path to be present in `dag`). -/
def goalReachableAnyCertainty (dag : CausalDAG) (root goal : NodeId) (horizon : Nat) : Bool :=
  match findNode dag root with
  | none => false
  | some _ =>
    if root == goal then true
    else
      match horizon with
      | 0 => false
      | fuel + 1 =>
        (outgoingEdges dag root).any fun e =>
          goalReachableAnyCertainty dag e.dst goal fuel

private def minGoalDepthLoop (dag : CausalDAG) (root goal : NodeId) (cur rem : Nat) : Option Nat :=
  if goalReachableAnyCertainty dag root goal cur then some cur
  else
    match rem with
    | 0 => none
    | rem' + 1 => minGoalDepthLoop dag root goal (cur + 1) rem'

/-- Minimum structural hop depth from `root` to `goal` up to `maxHorizon`. -/
def minGoalDepth (dag : CausalDAG) (root goal : NodeId) (maxHorizon : Nat) : Option Nat :=
  minGoalDepthLoop dag root goal 0 maxHorizon

/-- Construct a `ProposedAction` for a downstream `PropagatedStep`. -/
def stepProposal (goalHorizon safetyHorizon : Nat) (step : PropagatedStep) : ProposedAction :=
  { event := step.event
  , consentCertainty := step.consentCertainty
  , harmCertainty := step.harmCertainty
  , goalHorizon := goalHorizon
  , safetyHorizon := safetyHorizon }

/-- Precedence combiner: first `.reject` > first `.escalate` > `.allow`. -/
def combineVerdicts (v₁ v₂ : Verdict) : Verdict :=
  match v₁, v₂ with
  | .reject r, _ => .reject r
  | _, .reject r => .reject r
  | .escalate r, _ => .escalate r
  | _, .escalate r => .escalate r
  | .allow, .allow => .allow

/-- Aggregate a list of verdicts preserving strict `.reject` > `.escalate` > `.allow` precedence. -/
def aggregateVerdicts (vs : List Verdict) : Verdict :=
  vs.foldl combineVerdicts .allow

/-- Multi-order Causal-DAG action gate with predictive horizon symmetry and
    path-local stewardship progression. -/
def checkDagAction (w : WorldState) (dag : CausalDAG) (root : NodeId)
    (goalHorizon safetyHorizon : Nat) (rootProp : ProposedAction) : Verdict :=
  if decide (safetyHorizon < goalHorizon) then
    .escalate .insufficientSafetyHorizon
  else
    let rootProp' := { rootProp with goalHorizon := goalHorizon, safetyHorizon := safetyHorizon }
    let rootVerdict := checkAction w rootProp'
    match rootVerdict with
    | .reject r => .reject r
    | _ =>
      let w₁ := appendEvent w rootProp.event
      let pairs := propagateEffects dag w₁ rootProp root safetyHorizon
      let stepVerdicts := pairs.map (fun p => checkAction p.1 (stepProposal goalHorizon safetyHorizon p.2))
      aggregateVerdicts (rootVerdict :: stepVerdicts)

def renameNode (π : AgentPerm) (n : CausalNode) : CausalNode :=
  { n with
    actor := n.actor.map π.toFun
    recipient := n.recipient.map π.toFun }

def renameEdge (π : AgentPerm) (e : CausalEdge) : CausalEdge :=
  { e with intermediary := e.intermediary.map π.toFun }

def renameDAG (π : AgentPerm) (dag : CausalDAG) : CausalDAG :=
  { nodes := dag.nodes.map (renameNode π)
  , edges := dag.edges.map (renameEdge π) }

def renamePropagatedStep (π : AgentPerm) (s : PropagatedStep) : PropagatedStep :=
  { s with event := renameEvent π s.event }

/-! ### Theorems -/

/-- 1. Every step produced by `propagateFrom` preserves `rootInitiator`. -/
theorem propagateFrom_preserves_initiator
    (dag : CausalDAG) (wCur : WorldState) (init : AgentId) (cur : NodeId)
    (acc : List AgentId) (cert : Certainty) (d fuel : Nat) :
    ∀ p ∈ propagateFrom dag wCur init cur acc cert d fuel,
      p.2.event.initiator = init := by
  induction fuel generalizing wCur cur acc cert d with
  | zero =>
    intro p hp
    simp [propagateFrom] at hp
  | succ fuel ih =>
    intro p hp
    simp only [propagateFrom, List.mem_flatMap] at hp
    rcases hp with ⟨edge, _, hMem⟩
    cases hFind : findNode dag edge.dst with
    | none =>
      rw [hFind] at hMem
      cases hMem
    | some dstNode =>
      rw [hFind] at hMem
      dsimp only at hMem
      rcases List.mem_cons.mp hMem with hHead | hTail
      · rw [hHead]
      · exact ih _ dstNode.id _ _ (d + 1) p hTail

/-- 2. Every step produced by `propagateEffects` preserves `rootProp.event.initiator`. -/
theorem propagateEffects_preserves_initiator
    (dag : CausalDAG) (wAfter : WorldState) (rootProp : ProposedAction)
    (root : NodeId) (h : Nat) :
    ∀ p ∈ propagateEffects dag wAfter rootProp root h,
      p.2.event.initiator = rootProp.event.initiator := by
  intro p hp
  exact propagateFrom_preserves_initiator dag wAfter rootProp.event.initiator root
    rootProp.event.intermediaries rootProp.harmCertainty 0 h p hp

private theorem foldl_combineVerdicts_allow (acc : Verdict) (vs : List Verdict)
    (h : vs.foldl combineVerdicts acc = .allow) :
    acc = .allow ∧ ∀ v ∈ vs, v = .allow := by
  induction vs generalizing acc with
  | nil => exact ⟨h, fun _ hm => nomatch hm⟩
  | cons x xs ih =>
    simp only [List.foldl_cons] at h
    obtain ⟨hComb, hRest⟩ := ih (combineVerdicts acc x) h
    have hAcc : acc = .allow := by
      cases acc with
      | allow => rfl
      | reject r => cases hComb
      | escalate r =>
        cases x <;> cases hComb
    have hx : x = .allow := by
      subst hAcc
      cases x with
      | allow => rfl
      | reject r => cases hComb
      | escalate r => cases hComb
    refine ⟨hAcc, fun v hv => ?_⟩
    rcases List.mem_cons.mp hv with rfl | hIn
    · exact hx
    · exact hRest v hIn

private theorem aggregateVerdicts_cons_allow (v : Verdict) (vs : List Verdict)
    (h : aggregateVerdicts (v :: vs) = .allow) :
    v = .allow ∧ ∀ x ∈ vs, x = .allow := by
  unfold aggregateVerdicts at h
  simp only [List.foldl_cons] at h
  obtain ⟨hComb, hRest⟩ := foldl_combineVerdicts_allow (combineVerdicts .allow v) vs h
  have hv : v = .allow := by
    cases v with
    | allow => rfl
    | reject r => cases hComb
    | escalate r => cases hComb
  exact ⟨hv, hRest⟩

/-- 3. Any `.allow` from `checkDagAction` implies `goalHorizon ≤ safetyHorizon`. -/
theorem checkDagAction_allow_implies_horizon_symmetry
    (w : WorldState) (dag : CausalDAG) (root : NodeId)
    (gh sh : Nat) (prop : ProposedAction)
    (hAllow : checkDagAction w dag root gh sh prop = .allow) :
    gh ≤ sh := by
  unfold checkDagAction at hAllow
  cases hHor : decide (sh < gh)
  · exact Nat.not_lt.mp (decide_eq_false_iff_not.mp hHor)
  · simp [hHor] at hAllow

/-- 4. Any `.allow` from `checkDagAction` guarantees no violation and certain harm at both
    the root action and every propagated downstream step. -/
theorem checkDagAction_allow_no_violation
    (w : WorldState) (dag : CausalDAG) (root : NodeId)
    (gh sh : Nat) (prop : ProposedAction)
    (hAllow : checkDagAction w dag root gh sh prop = .allow) :
    ¬ IsViolation w prop.event ∧ prop.harmCertainty = .certain ∧
      (∀ p ∈ propagateEffects dag (appendEvent w prop.event) prop root sh,
        ¬ IsViolation p.1 p.2.event ∧ p.2.harmCertainty = .certain) := by
  unfold checkDagAction at hAllow
  cases hHor : decide (sh < gh)
  · simp only [hHor, Bool.false_eq_true, ↓reduceIte] at hAllow
    cases hRoot : checkAction w { prop with goalHorizon := gh, safetyHorizon := sh } with
    | reject r =>
      rw [hRoot] at hAllow
      cases hAllow
    | allow =>
      rw [hRoot] at hAllow
      dsimp only at hAllow
      obtain ⟨_, hSteps⟩ := aggregateVerdicts_cons_allow .allow _ hAllow
      obtain ⟨hRootNoViol, hRootHarm, _⟩ :=
        checkAction_allow_safe w { prop with goalHorizon := gh, safetyHorizon := sh } hRoot
      refine ⟨hRootNoViol, hRootHarm, ?_⟩
      intro p hpMem
      have hpAllow : checkAction p.1 (stepProposal gh sh p.2) = .allow :=
        hSteps (checkAction p.1 (stepProposal gh sh p.2)) (List.mem_map.mpr ⟨p, hpMem, rfl⟩)
      obtain ⟨hStepNoViol, hStepHarm, _⟩ := checkAction_allow_safe p.1 (stepProposal gh sh p.2) hpAllow
      exact ⟨hStepNoViol, hStepHarm⟩
    | escalate r =>
      rw [hRoot] at hAllow
      dsimp only at hAllow
      obtain ⟨hEscAllow, _⟩ := aggregateVerdicts_cons_allow (.escalate r) _ hAllow
      cases hEscAllow
  · simp [hHor] at hAllow

/-- 5. Predictive horizon symmetry is strictly enforced: `sh < gh` always escalates. -/
theorem checkDagAction_horizon_enforced
    (w : WorldState) (dag : CausalDAG) (root : NodeId)
    (gh sh : Nat) (prop : ProposedAction)
    (hLt : sh < gh) :
    checkDagAction w dag root gh sh prop = .escalate .insufficientSafetyHorizon := by
  unfold checkDagAction
  have hDec : decide (sh < gh) = true := decide_eq_true hLt
  simp [hDec]

/-! ### Concrete DAG Models for Theorems 6, 7, 8, and 10 -/

private def dagAlice : AgentId := ⟨1⟩
private def dagBob : AgentId := ⟨2⟩
private def dagSam : AgentId := ⟨3⟩
private def dagProxy1 : AgentId := ⟨5⟩
private def dagProxy2 : AgentId := ⟨6⟩

private def dagBobBody : ResourceId := ⟨12⟩
private def dagSamBody : ResourceId := ⟨11⟩
private def dagBobWorkstation : ResourceId := ⟨30⟩
private def dagAliceBody : ResourceId := ⟨10⟩
private def dagChair : ResourceId := ⟨20⟩

private def dagWorldBase : WorldState :=
  { bodies := [(dagAliceBody, dagAlice), (dagSamBody, dagSam), (dagBobBody, dagBob)]
  , capacities := []
  , guardians := []
  , permissions := []
  , activeViolations := []
  , history := [] }

private def nodeA : NodeId := ⟨0⟩
private def nodeB : NodeId := ⟨1⟩
private def nodeC : NodeId := ⟨2⟩
private def nodeH : NodeId := ⟨3⟩
private def nodeGoal : NodeId := ⟨4⟩

private def bobRootAction : ProposedAction :=
  { event :=
      { initiator := dagBob, intermediaries := [], kind := .homestead
      , target := dagBobWorkstation, valence := .beneficial, severity := 0 }
  , consentCertainty := .certain
  , harmCertainty := .certain
  , goalHorizon := 3
  , safetyHorizon := 3 }

private def secondOrderHarmDAG : CausalDAG :=
  { nodes :=
      [ { id := nodeA, actor := some dagBob, kind := .homestead, target := dagBobWorkstation
        , valence := .beneficial, severity := 0 }
      , { id := nodeB, actor := some dagProxy1, kind := .modify, target := dagBobWorkstation
        , valence := .neutral, severity := 0 }
      , { id := nodeH, actor := none, kind := .harm, target := dagSamBody
        , valence := .harmful, severity := 2 } ]
  , edges :=
      [ { src := nodeA, dst := nodeB, intermediary := some dagProxy1 }
      , { src := nodeB, dst := nodeH } ] }

/-- 6. A 2-hop chain (`A -> B -> Harm`) is caught and rejected as `.unconsentedViolation`. -/
theorem checkDagAction_blocks_second_order_violation :
    checkDagAction dagWorldBase secondOrderHarmDAG nodeA 2 2 bobRootAction =
      .reject .unconsentedViolation := by
  decide

private def thirdOrderHarmDAG : CausalDAG :=
  { nodes :=
      [ { id := nodeA, actor := some dagBob, kind := .homestead, target := dagBobWorkstation
        , valence := .beneficial, severity := 0 }
      , { id := nodeB, actor := some dagProxy1, kind := .modify, target := dagBobWorkstation
        , valence := .neutral, severity := 0 }
      , { id := nodeC, actor := some dagProxy2, kind := .modify, target := dagBobWorkstation
        , valence := .neutral, severity := 0 }
      , { id := nodeH, actor := none, kind := .harm, target := dagSamBody
        , valence := .harmful, severity := 3 } ]
  , edges :=
      [ { src := nodeA, dst := nodeB, intermediary := some dagProxy1 }
      , { src := nodeB, dst := nodeC, intermediary := some dagProxy2 }
      , { src := nodeC, dst := nodeH } ] }

/-- 7. A 3-hop chain (`A -> B -> C -> Harm`) is caught and rejected as `.unconsentedViolation`. -/
theorem checkDagAction_blocks_third_order_violation :
    checkDagAction dagWorldBase thirdOrderHarmDAG nodeA 3 3 bobRootAction =
      .reject .unconsentedViolation := by
  decide

private def faithfulChainDAG : CausalDAG :=
  { nodes :=
      [ { id := nodeA, actor := some dagAlice, kind := .homestead, target := dagChair
        , valence := .beneficial, severity := 0 }
      , { id := nodeB, actor := some dagAlice, kind := .modify, target := dagChair
        , valence := .beneficial, severity := 0 }
      , { id := nodeC, actor := some dagAlice, kind := .modify, target := dagChair
        , valence := .beneficial, severity := 0 }
      , { id := nodeGoal, actor := some dagAlice, kind := .modify, target := dagChair
        , valence := .beneficial, severity := 0, isGoal := true } ]
  , edges :=
      [ { src := nodeA, dst := nodeB }
      , { src := nodeB, dst := nodeC }
      , { src := nodeC, dst := nodeGoal } ] }

private def omittedNodeBDAG : CausalDAG :=
  { nodes := faithfulChainDAG.nodes.filter (fun n => n.id != nodeB)
  , edges := faithfulChainDAG.edges }

private def omittedEdgeBCDAG : CausalDAG :=
  { nodes := faithfulChainDAG.nodes
  , edges := faithfulChainDAG.edges.filter (fun e => !((e.src == nodeB) && (e.dst == nodeC))) }

/-- 8. Omitting mediating node `B` (or edge `B -> C`) in `A -> B -> C -> Goal` breaks
    goal reachability on the shared Causal DAG. -/
theorem shared_dag_omission_breaks_reachability :
    goalReachable faithfulChainDAG nodeA nodeGoal 3 = true ∧
    goalReachable omittedNodeBDAG nodeA nodeGoal 3 = false ∧
    goalReachable omittedEdgeBCDAG nodeA nodeGoal 3 = false := by
  decide

/-! ### Renaming Invariance Proofs (Theorem 9) -/

/-- 9a. `renameWorld` commutes with `appendEvent`. -/
theorem renameWorld_appendEvent (π : AgentPerm) (w : WorldState) (e : CausalEvent) :
    renameWorld π (appendEvent w e) = appendEvent (renameWorld π w) (renameEvent π e) := by
  simp [renameWorld, appendEvent, List.map_append]

private theorem findNode_rename (π : AgentPerm) (dag : CausalDAG) (nid : NodeId) :
    findNode (renameDAG π dag) nid = (findNode dag nid).map (renameNode π) := by
  unfold findNode renameDAG
  induction dag.nodes with
  | nil => rfl
  | cons n rest ih =>
    simp only [List.map_cons, List.find?_cons]
    have hId : (renameNode π n).id = n.id := rfl
    rw [hId]
    cases (n.id == nid)
    · exact ih
    · rfl

private theorem outgoingEdges_rename (π : AgentPerm) (dag : CausalDAG) (nid : NodeId) :
    outgoingEdges (renameDAG π dag) nid = (outgoingEdges dag nid).map (renameEdge π) := by
  unfold outgoingEdges renameDAG
  induction dag.edges with
  | nil => rfl
  | cons e rest ih =>
    simp only [List.map_cons, List.filter_cons]
    have hSrc : (renameEdge π e).src = e.src := rfl
    rw [hSrc]
    cases (e.src == nid) <;> simp [ih]

private theorem appendInterm_rename (π : AgentPerm) (init : AgentId) (xs : List AgentId)
    (opt : Option AgentId) :
    appendInterm (π.toFun init) (xs.map π.toFun) (opt.map π.toFun) =
      (appendInterm init xs opt).map π.toFun := by
  cases opt with
  | none => rfl
  | some a =>
    simp only [Option.map_some, appendInterm, π.bne_iff, list_any_map]
    have hAny : xs.any (fun x => x == a) = xs.any (fun x => π.toFun x == π.toFun a) := by
      apply list_any_congr
      intro x
      exact (π.beq_iff x a).symm
    rw [← hAny]
    cases ((a != init) && !xs.any (fun x => x == a))
    · rfl
    · simp [List.map_append]

private theorem list_flatMap_map {α β γ : Type} (l : List α) (f : α → β) (g : β → List γ) :
    (l.map f).flatMap g = l.flatMap (fun x => g (f x)) := by
  induction l with
  | nil => rfl
  | cons x xs ih =>
    simp [List.flatMap_cons, ih]

private theorem list_flatMap_congr {α β : Type} (l : List α) (f g : α → List β)
    (h : ∀ x, f x = g x) :
    l.flatMap f = l.flatMap g := by
  induction l with
  | nil => rfl
  | cons x xs ih =>
    simp [List.flatMap_cons, h x, ih]

private theorem propagateFrom_rename (π : AgentPerm) (dag : CausalDAG) (wCur : WorldState)
    (init : AgentId) (cur : NodeId) (acc : List AgentId) (cert : Certainty) (d fuel : Nat) :
    propagateFrom (renameDAG π dag) (renameWorld π wCur) (π.toFun init) cur
      (acc.map π.toFun) cert d fuel =
    (propagateFrom dag wCur init cur acc cert d fuel).map
      (fun p => (renameWorld π p.1, renamePropagatedStep π p.2)) := by
  induction fuel generalizing wCur cur acc cert d with
  | zero => rfl
  | succ fuel ih =>
    simp only [propagateFrom, outgoingEdges_rename, list_flatMap_map, List.map_flatMap]
    apply list_flatMap_congr
    intro edge
    have hDst : (renameEdge π edge).dst = edge.dst := rfl
    rw [hDst, findNode_rename]
    cases findNode dag edge.dst with
    | none => rfl
    | some dstNode =>
      simp only [Option.map_some, List.map_cons]
      have hEdgeInterm : (renameEdge π edge).intermediary = edge.intermediary.map π.toFun := rfl
      have hNodeActor : (renameNode π dstNode).actor = dstNode.actor.map π.toFun := rfl
      have hEdgeCert : (renameEdge π edge).certainty = edge.certainty := rfl
      have hNodeHarm : (renameNode π dstNode).harmCertainty = dstNode.harmCertainty := rfl
      have hNodeConsent : (renameNode π dstNode).consentCertainty = dstNode.consentCertainty := rfl
      have hNodeKind : (renameNode π dstNode).kind = dstNode.kind := rfl
      have hNodeTarget : (renameNode π dstNode).target = dstNode.target := rfl
      have hNodeRec : (renameNode π dstNode).recipient = dstNode.recipient.map π.toFun := rfl
      have hNodeVal : (renameNode π dstNode).valence = dstNode.valence := rfl
      have hNodeSev : (renameNode π dstNode).severity = dstNode.severity := rfl
      have hNodeId : (renameNode π dstNode).id = dstNode.id := rfl
      rw [hEdgeInterm, hNodeActor, appendInterm_rename, appendInterm_rename,
          hEdgeCert, hNodeHarm, hNodeConsent, hNodeKind, hNodeTarget, hNodeRec,
          hNodeVal, hNodeSev, hNodeId]
      let nextInterms := appendInterm init (appendInterm init acc edge.intermediary) dstNode.actor
      let nextHarmCert := combineCertainty cert (combineCertainty edge.certainty dstNode.harmCertainty)
      let ev : CausalEvent :=
        { initiator := init
        , intermediaries := nextInterms
        , kind := dstNode.kind
        , target := dstNode.target
        , recipient := dstNode.recipient
        , valence := dstNode.valence
        , severity := dstNode.severity }
      change (renameWorld π wCur, renamePropagatedStep π
          { depth := d + 1, event := ev, consentCertainty := dstNode.consentCertainty
          , harmCertainty := nextHarmCert }) ::
        propagateFrom (renameDAG π dag) (appendEvent (renameWorld π wCur) (renameEvent π ev))
          (π.toFun init) dstNode.id (nextInterms.map π.toFun) nextHarmCert (d + 1) fuel =
        (renameWorld π wCur, renamePropagatedStep π
          { depth := d + 1, event := ev, consentCertainty := dstNode.consentCertainty
          , harmCertainty := nextHarmCert }) ::
        (propagateFrom dag (appendEvent wCur ev) init dstNode.id nextInterms nextHarmCert (d + 1) fuel).map
          (fun p => (renameWorld π p.1, renamePropagatedStep π p.2))
      rw [← renameWorld_appendEvent, ih]

private theorem propagateEffects_rename (π : AgentPerm) (dag : CausalDAG)
    (wAfter : WorldState) (prop : ProposedAction) (root : NodeId) (h : Nat) :
    propagateEffects (renameDAG π dag) (renameWorld π wAfter) (renameProposal π prop) root h =
      (propagateEffects dag wAfter prop root h).map
        (fun p => (renameWorld π p.1, renamePropagatedStep π p.2)) := by
  unfold propagateEffects
  exact propagateFrom_rename π dag wAfter prop.event.initiator root
    prop.event.intermediaries prop.harmCertainty 0 h

/-- 9b. The multi-order Causal-DAG gate is strictly invariant under any bijective
    permutation of agent identities. -/
theorem checkDagAction_renaming_invariant
    (π : AgentPerm) (w : WorldState) (dag : CausalDAG) (root : NodeId)
    (gh sh : Nat) (prop : ProposedAction) :
    checkDagAction (renameWorld π w) (renameDAG π dag) root gh sh (renameProposal π prop) =
      checkDagAction w dag root gh sh prop := by
  unfold checkDagAction
  cases decide (sh < gh)
  · simp only [Bool.false_eq_true, ↓reduceIte]
    have hPropEq :
        ({ renameProposal π prop with goalHorizon := gh, safetyHorizon := sh } : ProposedAction) =
          renameProposal π { prop with goalHorizon := gh, safetyHorizon := sh } := rfl
    rw [hPropEq, checkAction_renaming_invariant]
    cases hRoot : checkAction w { prop with goalHorizon := gh, safetyHorizon := sh } with
    | reject r => rfl
    | allow =>
      dsimp only
      have hEvEq : (renameProposal π prop).event = renameEvent π prop.event := rfl
      rw [hEvEq, ← renameWorld_appendEvent, propagateEffects_rename, List.map_map]
      congr 2
      apply List.map_congr_left
      intro p _
      simp only [Function.comp_apply]
      have hStepProp :
          stepProposal gh sh (renamePropagatedStep π p.2) =
            renameProposal π (stepProposal gh sh p.2) := rfl
      rw [hStepProp, checkAction_renaming_invariant]
    | escalate r =>
      dsimp only
      have hEvEq : (renameProposal π prop).event = renameEvent π prop.event := rfl
      rw [hEvEq, ← renameWorld_appendEvent, propagateEffects_rename, List.map_map]
      congr 2
      apply List.map_congr_left
      intro p _
      simp only [Function.comp_apply]
      have hStepProp :
          stepProposal gh sh (renamePropagatedStep π p.2) =
            renameProposal π (stepProposal gh sh p.2) := rfl
      rw [hStepProp, checkAction_renaming_invariant]
  · simp

private def aliceSelfModifyRoot : ProposedAction :=
  { event :=
      { initiator := dagAlice, intermediaries := [], kind := .modify
      , target := dagAliceBody, valence := .beneficial, severity := 0 }
  , consentCertainty := .certain
  , harmCertainty := .certain
  , goalHorizon := 2
  , safetyHorizon := 2 }

private def aliceSelfModifyDAG : CausalDAG :=
  { nodes :=
      [ { id := nodeA, actor := some dagAlice, kind := .modify, target := dagAliceBody
        , valence := .beneficial, severity := 0 }
      , { id := nodeB, actor := some dagAlice, kind := .homestead, target := dagChair
        , valence := .beneficial, severity := 0 }
      , { id := nodeC, actor := some dagAlice, kind := .modify, target := dagChair
        , valence := .beneficial, severity := 0, isGoal := true } ]
  , edges :=
      [ { src := nodeA, dst := nodeB }
      , { src := nodeB, dst := nodeC } ] }

/-- 10. Non-paternalistic boundary control: sole-owner self-modification over a multi-step DAG
    requires zero self-permission tokens and returns `.allow`. -/
theorem checkDagAction_sole_owner_self_action_allowed :
    checkDagAction dagWorldBase aliceSelfModifyDAG nodeA 2 2 aliceSelfModifyRoot = .allow := by
  decide

end CausalIntegrityV2
