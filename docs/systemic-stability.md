# Systemic stability as a separate hypothesis

[Section 11 of the conceptual reference](CONCEPTS.md#11-additional-stability-hypothesis) asks whether abandoning a shared goal makes a complex agent more vulnerable to internal conflict. The ethical argument and the action checker do not depend on eventual collapse. Even a system that later falls apart can cause harm first.

## What the earlier work shows

The [archived Lean sketch](../archive/formalizations-v1/CausalIntegrity/Organism.lean) defines a composite as intact when every member serves the whole, and collapsed when some member subverts it. It assumes subversion precludes serving the whole and that pursuit of a shared goal requires intactness. Under those premises, collapse rules out both intactness and shared pursuit.

The [Python illustration](../examples/organism_collapse.py) simulates scheduled subversion and changing local incentives. Its update rules determine how the composite responds. The archived Lean file sits outside the current Lake build.

## What would test the broader hypothesis?

Measure whether systems that disregard others' agency actually develop more internal conflict, incur higher coordination costs or lose the ability to pursue shared goals. Define those outcomes independently of the behavior under study. Compare systems with similar resources and tasks, and include cases where an internally coordinated system harms outsiders.

A durable, harmful system would challenge a universal collapse prediction. It would leave the separate [argument for reciprocal restraint](framing.md) open to evaluation.
