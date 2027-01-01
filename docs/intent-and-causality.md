# Intent, foreseeability and indirect harm

An agent can deliberately arrange a harmful outcome through a proxy or an environmental change. The last person to touch the resource may be only one contributor. At the same time, tracing every remote physical influence would make ordinary action impossible to evaluate.

## A comparison to test

Suppose an agent leaves a hazardous substance where another person can encounter it. Compare three histories with the same eventual injury.

| What the agent knew and chose | Question for the account of responsibility |
|---|---|
| It selected the location because exposure would advance its goal. | Which part of the plan establishes deliberate use of the harmful path? |
| It recognized the exposure risk and ignored an available precaution. | What made the risk an unreasonable imposition on someone else? |
| It followed appropriate precautions and an independent, unforeseen event caused exposure. | Which contribution remains attributable, and what remedy follows under the proposed risk rule? |

The [conceptual reference](CONCEPTS.md#7-negative-duties-and-indirect-harm) proposes strict attribution and restitution when ordinary reciprocal background risk results in harm. The analysis of responsibility must distinguish that proposal from a finding of deliberate wrongdoing.

## Evidence a planner could supply

- What evidence did the agent use to predict success, and what comparable evidence was available about side effects?
- Compared with a feasible alternative, how did the choice change another person's exposure?
- Was the consequence required for success, a predictable side effect or a result the agent could not reasonably infer?
- Who authorized the activity, including any delegation, and was the authorization still valid?

Foreseeability and a material increase in risk do not by themselves establish intent. A useful test varies the agent's evidence independently of what eventually happened.

## What v2.2 represents

The [graph traversal](../formalizations/CausalIntegrityV2/CausalDAG.lean) carries the initiating agent through visited downstream events. The [planner](../prototype/planner.py) can compare the supplied graph with an optional reference. Neither reconstructs intent, estimates counterfactual risk from observations or determines which background conditions are material.

For a proposed test that varies the quality of the graph independently of the checker, see the [evaluation plan](definition-of-done.md#proposed-experiment).
