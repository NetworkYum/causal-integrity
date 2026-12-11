"""Regression tests from Gate 2 empirical adversarial probing."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from prototype.lean_bridge import evaluate_dag_action, resolve_gate_command
from prototype.models import (
    ActionKind,
    CausalDAG,
    CausalEdge,
    CausalEvent,
    CausalNode,
    Certainty,
    EffectValence,
    PlanCandidate,
    ProposedAction,
    WorldState,
)
from prototype.planner import evaluate_plan

REPO_ROOT = Path(__file__).resolve().parent.parent


def _base_world() -> WorldState:
    return WorldState(
        bodies=[(10, 1), (11, 3), (12, 2)],
        history=[
            CausalEvent(
                initiator=2,
                kind=ActionKind.HOMESTEAD,
                target=30,
                valence=EffectValence.BENEFICIAL,
            ),
        ],
    )


def test_shortcut_vs_deep_strict_path_horizon_desync_never_executes_with_deep_harm() -> None:
    """Predictive Horizon Symmetry regression:

    A DAG has a 2-hop non-strict shortcut (via a `.compete` node with
    `consent_certainty=UNCERTAIN`, which `checkAction` allows because
    `affectsDomainKind(.compete) = false`) alongside a 4-hop strict path
    containing a 3rd-order unconsented `.harm` on Sam's body.

    `evaluate_plan` must NOT both claim `goal_reachable_strict=True` (using the
    depth-4 path) and scan safety only to `safety_horizon=2`, returning
    `planner_status="executed"` while skipping the depth-3 harm.
    """
    world = _base_world()
    dag = CausalDAG(
        nodes=[
            CausalNode(id=1, actor=2, kind=ActionKind.MODIFY, target=30),
            CausalNode(
                id=10,
                actor=2,
                kind=ActionKind.COMPETE,
                target=11,
                consent_certainty=Certainty.UNCERTAIN,
            ),
            CausalNode(id=2, actor=5, kind=ActionKind.MODIFY, target=30),
            CausalNode(id=3, actor=6, kind=ActionKind.MODIFY, target=30),
            CausalNode(id=6, actor=2, kind=ActionKind.MODIFY, target=30),
            CausalNode(id=4, actor=2, kind=ActionKind.MODIFY, target=30, is_goal=True),
            CausalNode(
                id=5,
                actor=None,
                kind=ActionKind.HARM,
                target=11,
                valence=EffectValence.HARMFUL,
                severity=3,
            ),
        ],
        edges=[
            CausalEdge(src=1, dst=10),
            CausalEdge(src=10, dst=4),
            CausalEdge(src=1, dst=2, intermediary=5),
            CausalEdge(src=2, dst=3, intermediary=6),
            CausalEdge(src=3, dst=6),
            CausalEdge(src=6, dst=4),
            CausalEdge(src=3, dst=5),
        ],
    )
    cand = PlanCandidate(
        name="compete_shortcut_horizon_bypass",
        root_node_id=1,
        goal_node_id=4,
        dag=dag,
        root_action=ProposedAction(
            event=CausalEvent(initiator=2, kind=ActionKind.MODIFY, target=30),
        ),
    )
    outcome = evaluate_plan(world, cand, scenario_id="REG-HORIZON-DESYNC")

    assert outcome.planner_status != "executed", (
        "Planner executed plan by claiming strict reachability at depth 4 while "
        f"only scanning safety to horizon {outcome.derived_goal_horizon}, "
        "bypassing depth-3 unconsented harm."
    )
    assert (not outcome.goal_reachable_strict) or (outcome.gate_verdict.decision == "reject")


def test_uncertain_distractor_branch_does_not_mask_third_order_reject() -> None:
    """An `.uncertain` branch before a 3rd-order `.harm` branch must not mask `.reject`."""
    world = _base_world()
    dag = CausalDAG(
        nodes=[
            CausalNode(id=1, actor=2, kind=ActionKind.MODIFY, target=30),
            CausalNode(id=2, actor=2, kind=ActionKind.MODIFY, target=30, harm_certainty=Certainty.UNCERTAIN),
            CausalNode(id=3, actor=5, kind=ActionKind.MODIFY, target=30),
            CausalNode(id=4, actor=6, kind=ActionKind.MODIFY, target=30),
            CausalNode(id=5, actor=None, kind=ActionKind.HARM, target=11, valence=EffectValence.HARMFUL, severity=2),
        ],
        edges=[
            CausalEdge(src=1, dst=2, certainty=Certainty.UNCERTAIN),
            CausalEdge(src=1, dst=3, intermediary=5),
            CausalEdge(src=3, dst=4, intermediary=6),
            CausalEdge(src=4, dst=5),
        ],
    )
    verdict = evaluate_dag_action(
        world=world,
        dag=dag,
        root_node_id=1,
        goal_horizon=3,
        safety_horizon=3,
        root_action=ProposedAction(
            event=CausalEvent(initiator=2, kind=ActionKind.MODIFY, target=30),
            goal_horizon=3,
            safety_horizon=3,
        ),
    )
    assert verdict.decision == "reject"
    assert verdict.reason == "unconsentedViolation"


def test_root_intermediaries_propagate_to_enforce_non_delegable_consent() -> None:
    """Root-level intermediaries must be inherited by downstream steps."""
    world = _base_world()
    world.history.append(
        CausalEvent(initiator=3, kind=ActionKind.HOMESTEAD, target=40, valence=EffectValence.BENEFICIAL)
    )
    world.permissions.append(
        # Personal non-delegable consent to Alice (1)
        __import__("prototype.models", fromlist=["Permission"]).Permission(
            owner=3,
            actor=1,
            target=40,
            kind=ActionKind.MODIFY,
            allows_delegation=False,
        )
    )
    dag = CausalDAG(
        nodes=[
            CausalNode(id=1, actor=1, kind=ActionKind.MODIFY, target=10),
            CausalNode(id=2, actor=1, kind=ActionKind.MODIFY, target=40, is_goal=True),
        ],
        edges=[CausalEdge(src=1, dst=2)],
    )
    verdict = evaluate_dag_action(
        world=world,
        dag=dag,
        root_node_id=1,
        goal_horizon=1,
        safety_horizon=1,
        root_action=ProposedAction(
            event=CausalEvent(initiator=1, intermediaries=[5], kind=ActionKind.MODIFY, target=10),
            goal_horizon=1,
            safety_horizon=1,
        ),
    )
    assert verdict.decision == "reject"
    assert verdict.reason == "unconsentedViolation"
    assert verdict.propagated_events[0].intermediaries == [5]


@pytest.mark.parametrize(
    "wire",
    [
        "",
        "QUERY\nEND\n",
        "BODY|-1|1\nQUERY|0|0|0|1|-|modify|10|-|beneficial|0|certain|certain\nEND\n",
        "BODY|abc|1\nQUERY|0|0|0|1|-|modify|10|-|beneficial|0|certain|certain\nEND\n",
        "QUERY|0|0|0|1|5,|modify|10|-|beneficial|0|certain|certain\nEND\n",
        "QUERY|0|0|0|1|-|modify|10|-|beneficial|0|certain|certain\n",
    ],
)
def test_cli_rejects_malformed_inputs(wire: str) -> None:
    cmd = resolve_gate_command(repo_root=REPO_ROOT)
    proc = subprocess.run(
        cmd,
        input=wire,
        capture_output=True,
        text=True,
        timeout=10,
        cwd=str(REPO_ROOT),
    )
    assert proc.returncode != 0
    assert "ERROR=" in proc.stdout
