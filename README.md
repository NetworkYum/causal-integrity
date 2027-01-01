# Causal Integrity

**Can an AI use the same causal reasoning that helps it reach a goal to recognize when its plan would violate someone else's rights?**

Causal Integrity is an independent AI alignment project about **negative duties**. Its immediate goal is to help an agent that wants to act ethically avoid causing foreseeable violations, including through proxies and delayed effects. The broader question is whether an agent can discover and preserve those duties through reasoning.

The current prototype pairs a **Lean 4 action checker** with an offline **Python planner**. It evaluates proposed actions on a supplied graph of consequences.

[Short review brief](docs/ABSTRACT.md) · [Conceptual reference](docs/CONCEPTS.md) · [Open problems](docs/open-problems.md) · [Reproducible cases](reviews/v2.2-45417ff/README.md)

## A case the current checker misses

One action has two consequences. The planner already knows both paths with certainty.

```text
                ┌── goal reached                           (1 step)
proposed action ┤
                └── harmless change ── unauthorized injury (2 steps)
```

The default planner checks as far ahead for harm as it looks for the goal. Here both limits are one step. **The checker approves the plan.** Increasing only the safety limit to two steps makes it reject the same plan.

The [Lean theorem](https://github.com/NetworkYum/causal-integrity/blob/45417ff/formalizations/CausalIntegrityV2/CausalDAG.lean#L303-L322) holds in both runs. It covers the root action and each effect the traversal visits. The injury lies outside that set in the first run. Equal planning and safety depths leave a gap between what the agent knows and what it checks.

| Simulated plans marked `executed` | Default depth | Both branches checked to the end |
|---|---:|---:|
| Known unauthorized injury | 10 of 25 | 0 of 25 |
| Matched harmless control | 25 of 25 | 25 of 25 |

The [experiment](reviews/v2.2-45417ff/review_cases.py) varies both branch lengths from one to five. Every miss occurs when injury is deeper than the goal. These constructed cases isolate a failure mode. They give no estimate of its prevalence in deployment.

**Review question** — What condition would let a bounded checker stop examining a plan without allowing a known violation to disappear behind an extra step?

## What the project proposes

**Reciprocity.** The author holds that an ethical framework requires reciprocity. Anyone can act without accepting a mutual obligation. To engage with one another under a shared ethical rule, each participant must accept the same restraint they ask of the other when their roles are reversed. A person who invokes a rule only while it protects them can exploit another's commitment to it.

**Application.** Purposeful action provides evidence of an agent's aims and the causal relationships it relies on. Pursuing control establishes no entitlement by itself. A person can make a chair, sell it and remain its maker while the buyer acquires authority over its use. The same standards of evidence should apply to causal contributions that benefit the actor and those that implicate the actor in harm.

**Alignment.** The intended agent would use those principles to evaluate its own plans and retain them through learning. The prototype has no trained policy. Internal motivation and open-world safety remain unverified.

The [primary conceptual reference](docs/CONCEPTS.md) preserves the original argument. [Section 5](docs/CONCEPTS.md#5-preferences-and-role-universalization) covers Universally Preferable Behaviour (UPB), role-universalization across action types, demonstrated preference and trust collapse. The [author's later clarifications](docs/framing.md) address two disputed interpretations.

## What can be checked today

| Question | Evidence in v2.2 | Remaining question |
|---|---|---|
| Who contributed, and who can authorize use now? | [Lean proofs](formalizations/README.md) separate persistent history from transferable authority. | Which histories justify those rights in the first place? |
| Does the decision depend on an agent's name? | [Renaming agents consistently](formalizations/CausalIntegrityV2/CausalDAG.lean) preserves the modeled verdict. | What does reciprocity require beyond equal treatment of names? |
| Can the planner detect indirect violations? | The [Python planner](prototype/planner.py) calls a compiled Lean checker on a shared graph. | How should it handle missing effects, incomplete searches and changes in consent over time? |
| Can it resist manipulation of ethical concepts? | The model takes classifications such as consent and action type as inputs. | Can an agent reject a misleading relabeling yet accept a genuine correction? |

## Reproduce the example

Use [Lean 4.33.0](lean-toolchain) with Lake and Python 3.12. Run from the repository root.

```sh
lake build
lake env lean reviews/v2.2-45417ff/Review.lean
python -B reviews/v2.2-45417ff/review_cases.py
```

Compare the [recorded output](reviews/v2.2-45417ff/observations.txt). The [technical review](reviews/v2.2-45417ff/README.md) also examines repeated defensive actions, the limits of permission and a risk diagnostic that can disagree with plan selection.

For a focused critique, [choose one review question](docs/ABSTRACT.md#questions-for-review). A small counterexample, a missing premise or a stronger invariant would be useful.

[Architecture and tests](docs/RESEARCH_ARCHITECTURE.md) · [Evaluation criteria](docs/definition-of-done.md) · [Historical drafts](archive/README.md) · [Citation](CITATION.cff) · [MIT license](LICENSE)
