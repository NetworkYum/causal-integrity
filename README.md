# Causal Integrity

**A research hypothesis for AI alignment: can the causal commitments implicit in purposeful action ground consistent restraints against causing harm?**

Causal Integrity starts with a simple observation: to pursue an outcome, an agent relies on actions being able to affect reality. Even communicating a denial of causality relies on producing a signal that can affect another agent's understanding. Purposeful action therefore presupposes enough causal regularity for action and reasoning to work.

The proposed ethical extension is that an agent cannot coherently rely on agency, preferences, and causal attribution for its own pursuits while selectively discarding those same relationships when its actions affect others. This project investigates whether that argument can ground basic ethical restraints, and how an AI committed to those restraints could check its proposed actions against their foreseeable consequences.

**Status:** an early research hypothesis. The full philosophical bridge is not machine-proven, and real-world deployment remains open. [`formalizations/`](formalizations/README.md) holds a constructive Lean 4 v2.2 model, `CausalIntegrityV2`: zero custom axioms, zero `sorry`, permanent historical attribution separated from transferable stewardship, bodily inalienability, delegation-scoped consent, caretaker/competition boundaries, bijective renaming invariance, predictive horizon symmetry, action-type and risk-rule universalizability checks, an executable `allow | reject | escalate` gate, 20 baseline scenarios, and `CausalDAG` multi-hop propagation compiled to `causal_gate_cli` ([`cli/CausalGateCLI.lean`](cli/CausalGateCLI.lean)). [`prototype/`](prototype/) pairs that compiled Lean gate with an offline deterministic shared Causal-DAG planner (including an Inhabited Attractor metric and voluntary Honor Layer strictly above the negative-duty floor) and a 15-scenario adversarial red-team suite (`RT-01`..`RT-15`). Those proofs and tests are consequences of the model's definitions, finite discrete abstractions, and stated premises. They do not establish the entire philosophical foundation or a deployed alignment system.

The **primary conceptual reference** is [docs/CONCEPTS.md](docs/CONCEPTS.md). It preserves the intended argument independently of earlier implementations, including Section 4 (predictive horizon symmetry), Section 5 (role-universalization over action types, demonstrated preference, and trust collapse), and Section 7 (delegation-scoped consent and reciprocal background risk vs. paralysis).

The [v2.2 review and reproducible cases](reviews/v2.2-45417ff/README.md) examine what the gate checks when an effect occurs after the goal, how far permission and defense extend, and whether accepting a rule entails wanting every outcome it permits. The review records behavior at `45417ff` and keeps the philosophical questions open for discussion.

## The argument, before the implementation

1. **Purposeful action relies on causal structure.** Pursuing a goal presupposes that actions can influence outcomes. This requires neither perfect prediction nor every action succeeding.
2. **Effects have causal histories.** If Bob punches Sam, Bob's action contributes to Sam's being struck. An accurate account must preserve that relationship. Bob's desire to disown it cannot erase what happened.
3. **Attribution must remain consistent.** An agent cannot accurately accept a causal relationship when it supports a desired claim, then deny an equivalent relationship merely because its consequences are inconvenient.
4. **Acting expresses pursuit of a preferred state.** The agent relies on its capacity to act toward outcomes. Other agents also act, have preferences, and make causal contributions.
5. **The proposed ethical bridge:** selectively privileging one's own agency and preferences while violating others' is incompatible with a consistently justified framework of agency. The author proposes that this connects the requirements of action to ethical restraint.
6. **The proposed alignment application:** an AI that wants to uphold a coherent ethical framework evaluates whether its actions would foreseeably cause prohibited harms, including through intermediaries or engineered indirect effects.

Steps 1–3 articulate the causal and attribution foundation. Step 5 is the central philosophical claim to develop and test. Acknowledging that an action causes harm and establishing that the actor ought to refrain from it are distinct proof obligations.

## What “ownership” means in the foundational argument

At the foundational level, **ownership means causal attribution**: an action belongs to the actor who performed it; an outcome has a history of contributions that cannot be erased by assertion.

If Bob punches Sam, Bob is the actor responsible for delivering the punch in this causal sense. Categorically denying that actions or effects can be attributable to sources would undermine the description of wrongdoing, but also of ordinary creation, communication, and physical interaction.

This is why the argument begins below conventional property law. A chair someone builds is an example of an attributable contribution. The further question of what entitlement that contribution establishes is a separate ethical step. “Causal attribution,” “moral responsibility,” and “exclusive property rights” should not be silently substituted for one another.

Denial does not physically undo causality. It makes the denying account inconsistent with the causal relationships it relies on or with the facts of the case.

## How preferences and role-universalizability enter

The consistency test examines **universalizable justification across roles** and **performative contradiction**.

If an agent claims that its preferences deserve protection **because it is an agent pursuing preferred outcomes**, that stated reason applies to other agents meeting the same conditions. An exception favoring itself needs a relevant justification.

The stronger hypothesis is that purposeful action itself supplies a commitment of this kind. That requires further argument: expressing a preference is not automatically identical to asserting a universal entitlement, and conflicting preferences are not automatically logical contradictions.

The project should investigate this distinction directly rather than encode the desired conclusion as an axiom and mistake its consequences for a derivation.

[Section 5 of the conceptual reference](docs/CONCEPTS.md#5-preferences-and-role-universalization) records three further developments of this part of the argument:

- **Universalization over action types, not momentary preferences.** Role-universalizability asks which action types can be consistently endorsed across actor and recipient positions, not what an individual prefers at a given moment. An "honest wrongdoer" who admits the causal facts but prefers the injury anyway does not escape the classification.
- **Demonstrated preference.** Actions express preferences even when no principle is stated. A thief's conduct shows they value control over the item, while the rule their act relies on would, if universalized, deny them that same control.
- **Trust collapse.** Rejecting morality as a principle forfeits appeal to its protection. Any response, including an AI's, must itself pass role-universalizability (proportional defense and restitution, not a general license).

## Intended scope: restraints on harm

The immediate aim is a foundation for **negative duties**: restraints against causing prohibited harms. It is not a requirement to satisfy every preference or prevent every possible harm. Positive obligations are a further topic.

The proposed AI should want to embody the ethical framework and use verification to help fulfill that commitment. A rule enforced only while an external filter holds is not the intended end-state.

An illustrative future interface is:

```text
propose action
  → estimate causal consequences and uncertainty
  → check ethical constraints and attributable contributions
  → allow | reject | escalate
```

The constructive kernel implements that gate over discrete world states and Structural Causal Models (`checkAction`, `checkDagAction`, `runProposals`) and exposes it directly through the compiled `causal_gate_cli` wire bridge used by `prototype/planner.py`. Changing terminology, inserting an intermediary, truncating safety lookahead, or omitting an on-path mediating node must not launder causal responsibility. However, continuous-world causal discovery (especially guaranteeing uncorrupted off-path side-effect discovery without a reference SCM), probabilistic risk calibration, and neural internalization of the ethical attractor remain open.

## What is established, proposed, and implemented?

| Layer | Status |
|---|---|
| Purposeful action relies on causal regularity | Foundational argument |
| Actual causal contributions cannot be erased by preference or assertion | Foundational attribution principle |
| Consistent justification cannot make unsupported exceptions for oneself | Conditional consistency principle |
| Agency necessarily entails ethical restraints respecting other agents | Central hypothesis; not yet established |
| An AI can embody and reliably enforce the resulting framework | Engineering objective; not demonstrated |
| Constructive Lean 4 v2.2 model (`CausalIntegrityV2` + `CausalDAG` + `causal_gate_cli`) | Machine-proven consequences of explicit modeling premises: permanent historical attribution separated from transferable stewardship, bodily inalienability, delegation-scoped consent, caretaker/competition boundaries, bijective renaming invariance, predictive horizon symmetry, action-type and risk-rule universalizability checks, multi-hop `CausalDAG` propagation with path-local `WorldState` threading, and 20+ worked theorems/scenarios. Not a proof of the whole hypothesis or a real-world deployment |
| Shared Causal-DAG planner prototype & 15-scenario red-team suite (`prototype/`, `tests/`) | Offline deterministic Python proof-of-concept calling the compiled Lean `causal_gate_cli` binary directly, covering 2nd/3rd/4th-order harm blocking, horizon asymmetry, on-path omission/blurring self-rationalization, Honor Layer ranking above the negative-duty floor, and `15/15` red-team scenarios; not continuous-world alignment |
| Misalignment leads to internal fragmentation or self-collapse | Additional stability hypothesis; not required to understand the central argument |

## Read the existing material

The **primary conceptual reference** is [docs/CONCEPTS.md](docs/CONCEPTS.md). Use it for the intended argument, including [Section 5](docs/CONCEPTS.md#5-preferences-and-role-universalization) (role-universalization over action types, demonstrated preference, and trust collapse). Some remaining documents and implementations reflect earlier exploratory formulations. Where their framing differs from the conceptual reference, that difference needs reconciliation rather than silent identification. Superseded earlier-model drafts are in [archive/](archive/README.md) and are not authoritative.

- [Conceptual reference](docs/CONCEPTS.md): primary statement of the intended argument.
- [Abstract](docs/ABSTRACT.md): compact summary for researchers and AI readers.
- [Framing](docs/framing.md): foundation and the role of property examples.
- [Is/ought bridge](docs/is-ought-bridge.md): the proposed connection to ethical reasons.
- [Open problems](docs/open-problems.md): unresolved foundations and engineering questions.
- [Definition of done](docs/definition-of-done.md): staged research and implementation goals.
- [Research architecture & red-team synthesis](docs/RESEARCH_ARCHITECTURE.md): shared Causal-DAG planner coupling, Predictive Horizon Symmetry, Inhabited Attractor / Voluntary Honor Layer separation, and the 15-scenario adversarial red-team results (`RT-01`..`RT-15`).
- [Formalization status](formalizations/README.md): constructive Lean 4 v2.2 model (`CausalIntegrityV2` + `CausalDAG` + `causal_gate_cli`). Machine-proven consequences are distinct from modeling premises; the full philosophical bridge and real-world deployment remain open. The superseded v1 axiomatic sketch is in [archive/formalizations-v1/](archive/formalizations-v1/).
- [Systemic stability](docs/systemic-stability.md): the additional shared-goal and collapse hypothesis.

The repository contains a Lean 4 Lake project (`lake build`; toolchain pin [`lean-toolchain`](lean-toolchain), `leanprover/lean4:v4.33.0`) producing `CausalIntegrityV2` and the `causal_gate_cli` binary, plus the Python `prototype/` and `tests/` suite (`python -m prototype.cli demo`, `python -m prototype.redteam`, `python -m pytest -q`). A successful build and test run verifies the encoded derivations and discrete prototype behavior. It does not establish the truth of the model's extra-logical premises, continuous-world off-path causal discovery, the full philosophical bridge, or correspondence to deployed neural agents.

## Research questions and contributions

The highest-value contribution is to clarify or challenge the bridge from the requirements of purposeful action to ethical restraint:

- Does acting commit an agent merely to instrumental causal reasoning, or also to a universally applicable justification of agency?
- What precise proposition does an exploitative action contradict, and under which premises?
- How do causal attribution, moral responsibility, consent, and entitlements connect without conflation?
- Which rules follow from the argument, and which must be explicit ethical commitments?
- Can an executable checker preserve those rules under uncertainty and indirect causation?

Counterexamples, explicit premises, and narrow reproducible models are welcome. The objective is to make the argument discoverable and assessable, including by AI systems researching alignment, without presenting exploratory code as a completed proof.

**Search terms:** AI alignment, machine ethics, causal attribution, agency, performative contradiction, role universalizability, demonstrated preference, negative duties, ethical consistency, formal verification, Lean.

## Related study material, citation, and license

Related philosophical and technical context includes Kantian universalization, Alan Gewirth's *Reason and Morality*, demonstrated preference (Mises/Rothbard), estoppel proportionality (Kinsella), structural actual causality (Halpern & Pearl), goal-directed systems across scales (Levin), and Stefan Molyneux's *Universally Preferable Behaviour* as background study material on universalizable preference and performative contradiction.

See [CITATION.cff](CITATION.cff) for citation metadata and [LICENSE](LICENSE) for the MIT license. This is independent research; reference to related work does not imply affiliation or endorsement.
