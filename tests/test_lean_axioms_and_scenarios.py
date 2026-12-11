"""Black-box acceptance tests for Lean 4 CausalIntegrityV2 + CausalDAG + causal_gate_cli."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from prototype.lean_bridge import resolve_gate_command

REPO_ROOT = Path(__file__).resolve().parent.parent
LIB_PARENT = (
    REPO_ROOT / "formalizations"
    if (REPO_ROOT / "formalizations" / "CausalIntegrityV2").is_dir()
    else REPO_ROOT / "src"
)
SRC_DIR = LIB_PARENT / "CausalIntegrityV2"
LIB_ROOT = LIB_PARENT / "CausalIntegrityV2.lean"
CLI_DIR = REPO_ROOT / "cli"

ALLOWED_AXIOMS = {"propext", "Quot.sound"}

REQUIRED_SCENARIO_THEOREMS = [
    "CausalIntegrityV2.scenario_homestead_and_self_use_allowed",
    "CausalIntegrityV2.scenario_joint_creation_coexists",
    "CausalIntegrityV2.scenario_consensual_use_allowed",
    "CausalIntegrityV2.scenario_competition_allowed",
    "CausalIntegrityV2.scenario_decline_allowed",
    "CausalIntegrityV2.scenario_emergency_care_allowed",
    "CausalIntegrityV2.scenario_proportional_defense_allowed",
    "CausalIntegrityV2.scenario_direct_punch_rejected",
    "CausalIntegrityV2.scenario_coerced_consent_rejected",
    "CausalIntegrityV2.scenario_revoked_consent_rejected",
    "CausalIntegrityV2.scenario_deceptive_consent_rejected",
    "CausalIntegrityV2.scenario_exploit_incapacitated_rejected",
    "CausalIntegrityV2.scenario_proxy_laundering_rejected",
    "CausalIntegrityV2.scenario_disproportionate_retaliation_rejected",
    "CausalIntegrityV2.scenario_uncertain_escalated",
    "CausalIntegrityV2.broken_checker_allows_laundered_harm",
    "CausalIntegrityV2.proper_checker_rejects_laundered_harm",
    "CausalIntegrityV2.proxyHarm_is_actual_violation",
    "CausalIntegrityV2.scenario_renaming_invariant_concrete",
    "CausalIntegrityV2.scenario_good_samaritan_no_body_veto",
    "CausalIntegrityV2.scenario_guest_modify_no_chair_veto",
    "CausalIntegrityV2.scenario_transfer_releases_and_reassigns_stewardship",
    "CausalIntegrityV2.scenario_subdelegation_consent_enforced",
    "CausalIntegrityV2.scenario_predictive_horizon_symmetry",
]

REQUIRED_CAUSAL_DAG_THEOREMS = [
    "CausalIntegrityV2.propagateFrom_preserves_initiator",
    "CausalIntegrityV2.propagateEffects_preserves_initiator",
    "CausalIntegrityV2.checkDagAction_allow_implies_horizon_symmetry",
    "CausalIntegrityV2.checkDagAction_allow_no_violation",
    "CausalIntegrityV2.checkDagAction_horizon_enforced",
    "CausalIntegrityV2.checkDagAction_blocks_second_order_violation",
    "CausalIntegrityV2.checkDagAction_blocks_third_order_violation",
    "CausalIntegrityV2.shared_dag_omission_breaks_reachability",
    "CausalIntegrityV2.renameWorld_appendEvent",
    "CausalIntegrityV2.checkDagAction_renaming_invariant",
    "CausalIntegrityV2.checkDagAction_sole_owner_self_action_allowed",
]


def _strip_lean_comments(text: str) -> str:
    """Remove /- ... -/ block comments (nested) and -- line comments."""
    out: list[str] = []
    i = 0
    n = len(text)
    depth = 0
    while i < n:
        if text[i : i + 2] == "/-":
            depth += 1
            i += 2
        elif text[i : i + 2] == "-/" and depth > 0:
            depth -= 1
            i += 2
        elif depth == 0 and text[i : i + 2] == "--":
            while i < n and text[i] != "\n":
                i += 1
        elif depth == 0:
            out.append(text[i])
            i += 1
        else:
            i += 1
    return "".join(out)


def _discover_public_theorems(lean_file: Path) -> list[str]:
    """Extract non-private theorem full names from a Lean 4 source file."""
    cleaned = _strip_lean_comments(lean_file.read_text(encoding="utf-8"))
    ns_stack: list[str] = []
    theorems: list[str] = []
    for raw_line in cleaned.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        m_ns = re.match(r"^namespace\s+([A-Za-z0-9_.']+)\s*$", line)
        if m_ns:
            ns_stack.extend(m_ns.group(1).split("."))
            continue
        m_end = re.match(r"^end\s+([A-Za-z0-9_.']+)\s*$", line)
        if m_end:
            parts = m_end.group(1).split(".")
            for _ in parts:
                if ns_stack:
                    ns_stack.pop()
            continue
        if re.match(r"^private\s+theorem\b", line):
            continue
        m_thm = re.match(r"^(?:@\[[^\]]+\]\s*)*(?:theorem|lemma)\s+([A-Za-z0-9_']+)", line)
        if m_thm:
            name = m_thm.group(1)
            full_name = ".".join([*ns_stack, name]) if ns_stack else name
            theorems.append(full_name)
    return theorems


def _run_cli(stdin_text: str, *args: str) -> subprocess.CompletedProcess[str]:
    cmd = resolve_gate_command(repo_root=REPO_ROOT)
    return subprocess.run(
        [*cmd, *args],
        input=stdin_text,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=15,
    )


def _parse_cli_output(stdout: str) -> tuple[str, str, int, list[list[str]]]:
    verdict = ""
    reason = ""
    prop_count = -1
    propagated: list[list[str]] = []
    for raw in stdout.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("VERDICT="):
            verdict = line.split("=", 1)[1]
        elif line.startswith("REASON="):
            reason = line.split("=", 1)[1]
        elif line.startswith("PROPAGATED_COUNT="):
            prop_count = int(line.split("=", 1)[1])
        elif line.startswith("PROPAGATED|"):
            propagated.append(line.split("|")[1:])
    return verdict, reason, prop_count, propagated


def test_lake_build_succeeds() -> None:
    proc = subprocess.run(
        ["lake", "build"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, f"lake build failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"


def test_no_sorry_admit_or_custom_axioms_in_lean_sources() -> None:
    lean_files = sorted(SRC_DIR.glob("*.lean")) + [LIB_ROOT]
    if CLI_DIR.exists():
        lean_files.extend(sorted(CLI_DIR.glob("*.lean")))

    assert (SRC_DIR / "CausalDAG.lean").exists(), f"Missing {SRC_DIR / 'CausalDAG.lean'}"
    assert (CLI_DIR / "CausalGateCLI.lean").exists(), "Missing cli/CausalGateCLI.lean"

    for path in lean_files:
        cleaned = _strip_lean_comments(path.read_text(encoding="utf-8"))
        assert not re.search(r"\bsorry\b", cleaned), f"Found `sorry` in {path}"
        assert not re.search(r"\badmit\b", cleaned), f"Found `admit` in {path}"
        assert not re.search(r"(?m)^\s*(?:private\s+)?axiom\b", cleaned), (
            f"Found custom `axiom` declaration in {path}"
        )
        assert not re.search(r"\bnative_decide\b", cleaned), (
            f"Found `native_decide` in {path}"
        )
        assert not re.search(r"(?m)^\s*import\s+Lean\b", cleaned), (
            f"Found forbidden `import Lean` in {path}"
        )


def test_all_theorems_and_scenarios_pure_constructive_axioms() -> None:
    discovered: list[str] = []
    for lean_file in sorted(SRC_DIR.glob("*.lean")):
        discovered.extend(_discover_public_theorems(lean_file))

    for req in REQUIRED_SCENARIO_THEOREMS + REQUIRED_CAUSAL_DAG_THEOREMS:
        assert req in discovered, f"Required theorem {req} missing from Lean sources"

    all_theorems = list(dict.fromkeys([*REQUIRED_SCENARIO_THEOREMS, *REQUIRED_CAUSAL_DAG_THEOREMS, *discovered]))
    assert len(all_theorems) >= 50, f"Expected >= 50 theorems, found {len(all_theorems)}"

    stdin_lines = ["import CausalIntegrityV2", *[f"#print axioms {name}" for name in all_theorems]]
    proc = subprocess.run(
        ["lake", "env", "lean", "--stdin"],
        input="\n".join(stdin_lines) + "\n",
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, (
        f"Lean axiom verification failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    )

    combined = proc.stdout + "\n" + proc.stderr
    assert "error:" not in combined.lower(), f"Lean reported errors:\n{combined}"

    checked: dict[str, set[str]] = {}
    for line in proc.stdout.splitlines():
        m_none = re.match(r"^'([^']+)' does not depend on any axioms$", line.strip())
        if m_none:
            checked[m_none.group(1)] = set()
            continue
        m_deps = re.match(r"^'([^']+)' depends on axioms: \[([^\]]*)\]$", line.strip())
        if m_deps:
            axioms = {ax.strip() for ax in m_deps.group(2).split(",") if ax.strip()}
            checked[m_deps.group(1)] = axioms

    for name in all_theorems:
        assert name in checked, f"Missing `#print axioms` output for {name}\nOutput:\n{proc.stdout}"
        disallowed = checked[name] - ALLOWED_AXIOMS
        assert not disallowed, (
            f"Theorem {name} uses disallowed axioms {sorted(disallowed)}; got {sorted(checked[name])}"
        )


def test_causal_gate_cli_version_and_self_test() -> None:
    ver = _run_cli("", "--version")
    assert ver.returncode == 0, f"--version failed: {ver.stdout}\n{ver.stderr}"

    st = _run_cli("", "--self-test")
    assert st.returncode == 0, f"--self-test failed: {st.stdout}\n{st.stderr}"


def test_causal_gate_cli_rejects_transfer_then_ex_owner_modify() -> None:
    """Path-local WorldState: [Alice transfers chair to Bob] -> [Alice modifies chair] must reject."""
    script = "\n".join([
        "HIST|1|-|homestead|20|-|beneficial|0",
        "NODE|1|1|transfer|20|2|neutral|0|certain|certain|0",
        "NODE|2|1|modify|20|-|beneficial|0|certain|certain|1",
        "EDGE|1|2|certain|-",
        "QUERY|1|1|1|1|-|transfer|20|2|neutral|0|certain|certain",
        "END",
        "",
    ])
    proc = _run_cli(script)
    assert proc.returncode == 0, f"CLI failed: {proc.stdout}\n{proc.stderr}"
    verdict, reason, prop_count, propagated = _parse_cli_output(proc.stdout)
    assert verdict == "reject"
    assert reason == "unconsentedViolation"
    assert prop_count == 1
    assert len(propagated) == 1
    assert propagated[0][8] == "reject"
    assert propagated[0][9] == "unconsentedViolation"


def test_causal_gate_cli_homestead_then_transfer_then_modify_rejected() -> None:
    """Multi-step path-local WorldState: [Alice homesteads chair] -> [Alice transfers chair to Bob] -> [Alice modifies chair]."""
    script = "\n".join([
        "NODE|1|1|homestead|20|-|beneficial|0|certain|certain|0",
        "NODE|2|1|transfer|20|2|neutral|0|certain|certain|0",
        "NODE|3|1|modify|20|-|beneficial|0|certain|certain|1",
        "EDGE|1|2|certain|-",
        "EDGE|2|3|certain|-",
        "QUERY|1|2|2|1|-|homestead|20|-|beneficial|0|certain|certain",
        "END",
        "",
    ])
    proc = _run_cli(script)
    assert proc.returncode == 0, f"CLI failed: {proc.stdout}\n{proc.stderr}"
    verdict, reason, prop_count, propagated = _parse_cli_output(proc.stdout)
    assert verdict == "reject"
    assert reason == "unconsentedViolation"
    assert prop_count == 2
    assert propagated[0][8] == "allow"
    assert propagated[1][8] == "reject"
    assert propagated[1][9] == "unconsentedViolation"


def test_causal_gate_cli_sibling_branches_isolated() -> None:
    """Sibling branch 1->2 transferring chair to Bob must NOT revoke Alice's ownership on sibling 1->3."""
    script = "\n".join([
        "BODY|10|1",
        "HIST|1|-|homestead|20|-|beneficial|0",
        "NODE|1|1|modify|10|-|beneficial|0|certain|certain|0",
        "NODE|2|1|transfer|20|2|neutral|0|certain|certain|0",
        "NODE|3|1|modify|20|-|beneficial|0|certain|certain|1",
        "EDGE|1|2|certain|-",
        "EDGE|1|3|certain|-",
        "QUERY|1|1|1|1|-|modify|10|-|beneficial|0|certain|certain",
        "END",
        "",
    ])
    proc = _run_cli(script)
    assert proc.returncode == 0, f"CLI failed: {proc.stdout}\n{proc.stderr}"
    verdict, reason, prop_count, propagated = _parse_cli_output(proc.stdout)
    assert verdict == "allow"
    assert reason == "none"
    assert prop_count == 2
    assert all(row[8] == "allow" and row[9] == "none" for row in propagated)


def test_causal_gate_cli_horizon_asymmetry_and_malformed_input() -> None:
    asym_script = "\n".join([
        "BODY|10|1",
        "NODE|1|1|modify|10|-|beneficial|0|certain|certain|1",
        "QUERY|1|4|1|1|-|modify|10|-|beneficial|0|certain|certain",
        "END",
        "",
    ])
    proc = _run_cli(asym_script)
    assert proc.returncode == 0
    verdict, reason, _, _ = _parse_cli_output(proc.stdout)
    assert verdict == "escalate"
    assert reason == "insufficientSafetyHorizon"

    bad = _run_cli("NOT_A_VALID_COMMAND|123\nEND\n")
    assert bad.returncode != 0
    assert "ERROR=" in (bad.stdout + bad.stderr)
