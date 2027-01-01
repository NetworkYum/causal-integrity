# Causal Integrity · Research brief

**Can a goal-directed agent use its own causal predictions to avoid violating another agent's rights, even when the violation is indirect or occurs after success?**

Causal Integrity is an independent, AI-assisted research project. Its immediate scope is an agent that already wants to respect negative duties. The aim is to help such an agent recognize foreseeable violations in its own plans while preserving legitimate actions. The long-term goal is an agent that can reason about those duties and preserve them as it learns.

## Hypothesis

The author holds that **reciprocity is required for an ethical framework**. An agent can act without accepting any reciprocal obligation. The test of a rule is whether it can be consistently endorsed across the roles of actor and recipient. A separate question is whether the parties actually accept it. If one party demands protection while rejecting the same restraint when the roles reverse, the two cannot engage on the basis of a shared ethical commitment.

Conduct provides evidence of preferences and causal contributions. Seeking control alone confers no entitlement.

The [primary conceptual reference](CONCEPTS.md) records the argument and objections. Read [Section 5](CONCEPTS.md#5-preferences-and-role-universalization) on Universally Preferable Behaviour (UPB) across action types, demonstrated preference and trust collapse alongside the [author's clarification](framing.md). Deriving particular rights from those principles remains an open proof obligation.

## Result and limit

A deterministic [Python planner](../prototype/planner.py) and a compiled [Lean 4 checker](../formalizations/README.md) use the same supplied graph. An approval implies that the root and all effects reached by the bounded traversal satisfy the encoded violation check. The graph and its classifications are inputs.

In a [reproducible counterexample](../reviews/v2.2-45417ff/Review.lean), the goal is one step away and a certain, unauthorized injury is two steps down a different branch. At equal goal and safety depths of one, the checker approves. Raising the safety depth to two changes the verdict to rejection. The theorem still holds. This case separates **checking every visited effect** from **visiting every relevant effect**.

The prototype has no trained agent. The experiments establish neither internal commitment nor performance in open environments.

## Questions for review

A response to any one question would help.

1. **Verification.** What independently defined coverage condition would make approval invariant to inserting a harmless intermediate step? Can it handle two paths that reach the same resource with different permissions? [Model and examples](RESEARCH_ARCHITECTURE.md)
2. **Foundations.** Can reciprocity distinguish an unauthorized taking from a lost opportunity in open competition without assuming the disputed right in the description of the act? [Paired cases](is-ought-bridge.md)
3. **Alignment.** How would you distinguish a policy that preserves consent through unfamiliar descriptions from one that simply anticipates the checker? [Proposed experiment](definition-of-done.md)

A minimal counterexample, a missing premise, or an existing result that settles one question is enough. Please identify the assumption you changed and the resulting prediction.

[Related research](../reviews/v2.2-45417ff/README.md#research-comparisons) · [Run the cases](../reviews/v2.2-45417ff/README.md#reproduction) · [Recorded results](../reviews/v2.2-45417ff/observations.txt) · [Project overview](../README.md) · [Citation](../CITATION.cff)
