import pytest

from app.domain.trust import HIGHEST_TRUST, LOWEST_TRUST
from app.prompts.margaret import LABELS_FOR_AI, build_instructions


def test_mood_follows_trust():
    assert "you are upset" in build_instructions(2)
    assert "polite but guarded" in build_instructions(3)
    assert "you feel safe" in build_instructions(8)


@pytest.mark.parametrize("trust", range(LOWEST_TRUST, HIGHEST_TRUST + 1))
def test_every_trust_level_has_complete_instructions(trust):
    instructions = build_instructions(trust)
    assert "{" not in instructions
    assert all(label in instructions for label in LABELS_FOR_AI)
