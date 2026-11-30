# Tutorial: Write your first canopus pattern

You are an ML engineer auditing your team's notebooks for data leakage. A canopus pattern asks one question about a pipeline: **does a sequence of steps with these properties occur, in this order?** This walkthrough turns a real anti-pattern from the [catalog](./ANTIPATTERNS.md) into a runnable pattern, piece by piece. Every snippet below is a complete program you can copy, save, and run.

Setup (one-time): Python 3.10 + `uv`, grammar compiled (see the [README](../README.md)). To follow along locally, save each snippet to `first_pattern.canopus` and run:

```bash
$ uv run python main.py first_pattern.canopus
```

The model goes to stdout; diagnostics go to stderr; a clean pattern exits `0`.

## 1. Match a single step

A pipeline is a sequence of steps. The smallest pattern matches one step by its properties. Properties are `key = "value"` or `key != "value"` pairs inside brackets:

```canopus
pattern RetrainSecond = [ step = "Training" ]
```

Any pipeline containing a `Training` step matches. `!=` states the negative form: `[ step != "Evaluation" ]` matches any step that is *not* an Evaluation.

## 2. Chain steps into an order

The anti-pattern we want, catalog **1.1 Contamination**, is *retraining after inspecting results*. That is an *order* of steps, not a single one. Chain steps with `->`:

```canopus
pattern RetrainChain = [ step = "Modeling" ]
  -> [ step = "Training" ]
  -> [ step = "Prediction" ]
  -> [ step = "Evaluation" ]
```

A pipeline matches only when those four steps occur consecutively in exactly that order. That already flags the core problem: evaluating, then modelling again, but it is too strict. Real notebooks have steps in between.

## 3. Skip over the rest

Two modifiers loosen the match:

- `*` after a primary matches *any single step*: `* -> [ step = "Training" ]` matches a Training step that follows anything else.
- Multiplicity `+`/`*` repeats the primary: `[ step = "Evaluation" ]*` matches zero or more consecutive Evaluation steps; `[ step = "Evaluation" ]+` requires at least one.

The full anti-pattern reads: model, train, predict, then *any number of evaluations*, then *anything except re-entering modeling*, then a *fresh training* (a second pass at training after seeing results):

```canopus
pattern Contamination =
  [ step = "Modeling" ]
  -> [ step = "Training" ]
  -> [ step = "Prediction" ]
  -> [ step = "Evaluation" ]*
  -> [ step != "Modeling" ]*
  -> [ step = "Training" ]
```

The `[ step != "Modeling" ]*` filter allows anything between the evaluation and the retrain *except another Modelling step*, so the pattern does not accidentally match a multi-stage modelling pipeline.

This is the pattern. It is checked into the repo at [`tests/resources/tutorial_first_pattern.canopus`](../tests/resources/tutorial_first_pattern.canopus). Run it:

```bash
$ uv run python main.py tests/resources/tutorial_first_pattern.canopus
pattern name= Contamination
	-  multiplicity='1' conditions=[Condition(key='step', op='=', value='Modeling')]
	-  multiplicity='1' conditions=[Condition(key='step', op='=', value='Training')]
	-  multiplicity='1' conditions=[Condition(key='step', op='=', value='Prediction')]
	-  multiplicity='*' conditions=[Condition(key='step', op='=', value='Evaluation')]
	-  multiplicity='*' conditions=[Condition(key='step', op='!=', value='Modeling')]
	-  multiplicity='1' conditions=[Condition(key='step', op='=', value='Training')]
```

Exit code `0`: the pattern parsed clean and compiled into a model. A notebook audit later runs this model over pipeline traces to report matching notebooks.

## 4. Tighten it: anchor the pipeline

`start` and `end` anchor the match to the whole pipeline. This is useful when the anti-pattern is the *shape of the entire notebook* (see catalog 3.1, which matches notebooks with no Evaluation step at all):

```canopus
pattern ContaminationAnchored = start
  -> [ step = "Modeling" ]
  -> [ step = "Training" ]
  -> [ step = "Prediction" ]
  -> [ step = "Evaluation" ]*
  -> [ step != "Modeling" ]*
  -> [ step = "Training" ]
  -> end
```

An anchored pipeline needs at least one step between `start` and `end`. As a result, `start -> end` is a parse error.

## 5. Name and reuse

Patterns can name other patterns (defined earlier or imported), and group alternatives with `(` `|` `)`. Split the contamination check into named, reusable pieces (the order matters): a pattern body may only reference a pattern defined above it:

```canopus
pattern Trace = [ step = "Modeling" ]
  -> [ step = "Training" ]
  -> [ step = "Prediction" ]

pattern ContaminationComposed = Trace
  -> [ step = "Evaluation" ]*
  -> [ step != "Modeling" ]*
  -> [ step = "Training" ]
```

Alternatives compose an "any of these anti-patterns" triage matcher. Here, `Contamination` (from section 3) is grouped with the catalog's 1.2 `FitBeforeSplit`:

```canopus
pattern Contamination =
  [ step = "Modeling" ]
  -> [ step = "Training" ]
  -> [ step = "Prediction" ]
  -> [ step = "Evaluation" ]*
  -> [ step != "Modeling" ]*
  -> [ step = "Training" ]

pattern FitBeforeSplit = start
  -> [ step = "Data Preparation", function = "fit" ]
  -> [ step != "Data Splitting" ]*
  -> [ step = "Data Splitting" ]

pattern LeakageAny = (Contamination | FitBeforeSplit)
```

Run `LeakageAny` first to get the coarse "at-risk" subset of a corpus, then run each sub-pattern to attribute *which* leak applies. This corresponds to the catalog's own refinement workflow in section 6.

## 6. What you have not seen

- **Imports**: `import Name, Name2` shares patterns across pattern files (imports must precede all pattern definitions).
- **Full syntax rules**: full syntax rules are introduced in the [README](../README.md) *DSL syntax* section.
- **The full catalog**: covered domain is introduced as a catalog of patterns in [domain-coverage matrix](./COVERAGE_DOMAIN.md).
