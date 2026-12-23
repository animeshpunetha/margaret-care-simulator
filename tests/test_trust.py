import pytest

from app.domain.trust import BEHAVIOURS, BehaviourLabel as Label, next_trust


@pytest.mark.parametrize(
    ("trust", "labels", "expected"),
    [
        (4, [], 4),
        (4, [Label.EXPLAINED], 5),
        (4, [Label.OFFERED_CHOICE, Label.ACCEPTED_NO], 5),  # slow to earn
        (4, [Label.RUSHED], 3),
        (4, [Label.ORDERED, Label.THREATENED], 2),  # quick to lose
        (4, [Label.RUSHED, Label.RUSHED], 3),  # a repeated label counts once
        (4, [Label.EXPLAINED, Label.RUSHED], 4),  # good and bad balance out
        (10, [Label.EXPLAINED], 10),
        (1, [Label.ORDERED], 0),
    ],
)
def test_next_trust(trust, labels, expected):
    assert next_trust(trust, labels) == expected


def test_every_label_has_points_and_a_meaning():
    assert set(BEHAVIOURS) == set(Label)
