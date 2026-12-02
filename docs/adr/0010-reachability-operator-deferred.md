# 0010: Defer the `~>` dataflow-reachability operator

- **Status:** Accepted
- **Date:** 2026-11-30
- **Companion decision:** `0007` (capture + backreference).

## Context

Capture + backreference (`0007`) expresses *pairwise* element identity: the
same element consumed here is consumed there. Some leakage shapes are
*transitive* instead — the data read by tuning is derived through a chain of
steps from the split's held-out child, or flows out one branch and into
another (fan-out: one matrix multiply feeding two models). The draft's
vocabulary considered a dedicated connective for exactly that:

```
[ step = "Evaluation", produces = $v ] ~> [ step = "Modeling", consumes = $w ]
```

where `~>` means "reachable along producer→consumer lineage edges", not
"adjacent in the step sequence".

## Decision

- The `~>` operator is **deferred** — not implemented, documented as the
  intended extension point for flow-wise claims.
- `~>` changes the matching automaton from sequence-regex to graph
  reachability, and requires lineage edges with direction; capture +
  backreference covers the common, pairwise case, and materializing the
  transitive closure at extraction costs O(n²) per notebook before any match
  runs. Neither cost is justified by today's catalog.
- Revisit trigger: the first catalogued pattern whose claim is transitive or
  fan-out and cannot be stated as pairwise equality.

## Alternatives considered

- **Implement `~>` now.** Rejected: engine change plus lineage-direction
  contract before the extraction pass exists to satisfy it — building a
  matcher feature on unbuilt data.
- **Extraction-time closure materialization.** Rejected: O(n²) lineage
  descriptors per notebook, and closure still cannot express *direction*
  (produced by X, consumed by Y) without the edge model `~>` implies.

## Consequences

- **Positive:** pairwise claims are testable and precise; the language never
  over-promises flow-wise reasoning.
- **Negative:** arbitrary-depth and fan-out claims remain out of reach until
  revisiting; patterns needing them must encode chains as explicit
  intermediate binds (finite, verbose).
