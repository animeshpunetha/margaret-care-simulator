"""Margaret's voice, made on this computer by the free Kokoro model."""

import io
import logging
import wave
from pathlib import Path
from threading import Lock

import numpy as np
from kokoro_onnx import Kokoro

from app.interfaces import VoiceUnavailable

MODEL_FILE = "kokoro-v1.0.int8.onnx"
VOICES_FILE = "voices-v1.0.bin"

VOICE = "af_heart"
LANGUAGE = "en-us"
SPEED = 0.85  # she takes her time

logger = logging.getLogger(__name__)


class KokoroVoice:
    def __init__(self, model_folder: Path) -> None:
        self._kokoro = _load(model_folder)
        self._one_at_a_time = Lock()
        if self._kokoro is not None:
            self.speak("Hello.")  # the first call is slow, so make it before anyone is waiting

    def speak(self, text: str) -> bytes:
        if self._kokoro is None:
            raise VoiceUnavailable("Kokoro is not set up")
        with self._one_at_a_time:
            samples, sample_rate = self._kokoro.create(
                text, voice=VOICE, speed=SPEED, lang=LANGUAGE
            )
        return _to_wav(samples, sample_rate)


def _load(model_folder: Path) -> Kokoro | None:
    model, voices = model_folder / MODEL_FILE, model_folder / VOICES_FILE
    if not (model.exists() and voices.exists()):
        logger.warning("Using the browser's voice. For a better one: python -m tools.setup_voice")
        return None
    return Kokoro(str(model), str(voices))


def _to_wav(samples: np.ndarray, sample_rate: int) -> bytes:
    pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm.tobytes())
    return buffer.getvalue()
