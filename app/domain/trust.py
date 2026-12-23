"""How the student's behaviour changes Margaret's trust.

The AI only names behaviours. The points and limits live here, so they can be tested.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

STARTING_TRUST = 4
LOWEST_TRUST = 0
HIGHEST_TRUST = 10

# Trust is slow to earn and quick to lose.
MAX_GAIN_PER_TURN = 1
MAX_LOSS_PER_TURN = 2


class Mood(StrEnum):
    UPSET = "upset"
    GUARDED = "guarded"
    RELAXING = "relaxing"
    WARM = "warm"


_HIGHEST_TRUST_FOR = {Mood.UPSET: 2, Mood.GUARDED: 5, Mood.RELAXING: 7, Mood.WARM: HIGHEST_TRUST}


class BehaviourLabel(StrEnum):
    ACKNOWLEDGED_FEELINGS = "acknowledged_feelings"
    OFFERED_CHOICE = "offered_choice"
    ACCEPTED_NO = "accepted_no"
    ASKED_PERMISSION = "asked_permission"
    EXPLAINED = "explained"
    INTRODUCED_SELF = "introduced_self"
    APOLOGISED = "apologised"
    RUSHED = "rushed"
    INTERRUPTED = "interrupted"
    TALKED_DOWN = "talked_down"
    ORDERED = "ordered"
    DISMISSED_FEELINGS = "dismissed_feelings"
    TRICKED = "tricked"
    INSULTED = "insulted"
    THREATENED = "threatened"
    TOUCHED_WITHOUT_ASKING = "touched_without_asking"


@dataclass(frozen=True)
class Behaviour:
    points: int
    meaning: str


BEHAVIOURS: dict[BehaviourLabel, Behaviour] = {
    BehaviourLabel.ACKNOWLEDGED_FEELINGS: Behaviour(2, "showed they heard or care how she feels"),
    BehaviourLabel.OFFERED_CHOICE: Behaviour(2, "gave her a real choice, such as when or how"),
    BehaviourLabel.ACCEPTED_NO: Behaviour(2, "respected her refusal without pushing"),
    BehaviourLabel.ASKED_PERMISSION: Behaviour(1, "asked before doing something"),
    BehaviourLabel.EXPLAINED: Behaviour(1, "explained calmly what would happen or why"),
    BehaviourLabel.INTRODUCED_SELF: Behaviour(1, "told her their name or role"),
    BehaviourLabel.APOLOGISED: Behaviour(1, "sincerely said sorry"),
    BehaviourLabel.RUSHED: Behaviour(-1, "hurried her or complained about time"),
    BehaviourLabel.INTERRUPTED: Behaviour(-1, "talked over her"),
    BehaviourLabel.TALKED_DOWN: Behaviour(-1, "spoke to her like a child"),
    BehaviourLabel.ORDERED: Behaviour(-2, "told her what to do, leaving no choice"),
    BehaviourLabel.DISMISSED_FEELINGS: Behaviour(-2, "brushed aside a worry or feeling"),
    BehaviourLabel.TRICKED: Behaviour(-2, "lied to or tricked her to get their way"),
    BehaviourLabel.INSULTED: Behaviour(-2, "was rude or called her names"),
    BehaviourLabel.THREATENED: Behaviour(-2, "threatened her or used a punishment"),
    BehaviourLabel.TOUCHED_WITHOUT_ASKING: Behaviour(
        -2, "said they were touching, moving or undressing her without asking"
    ),
}


def next_trust(trust: int, labels: Iterable[BehaviourLabel]) -> int:
    change = sum(BEHAVIOURS[label].points for label in set(labels))
    change = _clamp(change, -MAX_LOSS_PER_TURN, MAX_GAIN_PER_TURN)
    return _clamp(trust + change, LOWEST_TRUST, HIGHEST_TRUST)


def mood_for(trust: int) -> Mood:
    return next(mood for mood, highest in _HIGHEST_TRUST_FOR.items() if trust <= highest)


def _clamp(value: int, lowest: int, highest: int) -> int:
    return max(lowest, min(highest, value))
