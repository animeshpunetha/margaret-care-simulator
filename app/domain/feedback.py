"""Feedback for the student at the end of a session."""

import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from enum import StrEnum


class FeedbackArea(StrEnum):
    COMMUNICATION = "communication"
    CONSENT = "consent"
    DIGNITY = "dignity"


@dataclass(frozen=True)
class AreaFeedback:
    strength: str | None  # None when there was nothing honest to say
    improve: str | None
    quote: str | None  # the student's own words


Feedback = dict[FeedbackArea, AreaFeedback]


def without_invented_quotes(feedback: Feedback, student_lines: Iterable[str]) -> Feedback:
    """AI can misquote people. Keep a quote only if the student really said it."""
    spoken = [_words(line) for line in student_lines]
    return {
        area: notes if _was_said(notes.quote, spoken) else replace(notes, quote=None)
        for area, notes in feedback.items()
    }


def _was_said(quote: str | None, spoken: list[str]) -> bool:
    words = _words(quote or "")
    return bool(words.strip()) and any(words in line for line in spoken)


def _words(text: str) -> str:
    """Lower-case words only, so punctuation differences don't matter but every word does."""
    plain = text.lower().replace("\u2019", "").replace("'", "")
    return f" {' '.join(re.findall(r'[^\W_]+', plain))} "
