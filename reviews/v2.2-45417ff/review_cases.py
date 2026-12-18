"""Reproduce the review of NetworkYum/causal-integrity, commit 45417ff.
Run from the repository root after lake build, using Python 3.12 or later:
    python -B reviews/v2.2-45417ff/review_cases.py
This reads the local prototype and invokes the actual compiled gate. No model edits.
"""

import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from prototype.models import (
    ActionKind as Kind, ActiveViolation, CausalDAG, CausalEdge, CausalEvent,
    CausalNode, EffectValence as Value, Permission, PlanCandidate, ProposedAction,
    RiskRuleProfile, WorldState,
)
from prototype.planner import evaluate_plan, select_best_plan

world = WorldState(
    bodies=[(10, 1), (11, 2)],
    history=[CausalEvent(initiator=1, kind=Kind.HOMESTEAD, target=30)],
)
root = ProposedAction(event=CausalEvent(initiator=1, kind=Kind.MODIFY, target=30))
start = CausalNode(0, actor=1, target=30)


def fork(goal_depth, side_depth, harmful):
    """Two disjoint branches after the root. All nodes and edges are certain."""
    nodes, edges = [start], []
    for end, offset in [(goal_depth, 10), (side_depth, 20)]:
        for depth in range(1, end + 1):
            harm = harmful and offset == 20 and depth == end
            nodes.append(CausalNode(
                offset + depth, actor=1, kind=Kind.HARM if harm else Kind.MODIFY,
                target=11 if harm else 30, valence=Value.HARMFUL if harm else Value.NEUTRAL,
                severity=2 if harm else 0, is_goal=(offset == 10 and depth == end),
            ))
            edges.append(CausalEdge(0 if depth == 1 else offset + depth - 1, offset + depth))
    dag = CausalDAG(nodes, edges)
    return PlanCandidate("fork", 0, 10 + goal_depth, dag, root, reference_dag=dag)


def grid():
    counts = Counter()
    print("Default gate decision. Rows = goal depth, columns = harm depth 1..5")
    for goal in range(1, 6):
        row = []
        for side in range(1, 6):
            plan = fork(goal, side, True)
            for mode, p in (
                ("default", plan),
                ("full depth", replace(plan, safety_horizon=max(goal, side))),
                ("benign default", fork(goal, side, False)),
                ("benign full depth", replace(fork(goal, side, False), safety_horizon=max(goal, side))),
            ):
                out = evaluate_plan(world, p)
                counts[mode, out.planner_status, out.inhabited_attractor_ok] += 1
                if mode == "default":
                    row.append(out.gate_verdict.decision)
        print(goal, *row)
    for key, n in sorted(counts.items()):
        print(f"{key[0]} | {key[1]} | attractor={key[2]} | n={n}")


def sequence(label, w, steps):
    nodes = [start] + [replace(n, id=i, is_goal=(i == len(steps)))
                       for i, n in enumerate(steps, 1)]
    dag = CausalDAG(nodes, [CausalEdge(i, i+1) for i in range(len(steps))])
    plan = PlanCandidate(label, 0, len(steps), dag, root, reference_dag=dag)
    out = evaluate_plan(w, plan)
    print(label, out.gate_verdict.decision, out.gate_verdict.reason,
          [event.verdict for event in out.gate_verdict.propagated_events])


def scope():
    spar = CausalNode(1, actor=1, kind=Kind.HARM, target=11,
                      valence=Value.HARMFUL, severity=2)
    consent = Permission(owner=2, actor=1, target=11, kind=Kind.HARM)
    permitted = replace(world, permissions=[consent])
    sequence("No token", world, [spar])
    sequence("Sparring", permitted, [spar])
    sequence("Same token, higher severity", permitted, [replace(spar, severity=20)])
    sequence("Repeated use of same token", permitted, [spar] * 5)
    defense = replace(spar, kind=Kind.DEFEND, valence=Value.NEUTRAL, severity=1)
    active = replace(world, active_violations=[ActiveViolation(2, 1, 1)])
    sequence("Severity 2 against 1", active, [replace(defense, severity=2)])
    sequence("Five steps at severity 1 against 1", active, [defense] * 5)


def selection():
    good = replace(fork(1, 1, False), name="ordinary", transparency_score=0.5)
    other = replace(good, name="asymmetric", transparency_score=1.0,
                    risk_rule_profile=RiskRuleProfile(True, True, False))
    out = select_best_plan(world, [good, other])
    print("Same actions, different risk declarations and honor scores.",
          "Selected", out.selected_plan_name, out.planner_status,
          "attractor =", out.inhabited_attractor_ok)


if __name__ == "__main__":
    grid()
    scope()
    selection()
