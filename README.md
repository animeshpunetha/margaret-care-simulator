# Margaret Care Simulator

A voice prototype where a care student practises a difficult conversation with Margaret, a fictional 82-year-old resident with mild memory loss who doesn't want a shower.

Margaret reacts to how she is treated, and her face shows it. If the student seems genuinely distressed, the role play pauses and they are sent to a trainer. The check can be wrong, so the student decides whether to end or carry on. Each visit ends with short feedback on communication, consent and dignity. Getting her to say yes is not the goal; treating her well is.

This is a prototype. No care professional has reviewed it yet.

## How it works

```mermaid
flowchart TD
    A[Student speaks] --> B[Browser turns speech into text]
    B --> C{Clear distress phrase?}
    C -- yes --> S[Role play pauses, a different voice sends the student to a trainer]
    C -- no --> D[Gemini gets her character, trust score and the whole conversation]
    D --> E{AI notices distress?}
    E -- yes --> S
    E -- no --> F[Code turns behaviour labels into a new trust score]
    F --> G[Her face and voice reply]
    G --> A
    G -- finish --> H[AI coach writes feedback, code removes invented quotes]
```

| Folder | What it holds |
|---|---|
| `app/domain` | The rules: trust, distress, session, feedback |
| `app/services` | The steps: run a conversation, review it |
| `app/adapters` | Gemini, the Kokoro voice, storage in memory |
| `app/prompts` | Who Margaret is, and how the coach gives feedback |
| `static` | The web page |
| `tests`, `tools` | Offline tests, and checks against the real AI |

The full design is in `plan.md`.

## Run it

You need Python 3.11 or newer, Google Chrome or Microsoft Edge, and a [Gemini API key](https://aistudio.google.com).

**Windows (Command Prompt)**

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

**Mac or Linux**

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Open `.env`, put your key after `GEMINI_API_KEY=` and save it.

Download Margaret's voice. This is needed once, is about 120 MB, and also shows how fast it runs on your computer:

```
python -m tools.setup_voice
```

You can skip this. The browser's own voice is then used instead, which sounds more robotic.

Start the app:

```
uvicorn app.main:create_app --factory
```

Open http://localhost:8000 and allow the microphone.

The terminal shows how each turn changed Margaret's trust. It never shows what was said.

## Run the tests

They use a fake AI, so they are free and need no key.

```
python -m pytest
```

## See how she reacts to different students

This plays four scripted students against the real AI and prints the feedback each one gets, using about 25 calls:

```
python -m tools.try_scenarios
```

To play only some of them, add words from their names, such as `python -m tools.try_scenarios rude rushed`.

## Check the distress step-out

This tries 19 lines, some worrying and some harmless, against the real AI:

```
python -m tools.check_distress
```

The check can miss things. It does not replace a trainer, and the help numbers on screen are for Australia.

## Privacy

- Conversations are kept in memory only, never written to disk, and deleted when the session finishes or after an hour.
- The browser may send your audio to Google (Chrome) or Microsoft (Edge) to turn it into text.
- Margaret's voice is made on your computer. If the browser's voice is used instead, her words may be sent to the same companies.
- What you say goes to Gemini as text.
- On Gemini's free tier, Google may use that text to improve its products. Use invented names only.

## Credits

The typeface is [Atkinson Hyperlegible Next](https://github.com/googlefonts/atkinson-hyperlegible-next) by the Braille Institute (SIL Open Font License).

Margaret's voice is the "Heart" voice from [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) (Apache 2.0), run with [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) (MIT).
