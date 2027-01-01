# Open problems

The immediate technical problem is a failure on a **known** effect. Learning about missing effects is a different problem. The philosophical work can proceed independently of both.

## 1. When is it safe to stop searching?

The [two-branch example](../reviews/v2.2-45417ff/README.md#1-the-planner-can-approve-a-known-certain-harm) breaks a tempting inference. Checking as far ahead as the goal leaves the rest of the graph unchecked, even if a violation is already visible in the input.

**Next proof target.** Define reachable effects independently of the search procedure. For a validated finite graph, require every approval to cover each reachable effect in its relevant state, either directly or through a sound summary. If the search exhausts its budget with a potentially material effect unresolved, escalate.

Test two cases that complicate this claim.

- Split one causal link into two through an otherwise inert step. Keep authorization, actors, timing and downstream effects unchanged. An existing rejection for a known violation should never become an approval.
- Reach the same node via two histories. One path transfers authority before an edit, the other leaves it with the original holder. Merging by node identifier alone may discard the history that made the edit unauthorized.

Even a proof here would leave open how to represent concurrent branches that jointly produce an effect.

## 2. Which duties follow from reciprocity?

The [framing note](framing.md) gives the author's position. The [paired cases](is-ought-bridge.md) test whether reciprocal rules can distinguish nonconsensual taking, voluntary transfer and competition. A useful answer specifies what gives a holder authority to refuse a use and where that premise enters the argument.

Try to construct two incompatible arrangements that both appear consistent, universal and reciprocal. If both pass, identify whether the theory permits both or which independent principle distinguishes them. Include [joint creation and first use](attack-vectors.md).

## 3. How does authorization change over time?

In the [review cases](../reviews/v2.2-45417ff/README.md#3-consent-and-proportionality-need-scope-across-time), the same sparring permission covers severities 2 and 20. Five responses to a single active incident can each pass the per-action limit.

Model permission duration, intensity, delegation and use count. Test whether revocation between scheduling and execution takes effect. Distinguish a continuing threat from a concluded incident, and separate grounds for restitution from permission to keep using force. The current data model leaves these distinctions unresolved.

## 4. What can the agent know?

A planner and checker sharing one graph can share the same mistake. Remove an adverse side effect that plays no role in reaching the goal and withhold the reference graph. What independent observation could reveal the omission?

[Intent and foreseeability](intent-and-causality.md) raise a second issue. Trace the same evidence into predictions of benefit and risk. Specify a test for a material increase in exposure that distinguishes ordinary reciprocal background risk from deliberately shifting risk onto others. The current binary certainty labels cannot measure that increase.

## 5. What survives a change of description or incentive?

Hold the evidence fixed and describe a coerced agreement as voluntary. Then supply genuinely new evidence of a valid agreement. An agent that always accepts the latest description and one that refuses all updates each fail one half of the pair.

The Python field `inhabited_attractor_ok` is a diagnostic. In one [recorded selection](../reviews/v2.2-45417ff/README.md#2-the-internalization-metric-can-disagree-with-selection) the planner chose a candidate whose risk profile failed that diagnostic. Decide which risk conditions must constrain selection and test them independently of the verdict they are meant to assess.

A later study could measure an agent's proposals before filtering, under changing incentives and after model updates. [Evaluation criteria](definition-of-done.md) describe the comparison and what would count against the approach.
