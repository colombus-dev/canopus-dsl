# Domain coverage for the Canopus DSL

> Important Note: this catalog is currently a draft/placeholder with synthetic patterns. It will be updated after discussions with experts

**Question:** can the canopus DSL state every anti-pattern the domain calls for? The intended domain is the
catalog in [ANTIPATTERNS.md](./ANTIPATTERNS.md).

**Method:** each fenced example block in the catalog is parsed with the current grammar. The check is mechanical, not a doc exercise: the
parametrized suite in [`tests/unit/test_domain_coverage.py`](../tests/unit/test_domain_coverage.py) parses every block on every run. A block the grammar rejected would fail the suite, and would be listed here as a gap.

> This catalog and associated test prove parseability, not that matches are *semantically* correct on real profiles. For this reason, collecting feedback from experts is required.

## Matrix

| # | Anti-pattern (catalog) | Example pattern | Verdict |
|---|---|---|---|
| 1.1 | Train/test contamination (retrain after inspection) | `Contamination` | Expressible |
| 1.2 | Preprocessing fit before the split | `FitBeforeSplit` | Expressible but needs `Data Splitting` step category to bind |
| 1.3 | Target leakage via target-aware encoding | `TargetLeakage` | Expressible |
| 2.1 | Scaling before outlier detection (both orderings) | `ScaleBeforeOutlierRemoval`, `OutlierBeforeScale` | Expressible |
| 2.2 | Pipeline jungle / tangled stages | `NotDataPrep`, `PipelineJungle` (pattern reuse) | Expressible |
| 2.3 | Modeling masquerading as Data Preparation | `SuspiciousLibraryCallInModeling` | Expressible but needs `library` profiling function |
| 3.1 | No Evaluation step at all | `NoEvaluation` (negative match via `start`/`end` + `!=`) | Expressible |
| 3.2 | Submit-without-evaluate | `PredictionWithoutPriorEvaluation` | Expressible |
| 3.3 | Evaluation on training data only | `EvalWithoutSplit` | Expressible but needs `Data Splitting` step added to the `step` taxonomy |
| 4.1 | Tuning step touching held-out data | `TuneAfterEvaluation` | Expressible but needs `function` profiling function (for `GridSearchCV`) |
| 5.1 | Missing bias mitigation despite sensitive handling | `SensitiveFeatureNoMitigation` (illustrative) | Partially expressible but needs positive sensitive-attribute condition + negation, done in Colombus as set-subtraction of two patterns |
| 5.2 | Library lock-in check | `NnablaMitigation`, `SklearnMitigation` | Expressible |
| 6 | Anti-pattern score meta-pattern | `AntiPatternAny` (imports + alternation) | Expressible |

## Gaps

The DSL stayed out of the XSLT trap (see `docs/adr/000x-dataflow-pattern-variables.md`):
conditions are conjunctive equality/inequality on step descriptors, one
descriptor role per value. The catalog pushes against that boundary in two
places. The boundary itself is audit point 3 (an explicit README *non-goals*
section, not yet written); the dataflow ADR (`docs/adr/000x-dataflow-pattern-variables.md`)
already states matching stays equality on bound values, with no computation.

1. **Dataflow**: Most of the patterns in the catalog require to use dataflow for proper bad practices caracterization. For instance, patterns addressing data leakage often require to track the variables used (e.g., same dataframe used in fit and score)

1. **Some patterns need set-substraction for the final result** (5.1). Canopus's bracket conditions only express conjunctive equality/inequality per single step, so the precise 5.1 check "sensitive feature handled, but no mitigation step anywhere" cannot be written as one pattern and must instead be composed in Colombus as the set subtraction match(SensitiveHandled) − match(HasMitigation), where each half is an expressible pattern.
