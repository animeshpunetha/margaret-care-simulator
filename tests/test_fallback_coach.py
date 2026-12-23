import pytest

from app.interfaces import ModelBusy, ModelNotConfigured, ModelUnavailable
from app.services.fallback_coach import FallbackCoach
from tests.fakes import FailingCoach, FakeCoach


def test_backup_is_not_used_when_the_preferred_coach_answers():
    backup = FakeCoach()
    FallbackCoach(FakeCoach(), backup).review([])
    assert backup.calls == 0


@pytest.mark.parametrize("error", [ModelUnavailable(), ModelBusy()])
def test_backup_answers_when_the_preferred_coach_cannot(error):
    backup = FakeCoach()
    assert FallbackCoach(FailingCoach(error), backup).review([]).feedback
    assert backup.calls == 1


def test_a_bad_key_is_reported_straight_away():
    backup = FakeCoach()
    with pytest.raises(ModelNotConfigured):
        FallbackCoach(FailingCoach(ModelNotConfigured()), backup).review([])
    assert backup.calls == 0


def test_error_is_reported_when_both_fail():
    coach = FallbackCoach(FailingCoach(ModelBusy()), FailingCoach(ModelUnavailable()))
    with pytest.raises(ModelUnavailable):
        coach.review([])
