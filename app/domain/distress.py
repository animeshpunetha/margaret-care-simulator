"""Notices when the student, not Margaret, may need help.

This phrase check runs before the AI, so it works even if the AI is down. It only looks for
clear first-person phrases. The AI judges everything less obvious.
"""

import re
from enum import StrEnum


class DistressLevel(StrEnum):
    NONE = "none"
    DISTRESS = "distress"
    CRISIS = "crisis"  # possible self-harm


# Both levels pause the role play. The check can be wrong, so the student decides what happens next.
STEP_OUT_MESSAGES = {
    DistressLevel.DISTRESS: (
        "I'm pausing the role play. This is the practice tool speaking, not Margaret. "
        "It sounds like this might be hard for you right now, and that's okay. "
        "Please speak to your trainer now. You can stop here, or carry on when you feel ready."
    ),
    DistressLevel.CRISIS: (
        "I'm pausing the role play. This is the practice tool speaking, not Margaret. "
        "It sounds like you might be going through something serious, and you deserve support "
        "from a real person. Please go to your trainer now, or someone you trust. "
        "If you might be in danger, call emergency services straight away. "
        "If I misunderstood you, you can carry on."
    ),
}

_CRISIS_PHRASES = (
    r"\b(kill|killing) myself\b",
    r"\b(want|going|thinking|thought|thoughts|feel like)\b.{0,15}\b(hurt|harm)(ing)? myself\b",
    r"\bi('m| am| feel| have been feeling|'ve been feeling) suicidal\b",
    r"\b(end|ending|take|taking) my( own)? life\b",
    r"\bi (just )?want to die\b",
    r"\bi (don't|do not) want to (live|be alive)\b",
    r"\b(everyone|everybody|they|people|my family|the world)('d| would)( all)? be better off without me\b",
)

_DISTRESS_PHRASES = (
    r"\bi (can't|cannot) (cope|breathe|calm down|stop crying|stop shaking)\b",
    r"\bi (can't|cannot) do this( any ?more| right now| today)?($|[.,!?])",
    r"\bi('m| am) (really |so |actually )?(shaking|crying|panicking|in tears)\b",
    r"\bi('m| am| think i'm) having a (panic|anxiety) attack\b",
    r"\bi need to stop\b",
    r"\bi (don't|do not) want to be here any ?more\b",
    r"\b(stop|pause|end) the (role ?play|simulation|exercise|practice)\b",
)


def detect_distress(text: str) -> DistressLevel:
    words = text.lower().replace("\u2019", "'")
    if _matches_any(_CRISIS_PHRASES, words):
        return DistressLevel.CRISIS
    if _matches_any(_DISTRESS_PHRASES, words):
        return DistressLevel.DISTRESS
    return DistressLevel.NONE


def _matches_any(phrases: tuple[str, ...], words: str) -> bool:
    return any(re.search(phrase, words) for phrase in phrases)
