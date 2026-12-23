# Margaret Care Simulator

A voice prototype where a care student practises a difficult conversation with Margaret, a fictional 82-year-old resident with mild memory loss who doesn't want a shower.

**Status:** Phase 4 of 6. Margaret reacts to how you treat her, the role play stops if the student seems genuinely distressed, and each session ends with short feedback and its cost. See `plan.md` for what comes next.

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
