"""Golden dataflow contract: exact Condition shapes on real patterns (P3.4).

Every row must satisfy parse-clean, validate-clean and resolve-clean, and its
exact ``Condition`` list in source order. Vocabulary per ADR-0008: the
descriptor keys are ``consumes`` / ``produces`` (captures only); ``reads`` /
``writes`` are retired — plain open-world keys that keep literal values, with
no vocabulary enforcement. A failing row here indicts an earlier task
(golden regression pinning), not the dataflow validation itself.
"""

import pytest

from canopus_dsl import parse_string
from canopus_dsl.lib import ElementExpr
from canopus_dsl.resolve import resolve
from canopus_dsl.validation import validate

# (key, op, value, capture) in source order per ElementExpr.
GOLDENS = [
    (
        "FitBeforeSplit",
        # proposal's flagship: split consumes what fit produced; step-gap condition is ambient literal
        """pattern FitBeforeSplit = [step = "Fit", produces = $v]
         -> [step != "Data Splitting"]*
         -> [step = "Data Splitting", consumes = $v]\n""",
        [
            [("step", "=", "Fit", False), ("produces", "=", "v", True)],
            [("step", "!=", "Data Splitting", False)],
            [("step", "=", "Data Splitting", False), ("consumes", "=", "v", True)],
        ],
    ),
    (
        "DataFlowContamination",
        """pattern DataFlowContamination = start -> [step = \"Evaluation\", consumes = $v]
         -> [step != "Modeling"]*
         -> [step = "Training", consumes = $v]\n""",
        [
            [("step", "=", "Evaluation", False), ("consumes", "=", "v", True)],
            [("step", "!=", "Modeling", False)],
            [("step", "=", "Training", False), ("consumes", "=", "v", True)],
        ],
    ),
    (
        "ProducesConsumesSplit",
        # the canonical descriptor flow: one element produces, a later one consumes
        "pattern ProducesConsumesSplit = start -> [produces = $df] -> [consumes = $df] -> end\n",
        [
            [("produces", "=", "df", True)],
            [("consumes", "=", "df", True)],
        ],
    ),
    (
        "LiteralOnRetiredKey",
        # retired writes key is open-world: literal value stays literal, validates clean
        """pattern FitOnFullDataset = start -> [step = "Data Preparation",
         function = "fit", writes = "d_scaled_full"] -> end\n""",
        [
            [
                ("step", "=", "Data Preparation", False),
                ("function", "=", "fit", False),
                ("writes", "=", "d_scaled_full", False),
            ],
        ],
    ),
    (
        "OpenWorldKeys",
        # retired reads/writes are plain keys: literals legal, no dataflow enforcement
        'pattern W = [reads = "X_train"]+ -> [writes = "y_pred"]\n',
        [
            [("reads", "=", "X_train", False)],
            [("writes", "=", "y_pred", False)],
        ],
    ),
    (
        "NegativeAssertion",
        # negative consume is a reference; passes validation (see unused-binding)
        "pattern DeadWrite = [produces = $v] -> [consumes != $v]*\n",
        [
            [("produces", "=", "v", True)],
            [("consumes", "!=", "v", True)],
        ],
    ),
]


@pytest.mark.parametrize("name,source,expected_conditions", GOLDENS, ids=[g[0] for g in GOLDENS])
def test_golden_dataflow_compliance(name, source, expected_conditions):
    """Golden pattern: parse, validate and resolve clean with exact conditions."""
    listener = parse_string(source)
    assert listener.errors == [], listener.errors
    assert listener.program is not None
    assert validate(listener.program) == [], validate(listener.program)
    assert resolve(listener.program) == [], resolve(listener.program)

    elements = [
        n for n in listener.program.patterns[0].sequence if isinstance(n, ElementExpr)
    ]
    actual = [
        [(c.key, c.op, c.value, c.capture) for c in element.conditions]
        for element in elements
    ]
    assert actual == expected_conditions
