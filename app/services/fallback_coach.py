"""Keeps feedback working when the preferred coach is unavailable."""

import logging
from collections.abc import Sequence

from app.domain.session import Turn
from app.interfaces import CoachReview, FeedbackCoach, ModelNotConfigured, ModelUnavailable

logger = logging.getLogger(__name__)


class FallbackCoach:
    """A FeedbackCoach that asks a second coach if the first one cannot answer."""

    def __init__(self, preferred: FeedbackCoach, backup: FeedbackCoach) -> None:
        self._preferred = preferred
        self._backup = backup

    def review(self, turns: Sequence[Turn]) -> CoachReview:
        try:
            return self._preferred.review(turns)
        except ModelNotConfigured:
            raise  # the backup would fail for the same reason
        except ModelUnavailable as error:
            logger.warning("Preferred coach unavailable, using the backup. %s", error)
            return self._backup.review(turns)
