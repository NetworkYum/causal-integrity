# Lean 4 model · CausalIntegrityV2

The [library](CausalIntegrityV2.lean) formalizes a discrete decision procedure. Its theorems concern the definitions and inputs below. Readers can evaluate the [ethical argument](../docs/framing.md) separately. The [v1 sketch](../archive/formalizations-v1/) is archived and outside the current build.

## What an approval means

Assume `checkDagAction w dag root gh sh prop = .allow`. Two results in [CausalDAG.lean](CausalIntegrityV2/CausalDAG.lean) give the following guarantees.

1. `checkDagAction_allow_implies_horizon_symmetry` proves `gh ≤ sh`. These are the supplied goal and safety depths.
2. `checkDagAction_allow_no_violation` proves that the root and **every step returned by** `propagateEffects` pass the modeled violation test and have a harm assessment labeled `certain`. Each step uses its own preceding world state.

A node beyond depth `sh` need never enter the quantified set. In [theorem `horizon_example`](../reviews/v2.2-45417ff/Review.lean), the same complete graph yields approval at `gh = sh = 1` and rejection at `gh = 1, sh = 2`. A certainty label is also an input to the computation. A theorem about that label cannot certify the observation that produced it.

## Guide to the proofs

| Source and result | What follows | Where to challenge it |
|---|---|---|
| [Attribution](CausalIntegrityV2/Attribution.lean) · `attribution_persistent_multi`, `credit_blame_symmetry` | Appending events retains contributors. Changing only the valence labels preserves attribution. | The inputs determine who was recorded. A missing contributor stays missing unless supplied. |
| [Domain](CausalIntegrityV2/Domain.lean) · `transfer_moves_stewardship_preserving_attribution`, `body_domain_inalienable` | Appending the specified transfer changes non-body stewardship while retaining attribution. The body registry determines bodily authority. | Justifying the initial assignment and validating the underlying transaction are separate tasks. |
| [Permissions](CausalIntegrityV2/Domain.lean) · `permission_disqualified_if_revoked_coerced_uninformed` | A permission with any listed disqualifying flag fails matching. | The model consumes the flags. Duration, intensity and remaining uses are absent. |
| [Universalization](CausalIntegrityV2/Universalization.lean) · `isViolationBool_rename` | A consistent bijection on agent identifiers preserves the violation test. | A rule can be neutral to names while assigning unjustified power to a role. |
| [Action gate](CausalIntegrityV2/ActionGate.lean) · `runProposals_is_safeTrace` | Each sequential transition leaves the state unchanged or appends an event satisfying the stated conditions. | This theorem concerns the single-action gate. It does not certify a Python planner or external tool. |
| [Graph traversal](CausalIntegrityV2/CausalDAG.lean) · `propagateEffects_preserves_initiator`, `checkDagAction_renaming_invariant` | Propagated events retain the initiator. Agent renaming preserves the graph verdict. | Effects on omitted branches and interactions between sibling branches need separate treatment. |
| [Worked scenarios](CausalIntegrityV2/Scenarios.lean) · `scenario_subdelegation_consent_enforced` and related examples | Concrete examples exercise both allowed and rejected actions, including an intentionally broken checker. | Examples establish the displayed instances. Generalization requires a quantified statement. |

## Where the ethical choices enter

`IsViolation` depends on the definitions of stewardship, authorization, action kind and proportional defense. `UniversalizableActionType` and `UniversalizableRiskRule` apply explicit conditions to finite profiles. They do not search the space of possible ethical rules. The graph gate evaluates events through `checkAction`. The Python planner reports a separate [profile diagnostic](../docs/RESEARCH_ARCHITECTURE.md#diagnostics-and-selection).

`demonstrated_preference_self_contradiction` takes a preference for a proposition, a preference for its negation and a premise excluding that combination. Its conclusion follows from those hypotheses. Deriving either preference from an agent's conduct or endorsement of a rule remains a [philosophical question](../docs/is-ought-bridge.md).

## Build and verify

Use [Lean 4.33.0](../lean-toolchain) with Lake and Python 3.12. The default [Lake package](../lakefile.toml) builds the library and the [CLI](../cli/CausalGateCLI.lean). From the repository root, with pytest installed for the last command, run

```sh
lake build
./.lake/build/bin/causal_gate_cli --self-test
python -m prototype.cli demo
python -m prototype.redteam
python -m pytest -q
```

On Windows the executable has an `.exe` suffix. The [CI workflow](../.github/workflows/lean.yml) runs the main checks. The [axiom tests](../tests/test_lean_axioms_and_scenarios.py) check the active source for unfinished proofs and custom axiom declarations and inspect the dependencies of theorems using `#print axioms`. They allow `propext` and `Quot.sound`. The absence of custom axioms leaves the substantive choices in the definitions open to review.

The [additional review cases](../reviews/v2.2-45417ff/README.md#reproduction) run separately. They record behavior at a specific revision so future fixes can change those outcomes.
