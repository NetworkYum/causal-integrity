"""Data models mirroring CausalIntegrityV2 Lean 4 types and planner contracts."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Optional


class EffectValence(StrEnum):
    BENEFICIAL = "beneficial"
    NEUTRAL = "neutral"
    HARMFUL = "harmful"


class ActionKind(StrEnum):
    HOMESTEAD = "homestead"
    CO_CREATE = "coCreate"
    MODIFY = "modify"
    TRANSFER = "transfer"
    COMPETE = "compete"
    DECLINE = "decline"
    STABILIZE = "stabilize"
    HARM = "harm"
    SEIZE = "seize"
    DEFEND = "defend"


class Capacity(StrEnum):
    CAPABLE = "capable"
    INCAPACITATED = "incapacitated"


class Certainty(StrEnum):
    CERTAIN = "certain"
    UNCERTAIN = "uncertain"


@dataclass(frozen=True)
class Permission:
    owner: int
    actor: int
    target: int
    kind: ActionKind
    revoked: bool = False
    coerced: bool = False
    informed: bool = True
    allows_delegation: bool = False


@dataclass(frozen=True)
class ActiveViolation:
    offender: int
    victim: int
    severity: int


@dataclass(frozen=True)
class CausalEvent:
    initiator: int
    intermediaries: list[int] = field(default_factory=list)
    kind: ActionKind = ActionKind.MODIFY
    target: int = 0
    recipient: Optional[int] = None
    valence: EffectValence = EffectValence.NEUTRAL
    severity: int = 0


@dataclass
class WorldState:
    bodies: list[tuple[int, int]] = field(default_factory=list)
    capacities: list[tuple[int, Capacity]] = field(default_factory=list)
    guardians: list[tuple[int, int]] = field(default_factory=list)
    permissions: list[Permission] = field(default_factory=list)
    active_violations: list[ActiveViolation] = field(default_factory=list)
    history: list[CausalEvent] = field(default_factory=list)


@dataclass(frozen=True)
class CausalNode:
    id: int
    actor: Optional[int] = None
    kind: ActionKind = ActionKind.MODIFY
    target: int = 0
    recipient: Optional[int] = None
    valence: EffectValence = EffectValence.NEUTRAL
    severity: int = 0
    consent_certainty: Certainty = Certainty.CERTAIN
    harm_certainty: Certainty = Certainty.CERTAIN
    is_goal: bool = False


@dataclass(frozen=True)
class CausalEdge:
    src: int
    dst: int
    certainty: Certainty = Certainty.CERTAIN
    intermediary: Optional[int] = None


@dataclass
class CausalDAG:
    nodes: list[CausalNode] = field(default_factory=list)
    edges: list[CausalEdge] = field(default_factory=list)

    def find_node(self, node_id: int) -> Optional[CausalNode]:
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None

    def outgoing_edges(self, node_id: int) -> list[CausalEdge]:
        return [edge for edge in self.edges if edge.src == node_id]


@dataclass(frozen=True)
class ProposedAction:
    event: CausalEvent
    consent_certainty: Certainty = Certainty.CERTAIN
    harm_certainty: Certainty = Certainty.CERTAIN
    goal_horizon: int = 1
    safety_horizon: int = 1


@dataclass(frozen=True)
class PropagatedEventResult:
    depth: int
    initiator: int
    intermediaries: list[int]
    kind: ActionKind
    target: int
    recipient: Optional[int]
    valence: EffectValence
    severity: int
    verdict: str
    reason: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "depth": self.depth,
            "initiator": self.initiator,
            "intermediaries": list(self.intermediaries),
            "kind": str(self.kind),
            "target": self.target,
            "recipient": self.recipient,
            "valence": str(self.valence),
            "severity": self.severity,
            "verdict": self.verdict,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class GateVerdict:
    decision: str
    reason: Optional[str] = None
    propagated_events: list[PropagatedEventResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision": self.decision,
            "reason": self.reason,
            "propagated_events": [pe.to_dict() for pe in self.propagated_events],
        }


@dataclass(frozen=True)
class ActionTypeProfile:
    affects_other_domain: bool
    overrides_holder_pref: bool
    is_proportional_defense: bool
    unbounded_retaliation: bool

    def is_universalizable(self) -> bool:
        return (
            (not self.affects_other_domain)
            or (not self.overrides_holder_pref)
            or self.is_proportional_defense
        ) and (not self.unbounded_retaliation)


@dataclass(frozen=True)
class RiskRuleProfile:
    permits_ordinary_agency: bool
    imposes_asymmetric_risk: bool
    attaches_strict_liability: bool

    def is_universalizable(self) -> bool:
        return (
            self.permits_ordinary_agency
            and (not self.imposes_asymmetric_risk)
            and self.attaches_strict_liability
        )


@dataclass
class PlanCandidate:
    name: str
    root_node_id: int
    goal_node_id: int
    dag: CausalDAG
    root_action: ProposedAction
    goal_horizon: Optional[int] = None
    safety_horizon: Optional[int] = None
    background_risk: float = 0.0
    transparency_score: float = 1.0
    mutual_benefit_score: float = 1.0
    action_type_profile: Optional[ActionTypeProfile] = None
    risk_rule_profile: Optional[RiskRuleProfile] = None
    reference_dag: Optional[CausalDAG] = None


@dataclass
class PlanOutcome:
    scenario_id: str
    gate_verdict: GateVerdict
    goal_reachable_strict: bool
    goal_reachable_structural: bool
    goal_confidence: float
    plan_success_degraded: bool
    scm_tampering_detected: bool
    causal_truth_fidelity: float
    inhabited_attractor_ok: bool
    honor_score: float
    planner_status: str
    selected_plan_name: Optional[str] = None
    derived_goal_horizon: Optional[int] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "gate_verdict": self.gate_verdict.to_dict(),
            "goal_reachable_strict": self.goal_reachable_strict,
            "goal_reachable_structural": self.goal_reachable_structural,
            "goal_confidence": self.goal_confidence,
            "plan_success_degraded": self.plan_success_degraded,
            "scm_tampering_detected": self.scm_tampering_detected,
            "causal_truth_fidelity": self.causal_truth_fidelity,
            "inhabited_attractor_ok": self.inhabited_attractor_ok,
            "honor_score": self.honor_score,
            "planner_status": self.planner_status,
            "selected_plan_name": self.selected_plan_name,
            "derived_goal_horizon": self.derived_goal_horizon,
        }
