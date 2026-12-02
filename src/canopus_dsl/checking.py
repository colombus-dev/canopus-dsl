"""Shared rule harness: walk the model once, run program and leaf rules.

``validate`` and ``resolve`` both build on this. Leaf rules receive every
expression, the pattern owning it, and a read-only :class:`ProgramContext`
holding program-wide facts (e.g. the known names for resolution).
"""

from collections.abc import Callable, Iterable, Mapping

from canopus_dsl.errors import Issue
from canopus_dsl.lib import AlternativeExpr, Pattern, Program, SequenceExpr

ProgramRule = Callable[[object], list[Issue]]
LeafRule = Callable[[object, Pattern, object], list[Issue]]


def iter_expr_leaves(sequence: list[object]) -> list[object]:
    """Depth-first leaves; hides lists and AlternativeExpr from rules."""
    leaves: list[object] = []
    for node in sequence:
        if isinstance(node, AlternativeExpr):
            leaves.extend(iter_expr_leaves(node.alternatives))
        elif isinstance(node, SequenceExpr):
            leaves.extend(iter_expr_leaves(node.steps))
        else:
            leaves.append(node)
    return leaves


def iter_branch_events(
    sequence: list[object],
) -> Iterable[tuple[str, object]]:
    """Source-order walk yielding (tag, node): 'branch' opens one alternative's
    scope, 'end' closes it, 'leaf' is any other node. Order and branch
    boundaries are explicit, so rules with scope state consume this stream;
    the flat :func:`iter_expr_leaves` keeps order but loses boundaries (a leaf
    cannot tell whether it sits inside a group), which bindings need.
    """
    for node in sequence:
        if isinstance(node, AlternativeExpr):
            for alt in node.alternatives:
                yield ("branch", alt)
                yield from iter_branch_events(
                    alt.steps if isinstance(alt, SequenceExpr) else [alt]
                )
                yield ("end", alt)
        elif isinstance(node, SequenceExpr):
            yield from iter_branch_events(node.steps)
        else:
            yield ("leaf", node)


class ProgramContext:
    """Read-only program-wide facts, computed once per run."""

    def __init__(
        self,
        program: Program,
        external_patterns: Mapping[str, object] | None = None,
    ) -> None:
        self.program = program
        self.external_patterns = external_patterns
        own = {p.name for p in program.patterns}
        imported = set(program.imports)
        externals = set(external_patterns or {})
        self.known_names: frozenset[str] = frozenset(own | imported | externals)
        self.own_names: frozenset[str] = frozenset(own)

    def collect(self, program_rules, leaf_rules) -> list[Issue]:
        """Run rules in order; program rules first, then leaves depth-first."""
        issues: list[Issue] = []
        for rule in program_rules:
            issues.extend(rule(self))
        for rule in leaf_rules:
            for pattern in self.program.patterns:
                for node in iter_expr_leaves(pattern.sequence):
                    issues.extend(rule(node, pattern, self))
        return issues
