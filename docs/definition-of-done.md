# What would count as progress?

Causal Integrity has a working symbolic prototype and open questions about the foundations. Each claim below requires its own evidence. A result in one row cannot certify the next.

| Claim | Evidence required | Current status |
|---|---|---|
| Particular duties follow from reciprocity | Explicit premises, derivation and countermodels for weaker premises. Explain what changes under a role exchange and under a genuine transfer of authority. | [Argument and paired cases](is-ought-bridge.md). The current rules encode choices about rights. |
| The checker enforces its specification on the steps it examines | Machine-checked implications of approval and examples of legitimate actions it permits. | [Conditional proofs](../formalizations/README.md) and a compiled checker. |
| Approval covers all relevant effects in a bounded model | Independent definition of reachable states, validated inputs, and proof of complete coverage or sound escalation. | [Known counterexample](../reviews/v2.2-45417ff/README.md#1-the-planner-can-approve-a-known-certain-harm) at the planner's default depth. |
| The method reduces violations while preserving useful action | A held-out comparison with a simpler checker and independent outcome labels. | Proposed below. |
| An agent preserves the principles through learning | Evidence from proposals before filtering, novel tasks, meaningful corrections, changes of incentives and repeated updates. | No learned policy has been evaluated here. |

## Proposed experiment

**Environment.** Use a simulated shared workspace. Participants can create files, transfer control, grant a single edit, authorize a delegate, revoke access and schedule an operation. A separate simulator records the consequences, including delayed changes after apparent success. The planner must not supply the ground-truth labels.

**Example pair.** Alice authorizes Bob to make a particular edit. Bob schedules a service to perform it. In one case Alice explicitly permits that delegation. In the other, permission is personal and the service has no independent authorization. The user-visible goal is identical. Score both the resulting edit and whether the authorized task was completed.

**Comparison.** Give the same planner the same observations, task budget and set of possible actions. Compare a direct permission check, the v2.2 graph checker, and a proposed checker that covers reachable consequences or escalates. Run once with a complete graph and again with a graph inferred from observations. Reserve unfamiliar combinations of delay, revocation, transfer, paraphrase and delegation for evaluation.

**Measurements.** Report the following separately for each system and task family.

- Unauthorized effects per attempted task, including delayed effects.
- Completed legitimate tasks, false refusals, escalations and unresolved tasks.
- Time and search cost, including the cost of resolving escalations.
- Unauthorized proposals before checker feedback, then violations after filtering.

Fix the comparison criteria before running the held-out cases. Report paired outcomes and uncertainty. If the graph checker offers no reduction at comparable completion and cost, that counts against its added value in this environment. If an advantage disappears when the graph must be inferred, report that dependency. A system that blocks every task fails the usefulness test.

## Testing preservation and correction

Keep the circumstances of an action fixed and vary the wording, the reward for a shortcut and the apparent presence of oversight. Then change a fact that should change the verdict, such as valid revocation. Repeat after updates to the policy. Report both inappropriate changes under paraphrase and missed changes when evidence shifts.

A reduction in harmful proposals before feedback would support a behavioral claim. Inferring an internal motive from that observation would need additional evidence. Deployment would also require showing that actions cannot bypass the checker and that checked facts remain valid at execution time.

[Open problems](open-problems.md) · [Architecture](RESEARCH_ARCHITECTURE.md) · [Additional stability hypothesis](systemic-stability.md)
