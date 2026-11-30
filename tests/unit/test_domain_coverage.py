"""Domain-coverage harness (audit point 4): the anti-pattern catalog is the
intended DSL domain, so every example in ``docs/ANTIPATTERNS.md`` must parse
clean under the current grammar. A block the grammar rejects is a real gap,
not a doc typo — the verdicts live in ``docs/COVERAGE_DOMAIN.md``.

Blocks deliberately excluded from the clean-parse claim are allowlisted with
the extension they need; the allowlist is deliberately empty until a block
proves unparseable.
"""

import re
from pathlib import Path

import pytest

from canopus_dsl import parse_string

ANTIPATTERNS_DOC = Path("docs/ANTIPATTERNS.md")

# ``fenced block index -> reason it may not parse``. A block that lands here
# must also be called out in the COVERAGE_DOMAIN matrix, or the two docs drift.
NOT_EXACTLY_EXPRESSIBLE: dict[int, str] = {}


def _catalog_blocks() -> list[str]:
    """Every fenced code block in the catalog, in document order."""
    text = ANTIPATTERNS_DOC.read_text()
    blocks = re.findall(r"```[^\n]*\n(.*?)```", text, re.DOTALL)
    assert blocks, f"no fenced blocks found in {ANTIPATTERNS_DOC}"
    return blocks


_CATALOG_BLOCKS = _catalog_blocks()


@pytest.mark.parametrize(
    ("index", "block"),
    list(enumerate(_CATALOG_BLOCKS)),
    ids=[f"block-{i}" for i in range(len(_CATALOG_BLOCKS))],
)
def test_catalog_pattern_parses_clean(index: int, block: str) -> None:
    """Each catalog example is a valid program under the current grammar."""
    if index in NOT_EXACTLY_EXPRESSIBLE:
        pytest.skip(NOT_EXACTLY_EXPRESSIBLE[index])
    listener = parse_string(block)
    assert listener.errors == []


def test_catalog_blocks_are_accounted_for() -> None:
    """Every unparseable block is declared; every declaration names a real block."""
    for index, reason in NOT_EXACTLY_EXPRESSIBLE.items():
        assert 0 <= index < len(_CATALOG_BLOCKS), f"block {index} does not exist"
        assert reason, f"missing reason for block {index}"
