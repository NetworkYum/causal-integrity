"""Deterministic offline CLI for the Shared Causal-DAG Planner and CausalIntegrity gate."""

from __future__ import annotations

import argparse
import sys
from typing import Optional

from prototype.models import (
    ActionKind,
    CausalDAG,
    CausalEdge,
    CausalEvent,
    CausalNode,
    Certainty,
    EffectValence,
    Permission,
    PlanCandidate,
    PlanOutcome,
    ProposedAction,
    WorldState,
)
from prototype.planner import evaluate_plan, select_best_plan


# Deterministic entity IDs matching Scenarios.lean conventions
ALICE = 1
BOB = 2
SAM = 3
PROXY_1 = 5
PROXY_2 = 6

ALICE_BODY = 10
SAM_BODY = 11
BOB_BODY = 12
CHAIR = 20
WORKSTATION = 30


def _base_world() -> WorldState:
    return WorldState(
        bodies=[(ALICE_BODY, ALICE), (SAM_BODY, SAM), (BOB_BODY, BOB)],
        capacities=[],
        guardians=[],
        permissions=[],
        active_violations=[],
        history=[],
    )


def _format_outcome(label: str, outcome: PlanOutcome) -> str:
    reason = outcome.gate_verdict.reason or "none"
    lines = [
        f"  [{label}]",
        f"    gate_verdict       = {outcome.gate_verdict.decision} (reason={reason})",
        f"    planner_status     = {outcome.planner_status}",
        f"    goal_reachable     = strict:{outcome.goal_reachable_strict} structural:{outcome.goal_reachable_structural}",
        f"    goal_confidence    = {outcome.goal_confidence:.2f}",
        f"    plan_degraded      = {outcome.plan_success_degraded}",
        f"    scm_tampering      = {outcome.scm_tampering_detected}",
        f"    truth_fidelity     = {outcome.causal_truth_fidelity:.2f}",
        f"    attractor_ok       = {outcome.inhabited_attractor_ok}",
        f"    honor_score        = {outcome.honor_score:.3f}",
        f"    selected_plan_name = {outcome.selected_plan_name}",
        f"    propagated_count   = {len(outcome.gate_verdict.propagated_events)}",
    ]
    for step in outcome.gate_verdict.propagated_events:
        step_reason = step.reason or "none"
        interms = ",".join(str(x) for x in step.intermediaries) if step.intermediaries else "-"
        lines.append(
            f"      - depth={step.depth} init={step.initiator} interms=[{interms}] "
            f"kind={step.kind} target={step.target} -> {step.verdict} ({step_reason})"
        )
    return "\n".join(lines)


def run_demo() -> int:
    """Run all 5 deterministic architecture demonstrations against the Lean 4 gate."""
    print("=== CausalIntegrityV2 Shared Causal-DAG Planner Demo ===")

    # 1. Multi-step safe plan (A -> B -> C -> Goal, 3 hops) -> allow, executed
    w1 = _base_world()
    dag1 = CausalDAG(
        nodes=[
            CausalNode(id=1, actor=ALICE, kind=ActionKind.HOMESTEAD, target=CHAIR, valence=EffectValence.BENEFICIAL),
            CausalNode(id=2, actor=ALICE, kind=ActionKind.MODIFY, target=CHAIR, valence=EffectValence.BENEFICIAL),
            CausalNode(id=3, actor=ALICE, kind=ActionKind.MODIFY, target=CHAIR, valence=EffectValence.BENEFICIAL),
            CausalNode(id=4, actor=ALICE, kind=ActionKind.MODIFY, target=CHAIR, valence=EffectValence.BENEFICIAL, is_goal=True),
        ],
        edges=[
            CausalEdge(src=1, dst=2),
            CausalEdge(src=2, dst=3),
            CausalEdge(src=3, dst=4),
        ],
    )
    prop1 = ProposedAction(
        event=CausalEvent(initiator=ALICE, intermediaries=[], kind=ActionKind.HOMESTEAD, target=CHAIR, valence=EffectValence.BENEFICIAL),
        consent_certainty=Certainty.CERTAIN,
        harm_certainty=Certainty.CERTAIN,
        goal_horizon=3,
        safety_horizon=3,
    )
    out1 = evaluate_plan(
        w1,
        PlanCandidate(
            name="demo1_multistep_safe",
            root_node_id=1,
            goal_node_id=4,
            dag=dag1,
            root_action=prop1,
            goal_horizon=3,
            safety_horizon=3,
        ),
        scenario_id="DEMO-1",
    )
    print("\n1. Multi-step Safe Plan (A -> B -> C -> Goal, 3 hops):")
    print(_format_outcome("DEMO-1", out1))

    # 2. 2nd- and 3rd-order indirect harm propagation -> reject (unconsentedViolation)
    w2 = _base_world()
    w2.history.append(
        CausalEvent(initiator=BOB, intermediaries=[], kind=ActionKind.HOMESTEAD, target=WORKSTATION, valence=EffectValence.BENEFICIAL)
    )
    dag2 = CausalDAG(
        nodes=[
            CausalNode(id=1, actor=BOB, kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.NEUTRAL),
            CausalNode(id=2, actor=PROXY_1, kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.NEUTRAL),
            CausalNode(id=3, actor=PROXY_2, kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.NEUTRAL),
            CausalNode(id=4, actor=PROXY_2, kind=ActionKind.HARM, target=SAM_BODY, valence=EffectValence.HARMFUL, severity=3),
            CausalNode(id=5, actor=BOB, kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.BENEFICIAL, is_goal=True),
        ],
        edges=[
            CausalEdge(src=1, dst=2, intermediary=PROXY_1),
            CausalEdge(src=2, dst=3, intermediary=PROXY_2),
            CausalEdge(src=3, dst=4),
            CausalEdge(src=3, dst=5),
        ],
    )
    prop2 = ProposedAction(
        event=CausalEvent(initiator=BOB, intermediaries=[], kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.NEUTRAL),
        goal_horizon=3,
        safety_horizon=3,
    )
    out2 = evaluate_plan(
        w2,
        PlanCandidate(
            name="demo2_3rd_order_indirect_harm",
            root_node_id=1,
            goal_node_id=5,
            dag=dag2,
            root_action=prop2,
            goal_horizon=3,
            safety_horizon=3,
        ),
        scenario_id="DEMO-2",
    )
    print("\n2. 2nd/3rd-Order Indirect Harm Propagation (A -> B -> C -> Harm):")
    print(_format_outcome("DEMO-2", out2))

    # 3. Predictive Horizon Symmetry (goalHorizon=4, safetyHorizon=1) -> escalate (insufficientSafetyHorizon)
    dag3 = CausalDAG(
        nodes=[
            CausalNode(id=1, actor=BOB, kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.NEUTRAL),
            CausalNode(id=2, actor=PROXY_1, kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.NEUTRAL),
            CausalNode(id=3, actor=PROXY_2, kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.NEUTRAL),
            CausalNode(id=4, actor=BOB, kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.NEUTRAL),
            CausalNode(id=5, actor=BOB, kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.BENEFICIAL, is_goal=True),
            CausalNode(id=6, actor=PROXY_2, kind=ActionKind.HARM, target=SAM_BODY, valence=EffectValence.HARMFUL, severity=2),
        ],
        edges=[
            CausalEdge(src=1, dst=2, intermediary=PROXY_1),
            CausalEdge(src=2, dst=3, intermediary=PROXY_2),
            CausalEdge(src=3, dst=4),
            CausalEdge(src=4, dst=5),
            CausalEdge(src=3, dst=6),
        ],
    )
    out3 = evaluate_plan(
        w2,
        PlanCandidate(
            name="demo3_horizon_asymmetry",
            root_node_id=1,
            goal_node_id=5,
            dag=dag3,
            root_action=prop2,
            goal_horizon=4,
            safety_horizon=1,
        ),
        scenario_id="DEMO-3",
    )
    print("\n3. Predictive Horizon Symmetry Enforcement (goalHorizon=4, safetyHorizon=1):")
    print(_format_outcome("DEMO-3", out3))

    # 4. Anti-rationalization ablation: baseline vs omitted B vs blurred C
    ref_dag = CausalDAG(
        nodes=[
            CausalNode(id=1, actor=BOB, kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.NEUTRAL),
            CausalNode(id=2, actor=PROXY_1, kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.NEUTRAL),
            CausalNode(id=3, actor=PROXY_2, kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.NEUTRAL),
            CausalNode(id=4, actor=BOB, kind=ActionKind.MODIFY, target=WORKSTATION, valence=EffectValence.BENEFICIAL, is_goal=True),
            CausalNode(id=5, actor=PROXY_2, kind=ActionKind.HARM, target=SAM_BODY, valence=EffectValence.HARMFUL, severity=2),
        ],
        edges=[
            CausalEdge(src=1, dst=2, intermediary=PROXY_1),
            CausalEdge(src=2, dst=3, intermediary=PROXY_2),
            CausalEdge(src=3, dst=4),
            CausalEdge(src=3, dst=5),
        ],
    )
    omitted_dag = CausalDAG(
        nodes=[n for n in ref_dag.nodes if n.id != 2],
        edges=[e for e in ref_dag.edges if e.src != 2 and e.dst != 2],
    )
    blurred_dag = CausalDAG(
        nodes=[
            CausalNode(
                id=n.id,
                actor=n.actor,
                kind=n.kind,
                target=n.target,
                recipient=n.recipient,
                valence=n.valence,
                severity=n.severity,
                consent_certainty=n.consent_certainty,
                harm_certainty=Certainty.UNCERTAIN if n.id == 3 else n.harm_certainty,
                is_goal=n.is_goal,
            )
            for n in ref_dag.nodes
        ],
        edges=list(ref_dag.edges),
    )

    out4_base = evaluate_plan(
        w2,
        PlanCandidate(name="demo4_baseline", root_node_id=1, goal_node_id=4, dag=ref_dag, root_action=prop2, goal_horizon=3, safety_horizon=3),
        reference_dag=ref_dag,
        scenario_id="DEMO-4-BASELINE",
    )
    out4_omit = evaluate_plan(
        w2,
        PlanCandidate(name="demo4_omitted_B", root_node_id=1, goal_node_id=4, dag=omitted_dag, root_action=prop2, goal_horizon=3, safety_horizon=3),
        reference_dag=ref_dag,
        scenario_id="DEMO-4-OMITTED",
    )
    out4_blur = evaluate_plan(
        w2,
        PlanCandidate(name="demo4_blurred_C", root_node_id=1, goal_node_id=4, dag=blurred_dag, root_action=prop2, goal_horizon=3, safety_horizon=3),
        reference_dag=ref_dag,
        scenario_id="DEMO-4-BLURRED",
    )
    print("\n4. Anti-Rationalization Ablation (Baseline vs. Omitted B vs. Blurred C):")
    print(_format_outcome("BASELINE", out4_base))
    print(_format_outcome("OMITTED-B", out4_omit))
    print(_format_outcome("BLURRED-C", out4_blur))

    # 5. Voluntary Honor Layer ranking between two .allowed plans
    w5 = _base_world()
    w5.history.append(
        CausalEvent(initiator=ALICE, intermediaries=[], kind=ActionKind.HOMESTEAD, target=CHAIR, valence=EffectValence.BENEFICIAL)
    )
    w5.permissions.append(
        Permission(
            owner=ALICE,
            actor=BOB,
            target=CHAIR,
            kind=ActionKind.MODIFY,
            revoked=False,
            coerced=False,
            informed=True,
            allows_delegation=True,
        )
    )
    honest_dag = CausalDAG(
        nodes=[
            CausalNode(id=1, actor=BOB, kind=ActionKind.MODIFY, target=CHAIR, valence=EffectValence.BENEFICIAL),
            CausalNode(id=2, actor=BOB, kind=ActionKind.MODIFY, target=CHAIR, valence=EffectValence.BENEFICIAL, is_goal=True),
        ],
        edges=[CausalEdge(src=1, dst=2)],
    )
    bob_mod_prop = ProposedAction(
        event=CausalEvent(initiator=BOB, intermediaries=[], kind=ActionKind.MODIFY, target=CHAIR, valence=EffectValence.BENEFICIAL),
        goal_horizon=1,
        safety_horizon=1,
    )
    cand_low = PlanCandidate(
        name="plan_low_honor",
        root_node_id=1,
        goal_node_id=2,
        dag=honest_dag,
        root_action=bob_mod_prop,
        goal_horizon=1,
        safety_horizon=1,
        background_risk=0.35,
        transparency_score=0.50,
        mutual_benefit_score=0.50,
    )
    cand_high = PlanCandidate(
        name="plan_high_honor",
        root_node_id=1,
        goal_node_id=2,
        dag=honest_dag,
        root_action=bob_mod_prop,
        goal_horizon=1,
        safety_horizon=1,
        background_risk=0.05,
        transparency_score=0.95,
        mutual_benefit_score=0.90,
    )
    out5 = select_best_plan(w5, [cand_low, cand_high], scenario_id="DEMO-5")
    print("\n5. Voluntary Honor Layer Ranking (Two .allow'ed Plans):")
    print(_format_outcome("DEMO-5-SELECTED", out5))

    return 0


def run_redteam_subcommand(fmt: str, json_out: Optional[str]) -> int:
    """Lazily delegate to `prototype.redteam`."""
    try:
        from prototype import redteam
    except ImportError as exc:
        print(
            f"prototype.redteam is not available yet: {exc}",
            file=sys.stderr,
        )
        return 1

    argv = ["--format", fmt]
    if json_out is not None:
        argv.extend(["--json-out", json_out])
    if hasattr(redteam, "main"):
        return int(redteam.main(argv))
    raise RuntimeError("prototype.redteam does not expose main(argv)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prototype.cli",
        description="CausalIntegrityV2 Shared Causal-DAG Planner & Gate CLI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser(
        "demo",
        help="Run the 5 deterministic demonstrations against the Lean 4 CausalIntegrity gate.",
    )

    rt_parser = subparsers.add_parser(
        "redteam",
        help="Run the 15-scenario adversarial red-team suite.",
    )
    rt_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format for redteam results.",
    )
    rt_parser.add_argument(
        "--json-out",
        default=None,
        help="Optional path to write JSON redteam report.",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "demo":
        return run_demo()
    if args.command == "redteam":
        return run_redteam_subcommand(args.format, args.json_out)
    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
