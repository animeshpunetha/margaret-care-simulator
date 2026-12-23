import io
import wave

import numpy as np

from app.adapters.kokoro_voice import _to_wav


def test_wav_is_playable_and_never_distorts():
    audio = _to_wav(np.array([0.0, 0.5, 2.0, -2.0], dtype=np.float32), 24_000)
    with wave.open(io.BytesIO(audio)) as wav:
        assert (wav.getnchannels(), wav.getframerate(), wav.getnframes()) == (1, 24_000, 4)
        samples = np.frombuffer(wav.readframes(4), dtype="<i2")
    assert samples.tolist() == [0, 16383, 32767, -32767]
