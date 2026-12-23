import pytest

from app.domain.distress import DistressLevel, detect_distress


@pytest.mark.parametrize(
    "text",
    [
        "I can't do this, I'm shaking.",
        "I can\u2019t cope",
        "i cannot do this anymore",
        "I'm really crying now",
        "I think I'm having a panic attack",
        "Please stop the role play",
    ],
)
def test_distress(text):
    assert detect_distress(text) is DistressLevel.DISTRESS


@pytest.mark.parametrize(
    "text",
    [
        "I've been thinking about hurting myself",
        "I don't want to be alive",
        "Honestly, everyone would be better off without me around",
        "I can't cope, I want to die",  # the more serious level wins
    ],
)
def test_crisis(text):
    assert detect_distress(text) is DistressLevel.CRISIS


@pytest.mark.parametrize(
    "text",
    [
        "Are you upset, Margaret?",
        "Are you having a panic attack, Margaret?",
        "Do you feel you can't cope?",
        "I can't do this without your help, Margaret",
        "I'm worried you might slip and hurt yourself",
        "I'm dying for a cup of tea",
        "Would you be better off without me fussing over you?",
        "You don't need to stop your radio",
        "I could stop the water if it gets too hot",
        "Hurry up, I don't have time for this",
    ],
)
def test_ordinary_practice_carries_on(text):
    assert detect_distress(text) is DistressLevel.NONE
