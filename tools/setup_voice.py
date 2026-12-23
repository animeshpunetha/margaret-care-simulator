"""Downloads Margaret's voice (about 120 MB, once) and times it on this computer.

Run with: python -m tools.setup_voice
"""

import hashlib
import io
import shutil
import time
import urllib.request
import wave
from pathlib import Path

from app.adapters.kokoro_voice import MODEL_FILE, VOICES_FILE, KokoroVoice
from app.config import MODEL_FOLDER

SOURCE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
CHECKSUMS = {
    MODEL_FILE: "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
    VOICES_FILE: "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}
TEST_LINES = (
    "Oh, hello dear.",
    "That is a relief to hear, thank you.",
    "I just find that bathroom rather drafty, and it puts me on edge.",
)


def main() -> None:
    MODEL_FOLDER.mkdir(exist_ok=True)
    for name, checksum in CHECKSUMS.items():
        _download(MODEL_FOLDER / name, checksum)
    _time_voice()


def _download(target: Path, checksum: str) -> None:
    if target.exists() and _checksum(target) == checksum:
        print(f"Already here: {target.name}")
        return
    print(f"Downloading {target.name} ...")
    partial = target.with_suffix(".part")
    with urllib.request.urlopen(SOURCE + target.name) as response, partial.open("wb") as file:
        shutil.copyfileobj(response, file)
    if _checksum(partial) != checksum:
        partial.unlink()
        raise SystemExit(f"{target.name} did not download correctly. Please run this again.")
    partial.replace(target)


def _checksum(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def _time_voice() -> None:
    voice = KokoroVoice(MODEL_FOLDER)
    print("\nSpeed on this computer:")
    for line in TEST_LINES:
        started = time.perf_counter()
        audio = voice.speak(line)
        took = time.perf_counter() - started
        with wave.open(io.BytesIO(audio)) as wav:
            length = wav.getnframes() / wav.getframerate()
        print(f"  {took:.1f} s to make {length:.1f} s of speech: {line}")


if __name__ == "__main__":
    main()
