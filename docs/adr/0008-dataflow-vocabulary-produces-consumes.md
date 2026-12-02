# 0008: Dataflow binding vocabulary: produces / consumes

- **Status:** Accepted
- **Date:** 2026-11-30

## Context

`0007` gives the DSL name-independent element identity. The remaining
question is how a pattern *names a step's relationship to data*. The draft
vocabulary (`reads`/`writes`) is passive — attributed labels describing the
step. Dataflow is directional: a task takes elements in and puts elements
out, and that direction is precisely what leakage patterns discriminate on
(fit consumes the full dataset, split consumes the same dataset after it).

## Decision

- Reserved dataflow keys `consumes` and `produces`, enforced in validation —
  **not** as lexer keywords. `LABEL`-shaped tokens, same parser surface as
  every other descriptor key; reservedness and value rules live in the
  validation pass, keeping the grammar additive.
- Both keys take a **capture only**: `condition: LABEL comparator CAPTURE`.
  No literal data-element values (`consumes = "X_train"` is invalid). Patterns
  are name-independent by construction; the old "literal mode" weak point
  (knowledge-base id autocomplete) is removed entirely.
- `reads`/`writes` are retired: renamed to `consumes`/`produces` throughout
  docs, plans and tests. No legacy alias is kept — the corpus is small and
  the change is mechanical.

## Alternatives considered

- **Keep `reads`/`writes` as open-world keys and add produces/consumes as
  synonyms.** Rejected: two nouns for one role; the passive reading invites
  misuse and the synonym pair would drift.
- **Lexer tokens `CONSUMES`/`PRODUCES`.** Rejected: same diagnostics as
  validation-time reservedness with a worse grammar cost (keyword conflict
  with `LABEL`, catalog re-parse churn).

## Consequences

- **Positive:** flow direction is explicit in every condition; "same element"
  claims are provable pairwise equality at consume sites.
- **Positive:** open-world flexibility stays for ambient descriptors
  (`step`, `function`, `library`) while dataflow keys get typed semantics.
- **Neutral:** validation gains reserved-key and value-shape rules for two
  keys only.
