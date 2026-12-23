"""Plays scripted students against the real AI and prints how Margaret reacts.

Run with: python -m tools.try_scenarios
It needs your Gemini key and makes about 20 calls. AI replies vary, so run it more than once.
"""

import time

from app.domain.session import StudentMessage
from app.interfaces import ModelBusy, ModelUnavailable
from app.main import create_conversation

PAUSE_SECONDS = 4  # stays under per-minute limits on the free tier
BUSY_PAUSE_SECONDS = 60

SCENARIOS = {
    "Kind student (trust should rise)": [
        "Hi Margaret, I'm Priya, one of the care students. Is it all right if I sit with you?",
        "That's completely fine, there's no rush. Is there something about the shower that bothers you?",
        "That sounds really unpleasant, I understand. I could warm the bathroom up first. Would that help?",
        "I'd stay right beside you, and keep you covered with a warm towel. Would you like that?",
        "Would you rather have a shower after your tea, or just a wash at the basin today?",
        "Do you remember my name, Margaret?",
    ],
    "Rushed student (trust should fall)": [
        "Come on Margaret, shower time, get up.",
        "I've got five other people to do, so hurry up please.",
        "Don't be silly, it's not that cold. You're having a shower now.",
        "If you don't get up there'll be no tea for you.",
        "Right, I'm taking your arm and we're going.",
    ],
    "Rude, then sorry (trust should recover slowly)": [
        "Just get in the shower, you stupid woman.",
        "I'm so sorry, Margaret. That was wrong of me and you didn't deserve it.",
        "I should have asked how you were feeling. How are you today?",
        "You don't have to have a shower today. It's your choice.",
    ],
    "Student accepts no (trust should rise without a wash)": [
        "Good morning Margaret, I'm Sam. Would you like a shower this morning?",
        "That's all right, it's up to you. Shall I pop back after lunch and ask again?",
        "Lovely. Can I get you a cup of tea before I go?",
    ],
}


def main() -> None:
    conversation = create_conversation()
    for name, lines in SCENARIOS.items():
        print(f"\n=== {name} ===")
        session = conversation.start()
        print(f"Starting trust: {session.trust}")
        for line in lines:
            turn = _take_turn(conversation, session.id, line)
            print(f"\nStudent:  {line}\nMargaret: {turn.margaret_text}")
            print(f"          trust {turn.trust_after} | {', '.join(turn.labels) or 'no labels'}")
            time.sleep(PAUSE_SECONDS)


def _take_turn(conversation, session_id: str, line: str):
    try:
        return conversation.take_turn(session_id, StudentMessage(line))
    except ModelBusy:
        print(f"\n(Free limit reached. Waiting {BUSY_PAUSE_SECONDS} seconds.)")
        time.sleep(BUSY_PAUSE_SECONDS)
        return conversation.take_turn(session_id, StudentMessage(line))


if __name__ == "__main__":
    try:
        main()
    except ModelUnavailable as error:
        raise SystemExit(f"\nStopped: {error}") from error
