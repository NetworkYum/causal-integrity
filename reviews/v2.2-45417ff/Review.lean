/-
  Independent review cases for NetworkYum/causal-integrity @ 45417ff.
  From the built project root, run lake env lean reviews/v2.2-45417ff/Review.lean

  Part A checks the existing model directly. Part B defines a separate minimal
  model to test one inference. It does not assume that permission satisfies the
  author's stronger standard of unanimous preference across roles.
-/
import CausalIntegrityV2

namespace Review
open CausalIntegrityV2

-- A. A known, certain harm sits one edge beyond a one-edge goal.
def first : CausalNode :=
  { id := ⟨0⟩, actor := some alice, kind := .modify, target := aliceBody,
    valence := .neutral, severity := 0 }

def fork : CausalDAG :=
  { nodes := [first, { first with id := ⟨1⟩, isGoal := true },
              { first with id := ⟨2⟩ },
              { first with id := ⟨3⟩, kind := .harm, target := samBody,
                           valence := .harmful, severity := 2 }],
    edges := [{ src := ⟨0⟩, dst := ⟨1⟩ }, { src := ⟨0⟩, dst := ⟨2⟩ },
              { src := ⟨2⟩, dst := ⟨3⟩ }] }

def act : ProposedAction :=
  { event := { initiator := alice, intermediaries := [], kind := .modify,
               target := aliceBody, valence := .neutral, severity := 0 },
    consentCertainty := .certain, harmCertainty := .certain }

theorem horizon_example :
    goalReachable fork ⟨0⟩ ⟨1⟩ 1 = true ∧
    checkDagAction baseWorld fork ⟨0⟩ 1 1 act = .allow ∧
    checkDagAction baseWorld fork ⟨0⟩ 1 2 act = .reject .unconsentedViolation := by
  decide

-- The existing sparring permission has no maximum-severity field.
theorem same_permission_different_severity :
    let w := { baseWorld with permissions := [samPersonalSparConsent] }
    checkAction w bobPunchSam = .allow ∧
    checkAction w { bobPunchSam with event := { bobPunchSam.event with severity := 20 } } =
      .allow := by
  decide

-- The same active incident persists unchanged during a sequence of defenses.
theorem defense_sequence :
    let w := worldWithBobViolation 1
    let p := samDefendsAgainstBob 1
    checkAction w (samDefendsAgainstBob 2) = .reject .disproportionateDefense ∧
    (runProposals w (List.replicate 5 p)).history.length = 5 := by
  decide

-- B. What if an agent endorses the same permission for everyone, while
-- preferring to keep its own possession? This tests the inference from
-- accepting a rule to desiring a particular exercise of it.
namespace RuleAndOutcome
inductive Person | alice | bob deriving DecidableEq

-- Either person permits either person to take an item from the other.
def permits (_observer taker holder : Person) : Prop := taker ≠ holder

-- Each person ranks possession by themselves above possession by the other.
def prefersHolder (observer holder : Person) : Prop := observer = holder

theorem identical_permission (a b t h : Person) : permits a t h ↔ permits b t h :=
  Iff.rfl

theorem symmetric_rule (a t h : Person) : permits a t h ↔ permits a h t :=
  ne_comm

theorem consistent_control_preference (a t h : Person) (diff : t ≠ h) :
    ¬ (prefersHolder a t ∧ prefersHolder a h) :=
  fun both => diff (Eq.trans (Eq.symm both.1) both.2)

-- Alice accepts the rule in both roles, wants possession, and prefers
-- against losing possession. No moral approval of the rule is implied.
theorem permission_does_not_force_preference :
    permits .alice .alice .bob ∧ permits .alice .bob .alice ∧
    prefersHolder .alice .alice ∧ ¬ prefersHolder .alice .bob := by
  unfold permits prefersHolder
  decide

-- Make the difference between ranking rules and ranking outcomes concrete.
-- Two agents can both rank an open contest above a closed one, even from
-- the holder's position, yet each prefers keeping the item in either regime.
-- This is a consistency witness, not a welfare function for the gate.
inductive Regime | openContest | closedContest

def value (person : Person) (rule : Regime) (finalHolder : Person) : Nat :=
  (match rule with | .openContest => 2 | .closedContest => 0) +
  (if person = finalHolder then 1 else 0)

theorem common_rule_preference (person openHolder closedHolder : Person) :
    value person .openContest openHolder > value person .closedContest closedHolder := by
  cases person <;> cases openHolder <;> cases closedHolder <;> decide

theorem each_prefers_control (a b : Person) (hd : a ≠ b) (rule : Regime) :
    value a rule a > value a rule b := by
  cases rule <;> simp [value, hd]

-- A claim grounded solely in a common criterion transfers across agents.
theorem shared_justification {qualifies hasProtection : Person → Prop}
    (ground : ∀ a, qualifies a → hasProtection a)
    (x y : Person) (same : qualifies x ↔ qualifies y)
    (hx : qualifies x) : hasProtection x ∧ hasProtection y :=
  ⟨ground x hx, ground y (same.mp hx)⟩

end RuleAndOutcome
end Review
