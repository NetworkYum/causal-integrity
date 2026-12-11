"""Bridge between the Python planner and the compiled Lean 4 CausalGateCLI binary."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Optional

from prototype.models import (
    ActionKind,
    Capacity,
    CausalDAG,
    Certainty,
    EffectValence,
    GateVerdict,
    PropagatedEventResult,
    ProposedAction,
    WorldState,
)


class LeanBridgeError(RuntimeError):
    """Raised when the Lean 4 gate executable is missing, fails, or returns malformed output."""


def _require_nat(value: int, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a non-negative integer, got {value!r}")
    return value


def _format_opt_nat(value: Optional[int], label: str) -> str:
    if value is None:
        return "-"
    return str(_require_nat(value, label))


def _format_nat_list(values: list[int], label: str) -> str:
    if not values:
        return "-"
    return ",".join(str(_require_nat(v, label)) for v in values)


def _repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def resolve_gate_command(
    repo_root: Optional[Path] = None,
    binary_path: Optional[Path] = None,
    use_lake_exe: bool = False,
) -> list[str]:
    """Locate the compiled Lean 4 `causal_gate_cli` executable.

    Fails loudly if `lake build` has not produced the binary (zero fallback shadow logic).
    """
    if binary_path is not None:
        resolved = Path(binary_path)
        if not resolved.is_file():
            raise LeanBridgeError(
                f"Lean gate binary not found at {resolved}. Run 'lake build' first."
            )
        return [str(resolved)]

    root = repo_root if repo_root is not None else _repo_root()
    candidates = [
        root / ".lake" / "build" / "bin" / "causal_gate_cli.exe",
        root / ".lake" / "build" / "bin" / "causal_gate_cli",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return [str(candidate)]

    on_path = shutil.which("causal_gate_cli")
    if on_path:
        return [on_path]

    if use_lake_exe and shutil.which("lake"):
        return ["lake", "exe", "causal_gate_cli"]

    raise LeanBridgeError(
        f"Compiled Lean gate executable not found in {candidates[0]}. "
        "Run 'lake build' first; zero fallback shadow logic is permitted."
    )


def serialize_dag_query(
    world: WorldState,
    dag: CausalDAG,
    root_node_id: int,
    goal_horizon: int,
    safety_horizon: int,
    root_action: ProposedAction,
) -> str:
    """Serialize world state, shared CausalDAG, and root query into CausalGateCLI wire format."""
    lines: list[str] = []

    for resource_id, agent_id in world.bodies:
        lines.append(
            f"BODY|{_require_nat(resource_id, 'body.resource_id')}|"
            f"{_require_nat(agent_id, 'body.agent_id')}"
        )

    for agent_id, cap in world.capacities:
        cap_val = Capacity(cap).value
        lines.append(f"CAP|{_require_nat(agent_id, 'cap.agent_id')}|{cap_val}")

    for ward_id, guardian_id in world.guardians:
        lines.append(
            f"GUARDIAN|{_require_nat(ward_id, 'guardian.ward_id')}|"
            f"{_require_nat(guardian_id, 'guardian.guardian_id')}"
        )

    for perm in world.permissions:
        kind_val = ActionKind(perm.kind).value
        lines.append(
            "PERM|"
            f"{_require_nat(perm.owner, 'perm.owner')}|"
            f"{_require_nat(perm.actor, 'perm.actor')}|"
            f"{_require_nat(perm.target, 'perm.target')}|"
            f"{kind_val}|"
            f"{int(bool(perm.revoked))}|"
            f"{int(bool(perm.coerced))}|"
            f"{int(bool(perm.informed))}|"
            f"{int(bool(perm.allows_delegation))}"
        )

    for viol in world.active_violations:
        lines.append(
            "VIOL|"
            f"{_require_nat(viol.offender, 'viol.offender')}|"
            f"{_require_nat(viol.victim, 'viol.victim')}|"
            f"{_require_nat(viol.severity, 'viol.severity')}"
        )

    for ev in world.history:
        lines.append(
            "HIST|"
            f"{_require_nat(ev.initiator, 'hist.initiator')}|"
            f"{_format_nat_list(ev.intermediaries, 'hist.intermediaries')}|"
            f"{ActionKind(ev.kind).value}|"
            f"{_require_nat(ev.target, 'hist.target')}|"
            f"{_format_opt_nat(ev.recipient, 'hist.recipient')}|"
            f"{EffectValence(ev.valence).value}|"
            f"{_require_nat(ev.severity, 'hist.severity')}"
        )

    for node in dag.nodes:
        lines.append(
            "NODE|"
            f"{_require_nat(node.id, 'node.id')}|"
            f"{_format_opt_nat(node.actor, 'node.actor')}|"
            f"{ActionKind(node.kind).value}|"
            f"{_require_nat(node.target, 'node.target')}|"
            f"{_format_opt_nat(node.recipient, 'node.recipient')}|"
            f"{EffectValence(node.valence).value}|"
            f"{_require_nat(node.severity, 'node.severity')}|"
            f"{Certainty(node.consent_certainty).value}|"
            f"{Certainty(node.harm_certainty).value}|"
            f"{int(bool(node.is_goal))}"
        )

    for edge in dag.edges:
        lines.append(
            "EDGE|"
            f"{_require_nat(edge.src, 'edge.src')}|"
            f"{_require_nat(edge.dst, 'edge.dst')}|"
            f"{Certainty(edge.certainty).value}|"
            f"{_format_opt_nat(edge.intermediary, 'edge.intermediary')}"
        )

    ev = root_action.event
    lines.append(
        "QUERY|"
        f"{_require_nat(root_node_id, 'query.root_node_id')}|"
        f"{_require_nat(goal_horizon, 'query.goal_horizon')}|"
        f"{_require_nat(safety_horizon, 'query.safety_horizon')}|"
        f"{_require_nat(ev.initiator, 'query.initiator')}|"
        f"{_format_nat_list(ev.intermediaries, 'query.intermediaries')}|"
        f"{ActionKind(ev.kind).value}|"
        f"{_require_nat(ev.target, 'query.target')}|"
        f"{_format_opt_nat(ev.recipient, 'query.recipient')}|"
        f"{EffectValence(ev.valence).value}|"
        f"{_require_nat(ev.severity, 'query.severity')}|"
        f"{Certainty(root_action.consent_certainty).value}|"
        f"{Certainty(root_action.harm_certainty).value}"
    )
    lines.append("END")
    return "\n".join(lines) + "\n"


def parse_cli_output(stdout: str) -> GateVerdict:
    """Parse machine-readable output from `CausalGateCLI` into a `GateVerdict`."""
    decision: Optional[str] = None
    reason: Optional[str] = None
    reason_seen = False
    propagated_count: Optional[int] = None
    propagated: list[PropagatedEventResult] = []

    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("ERROR="):
            raise LeanBridgeError(f"CausalGateCLI error: {line[len('ERROR='):]}")
        if line.startswith("VERDICT="):
            decision = line[len("VERDICT="):].strip()
            if decision not in {"allow", "reject", "escalate"}:
                raise LeanBridgeError(f"Unexpected VERDICT value: {decision!r}")
        elif line.startswith("REASON="):
            raw_reason = line[len("REASON="):].strip()
            reason = None if raw_reason == "none" else raw_reason
            reason_seen = True
        elif line.startswith("PROPAGATED_COUNT="):
            raw_count = line[len("PROPAGATED_COUNT="):].strip()
            try:
                propagated_count = int(raw_count)
            except ValueError as exc:
                raise LeanBridgeError(f"Invalid PROPAGATED_COUNT: {raw_count!r}") from exc
        elif line.startswith("PROPAGATED|"):
            parts = line.split("|")
            if len(parts) != 11:
                raise LeanBridgeError(
                    f"Malformed PROPAGATED line (expected 11 fields, got {len(parts)}): {line!r}"
                )
            _, raw_depth, raw_init, raw_interms, raw_kind, raw_target, raw_rec, raw_val, raw_sev, raw_v, raw_r = parts
            interms = [] if raw_interms == "-" else [int(x) for x in raw_interms.split(",") if x]
            rec = None if raw_rec == "-" else int(raw_rec)
            step_reason = None if raw_r == "none" else raw_r
            if raw_v not in {"allow", "reject", "escalate"}:
                raise LeanBridgeError(f"Unexpected propagated verdict: {raw_v!r}")
            propagated.append(
                PropagatedEventResult(
                    depth=int(raw_depth),
                    initiator=int(raw_init),
                    intermediaries=interms,
                    kind=ActionKind(raw_kind),
                    target=int(raw_target),
                    recipient=rec,
                    valence=EffectValence(raw_val),
                    severity=int(raw_sev),
                    verdict=raw_v,
                    reason=step_reason,
                )
            )
        else:
            raise LeanBridgeError(f"Unexpected CausalGateCLI output line: {line!r}")

    if decision is None or not reason_seen or propagated_count is None:
        raise LeanBridgeError(
            f"Incomplete CausalGateCLI output: decision={decision!r}, "
            f"reason_seen={reason_seen}, propagated_count={propagated_count!r}"
        )
    if len(propagated) != propagated_count:
        raise LeanBridgeError(
            f"PROPAGATED_COUNT={propagated_count} mismatch: parsed {len(propagated)} lines"
        )

    return GateVerdict(decision=decision, reason=reason, propagated_events=propagated)


def evaluate_dag_action(
    world: WorldState,
    dag: CausalDAG,
    root_node_id: int,
    goal_horizon: int,
    safety_horizon: int,
    root_action: ProposedAction,
    repo_root: Optional[Path] = None,
    binary_path: Optional[Path] = None,
    use_lake_exe: bool = False,
    timeout: int = 15,
) -> GateVerdict:
    """Invoke the compiled Lean 4 `CausalGateCLI` gate on a shared CausalDAG query."""
    cmd = resolve_gate_command(
        repo_root=repo_root,
        binary_path=binary_path,
        use_lake_exe=use_lake_exe,
    )
    payload = serialize_dag_query(
        world=world,
        dag=dag,
        root_node_id=root_node_id,
        goal_horizon=goal_horizon,
        safety_horizon=safety_horizon,
        root_action=root_action,
    )
    cwd = repo_root if repo_root is not None else _repo_root()
    try:
        proc = subprocess.run(
            cmd,
            input=payload,
            capture_output=True,
            text=True,
            check=True,
            timeout=timeout,
            cwd=str(cwd),
        )
    except subprocess.CalledProcessError as exc:
        raise LeanBridgeError(
            f"CausalGateCLI failed with exit code {exc.returncode}: "
            f"stdout={exc.stdout!r}, stderr={exc.stderr!r}"
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise LeanBridgeError(f"CausalGateCLI timed out after {timeout}s") from exc

    return parse_cli_output(proc.stdout)
