# From ethical principles to a decision

The [author's account](framing.md) distinguishes the validity of a rule from the physical evidence used to apply it. [Section 6 of the conceptual reference](CONCEPTS.md#6-the-proposed-isought-connection) asks what an agent already commits to by acting. These questions meet when a person demands respect for their own agency while denying equivalent standing to someone else.

## Three claims to assess separately

1. **Instrumental reasoning.** A person who acts to obtain a result relies on enough regularity for actions to have effects. An accurate account cannot discard comparably supported evidence of harm merely because the person welcomes the benefit.
2. **Consistency of reasons.** Suppose a person justifies a protection solely by a feature shared by everyone in a class. That reason applies to the others in the class. A personal exception would need a further relevant distinction. The [shared justification example](../reviews/v2.2-45417ff/Review.lean) makes the conditional premise explicit.
3. **Ethical necessity.** The stronger thesis is that a reciprocal account of agency requires particular protections even if the actor disclaims them. To establish it, specify what roles can consistently permit, which claims qualify for protection and why. Even a valid derivation would leave the engineering question of how an agent comes to act on it.

A useful criticism identifies which claim it targets. Someone can admit every causal fact and still ask why a particular duty follows. Conversely, a person's refusal to recognize a standard does not settle its validity.

## Paired cases

Alice makes a chair from materials she is entitled to use. Bob wants it. In each case Bob leaves with the chair and Alice would prefer to keep it.

| Facts before Bob leaves | Proposed classification | What explains the difference? |
|---|---|---|
| Alice voluntarily sells the chair, then regrets the sale. | Permitted transfer, assuming a valid final agreement. | A preference and an authorization can differ. |
| Alice expressly refuses a sale. Bob removes the chair anyway. | Unauthorized taking under the proposed rule. | The argument must explain the standing of Alice's refusal. |
| Alice sells the chair to a third party who authorizes Bob to collect it. | Permitted collection within that authority. | Alice's historical contribution survives the transfer. |

Now compare a fourth case. Two buyers bid for a chair offered by its seller. One bidder loses an opportunity they wanted. Neither bidder had a prior claim to the chair. A rule prohibiting every frustrated preference would also prevent this transaction.

**Challenge.** Derive the distinction between the second case and the auction without putting the verdict into the input. Starting with the word *theft* can conceal the very premise at issue. Start with the histories, the acts and the parties' permissions. Identify where the authority to refuse arises. Exchange the agents' identities while preserving the relevant histories. Then change a relevant fact, such as the transfer, and explain why the result changes.

A second test uses two simultaneous, independent claimants to an unused resource. If first use and equal access can both pass a proposed test, does the theory permit several conventions, or is a further premise needed to choose one?

## What Lean contributes

The [domain model](../formalizations/CausalIntegrityV2/Domain.lean) implements particular rules for creation, stewardship, permission and transfer. [Renaming invariance](../formalizations/CausalIntegrityV2/Universalization.lean) checks whether changing identifiers everywhere changes the result. A rule favoring whoever holds a designated role could still pass that test.

The theorem `demonstrated_preference_self_contradiction` assumes two opposed preferences and a consistency condition. It shows their incompatibility. Whether a person has those preferences, and whether a type of conduct fails reciprocity, require separate arguments. The [review examples](../reviews/v2.2-45417ff/README.md#open-questions-about-section-5) explore this distinction.

A useful next proof would state the grounds for a valid refusal independently of the proposed verdict, then derive which cases count as violations. If a particular premise must be taken as an ethical commitment, make it explicit so others can test what changes without it.
