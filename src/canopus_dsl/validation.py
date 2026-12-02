"""Semantic validation of the parsed model.

Rules come in two kinds:
- program rules: see the whole Program (e.g. duplicate pattern names)
- leaf rules:  see one expression plus the name of its owning pattern
Adding an invariant = adding one function and registering it.

The dataflow capture rules (ADR-0007/0008/0009) are split by concept, one
function per rule. Stateless element rules run as leaf rules (like the
resolution rules in ``resolve.py``); rules that carry scope state across
elements walk the branch-aware event stream (:func:`iter_branch_events`),
which keeps source order and branch boundaries. ``unused-binding`` needs no
scope at all and re-uses the flat leaf walker.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field

from canopus_dsl.checking import (
    LeafRule,
    ProgramContext,
    ProgramRule,
    iter_branch_events,
    iter_expr_leaves,
)
from canopus_dsl.constants import DATAFLOW_LABEL_PRODUCES, DATAFLOW_LABELS
from canopus_dsl.errors import Issue
from canopus_dsl.lib import ElementExpr, Pattern, Program


def _duplicate_pattern_names(ctx: ProgramContext) -> list[Issue]:
    """Check for duplicate pattern names in the program."""
    issues: list[Issue] = []
    seen: set[str] = set()
    for pattern in ctx.program.patterns:
        if pattern.name in seen:
            issues.append(
                Issue(
                    code="duplicate-pattern",
                    severity="error",
                    message=f"duplicate pattern name '{pattern.name}'",
                )
            )
        else:
            seen.add(pattern.name)
    return issues


# --- dataflow capture rules (ADR-0007, ADR-0008, ADR-0009) ---


def _literal_dataflow_value(
    node: object, pattern: Pattern, _ctx: ProgramContext
) -> list[Issue]:
    """ADR-0008: dataflow keys take a capture; a literal value is an error."""
    issues: list[Issue] = []
    if not isinstance(node, ElementExpr):
        return issues
    for condition in node.conditions:
        if condition.key in DATAFLOW_LABELS and not condition.capture:
            issues.append(
                Issue(
                    code="literal-dataflow-value",
                    severity="error",
                    message=(
                        f"dataflow key '{condition.key}' requires a capture "
                        f"(e.g. $name) in pattern '{pattern.name}'"
                    ),
                )
            )
    return issues


def _duplicate_produces(
    node: object, pattern: Pattern, _ctx: ProgramContext
) -> list[Issue]:
    """ADR-0009: at most one produces condition per element."""
    if not isinstance(node, ElementExpr):
        return []
    produces = [c for c in node.conditions if c.key == DATAFLOW_LABEL_PRODUCES]
    if len(produces) < 2:
        return []
    return [
        Issue(
            code="duplicate-produces",
            severity="error",
            message=(
                f"element has more than one produces condition "
                f"in pattern '{pattern.name}'"
            ),
        )
    ]


@dataclass
class _CaptureScope:
    """Pattern-local capture scope, alive across one pattern's walk.

    ``bound`` holds the names in scope; it is rolled back to the group entry
    at every branch exit. ``seen`` holds every name ever used and never rolls
    back, so a post-group reference to a branch-only name stays an
    ``unbound-capture`` (ADR-0007 strict roll-back).
    """

    bound: set[str] = field(default_factory=set)
    seen: set[str] = field(default_factory=set)
    _branch_stack: list[set[str]] = field(default_factory=list)

    def enter_branch(self) -> None:
        self._branch_stack.append(self.bound)
        self.bound = set(self.bound)

    def exit_branch(self) -> None:
        self.bound = self._branch_stack.pop()

    def bind(self, name: str) -> None:
        self.seen.add(name)
        self.bound.add(name)


def _capture_scope(ctx: ProgramContext) -> list[Issue]:
    """Binding discipline for captures, per pattern (ADR-0007, ADR-0009).

    A name's first in-pattern use binds; later uses are backreferences that
    must find their binder in branch-scoped scope (a binder inside a
    ``(... | ...)`` branch never escapes the group). ``produces`` binds too
    and its name must be fresh against the scope at element entry
    (``consumes = $v, produces = $v`` in one element is the legal
    in-place-mutation exception).
    """
    issues: list[Issue] = []
    for pattern in ctx.program.patterns:
        scope = _CaptureScope()
        for tag, node in iter_branch_events(pattern.sequence):
            if tag == "branch":
                scope.enter_branch()
            elif tag == "end":
                scope.exit_branch()
            elif isinstance(node, ElementExpr):
                _check_capture_element(scope, node, pattern, issues)
    return issues


def _check_capture_element(
    scope: _CaptureScope,
    element: ElementExpr,
    pattern: Pattern,
    issues: list[Issue],
) -> None:
    """Apply the scope rules to one element's conditions in list order."""
    entry_bound = scope.bound.copy()
    for condition in element.conditions:
        if not condition.capture:
            continue
        name = condition.value
        if condition.key == DATAFLOW_LABEL_PRODUCES:
            if name in entry_bound:
                issues.append(
                    Issue(
                        code="produces-already-bound",
                        severity="error",
                        message=(
                            f"produces '${name}' names a variable already "
                            f"bound in pattern '{pattern.name}'"
                        ),
                    )
                )
            else:
                scope.bind(name)
        elif name not in scope.seen:
            scope.bind(name)
        elif name not in scope.bound:
            issues.append(
                Issue(
                    code="unbound-capture",
                    severity="error",
                    message=(f"capture '${name}' unbound in pattern '{pattern.name}'"),
                )
            )


def _unused_binding(ctx: ProgramContext) -> list[Issue]:
    """ADR-0009: a produced name never consumed anywhere in the pattern is a
    dead lineage claim. Counts every capture, including inside branches that
    roll back; negative consumes count as references. Flat walk: the warning
    depends on totals per pattern, not on scope.
    """
    issues: list[Issue] = []
    for pattern in ctx.program.patterns:
        produced: set[str] = set()
        consumed: set[str] = set()
        for node in iter_expr_leaves(pattern.sequence):
            if not isinstance(node, ElementExpr):
                continue
            for condition in node.conditions:
                if not condition.capture:
                    continue
                if condition.key == DATAFLOW_LABEL_PRODUCES:
                    produced.add(condition.value)
                else:
                    consumed.add(condition.value)
        for name in sorted(produced - consumed):
            issues.append(
                Issue(
                    code="unused-binding",
                    severity="warning",
                    message=(
                        f"produced capture '${name}' is never consumed "
                        f"in pattern '{pattern.name}'"
                    ),
                )
            )
    return issues


DEFAULT_PROGRAM_RULES: tuple[ProgramRule, ...] = (
    _duplicate_pattern_names,
    _capture_scope,
    _unused_binding,
)
DEFAULT_LEAF_RULES: tuple[LeafRule, ...] = (
    _literal_dataflow_value,
    _duplicate_produces,
)


def validate(
    program: Program,
    program_rules: Iterable[ProgramRule] = DEFAULT_PROGRAM_RULES,
    leaf_rules: Iterable[LeafRule] = DEFAULT_LEAF_RULES,
) -> list[Issue]:
    """Return every invariant violation in ``program``; valid input yields [].

    ``program_rules`` see the whole model; ``leaf_rules`` get each expression
    and the name of the pattern owning it. Rule order determines output order.
    """
    return ProgramContext(program).collect(program_rules, leaf_rules)
