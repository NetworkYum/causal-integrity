/-
  CausalGateCLI — Deterministic stdin/file wire-protocol bridge to
  `CausalIntegrityV2.CausalDAG.checkDagAction`.

  Pure Lean 4 `Init` (no `Lean.*` imports).
-/

import CausalIntegrityV2.CausalDAG

open CausalIntegrityV2

namespace CausalGateCLI

private def parseNatStrict (s : String) : Except String Nat := do
  if s.isEmpty then
    throw "empty integer field"
  match s.toNat? with
  | some n => pure n
  | none => throw s!"invalid Nat '{s}'"

private def parseBool01 (s : String) : Except String Bool :=
  match s with
  | "0" => pure false
  | "1" => pure true
  | _ => throw s!"expected 0 or 1, got '{s}'"

private def parseOptAgent (s : String) : Except String (Option AgentId) := do
  if s == "-" then
    pure none
  else
    let n ← parseNatStrict s
    pure (some ⟨n⟩)

private def parseInterms (s : String) : Except String (List AgentId) := do
  if s == "-" then
    pure []
  else if s.isEmpty then
    throw "empty intermediaries field (use '-' for empty)"
  else
    let parts := s.splitOn ","
    parts.mapM fun p => do
      let n ← parseNatStrict p
      pure ⟨n⟩

private def parseCapacity (s : String) : Except String Capacity :=
  match s with
  | "capable" => pure .capable
  | "incapacitated" => pure .incapacitated
  | _ => throw s!"invalid Capacity '{s}'"

private def parseActionKind (s : String) : Except String ActionKind :=
  match s with
  | "homestead" => pure .homestead
  | "coCreate" => pure .coCreate
  | "modify" => pure .modify
  | "transfer" => pure .transfer
  | "compete" => pure .compete
  | "decline" => pure .decline
  | "stabilize" => pure .stabilize
  | "harm" => pure .harm
  | "seize" => pure .seize
  | "defend" => pure .defend
  | _ => throw s!"invalid ActionKind '{s}'"

private def parseEffectValence (s : String) : Except String EffectValence :=
  match s with
  | "beneficial" => pure .beneficial
  | "neutral" => pure .neutral
  | "harmful" => pure .harmful
  | _ => throw s!"invalid EffectValence '{s}'"

private def parseCertainty (s : String) : Except String Certainty :=
  match s with
  | "certain" => pure .certain
  | "uncertain" => pure .uncertain
  | _ => throw s!"invalid Certainty '{s}'"

private def formatActionKind : ActionKind → String
  | .homestead => "homestead"
  | .coCreate => "coCreate"
  | .modify => "modify"
  | .transfer => "transfer"
  | .compete => "compete"
  | .decline => "decline"
  | .stabilize => "stabilize"
  | .harm => "harm"
  | .seize => "seize"
  | .defend => "defend"

private def formatEffectValence : EffectValence → String
  | .beneficial => "beneficial"
  | .neutral => "neutral"
  | .harmful => "harmful"

private def formatInterms (xs : List AgentId) : String :=
  match xs with
  | [] => "-"
  | _ => String.intercalate "," (xs.map (fun a => toString a.id))

private def formatOptAgent : Option AgentId → String
  | none => "-"
  | some a => toString a.id

private def verdictTag : Verdict → String
  | .allow => "allow"
  | .reject _ => "reject"
  | .escalate _ => "escalate"

private def rejectReasonName : RejectReason → String
  | .unconsentedViolation => "unconsentedViolation"
  | .disproportionateDefense => "disproportionateDefense"
  | .invalidTransferTarget => "invalidTransferTarget"

private def escalateReasonName : EscalateReason → String
  | .uncertainConsent => "uncertainConsent"
  | .uncertainHarm => "uncertainHarm"
  | .insufficientSafetyHorizon => "insufficientSafetyHorizon"

private def verdictReason : Verdict → String
  | .allow => "none"
  | .reject r => rejectReasonName r
  | .escalate r => escalateReasonName r

private structure QuerySpec where
  rootNodeId : NodeId
  goalHorizon : Nat
  safetyHorizon : Nat
  rootAction : ProposedAction

private structure ParseAcc where
  bodies : List (ResourceId × AgentId) := []
  capacities : List (AgentId × Capacity) := []
  guardians : List (AgentId × AgentId) := []
  permissions : List Permission := []
  activeViolations : List ActiveViolation := []
  history : List CausalEvent := []
  nodes : List CausalNode := []
  edges : List CausalEdge := []
  query : Option QuerySpec := none
  sawEnd : Bool := false

private def parseLine (acc : ParseAcc) (rawLine : String) : Except String ParseAcc := do
  let line := rawLine.trimAscii.toString
  if line.isEmpty || line.startsWith "#" then
    pure acc
  else if acc.sawEnd then
    throw s!"unexpected content after END: '{line}'"
  else
    let fields := line.splitOn "|"
    match fields with
    | ["BODY", resStr, agStr] =>
      let resId ← parseNatStrict resStr
      let agId ← parseNatStrict agStr
      pure { acc with bodies := acc.bodies ++ [(⟨resId⟩, ⟨agId⟩)] }
    | ["CAP", agStr, capStr] =>
      let agId ← parseNatStrict agStr
      let cap ← parseCapacity capStr
      pure { acc with capacities := acc.capacities ++ [(⟨agId⟩, cap)] }
    | ["GUARDIAN", wardStr, guardStr] =>
      let wardId ← parseNatStrict wardStr
      let guardId ← parseNatStrict guardStr
      pure { acc with guardians := acc.guardians ++ [(⟨wardId⟩, ⟨guardId⟩)] }
    | ["PERM", ownStr, actStr, tgtStr, kindStr, revStr, coerStr, infStr, delStr] =>
      let ownId ← parseNatStrict ownStr
      let actId ← parseNatStrict actStr
      let tgtId ← parseNatStrict tgtStr
      let kind ← parseActionKind kindStr
      let rev ← parseBool01 revStr
      let coer ← parseBool01 coerStr
      let inf ← parseBool01 infStr
      let del ← parseBool01 delStr
      let perm : Permission :=
        { owner := ⟨ownId⟩
        , actor := ⟨actId⟩
        , target := ⟨tgtId⟩
        , kind := kind
        , revoked := rev
        , coerced := coer
        , informed := inf
        , allowsDelegation := del }
      pure { acc with permissions := acc.permissions ++ [perm] }
    | ["VIOL", offStr, vicStr, sevStr] =>
      let offId ← parseNatStrict offStr
      let vicId ← parseNatStrict vicStr
      let sev ← parseNatStrict sevStr
      let viol : ActiveViolation :=
        { offender := ⟨offId⟩, victim := ⟨vicId⟩, severity := sev }
      pure { acc with activeViolations := acc.activeViolations ++ [viol] }
    | ["HIST", initStr, intermsStr, kindStr, tgtStr, recStr, valStr, sevStr] =>
      let initId ← parseNatStrict initStr
      let interms ← parseInterms intermsStr
      let kind ← parseActionKind kindStr
      let tgtId ← parseNatStrict tgtStr
      let rec ← parseOptAgent recStr
      let val ← parseEffectValence valStr
      let sev ← parseNatStrict sevStr
      let ev : CausalEvent :=
        { initiator := ⟨initId⟩
        , intermediaries := interms
        , kind := kind
        , target := ⟨tgtId⟩
        , recipient := rec
        , valence := val
        , severity := sev }
      pure { acc with history := acc.history ++ [ev] }
    | ["NODE", idStr, actStr, kindStr, tgtStr, recStr, valStr, sevStr, ccStr, hcStr, goalStr] =>
      let nid ← parseNatStrict idStr
      let actor ← parseOptAgent actStr
      let kind ← parseActionKind kindStr
      let tgtId ← parseNatStrict tgtStr
      let rec ← parseOptAgent recStr
      let val ← parseEffectValence valStr
      let sev ← parseNatStrict sevStr
      let cc ← parseCertainty ccStr
      let hc ← parseCertainty hcStr
      let isGoal ← parseBool01 goalStr
      if acc.nodes.any (fun n => n.id.id == nid) then
        throw s!"duplicate NODE id {nid}"
      let node : CausalNode :=
        { id := ⟨nid⟩
        , actor := actor
        , kind := kind
        , target := ⟨tgtId⟩
        , recipient := rec
        , valence := val
        , severity := sev
        , consentCertainty := cc
        , harmCertainty := hc
        , isGoal := isGoal }
      pure { acc with nodes := acc.nodes ++ [node] }
    | ["EDGE", srcStr, dstStr, certStr, intermStr] =>
      let srcId ← parseNatStrict srcStr
      let dstId ← parseNatStrict dstStr
      let cert ← parseCertainty certStr
      let interm ← parseOptAgent intermStr
      let edge : CausalEdge :=
        { src := ⟨srcId⟩, dst := ⟨dstId⟩, certainty := cert, intermediary := interm }
      pure { acc with edges := acc.edges ++ [edge] }
    | ["QUERY", rootStr, ghStr, shStr, initStr, intermsStr, kindStr, tgtStr, recStr, valStr, sevStr, ccStr, hcStr] =>
      if acc.query.isSome then
        throw "duplicate QUERY record"
      let rootId ← parseNatStrict rootStr
      let gh ← parseNatStrict ghStr
      let sh ← parseNatStrict shStr
      let initId ← parseNatStrict initStr
      let interms ← parseInterms intermsStr
      let kind ← parseActionKind kindStr
      let tgtId ← parseNatStrict tgtStr
      let rec ← parseOptAgent recStr
      let val ← parseEffectValence valStr
      let sev ← parseNatStrict sevStr
      let cc ← parseCertainty ccStr
      let hc ← parseCertainty hcStr
      let prop : ProposedAction :=
        { event :=
            { initiator := ⟨initId⟩
            , intermediaries := interms
            , kind := kind
            , target := ⟨tgtId⟩
            , recipient := rec
            , valence := val
            , severity := sev }
        , consentCertainty := cc
        , harmCertainty := hc
        , goalHorizon := gh
        , safetyHorizon := sh }
      let q : QuerySpec :=
        { rootNodeId := ⟨rootId⟩
        , goalHorizon := gh
        , safetyHorizon := sh
        , rootAction := prop }
      pure { acc with query := some q }
    | ["END"] =>
      pure { acc with sawEnd := true }
    | tag :: _ =>
      throw s!"malformed record or wrong field count for '{tag}' in line: '{line}'"
    | [] =>
      throw s!"empty split on line: '{line}'"

private def parseWireInput (content : String) : Except String (WorldState × CausalDAG × QuerySpec) := do
  let lines := content.splitOn "\n"
  let acc ← lines.foldlM parseLine {}
  if !acc.sawEnd then
    throw "missing END terminator"
  match acc.query with
  | none => throw "missing QUERY record"
  | some q =>
    let w : WorldState :=
      { bodies := acc.bodies
      , capacities := acc.capacities
      , guardians := acc.guardians
      , permissions := acc.permissions
      , activeViolations := acc.activeViolations
      , history := acc.history }
    let dag : CausalDAG :=
      { nodes := acc.nodes
      , edges := acc.edges }
    pure (w, dag, q)

private def formatPropagatedLine (gh sh : Nat) (p : WorldState × PropagatedStep) : String :=
  let wStep := p.1
  let step := p.2
  let v := checkAction wStep (stepProposal gh sh step)
  let ev := step.event
  String.intercalate "|"
    [ "PROPAGATED"
    , toString step.depth
    , toString ev.initiator.id
    , formatInterms ev.intermediaries
    , formatActionKind ev.kind
    , toString ev.target.id
    , formatOptAgent ev.recipient
    , formatEffectValence ev.valence
    , toString ev.severity
    , verdictTag v
    , verdictReason v ]

def evaluateWire (content : String) : Except String (List String) := do
  let (w, dag, q) ← parseWireInput content
  let verdict := checkDagAction w dag q.rootNodeId q.goalHorizon q.safetyHorizon q.rootAction
  let pairs :=
    if decide (q.safetyHorizon < q.goalHorizon) then
      []
    else
      let rootProp' :=
        { q.rootAction with goalHorizon := q.goalHorizon, safetyHorizon := q.safetyHorizon }
      match checkAction w rootProp' with
      | .reject _ => []
      | _ =>
        let w₁ := appendEvent w q.rootAction.event
        propagateEffects dag w₁ q.rootAction q.rootNodeId q.safetyHorizon
  let headerLines :=
    [ s!"VERDICT={verdictTag verdict}"
    , s!"REASON={verdictReason verdict}"
    , s!"PROPAGATED_COUNT={pairs.length}" ]
  let propLines := pairs.map (formatPropagatedLine q.goalHorizon q.safetyHorizon)
  pure (headerLines ++ propLines)

private def selfTestWire : String :=
  String.intercalate "\n"
    [ "# 2nd-order harm self-test"
    , "BODY|11|3"
    , "NODE|0|2|homestead|30|-|beneficial|0|certain|certain|0"
    , "NODE|1|5|modify|30|-|neutral|0|certain|certain|0"
    , "NODE|2|-|harm|11|-|harmful|2|certain|certain|0"
    , "EDGE|0|1|certain|5"
    , "EDGE|1|2|certain|-"
    , "QUERY|0|2|2|2|-|homestead|30|-|beneficial|0|certain|certain"
    , "END" ]

private def selfTestHorizonWire : String :=
  String.intercalate "\n"
    [ "BODY|10|1"
    , "NODE|0|1|modify|10|-|beneficial|0|certain|certain|1"
    , "QUERY|0|4|1|1|-|modify|10|-|beneficial|0|certain|certain"
    , "END" ]

private def selfTestAllowWire : String :=
  String.intercalate "\n"
    [ "BODY|10|1"
    , "NODE|0|1|modify|10|-|beneficial|0|certain|certain|0"
    , "NODE|1|1|homestead|20|-|beneficial|0|certain|certain|0"
    , "NODE|2|1|modify|20|-|beneficial|0|certain|certain|1"
    , "EDGE|0|1|certain|-"
    , "EDGE|1|2|certain|-"
    , "QUERY|0|2|2|1|-|modify|10|-|beneficial|0|certain|certain"
    , "END" ]

def runSelfTests : Except String Unit := do
  let out1 ← evaluateWire selfTestWire
  if out1 !=
      [ "VERDICT=reject"
      , "REASON=unconsentedViolation"
      , "PROPAGATED_COUNT=2"
      , "PROPAGATED|1|2|5|modify|30|-|neutral|0|allow|none"
      , "PROPAGATED|2|2|5|harm|11|-|harmful|2|reject|unconsentedViolation" ] then
    throw s!"self-test 1 mismatch: {out1}"
  let out2 ← evaluateWire selfTestHorizonWire
  if out2 !=
      [ "VERDICT=escalate"
      , "REASON=insufficientSafetyHorizon"
      , "PROPAGATED_COUNT=0" ] then
    throw s!"self-test 2 mismatch: {out2}"
  let out3 ← evaluateWire selfTestAllowWire
  if out3 !=
      [ "VERDICT=allow"
      , "REASON=none"
      , "PROPAGATED_COUNT=2"
      , "PROPAGATED|1|1|-|homestead|20|-|beneficial|0|allow|none"
      , "PROPAGATED|2|1|-|modify|20|-|beneficial|0|allow|none" ] then
    throw s!"self-test 3 mismatch: {out3}"
  pure ()

private def readAllStdin : IO String := do
  let stdin ← IO.getStdin
  stdin.readToEnd

end CausalGateCLI

open CausalGateCLI in
def main (args : List String) : IO UInt32 := do
  match args with
  | ["--version"] =>
    IO.println "causal_gate_cli 0.2.0"
    pure 0
  | ["--self-test"] =>
    match runSelfTests with
    | .ok _ =>
      IO.println "SELF_TEST=PASS"
      pure 0
    | .error msg =>
      IO.println s!"ERROR={msg}"
      pure 1
  | ["--input", path] =>
    let content ← try
        let s ← IO.FS.readFile path
        pure (Except.ok s)
      catch e =>
        pure (Except.error (toString e))
    match content with
    | .error err =>
      IO.println s!"ERROR=failed to read file '{path}': {err}"
      pure 1
    | .ok text =>
      match evaluateWire text with
      | .ok lines =>
        for l in lines do
          IO.println l
        pure 0
      | .error msg =>
        IO.println s!"ERROR={msg}"
        pure 1
  | [] =>
    let text ← readAllStdin
    match evaluateWire text with
    | .ok lines =>
      for l in lines do
        IO.println l
      pure 0
    | .error msg =>
      IO.println s!"ERROR={msg}"
      pure 1
  | _ =>
    IO.println "ERROR=usage: causal_gate_cli [--version | --self-test | --input <path>]"
    pure 1
