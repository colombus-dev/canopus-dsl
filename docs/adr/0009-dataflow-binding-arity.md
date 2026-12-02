# 0009: Binding arity — at-most-one produces, repeatable consumes

- **Status:** Accepted
- **Date:** 2026-11-30

## Context

`0008` defines the vocabulary; this ADR settles how many bindings each
element may carry. The stress case is a split step: `train_test_split`
emits four elements, `KFold` emits `k` pairs. Two ways to represent that:
bind every child at the split (repeatable `produces`), or leave the split
anonymous and name children at their *consume* sites via capture equality.

A census of every dataflow pattern in the anti-pattern catalog and the
golden dataflow tests shows all of them bind at most one produced element,
and more than that never name two outputs of the same split: train-vs-test
claims are made by consume-site backrefs

```
pattern TuneAfterEvaluation = [ step = "Evaluation", consumes = $test_child ]
  -> [ step = "Modeling", consumes = $test_child ]
```

where both names bind where used, not at the split.

## Decision

- At most **one** `produces` per element (validation rule).
- `produces` names must be fresh — never bound earlier in the element or in
  scope. Duplicate or already-bound names are errors.
- Exception: `consumes = $v, produces = $v` in the *same* element is legal
  and means in-place mutation (`df -= df.mean()`).
- `consumes` is unbounded; one name may be consumed repeatedly across the
  pattern (that is the backreference's purpose, `0007`).
- New warning `unused-binding`: a produced name never referenced by any
  later `consumes` (or its negative) anywhere in the pattern is a dead
  lineage claim.

## Alternatives considered

- **Repeatable `produces` (bind every split child at the split).** Zero
  grammar cost — the condition list is already plural — but zero catalog
  demand; it would complicate validation (freshness, pairwise distinctness)
  for claims nobody writes. Rejected.
- **Single `produces` + element-role descriptors / sub-element selection**
  (`role = "test"`, `$split[2]`). Rejected: role vocabulary must be
  standardized upstream, and qualified consumption is navigational selection

## Consequences

- **Positive:** the split's many children need no lexical presence; precision
  lives where the claim is made (the consume site).
- **Positive:** validation surface is three rules (at-most-one, fresh,
  mutation exception) plus one warning.
- **Neutral:** none for the grammar — the decision is entirely in validation
  semantics.
