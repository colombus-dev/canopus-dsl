# 0007: Dataflow via pattern variables (capture + backreference)

- **Status:** Accepted
- **Date:** 2026-11-23

## Context

Descriptor keys support only control-flow reasoning: "what data does this
task touch" is invisible, and leakage anti-patterns are control-flow
disguises. Literal variable names are unstable in notebooks (`X` is
reassigned, reused, shadowed), so a `reads = "X_train"` condition works
only when the author already knows the exact knowledge-base id. Leakage
detection needs a name-independent statement: *"the same data element
touched here is touched again there."*

## Decision

- New token `CAPTURE : '$' [a-z][a-zA-Z0-9_]*` (`$` appears nowhere else in
  the lexer); a condition value may be a capture:
  `condition: LABEL comparator CAPTURE`.
- First occurrence of `$v` in a pattern **binds** the `DataElement` that
  matched; every later occurrence is a **backreference** constraining the
  match to the same element. `!= $v` gives negative dataflow assertions.
- Scope is pattern-local and branch-scoped: pre-group bindings carry into
  every `(...|...)` branch, bindings made inside a branch never escape the
  group, and a backreference to a name not bound in its scope is an
  `unbound-capture` error.
- This repo parses, models and validates only. Matching semantics,
  `DataElement` lineage, `π_dataflow` def-use profiling and SQL compilation
  are a documented extraction contract (`../dataflow.md`) for the Colombus
  toolchain — never implemented here.

## Alternatives considered

- **Descriptor keys with literal values only (`reads = "X_train"`).**
  Rejected as the sole mechanism: breaks under renaming/reassignment and
  requires knowledge-base autocomplete the DSL author may not have. Retained
  nowhere — the vocabulary ADR (`0008`) removes literal data-element values
  entirely.
- **Dedicated reachability connective `~>`.** Powerful but requires graph
  reachability in the match engine; capture + backreference covers the common
  case. Deferred — see `0010`.

## Consequences

- **Positive:** leakage detection becomes name-independent and precise at the
  pattern level.
- **Positive:** repo/toolchain split is explicit — the language is ready now,
  the data that fires these patterns is a Colombus deliverable.
- **Negative:** matching behavior cannot be tested in-repo — golden tests pin
  the model and validation, not match outcomes.
- **Neutral:** the model grows `Condition.capture`.

## Confidence

Medium. The language side is fully specified; the value depends on the
not-yet-built extraction pass, so the contract may need adjustment once real
`π_dataflow` output exists.
