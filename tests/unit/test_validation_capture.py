"""Dataflow capture validation: bindings, branch scoping, arity (ADR-0007/0009).

Semantics (ADR-0007, ADR-0009):
- Pattern-local scope, left-to-right. The first in-pattern occurrence of a
  name binds; every later occurrence is a backreference and must find its
  binder in branch-scoped scope (a binder inside a branch never escapes it).
- ``produces``: at most one per element, and the name must be fresh against
  the scope at element entry; ``consumes = $v, produces = $v`` in the same
  element is the legal in-place-mutation exception.
- ``unused-binding``: a produced name never consumed anywhere in the pattern
  (negative consumes count as references) is a dead lineage claim.
- ADR-0008: ``consumes``/``produces`` take a capture only; a literal value on
  a dataflow key is an error.
"""

import pytest

from canopus_dsl import parse_string
from canopus_dsl.validation import validate

# Legal programs: parse clean and validate without any issue.
VALID_PROGRAMS = [
    # valid bind -> backref chain (proposal flagship, renamed per ADR-0008)
    (
        'pattern C = start -> [step = "Evaluation", consumes = $v]'
        ' -> [step != "Modeling"]*'
        ' -> [step = "Training", consumes = $v]\n'
    ),
    # a lone first use binds (ADR-0009 TuneAfterEvaluation shape)
    "pattern P = [consumes = $v]\n",
    # same-element in-place mutation (ADR-0009 exception)
    "pattern P = [consumes = $v, produces = $v]\n",
    # same-branch chain is legal
    "pattern P = ([consumes = $v] -> [consumes = $v]) -> end\n",
    # pre-group binding carries into every branch
    'pattern P = [produces = $v] -> ([consumes = $v] | [step = "X"]) -> end\n',
    # negative backreferences are legal; they count as references (ADR-0009)
    "pattern P = [produces = $v] -> [consumes != $v]\n",
    "pattern P = [produces = $v] -> [consumes != $v]*\n",
    # a binding made before a group stays visible inside nested group branches
    (
        'pattern P = [produces = $v]'
        ' -> (([consumes = $v] | [step = "X"]) | [consumes = $v]) -> end\n'
    ),
    # scopes are pattern-local: same name in two patterns, no coupling
    "pattern A = [consumes = $v]\npattern B = [consumes = $v]\n",
    # retired reads/writes are plain open-world keys, no legacy enforcement
    'pattern P = [reads = "X_train", writes = $v, consumes = $v]\n',
]


@pytest.mark.parametrize(
    "source", VALID_PROGRAMS, ids=[f"valid_{i}" for i in range(len(VALID_PROGRAMS))]
)
def test_valid_capture_programs(source):
    """Legal capture programs validate clean."""
    listener = parse_string(source)
    assert listener.errors == [], listener.errors
    assert validate(listener.program) == []


# (source, expected issue codes in order, severity of the first issue).
EXACT_ERROR_CASES = [
    # a binding made inside a group branch never escapes it (ADR-0007)
    (
        """pattern P = ([consumes = $v] | [produces = $v])
         -> [consumes = $v] -> end\n""",
        ["unbound-capture"],
        "error",
    ),
    # dataflow keys take captures only (ADR-0008)
    ('pattern P = [consumes = "X_train"]\n', ["literal-dataflow-value"], "error"),
    # a produces name must be fresh against the scope (ADR-0009)
    (
        "pattern P = [consumes = $v] -> [produces = $v]\n",
        ["produces-already-bound"],
        "error",
    ),
    # a produced name never consumed is a dead lineage claim (ADR-0009)
    ("pattern P = [produces = $v]\n", ["unused-binding"], "warning"),
    # a top-level produces after a branch (re)binds a branch-seen name: it is
    # fresh against scope at element entry, so only $w (produced, never
    # consumed) warns (regression pin for the produces-after-branch fix)
    (
        """pattern P = ([produces = $v] | [produces = $w])
         -> [produces = $v] -> [consumes = $v]\n""",
        ["unused-binding"],
        "warning",
    ),
]


@pytest.mark.parametrize(
    "source,expected_codes,severity",
    EXACT_ERROR_CASES,
    ids=[f"exact_{i}" for i in range(len(EXACT_ERROR_CASES))],
)
def test_dataflow_error_codes(source, expected_codes, severity):
    """Cases with a known, exact issue-code list."""
    listener = parse_string(source)
    assert listener.errors == [], listener.errors
    issues = validate(listener.program)
    assert [i.code for i in issues] == expected_codes
    assert issues[0].severity == severity


# (source, codes that must be reported; incidental warnings may be present too).
SUBSET_ERROR_CASES = [
    # at most one produces per element (ADR-0009); $a/$b also warn as unused
    ("pattern P = [produces = $a, produces = $b]\n", {"duplicate-produces"}),
    # at-most-one counts literal produces conditions too (ADR-0008 + ADR-0009)
    (
        'pattern P = [produces = "X", produces = $v]\n',
        {"duplicate-produces", "literal-dataflow-value"},
    ),
]


@pytest.mark.parametrize(
    "source,expected_codes",
    SUBSET_ERROR_CASES,
    ids=[f"subset_{i}" for i in range(len(SUBSET_ERROR_CASES))],
)
def test_dataflow_error_subset(source, expected_codes):
    """Cases asserting the mandatory codes while tolerating incidental ones."""
    listener = parse_string(source)
    assert listener.errors == [], listener.errors
    codes = {i.code for i in validate(listener.program)}
    assert expected_codes <= codes
