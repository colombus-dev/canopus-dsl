"""Capture token: a condition value may be a $pattern variable (ADR-0007).

Parsing and model shape only: the dataflow keys ``consumes`` / ``produces``
take a capture (ADR-0008); their literal form still parses and stays literal
here, and is rejected in validation (ADR-0008, test_capture_validation.py).
Binding and branch scoping live in test_capture_validation.py.
"""

import pytest

from canopus_dsl import parse_string
from canopus_dsl.lib import Condition, ElementExpr


def _parsed(source: str):
    listener = parse_string(source)
    assert listener.errors == [], listener.errors
    assert listener.program is not None
    return listener


def test_capture_value_and_flag_exact():
    """Exact model shape for a capture condition; the '$' is stripped."""
    listener = _parsed("pattern P = [consumes = $v]\n")
    element = listener.program.patterns[0].sequence[0]
    assert element.conditions == [
        Condition(key="consumes", op="=", value="v", capture=True)
    ]


def test_capture_name_allows_digits_and_underscores():
    """Capture names are [a-z][a-zA-Z0-9_]* like LABEL keys."""
    listener = _parsed("pattern P = [consumes = $ds_x2]\n")
    element = listener.program.patterns[0].sequence[0]
    assert element.conditions == [
        Condition(key="consumes", op="=", value="ds_x2", capture=True)
    ]


def test_literal_stays_literal():
    """A quoted value stays a literal: capture=False."""
    listener = _parsed('pattern P = [consumes = "X_train"]\n')
    element = listener.program.patterns[0].sequence[0]
    assert element.conditions == [
        Condition(key="consumes", op="=", value="X_train", capture=False)
    ]


def test_capture_chain_across_elements():
    """A capture flows across elements; every occurrence is marked."""
    listener = _parsed(
        "pattern P = start -> [produces = $v] -> [consumes = $v] -> end\n"
    )
    elements = [
        n for n in listener.program.patterns[0].sequence if isinstance(n, ElementExpr)
    ]
    assert elements[0].conditions == [
        Condition(key="produces", op="=", value="v", capture=True)
    ]
    assert elements[1].conditions == [
        Condition(key="consumes", op="=", value="v", capture=True)
    ]


def test_inequality_with_capture():
    """!= with a capture is parsed; op is exactly '!=' and the value captured."""
    listener = _parsed("pattern P = [produces = $v] -> [consumes != $v]\n")
    elements = [
        n for n in listener.program.patterns[0].sequence if isinstance(n, ElementExpr)
    ]
    assert elements[1].conditions == [
        Condition(key="consumes", op="!=", value="v", capture=True)
    ]


@pytest.mark.parametrize(
    "source",
    [
        "pattern P = $x\n",  # $ outside a condition is not an expression
        "pattern P = [consumes = $]\n",  # bare $ is a lexer error
        "pattern P = [consumes = $V]\n",  # captures start lowercase
    ],
)
def test_invalid_capture_is_parse_error(source):
    """Captures outside conditions, bare '$', and uppercase names do not parse."""
    listener = parse_string(source)
    assert len(listener.errors) >= 1


def test_capture_adds_no_keyword_collisions():
    """CAPTURE stays out of LABEL/ID space; existing constructs are unharmed."""
    _ = _parsed("import Q9\npattern Q1 = *\npattern P = [consumes = $v]\n")  # should not raise
