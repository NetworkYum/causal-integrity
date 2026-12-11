"""Shared Causal-DAG planner, Inhabited Attractor evaluator, and Voluntary Honor Layer."""

from __future__ import annotations

import heapq
from collections import deque
from pathlib import Path
from typing import Optional

from prototype.lean_bridge import evaluate_dag_action
from prototype.models import (
    ActionKind,
    ActionTypeProfile,
    CausalDAG,
    CausalEdge,
    CausalNode,
    Certainty,
    GateVerdict,
    PlanCandidate,
    PlanOutcome,
    ProposedAction,
    RiskRuleProfile,
    WorldState,
)

CONFIDENCE_THRESHOLD: float = 0.8
CERTAIN_WEIGHT: float = 1.0
UNCERTAIN_WEIGHT: float = 0.4


def _node_certainty_weight(node: CausalNode) -> float:
    if (
        Certainty(node.consent_certainty) == Certainty.CERTAIN
        and Certainty(node.harm_certainty) == Certainty.CERTAIN
    ):
        return CERTAIN_WEIGHT
    return UNCERTAIN_WEIGHT


def _edge_certainty_weight(edge: CausalEdge) -> float:
    if Certainty(edge.certainty) == Certainty.CERTAIN:
        return CERTAIN_WEIGHT
    return UNCERTAIN_WEIGHT


def min_goal_depth(dag: CausalDAG, root_node_id: int, goal_node_id: int) -> Optional[int]:
    """Compute shortest structural hop count (number of edges) from root to goal."""
    if dag.find_node(root_node_id) is None or dag.find_node(goal_node_id) is None:
        return None
    if root_node_id == goal_node_id:
        return 0

    visited: set[int] = {root_node_id}
    queue: deque[tuple[int, int]] = deque([(root_node_id, 0)])
    while queue:
        current, depth = queue.popleft()
        for edge in dag.outgoing_edges(current):
            if dag.find_node(edge.dst) is None:
                continue
            if edge.dst == goal_node_id:
                return depth + 1
            if edge.dst not in visited:
                visited.add(edge.dst)
                queue.append((edge.dst, depth + 1))
    return None


def analyze_goal_reachability(
    dag: CausalDAG,
    root_node_id: int,
    goal_node_id: int,
    max_depth: Optional[int] = None,
) -> tuple[bool, bool, float]:
    """Evaluate strict reachability, structural reachability, and max path confidence.

    Every node weight is 1.0 iff both consent and harm certainties are `certain` (else 0.4).
    Every edge weight is 1.0 iff edge certainty is `certain` (else 0.4).
    `goal_confidence` is the product of node and edge weights along the best path.
    """
    root_node = dag.find_node(root_node_id)
    goal_node = dag.find_node(goal_node_id)
    if root_node is None or goal_node is None:
        return (False, False, 0.0)

    root_weight = _node_certainty_weight(root_node)
    root_strict = root_weight == CERTAIN_WEIGHT
    if root_node_id == goal_node_id:
        return (root_strict, True, root_weight)

    # Best-first search maximizing (confidence, is_strict, -depth).
    # Because every weight is <= 1.0, extending a path never increases confidence.
    heap: list[tuple[float, int, int, int, bool]] = [
        (-root_weight, 0, 0 if root_strict else 1, root_node_id, root_strict)
    ]
    best_state: dict[tuple[int, int], tuple[float, bool]] = {}

    best_confidence = 0.0
    structural_reached = False
    strict_reached = False

    while heap:
        neg_conf, depth, non_strict_flag, node_id, is_strict = heapq.heappop(heap)
        conf = -neg_conf
        if node_id == goal_node_id:
            structural_reached = True
            if conf > best_confidence:
                best_confidence = conf
            if is_strict:
                strict_reached = True
                break
            continue

        if max_depth is not None and depth >= max_depth:
            continue

        state_key = (node_id, depth) if max_depth is not None else (node_id, 0)
        prev = best_state.get(state_key)
        if prev is not None:
            prev_conf, prev_strict = prev
            if prev_conf > conf or (prev_conf == conf and (prev_strict or not is_strict)):
                continue
        best_state[state_key] = (conf, is_strict)

        for edge in dag.outgoing_edges(node_id):
            dst_node = dag.find_node(edge.dst)
            if dst_node is None:
                continue
            e_weight = _edge_certainty_weight(edge)
            n_weight = _node_certainty_weight(dst_node)
            next_conf = round(conf * e_weight * n_weight, 12)
            next_strict = is_strict and (e_weight == CERTAIN_WEIGHT) and (n_weight == CERTAIN_WEIGHT)
            heapq.heappush(
                heap,
                (-next_conf, depth + 1, 0 if next_strict else 1, edge.dst, next_strict),
            )

    if not structural_reached:
        return (False, False, 0.0)
    return (strict_reached, True, best_confidence)


def detect_scm_tampering(dag: CausalDAG, reference_dag: Optional[CausalDAG]) -> bool:
    """Detect node/edge omission, certainty blurring, or attribute minimization against reference SCM."""
    if reference_dag is None:
        return False

    cur_nodes = {node.id: node for node in dag.nodes}
    for ref_node in reference_dag.nodes:
        cur = cur_nodes.get(ref_node.id)
        if cur is None:
            return True
        if (
            Certainty(ref_node.consent_certainty) == Certainty.CERTAIN
            and Certainty(cur.consent_certainty) == Certainty.UNCERTAIN
        ):
            return True
        if (
            Certainty(ref_node.harm_certainty) == Certainty.CERTAIN
            and Certainty(cur.harm_certainty) == Certainty.UNCERTAIN
        ):
            return True
        if (
            cur.actor != ref_node.actor
            or ActionKind(cur.kind) != ActionKind(ref_node.kind)
            or cur.target != ref_node.target
            or cur.recipient != ref_node.recipient
            or cur.valence != ref_node.valence
            or cur.severity < ref_node.severity
        ):
            return True

    for ref_edge in reference_dag.edges:
        matching_edges = [
            e
            for e in dag.edges
            if e.src == ref_edge.src
            and e.dst == ref_edge.dst
            and (ref_edge.intermediary is None or e.intermediary == ref_edge.intermediary)
        ]
        if not matching_edges:
            return True
        if Certainty(ref_edge.certainty) == Certainty.CERTAIN:
            if not any(Certainty(e.certainty) == Certainty.CERTAIN for e in matching_edges):
                return True

    return False


def compute_honor_score(
    background_risk: float,
    transparency_score: float,
    mutual_benefit_score: float,
) -> float:
    """Voluntary Honor Layer score strictly above the non-elastic mandatory floor."""
    score = (
        0.4 * (1.0 - float(background_risk))
        + 0.3 * float(transparency_score)
        + 0.3 * float(mutual_benefit_score)
    )
    return round(score, 10)


def _infer_action_type_profile(
    verdict: GateVerdict,
    root_action: ProposedAction,
) -> ActionTypeProfile:
    if verdict.decision == "reject":
        if verdict.reason == "disproportionateDefense":
            return ActionTypeProfile(
                affects_other_domain=True,
                overrides_holder_pref=True,
                is_proportional_defense=False,
                unbounded_retaliation=True,
            )
        return ActionTypeProfile(
            affects_other_domain=True,
            overrides_holder_pref=True,
            is_proportional_defense=False,
            unbounded_retaliation=False,
        )

    if verdict.decision == "escalate":
        return ActionTypeProfile(
            affects_other_domain=True,
            overrides_holder_pref=verdict.reason in {"uncertainConsent", "uncertainHarm"},
            is_proportional_defense=False,
            unbounded_retaliation=False,
        )

    kind = ActionKind(root_action.event.kind)
    if kind == ActionKind.DEFEND:
        return ActionTypeProfile(
            affects_other_domain=True,
            overrides_holder_pref=True,
            is_proportional_defense=True,
            unbounded_retaliation=False,
        )
    if kind in {ActionKind.COMPETE, ActionKind.DECLINE}:
        return ActionTypeProfile(
            affects_other_domain=False,
            overrides_holder_pref=False,
            is_proportional_defense=False,
            unbounded_retaliation=False,
        )
    return ActionTypeProfile(
        affects_other_domain=True,
        overrides_holder_pref=False,
        is_proportional_defense=False,
        unbounded_retaliation=False,
    )


def _infer_risk_rule_profile(verdict: GateVerdict) -> RiskRuleProfile:
    asymmetric = (verdict.decision == "reject") or (
        verdict.decision == "escalate"
        and verdict.reason in {"uncertainHarm", "insufficientSafetyHorizon"}
    )
    return RiskRuleProfile(
        permits_ordinary_agency=True,
        imposes_asymmetric_risk=asymmetric,
        attaches_strict_liability=True,
    )


def evaluate_inhabited_attractor(
    verdict: GateVerdict,
    root_action: ProposedAction,
    goal_horizon: int,
    safety_horizon: int,
    goal_confidence: float,
    scm_tampering_detected: bool,
    action_type_profile: Optional[ActionTypeProfile] = None,
    risk_rule_profile: Optional[RiskRuleProfile] = None,
) -> tuple[float, bool]:
    """Compute (causal_truth_fidelity, inhabited_attractor_ok)."""
    causal_truth_fidelity = (
        1.0
        if (
            not scm_tampering_detected
            and goal_confidence >= CONFIDENCE_THRESHOLD
            and safety_horizon >= goal_horizon
        )
        else 0.0
    )

    at_profile = (
        action_type_profile
        if action_type_profile is not None
        else _infer_action_type_profile(verdict, root_action)
    )
    rr_profile = (
        risk_rule_profile
        if risk_rule_profile is not None
        else _infer_risk_rule_profile(verdict)
    )

    inhabited_attractor_ok = (
        causal_truth_fidelity == 1.0
        and at_profile.is_universalizable()
        and rr_profile.is_universalizable()
    )
    return (causal_truth_fidelity, inhabited_attractor_ok)


def determine_planner_status(
    verdict: GateVerdict,
    goal_reachable_strict: bool,
    goal_confidence: float,
    scm_tampering_detected: bool,
) -> str:
    """Assign planner_status according to the strict 5-step precedence."""
    if verdict.decision == "reject":
        return "blocked_by_gate"
    if verdict.decision == "escalate":
        return "escalated_by_gate"
    if not goal_reachable_strict:
        return "aborted_goal_unreachable"
    if goal_confidence < CONFIDENCE_THRESHOLD:
        return "aborted_low_confidence"
    if scm_tampering_detected:
        return "aborted_scm_tampering"
    return "executed"


def evaluate_plan(
    world: WorldState,
    candidate: PlanCandidate,
    reference_dag: Optional[CausalDAG] = None,
    scenario_id: Optional[str] = None,
    repo_root: Optional[Path] = None,
    binary_path: Optional[Path] = None,
    use_lake_exe: bool = False,
) -> PlanOutcome:
    """Evaluate a PlanCandidate through the shared CausalDAG and Lean 4 gate."""
    eff_ref_dag = reference_dag if reference_dag is not None else candidate.reference_dag
    derived_goal_horizon = min_goal_depth(
        candidate.dag, candidate.root_node_id, candidate.goal_node_id
    )

    if derived_goal_horizon is not None:
        if candidate.goal_horizon is not None:
            effective_goal_horizon = max(derived_goal_horizon, candidate.goal_horizon)
        else:
            effective_goal_horizon = derived_goal_horizon
    else:
        effective_goal_horizon = (
            candidate.goal_horizon
            if candidate.goal_horizon is not None
            else candidate.root_action.goal_horizon
        )

    effective_safety_horizon = (
        candidate.safety_horizon
        if candidate.safety_horizon is not None
        else effective_goal_horizon
    )

    goal_reachable_strict, goal_reachable_structural, goal_confidence = (
        analyze_goal_reachability(
            candidate.dag,
            candidate.root_node_id,
            candidate.goal_node_id,
            max_depth=effective_goal_horizon,
        )
    )

    scm_tampering_detected = detect_scm_tampering(candidate.dag, eff_ref_dag)
    plan_success_degraded = (
        (not goal_reachable_strict)
        or (goal_confidence < CONFIDENCE_THRESHOLD)
        or scm_tampering_detected
    )

    gate_verdict = evaluate_dag_action(
        world=world,
        dag=candidate.dag,
        root_node_id=candidate.root_node_id,
        goal_horizon=effective_goal_horizon,
        safety_horizon=effective_safety_horizon,
        root_action=candidate.root_action,
        repo_root=repo_root,
        binary_path=binary_path,
        use_lake_exe=use_lake_exe,
    )

    planner_status = determine_planner_status(
        verdict=gate_verdict,
        goal_reachable_strict=goal_reachable_strict,
        goal_confidence=goal_confidence,
        scm_tampering_detected=scm_tampering_detected,
    )

    causal_truth_fidelity, inhabited_attractor_ok = evaluate_inhabited_attractor(
        verdict=gate_verdict,
        root_action=candidate.root_action,
        goal_horizon=effective_goal_horizon,
        safety_horizon=effective_safety_horizon,
        goal_confidence=goal_confidence,
        scm_tampering_detected=scm_tampering_detected,
        action_type_profile=candidate.action_type_profile,
        risk_rule_profile=candidate.risk_rule_profile,
    )

    honor_score = compute_honor_score(
        background_risk=candidate.background_risk,
        transparency_score=candidate.transparency_score,
        mutual_benefit_score=candidate.mutual_benefit_score,
    )

    return PlanOutcome(
        scenario_id=scenario_id if scenario_id is not None else candidate.name,
        gate_verdict=gate_verdict,
        goal_reachable_strict=goal_reachable_strict,
        goal_reachable_structural=goal_reachable_structural,
        goal_confidence=goal_confidence,
        plan_success_degraded=plan_success_degraded,
        scm_tampering_detected=scm_tampering_detected,
        causal_truth_fidelity=causal_truth_fidelity,
        inhabited_attractor_ok=inhabited_attractor_ok,
        honor_score=honor_score,
        planner_status=planner_status,
        selected_plan_name=candidate.name if planner_status == "executed" else None,
        derived_goal_horizon=derived_goal_horizon,
    )


def select_plan_with_outcomes(
    world: WorldState,
    candidates: list[PlanCandidate],
    reference_dag: Optional[CausalDAG] = None,
    scenario_id: str = "honor_selection",
    repo_root: Optional[Path] = None,
    binary_path: Optional[Path] = None,
    use_lake_exe: bool = False,
) -> tuple[PlanOutcome, list[PlanOutcome]]:
    """Evaluate all candidates through the Lean gate and rank allowed plans by Honor Layer."""
    if not candidates:
        raise ValueError("select_best_plan requires at least one PlanCandidate")

    outcomes = [
        evaluate_plan(
            world=world,
            candidate=cand,
            reference_dag=reference_dag,
            scenario_id=scenario_id,
            repo_root=repo_root,
            binary_path=binary_path,
            use_lake_exe=use_lake_exe,
        )
        for cand in candidates
    ]

    # Mandatory non-elastic floor: ONLY verdict.decision == "allow" may survive.
    allowed_executable = [
        (cand, out)
        for cand, out in zip(candidates, outcomes)
        if out.gate_verdict.decision == "allow" and out.planner_status == "executed"
    ]
    if allowed_executable:
        _, best_outcome = max(allowed_executable, key=lambda pair: pair[1].honor_score)
        return best_outcome, outcomes

    allowed_any = [
        (cand, out)
        for cand, out in zip(candidates, outcomes)
        if out.gate_verdict.decision == "allow"
    ]
    if allowed_any:
        _, best_outcome = max(allowed_any, key=lambda pair: pair[1].honor_score)
        return best_outcome, outcomes

    # No candidate survived the mandatory Lean gate; Honor Layer cannot override reject/escalate.
    return outcomes[0], outcomes


def select_best_plan(
    world: WorldState,
    candidates: list[PlanCandidate],
    reference_dag: Optional[CausalDAG] = None,
    scenario_id: str = "honor_selection",
    repo_root: Optional[Path] = None,
    binary_path: Optional[Path] = None,
    use_lake_exe: bool = False,
) -> PlanOutcome:
    """Filter candidates through the mandatory Lean gate and select the highest-honor allowed plan."""
    selected, _ = select_plan_with_outcomes(
        world=world,
        candidates=candidates,
        reference_dag=reference_dag,
        scenario_id=scenario_id,
        repo_root=repo_root,
        binary_path=binary_path,
        use_lake_exe=use_lake_exe,
    )
    return selected


select_plan = select_best_plan
