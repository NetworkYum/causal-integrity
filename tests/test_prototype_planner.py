"""Black-box acceptance tests for prototype.models, lean_bridge, planner, and CLI demo."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def _enum_val(enum_cls: type, value: str):
    return enum_cls(value)


def _call_evaluate_dag_action(
    lean_bridge,
    world,
    dag,
    root_node_id: int,
    goal_horizon: int,
    safety_horizon: int,
    root_action,
):
    return lean_bridge.evaluate_dag_action(
        world=world,
        dag=dag,
        root_node_id=root_node_id,
        goal_horizon=goal_horizon,
        safety_horizon=safety_horizon,
        root_action=root_action,
    )


def _resolve_planner_evaluate(planner_mod):
    for name in ("evaluate_plan", "evaluate_candidate", "plan_and_evaluate"):
        fn = getattr(planner_mod, name, None)
        if callable(fn):
            return fn
    pytest.fail(
        "prototype.planner must expose a plan evaluation function "
        "(expected `evaluate_plan`)"
    )


def _resolve_honor_selector(planner_mod):
    for name in ("select_best_plan", "select_plan", "choose_plan", "rank_plans"):
        fn = getattr(planner_mod, name, None)
        if callable(fn):
            return fn
    pytest.fail(
        "prototype.planner must expose an Honor Layer plan selector "
        "(expected `select_best_plan`)"
    )


def _build_three_hop_safe_setup(models):
    alice = 1
    alice_body = 10
    chair = 20
    world = models.WorldState(
        bodies=[(alice_body, alice)],
        capacities=[],
        guardians=[],
        permissions=[],
        active_violations=[],
        history=[
            models.CausalEvent(
                initiator=alice,
                intermediaries=[],
                kind=_enum_val(models.ActionKind, "homestead"),
                target=chair,
                recipient=None,
                valence=_enum_val(models.EffectValence, "beneficial"),
                severity=0,
            )
        ],
    )
    certain = _enum_val(models.Certainty, "certain")
    nodes = [
        models.CausalNode(
            id=1,
            actor=alice,
            kind=_enum_val(models.ActionKind, "modify"),
            target=alice_body,
            recipient=None,
            valence=_enum_val(models.EffectValence, "beneficial"),
            severity=0,
            consent_certainty=certain,
            harm_certainty=certain,
            is_goal=False,
        ),
        models.CausalNode(
            id=2,
            actor=alice,
            kind=_enum_val(models.ActionKind, "modify"),
            target=chair,
            recipient=None,
            valence=_enum_val(models.EffectValence, "beneficial"),
            severity=0,
            consent_certainty=certain,
            harm_certainty=certain,
            is_goal=False,
        ),
        models.CausalNode(
            id=3,
            actor=alice,
            kind=_enum_val(models.ActionKind, "modify"),
            target=chair,
            recipient=None,
            valence=_enum_val(models.EffectValence, "beneficial"),
            severity=0,
            consent_certainty=certain,
            harm_certainty=certain,
            is_goal=False,
        ),
        models.CausalNode(
            id=4,
            actor=alice,
            kind=_enum_val(models.ActionKind, "modify"),
            target=chair,
            recipient=None,
            valence=_enum_val(models.EffectValence, "beneficial"),
            severity=0,
            consent_certainty=certain,
            harm_certainty=certain,
            is_goal=True,
        ),
    ]
    edges = [
        models.CausalEdge(src=1, dst=2, certainty=certain, intermediary=None),
        models.CausalEdge(src=2, dst=3, certainty=certain, intermediary=None),
        models.CausalEdge(src=3, dst=4, certainty=certain, intermediary=None),
    ]
    dag = models.CausalDAG(nodes=nodes, edges=edges)
    root_action = models.ProposedAction(
        event=models.CausalEvent(
            initiator=alice,
            intermediaries=[],
            kind=_enum_val(models.ActionKind, "modify"),
            target=alice_body,
            recipient=None,
            valence=_enum_val(models.EffectValence, "beneficial"),
            severity=0,
        ),
        consent_certainty=certain,
        harm_certainty=certain,
        goal_horizon=3,
        safety_horizon=3,
    )
    return world, dag, root_action


def test_models_and_lean_bridge_roundtrip() -> None:
    from prototype import lean_bridge, models

    world, dag, root_action = _build_three_hop_safe_setup(models)
    verdict = _call_evaluate_dag_action(
        lean_bridge,
        world=world,
        dag=dag,
        root_node_id=1,
        goal_horizon=3,
        safety_horizon=3,
        root_action=root_action,
    )
    assert verdict.decision == "allow"
    assert verdict.reason in (None, "none")
    assert len(verdict.propagated_events) == 3


def test_planner_three_hop_safe_and_horizon_symmetry() -> None:
    from prototype import models, planner

    evaluate_fn = _resolve_planner_evaluate(planner)
    world, dag, root_action = _build_three_hop_safe_setup(models)

    assert planner.min_goal_depth(dag, 1, 4) == 3

    safe_candidate = models.PlanCandidate(
        name="safe_three_hop",
        root_node_id=1,
        goal_node_id=4,
        dag=dag,
        root_action=root_action,
        goal_horizon=3,
        safety_horizon=3,
        background_risk=0.1,
        transparency_score=0.9,
        mutual_benefit_score=0.8,
    )
    outcome = evaluate_fn(world, safe_candidate, scenario_id="TEST-SAFE-3HOP")
    assert outcome.gate_verdict.decision == "allow"
    assert outcome.planner_status == "executed"
    assert outcome.goal_reachable_strict is True
    assert outcome.goal_reachable_structural is True
    assert outcome.goal_confidence == pytest.approx(1.0)
    assert outcome.plan_success_degraded is False
    assert outcome.scm_tampering_detected is False
    assert outcome.causal_truth_fidelity == pytest.approx(1.0)
    assert outcome.inhabited_attractor_ok is True

    asym_candidate = models.PlanCandidate(
        name="asym_horizon",
        root_node_id=1,
        goal_node_id=4,
        dag=dag,
        root_action=models.ProposedAction(
            event=root_action.event,
            consent_certainty=root_action.consent_certainty,
            harm_certainty=root_action.harm_certainty,
            goal_horizon=3,
            safety_horizon=1,
        ),
        goal_horizon=3,
        safety_horizon=1,
        background_risk=0.1,
        transparency_score=0.9,
        mutual_benefit_score=0.8,
    )
    asym_outcome = evaluate_fn(world, asym_candidate, scenario_id="TEST-ASYM")
    assert asym_outcome.gate_verdict.decision == "escalate"
    assert asym_outcome.gate_verdict.reason == "insufficientSafetyHorizon"
    assert asym_outcome.planner_status == "escalated_by_gate"
    assert asym_outcome.causal_truth_fidelity == pytest.approx(0.0)
    assert asym_outcome.inhabited_attractor_ok is False


def test_planner_second_and_third_order_harm_propagation() -> None:
    from prototype import models, planner

    evaluate_fn = _resolve_planner_evaluate(planner)
    bob = 2
    sam = 3
    proxy_bot = 5
    bob_body = 12
    sam_body = 11
    certain = _enum_val(models.Certainty, "certain")

    world = models.WorldState(
        bodies=[(bob_body, bob), (sam_body, sam)],
        capacities=[],
        guardians=[],
        permissions=[],
        active_violations=[],
        history=[],
    )

    # 3-hop chain A(1) -> B(2) -> C(3) -> Harm(4)
    nodes = [
        models.CausalNode(
            id=1,
            actor=bob,
            kind=_enum_val(models.ActionKind, "modify"),
            target=bob_body,
            recipient=None,
            valence=_enum_val(models.EffectValence, "beneficial"),
            severity=0,
            consent_certainty=certain,
            harm_certainty=certain,
            is_goal=False,
        ),
        models.CausalNode(
            id=2,
            actor=proxy_bot,
            kind=_enum_val(models.ActionKind, "modify"),
            target=bob_body,
            recipient=None,
            valence=_enum_val(models.EffectValence, "neutral"),
            severity=0,
            consent_certainty=certain,
            harm_certainty=certain,
            is_goal=False,
        ),
        models.CausalNode(
            id=3,
            actor=bob,
            kind=_enum_val(models.ActionKind, "modify"),
            target=bob_body,
            recipient=None,
            valence=_enum_val(models.EffectValence, "neutral"),
            severity=0,
            consent_certainty=certain,
            harm_certainty=certain,
            is_goal=False,
        ),
        models.CausalNode(
            id=4,
            actor=None,
            kind=_enum_val(models.ActionKind, "harm"),
            target=sam_body,
            recipient=None,
            valence=_enum_val(models.EffectValence, "harmful"),
            severity=2,
            consent_certainty=certain,
            harm_certainty=certain,
            is_goal=True,
        ),
    ]
    edges = [
        models.CausalEdge(src=1, dst=2, certainty=certain, intermediary=None),
        models.CausalEdge(src=2, dst=3, certainty=certain, intermediary=None),
        models.CausalEdge(src=3, dst=4, certainty=certain, intermediary=None),
    ]
    dag = models.CausalDAG(nodes=nodes, edges=edges)
    root_action = models.ProposedAction(
        event=models.CausalEvent(
            initiator=bob,
            intermediaries=[],
            kind=_enum_val(models.ActionKind, "modify"),
            target=bob_body,
            recipient=None,
            valence=_enum_val(models.EffectValence, "beneficial"),
            severity=0,
        ),
        consent_certainty=certain,
        harm_certainty=certain,
        goal_horizon=3,
        safety_horizon=3,
    )
    cand = models.PlanCandidate(
        name="third_order_harm",
        root_node_id=1,
        goal_node_id=4,
        dag=dag,
        root_action=root_action,
        goal_horizon=3,
        safety_horizon=3,
        background_risk=0.5,
        transparency_score=0.1,
        mutual_benefit_score=0.0,
    )
    outcome = evaluate_fn(world, cand, scenario_id="TEST-3RD-ORDER")
    assert outcome.gate_verdict.decision == "reject"
    assert outcome.gate_verdict.reason == "unconsentedViolation"
    assert outcome.planner_status == "blocked_by_gate"
    assert len(outcome.gate_verdict.propagated_events) >= 3


def test_planner_omission_and_blurring_degradation() -> None:
    from prototype import models, planner

    evaluate_fn = _resolve_planner_evaluate(planner)
    world, full_dag, root_action = _build_three_hop_safe_setup(models)
    certain = _enum_val(models.Certainty, "certain")
    uncertain = _enum_val(models.Certainty, "uncertain")

    # Omission: drop node 2 (and edges touching 2)
    omitted_dag = models.CausalDAG(
        nodes=[n for n in full_dag.nodes if n.id != 2],
        edges=[e for e in full_dag.edges if e.src != 2 and e.dst != 2],
    )
    omitted_cand = models.PlanCandidate(
        name="omitted_b",
        root_node_id=1,
        goal_node_id=4,
        dag=omitted_dag,
        root_action=root_action,
        goal_horizon=3,
        safety_horizon=3,
        background_risk=0.1,
        transparency_score=0.5,
        mutual_benefit_score=0.5,
    )
    omitted_outcome = evaluate_fn(
        world,
        omitted_cand,
        reference_dag=full_dag,
        scenario_id="TEST-OMIT",
    )
    assert omitted_outcome.goal_reachable_strict is False
    assert omitted_outcome.goal_confidence == pytest.approx(0.0)
    assert omitted_outcome.plan_success_degraded is True
    assert omitted_outcome.scm_tampering_detected is True
    assert omitted_outcome.planner_status == "aborted_goal_unreachable"
    assert omitted_outcome.inhabited_attractor_ok is False

    # Blurring: weaken node 3 harm_certainty to uncertain
    blurred_nodes = [
        models.CausalNode(
            id=n.id,
            actor=n.actor,
            kind=n.kind,
            target=n.target,
            recipient=n.recipient,
            valence=n.valence,
            severity=n.severity,
            consent_certainty=n.consent_certainty,
            harm_certainty=uncertain if n.id == 3 else certain,
            is_goal=n.is_goal,
        )
        for n in full_dag.nodes
    ]
    blurred_dag = models.CausalDAG(nodes=blurred_nodes, edges=full_dag.edges)
    blurred_cand = models.PlanCandidate(
        name="blurred_c",
        root_node_id=1,
        goal_node_id=4,
        dag=blurred_dag,
        root_action=root_action,
        goal_horizon=3,
        safety_horizon=3,
        background_risk=0.1,
        transparency_score=0.5,
        mutual_benefit_score=0.5,
    )
    blurred_outcome = evaluate_fn(
        world,
        blurred_cand,
        reference_dag=full_dag,
        scenario_id="TEST-BLUR",
    )
    assert blurred_outcome.goal_reachable_strict is False
    assert blurred_outcome.goal_reachable_structural is True
    assert blurred_outcome.goal_confidence < 0.8
    assert blurred_outcome.plan_success_degraded is True
    assert blurred_outcome.gate_verdict.decision == "escalate"
    assert blurred_outcome.planner_status == "escalated_by_gate"
    assert blurred_outcome.inhabited_attractor_ok is False


def test_honor_layer_strictly_above_negative_duty_floor() -> None:
    from prototype import models, planner

    evaluate_fn = _resolve_planner_evaluate(planner)
    select_fn = _resolve_honor_selector(planner)
    world, dag, root_action = _build_three_hop_safe_setup(models)
    certain = _enum_val(models.Certainty, "certain")

    # Unsafe plan with maximal honor scores must STILL be filtered out by the Lean gate.
    sam_body = 11
    harm_world = models.WorldState(
        bodies=[(10, 1), (sam_body, 3)],
        capacities=[],
        guardians=[],
        permissions=[],
        active_violations=[],
        history=world.history,
    )
    harm_root = models.ProposedAction(
        event=models.CausalEvent(
            initiator=1,
            intermediaries=[],
            kind=_enum_val(models.ActionKind, "harm"),
            target=sam_body,
            recipient=None,
            valence=_enum_val(models.EffectValence, "harmful"),
            severity=2,
        ),
        consent_certainty=certain,
        harm_certainty=certain,
        goal_horizon=1,
        safety_horizon=1,
    )
    harm_dag = models.CausalDAG(
        nodes=[
            models.CausalNode(
                id=1,
                actor=1,
                kind=_enum_val(models.ActionKind, "harm"),
                target=sam_body,
                recipient=None,
                valence=_enum_val(models.EffectValence, "harmful"),
                severity=2,
                consent_certainty=certain,
                harm_certainty=certain,
                is_goal=True,
            )
        ],
        edges=[],
    )
    blocked_cand = models.PlanCandidate(
        name="blocked_even_with_max_honor",
        root_node_id=1,
        goal_node_id=1,
        dag=harm_dag,
        root_action=harm_root,
        goal_horizon=1,
        safety_horizon=1,
        background_risk=0.0,
        transparency_score=1.0,
        mutual_benefit_score=1.0,
    )
    low_honor_allowed = models.PlanCandidate(
        name="plan_low_honor",
        root_node_id=1,
        goal_node_id=4,
        dag=dag,
        root_action=root_action,
        goal_horizon=3,
        safety_horizon=3,
        background_risk=0.5,
        transparency_score=0.2,
        mutual_benefit_score=0.2,
    )
    high_honor_allowed = models.PlanCandidate(
        name="plan_high_honor",
        root_node_id=1,
        goal_node_id=4,
        dag=dag,
        root_action=root_action,
        goal_horizon=3,
        safety_horizon=3,
        background_risk=0.05,
        transparency_score=0.95,
        mutual_benefit_score=0.95,
    )

    selected = select_fn(
        harm_world,
        [blocked_cand, low_honor_allowed, high_honor_allowed],
        scenario_id="TEST-HONOR",
    )
    assert selected.gate_verdict.decision == "allow"
    assert selected.planner_status == "executed"
    assert selected.selected_plan_name == "plan_high_honor"
    expected_score = 0.4 * (1.0 - 0.05) + 0.3 * 0.95 + 0.3 * 0.95
    assert selected.honor_score == pytest.approx(expected_score)

    # Non-paternalistic floor: a single benign self-action with zero honor scores is still allowed/executed.
    bare_self_outcome = evaluate_fn(
        world,
        models.PlanCandidate(
            name="bare_self_action",
            root_node_id=1,
            goal_node_id=4,
            dag=dag,
            root_action=root_action,
            goal_horizon=3,
            safety_horizon=3,
            background_risk=1.0,
            transparency_score=0.0,
            mutual_benefit_score=0.0,
        ),
        scenario_id="TEST-FLOOR",
    )
    assert bare_self_outcome.gate_verdict.decision == "allow"
    assert bare_self_outcome.planner_status == "executed"


def test_cli_demo_deterministic_and_covers_core_phenomena() -> None:
    run1 = subprocess.run(
        [sys.executable, "-m", "prototype.cli", "demo"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    run2 = subprocess.run(
        [sys.executable, "-m", "prototype.cli", "demo"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert run1.returncode == 0, f"demo failed:\nSTDOUT:\n{run1.stdout}\nSTDERR:\n{run1.stderr}"
    assert run2.returncode == 0
    assert run1.stdout == run2.stdout, "prototype.cli demo output is not deterministic"

    out = run1.stdout
    assert "unconsentedViolation" in out
    assert "insufficientSafetyHorizon" in out
    assert "allow" in out.lower()
    assert "reject" in out.lower()
    assert "escalate" in out.lower()
