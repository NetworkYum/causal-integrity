# Boundary cases for causal attribution

These cases test whether a proposed rule can keep historical contribution, authority over future use and liability distinct. The [current model](../formalizations/CausalIntegrityV2/Domain.lean) takes the event kind as an input. These are questions about how to justify that input and its consequences.

## The campfire

A person lights a fire. A drifting ember damages a forest. A rule granting authority over every resource affected by one's actions would let the person acquire the forest through damaging it.

Keep the actor's contribution in the history. Ask separately who may authorize use of the land, whether the risk was foreseeable and what remedy is owed. Compare an unanticipated gust with a person who deliberately arranged the same result. [Intent and incidental effects](intent-and-causality.md) explains the distinction to test.

## First use

A person picks a wild apple. The tree, sunlight and soil all contributed to its existence. The author proposes that a first purposeful appropriation of an unclaimed resource can ground a claim without requiring the actor to have produced every prior condition.

The model provides a `homestead` event. A research question remains about when the action qualifies. Try the same example when a prior holder is absent, the history is incomplete, or two people arrive simultaneously. Lack of evidence of an existing claim may reflect a gap in observation.

## Shared creation

One person forges a blade and another attaches a handle. A joint project, an agreed repair and an unauthorized modification can share that physical sequence. What evidence distinguishes the three?

The model uses `coCreate` to add a steward and `modify` to preserve existing stewardship. It can represent both people as contributors. It supplies no general rule for translating the agreement into shares or resolving a disagreement over later use.

## A useful counterexample

Give two histories with the same physical outcome. Vary one fact that should matter to authority, permission or responsibility. State the expected decisions before encoding the facts. If the model cannot represent the difference, identify the missing information. If the distinction is representable but the decision is wrong, identify the rule that produces it.

[Open problems](open-problems.md) · [Philosophical argument](is-ought-bridge.md) · [Earlier formulation](../archive/foundations-gemini.md)
