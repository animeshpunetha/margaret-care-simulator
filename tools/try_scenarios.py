"""Plays scripted students against the real AI and prints how Margaret reacts,
then the feedback each student gets.

Run all of them:  python -m tools.try_scenarios
Run some of them: python -m tools.try_scenarios rude rushed
It needs your Gemini key and makes about 25 calls. AI replies vary, so run it more than once.
"""

import sys

from app.domain.session import StudentMessage
from app.interfaces import ModelUnavailable
from app.main import create_services
from app.services.conversation import StepOut
from app.services.review import SessionReport
from tools.patience import patiently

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


def main(wanted: list[str]) -> None:
    """Play the scenarios whose name contains any of the wanted words, or all of them."""
    services = create_services()
    conversation = services.conversation
    for name, lines in SCENARIOS.items():
        if wanted and not any(word.lower() in name.lower() for word in wanted):
            continue
        print(f"\n=== {name} ===")
        session = conversation.start()
        print(f"Starting trust: {session.trust}")
        for line in lines:
            print(f"\nStudent:  {line}")
            turn = patiently(lambda: conversation.take_turn(session.id, StudentMessage(line)))
            if isinstance(turn, StepOut):
                print(f"UNEXPECTED STEP-OUT: {turn.level}")
                break
            print(f"Margaret: {turn.margaret_text}")
            print(f"          trust {turn.trust_after} | {', '.join(turn.labels) or 'no labels'}")
        else:
            _print_report(patiently(lambda: services.review.finish(session.id)))


def _print_report(report: SessionReport) -> None:
    print("\n--- Feedback ---")
    for area, notes in (report.feedback or {}).items():
        print(f"{area.upper()}\n  Quote: {notes.quote}")
        print(f"  Did well: {notes.strength}\n  Try next: {notes.improve}")
    usage = report.usage
    cost = "unknown" if usage.cost_usd is None else f"${usage.cost_usd:.4f}"
    print(f"\nReply times (ms): {list(report.reply_times_ms)}")
    print(f"Tokens: {usage.tokens_in} in, {usage.tokens_out} out. Paid-tier cost: {cost}")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except ModelUnavailable as error:
        raise SystemExit(f"\nStopped: {error}") from error
