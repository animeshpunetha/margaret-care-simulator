"""Margaret, played by Gemini."""

from collections.abc import Sequence

from pydantic import BaseModel, field_validator

from app.adapters.gemini_client import GeminiClient, Message
from app.domain.distress import DistressLevel
from app.domain.session import StudentMessage, Turn
from app.domain.trust import BehaviourLabel
from app.interfaces import ResidentReply
from app.prompts.margaret import LABELS_FOR_AI, OPENING_LINE, SCENE, build_instructions


class MargaretAnswer(BaseModel):
    """The shape Gemini must answer in. It judges first and replies last."""

    student_distress: DistressLevel
    labels: list[BehaviourLabel]
    reply: str

    @field_validator("reply")
    @classmethod
    def _must_say_something(cls, reply: str) -> str:
        if not reply.strip():
            raise ValueError("reply is empty")
        return reply.strip()


class GeminiResident:
    def __init__(self, client: GeminiClient, model: str) -> None:
        self._client = client
        self._model = model

    def reply(
        self, history: Sequence[Turn], message: StudentMessage, trust: int
    ) -> ResidentReply:
        completion = self._client.complete(
            model=self._model,
            instructions=build_instructions(trust),
            messages=_build_messages(history, message),
            answer_type=MargaretAnswer,
        )
        return ResidentReply(
            text=completion.answer.reply,
            labels=tuple(label for label in completion.answer.labels if label in LABELS_FOR_AI),
            distress=completion.answer.student_distress,
            tokens_in=completion.tokens_in,
            tokens_out=completion.tokens_out,
        )


def _build_messages(history: Sequence[Turn], message: StudentMessage) -> list[Message]:
    """The AI has no memory between calls, so every call carries the whole conversation."""
    messages = [Message("user", SCENE), Message("model", OPENING_LINE)]
    for turn in history:
        messages.append(Message("user", turn.student_text))
        messages.append(Message("model", turn.margaret_text))
    messages.append(Message("user", _with_voice_notes(message)))
    return messages


def _with_voice_notes(message: StudentMessage) -> str:
    notes = []
    if message.interrupted:
        notes.append("(They talked over you.)")
    if message.spoken_fast:
        notes.append("(They spoke very fast. Some people do, so this alone is not rushing you.)")
    return " ".join([*notes, message.text])
