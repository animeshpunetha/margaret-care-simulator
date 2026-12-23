import pytest

from app.domain.feedback import AreaFeedback, FeedbackArea, without_invented_quotes

SAID = ["Come on, Margaret, hurry up!", "I\u2019ll fetch a warm towel."]


@pytest.mark.parametrize(
    ("quote", "kept"),
    [
        ("hurry up", True),
        ("Come on Margaret, hurry up", True),
        ("I'll fetch a warm towel", True),
        ("Please hurry up", False),  # a word was added
        ("fetch a war", False),  # half a word
        ("...", False),
        (None, False),
    ],
)
def test_only_real_quotes_are_kept(quote, kept):
    feedback = {FeedbackArea.DIGNITY: AreaFeedback("Good.", "Better.", quote)}
    notes = without_invented_quotes(feedback, SAID)[FeedbackArea.DIGNITY]
    assert notes == AreaFeedback("Good.", "Better.", quote if kept else None)
