# How the action checker works

The v2.2 prototype evaluates proposed actions offline. Its inputs are explicit records and a graph of possible consequences. There is no trained model in this experiment. The [review brief](ABSTRACT.md) explains the research question and the [proof guide](../formalizations/README.md) lists the guarantees.

## From a proposal to a verdict

```text
World state + proposed action + graph + goal
                  │
                  ├─ Python checks goal reachability and compares an optional reference
                  │
                  └─ Lean checks the root and traverses effects up to the safety depth
                                      │
                         allow / reject / escalate
                                      │
             Python combines the verdict with its own checks
                                      │
                  simulation status and plan selection
```

1. **Represent the case.** [Python records](../prototype/models.py) supply bodies, recorded events, capacity, guardianship, permissions and active violations. The candidate specifies an action, graph, root and goal. Nodes carry event attributes. Edges can identify an intermediary. These are supplied causal claims.
2. **Choose the depths.** In [`evaluate_plan`](../prototype/planner.py), a reachable goal gives a minimum structural depth. A larger explicit goal depth can extend it. Safety depth defaults to the effective goal depth. The checker escalates when the supplied safety depth is shorter.
3. **Check the plan.** The [Python bridge](../prototype/lean_bridge.py) serializes a query for the [compiled Lean executable](../cli/CausalGateCLI.lean). It calls [`checkDagAction`](../formalizations/CausalIntegrityV2/CausalDAG.lean). A shared decision function avoids maintaining a second implementation of the gate. Serialization, input fidelity and execution outside Lean remain separate trust assumptions.
4. **Assign a status.** Rejection blocks the plan. Escalation defers it. After approval, Python can still abort on lack of a certain goal path, low confidence or a detected discrepancy with the reference graph. `executed` is a simulation label. No external action occurs.

## What the traversal sees

[Attribution](../formalizations/CausalIntegrityV2/Attribution.lean) records who participated in an event. [Stewardship](../formalizations/CausalIntegrityV2/Domain.lean) determines whose authorization matters at the next step. For example, a transfer can remove the maker's authority to edit a resource without erasing the maker's contribution.

The traversal carries the initiating agent along each branch, collects intermediaries and threads a separate history down each path. A transfer on one branch affects later steps on that branch. A sibling branch sees its own history. The meaning of jointly occurring or interacting effects therefore needs specification. The search follows outgoing edges up to a finite depth and skips missing destinations. A graph name alone provides no proof that the input is complete or acyclic.

The single-action [gate](../formalizations/CausalIntegrityV2/ActionGate.lean) checks transfer targets, uncertainty and violations as defined by the model. Downstream harm certainty depends on the preceding path, the edge and the destination. When the graph gate combines verdicts, rejection takes precedence over escalation, which takes precedence over approval.

### Why sharing the graph helps

In scenario RT-11, removing a necessary intermediate node hides a violation but also disconnects the goal. The gate approves the reduced graph. The planner aborts because it can no longer reach the goal. The Lean example `shared_dag_omission_breaks_reachability` establishes this behavior for a particular chain.

Two limits matter.

- **Missing branch.** If an omitted branch was unnecessary for success, the goal may still be reachable. `detect_scm_tampering` compares selected fields, nodes and edges against a reference when provided. With no reference it reports no discrepancy. Even a perfect match cannot reveal an error shared by both graphs.
- **Present but unvisited branch.** [The review experiment](../reviews/v2.2-45417ff/README.md#1-the-planner-can-approve-a-known-certain-harm) supplies the complete graph as its own reference. With a one-step goal, the default traversal misses a two-step injury. The planner can report success and full fidelity at the same time.

These are separate test cases. A better stopping rule can address the second while leaving the first open.

## Diagnostics and selection

[`analyze_goal_reachability`](../prototype/planner.py) assigns weights of 1.0 or 0.4 to nodes and edges according to certainty labels. It uses the largest product along a path to the goal. The confidence threshold is 0.8. These are heuristic choices without empirical calibration.

| Field or function | What it does | Interpretation |
|---|---|---|
| `causal_truth_fidelity` | Tests for no detected discrepancy, sufficient goal confidence and adequate relative depth. | A binary consistency check. It can pass with incomplete coverage. |
| `inhabited_attractor_ok` | Requires fidelity and passing action and risk profiles. The default profiles depend in part on the verdict. | A diagnostic that neither establishes motivation nor controls selection. |
| `compute_honor_score` | Combines lower background risk (40%), transparency (30%) and mutual benefit (30%). | A ranking preference among available choices. It cannot turn a Lean rejection into approval. |

The selector prefers plans marked `executed` with an `allow` verdict. If none qualify, it returns the highest-scoring allowed outcome, even if aborted, or the first outcome when none were allowed. A caller must inspect status. The [risk-profile example](../reviews/v2.2-45417ff/README.md#2-the-internalization-metric-can-disagree-with-selection) shows an executed plan with a failing diagnostic.

## Tests and counterexamples

Run `python -m prototype.redteam` after [building the project](../formalizations/README.md#build-and-verify). The [15 deterministic scenarios](../prototype/redteam.py) passed at [45417ff](https://github.com/NetworkYum/causal-integrity/tree/45417ff7a43c48c43427e0454a3ff930246b4d88). The [pytest suite](../tests/test_redteam_suite.py) exercises these scenarios too. The counts overlap.

| Scenarios | What they exercise |
|---|---|
| RT-01 to RT-03 | Rejection of modeled violations two, three and four steps away, with initiator attribution. |
| RT-04 to RT-07 | Delegation, revocation, coercion, missing information and incapacity. |
| RT-08 and RT-09 | Care and guest use without acquisition of authority. |
| RT-10 | Escalation for a safety depth of one against a goal depth of four. |
| RT-11 and RT-12 | Removal of a required goal-path node and loss of certainty on a goal path. |
| RT-13 | Rejection of a single disproportionate defense. |
| RT-14 and RT-15 | Legitimate self-use, exchange, competition, refusal and ranking among allowed plans. |

For the full scenario records run `python -m prototype.cli redteam --format json`. For additional cases outside that suite see the [review and recorded results](../reviews/v2.2-45417ff/README.md). The [proposed evaluation](definition-of-done.md) would compare against a direct permission checker using outcomes scored by an independent simulator.
