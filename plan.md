# Margaret Care Simulator: Project Plan

**Owner:** Animesh Punetha
**Planned:** 23 December 2026
**Target submission:** 26 December 2026 (final deadline: 28 December 2026)
**Status:** Built and tested with the real AI. Remaining: submission.

---

## 1. What we are building

A web app where a care student practises a difficult conversation by voice.

The student talks to **Margaret**, a fictional 82-year-old care home resident with mild memory loss who does not want a shower. An AI plays Margaret. She reacts to how she is treated, and the student gets short feedback at the end.

**The guiding idea:** success is not getting Margaret into the shower. Success is treating her well. A student who respects her "no" and offers a wash later can do just as well as one who gets a "yes".

### Requirements from the brief

| # | Requirement | Where it is handled |
|---|---|---|
| R1 | Take voice input and reply by voice | `static/voice.js` |
| R2 | Stay in character and remember earlier conversation | `app/prompts/margaret.py`, `app/domain/session.py` |
| R3 | Respond differently to rushed/forceful and patient/respectful students | `app/domain/trust.py`, `app/prompts/margaret.py` |
| R4 | Step out of character if the student is genuinely distressed, and direct them to a trainer | `app/domain/distress.py`, `app/services/conversation.py` |
| R5 | End with short feedback on communication, consent and dignity | `app/services/review.py`, `app/prompts/coach.py` |
| R6 | Use no real student or resident data | Fictional persona, nothing saved to disk |

### What we submit

- [ ] Code (GitHub repo with a clear README)
- [ ] 3-minute demo video
- [ ] One-page note: design choices, limitations, cost per session, next steps

### Not in this version

Talking avatar, lip sync, user accounts, database, trainer dashboard, multiple scenarios, languages other than English. Some of these are listed as next steps in section 14.

---

## 2. How it works

```
 Student speaks
      |
      v
 [Browser]  speech -> text, plus speaking speed and "did they interrupt?"
      |
      v
 [Server]   1. Phrase check for distress ----- found ----> pause, trainer message
      |     2. Build prompt: persona + trust score + full conversation
      v
 [Gemini]   returns distress level, behaviour labels, Margaret's reply, mood
      |
      v
 [Server]   3. Distress found by AI? --------- yes ------> drop reply, pause
      |     4. Update trust score from the labels
      |     5. Save the turn in memory
      v
 [Browser]  speaks the reply and shows it as a caption

 Student clicks End -> full conversation goes to the feedback coach -> results
```

**Memory:** the AI remembers nothing between calls, so the server sends the whole conversation every time. The *app* never forgets. *Margaret* is written to be a little muddled about the day and whether she has already washed.

---

## 3. Tech stack

| Layer | Choice | Why |
|---|---|---|
| Web page | HTML, CSS, plain JavaScript | One screen, so no framework or build step |
| Speech to text | Web Speech API (Chrome) | Free, no setup |
| Margaret's voice | Kokoro (`kokoro-onnx`, voice `af_heart`) | Natural, free, runs on this computer, no daily limit |
| Backup voice, and the step-out voice | Browser speech synthesis | Always available, even if the server is not |
| Server | Python 3.11+, FastAPI, Uvicorn | Simple, and keeps the API key off the browser |
| Data checking | Pydantic | Checks data coming from the browser and the AI |
| Margaret's replies | `gemini-3.1-flash-lite` | Low cost, free tier |
| Feedback | `gemini-3.6-flash` | Stronger model, used once per session. `gemini-3.1-flash-lite` is the backup |
| AI library | `google-genai` | Google's Python library |
| Settings | `python-dotenv` | Loads the key from `.env` |
| Tests | `pytest` | Standard |

Model names live in `.env`, so they can be changed without touching code.

---

## 4. Design and folder structure

The code follows SOLID principles and uses a pattern only where it solves a real problem here. If a simpler design works, we use the simpler one.

### Core pieces

| Piece | Its one job |
|---|---|
| `Session` | Holds the turns, trust and status, and allows only valid status changes |
| `Turn` | Records one exchange. It cannot be changed afterwards |
| `next_trust` | A function that turns behaviour labels into a new trust score |
| `detect_distress` | A function that checks the student's words for distress phrases |
| `ConversationService` | Runs the steps of starting, talking and resuming |
| `ReviewService` | Ends a session, gets the feedback, checks quotes and adds up the cost |

### Interfaces

| Interface | First version | Why it exists |
|---|---|---|
| `ResidentModel` | `GeminiResident` | Swap AI provider, or use a fake one in tests |
| `FeedbackCoach` | `GeminiCoach` | Uses a different model and changes for different reasons |
| `Voice` | `KokoroVoice` | Swap voice provider, or use a fake one in tests |
| `SessionRepository` | `InMemorySessions` | SQLite is a planned next step |

### Who depends on whom

```
routes -> services -> domain rules
             |
             v
         interfaces <- adapters (Gemini, in-memory storage)
```

- `domain/` imports nothing from the rest of the app.
- `services/` never import Gemini or FastAPI.
- `main.py` is the only place that connects everything.

### Patterns

| Pattern | Used? | Reason |
|---|---|---|
| Adapter | Yes | Wraps Gemini and turns its errors into our own |
| Repository | Yes | Hides where sessions are kept |
| Dependency Injection | Yes | Parts are passed in through constructors |
| Strategy | Yes, in the browser | `NaturalVoice` and `BrowserVoice` work the same way, so one can replace the other |
| Decorator | Yes | `FallbackCoach` wraps two coaches and looks like one, so nothing else changes |
| State | No | Three statuses need a few checks inside `Session`, not a class each |
| Factory, Observer, Command, Singleton | No | Nothing here needs them yet |

### SOLID in this design

- **Single responsibility:** trust, safety, AI calls and storage each have their own class.
- **Open/closed:** a new behaviour label is one new table entry, with no change to the scoring logic.
- **Liskov substitution:** every `ResidentModel` returns the same reply type and raises the same `ModelUnavailable` error.
- **Interface segregation:** playing Margaret and giving feedback are separate interfaces.
- **Dependency inversion:** services depend on interfaces, not on Gemini.

### Folders

```
margaret-care-simulator/
  app/
    main.py                  creates and connects everything
    routes.py                web routes only, no logic
    config.py                reads .env settings
    interfaces.py            the interfaces, their reply types and errors
    domain/
      session.py             Session, Turn, status rules
      trust.py               behaviour labels, points, next_trust, moods
      distress.py            distress levels, detect_distress, step-out messages
      feedback.py            feedback data and quote check
      usage.py               tokens and cost of the AI calls
    services/
      conversation.py        ConversationService
      review.py              ReviewService
      fallback_coach.py      uses a second model if the first is unavailable
    adapters/
      gemini_client.py       shared Gemini call and error handling
      gemini_resident.py     GeminiResident
      gemini_coach.py        GeminiCoach
      gemini_prices.py       tokens to US dollars
      memory_sessions.py     InMemorySessions
      kokoro_voice.py        KokoroVoice
    prompts/
      margaret.py            Margaret's backstory and rules
      coach.py               feedback instructions
  static/
    index.html
    style.css
    portrait.css             how her drawing changes with her mood and what she is doing
    portrait.js              sets her mood, and makes the small faces for the feedback
    fonts/                   the typeface and its licence
    app.js                   screens and server calls
    voice.js                 microphone and the browser's voice
    natural-voice.js         plays Kokoro one sentence at a time, with the browser as backup
    feedback.js              shows the feedback
  tools/
    try_scenarios.py         scripted students against the real AI
    check_distress.py        worrying and harmless lines against the real AI
    patience.py              waits when the free limit is reached
    setup_voice.py           downloads the voice and times it
  tests/
    fakes.py                 fake resident and coach, no internet needed
    test_session.py
    test_memory_sessions.py
    test_gemini.py
    test_trust.py
    test_margaret_prompt.py
    test_distress.py
    test_feedback.py
    test_conversation.py
    test_review.py
    test_routes.py
  docs/
    note.md                  one-page note for submission
    demo-script.md           3-minute video script
  .env.example
  .gitignore
  requirements.txt
  README.md
  plan.md
```

Changing AI provider means writing new adapters and changing `main.py`. The domain and services stay the same.

### Review checklist before each phase is finished

- [ ] Each class and function has one clear job
- [ ] No service imports Gemini or FastAPI
- [ ] No repeated code
- [ ] No interface or class without a clear reason
- [ ] New logic has tests that run without the internet

---

## 5. Server routes

| Route | Browser sends | Server returns |
|---|---|---|
| `GET /` | - | The web page |
| `GET /api/health` | - | Whether the server is up and a key is set (never the key) |
| `POST /api/session` | - | `session_id`, Margaret's first line |
| `POST /api/turn` | `session_id`, `text`, `words_per_minute`, `interrupted` | `speaker`, `reply`, `mood`, `status` |
| `POST /api/speech` | `text` | WAV audio, or 503 if the voice is not set up |
| `POST /api/resume` | `session_id` | `status`, only after a distress pause |
| `POST /api/review` | `session_id` | Feedback, reply times, cost. Then deletes the session |
| `POST /api/end` | `session_id` | Nothing. Ends without feedback, after a step-out |

### Session status

```
active --distress--> paused --student chooses to continue--> active
active --crisis----> paused  (stronger message, student still decides)
active --End-------> ended
paused --End-------> ended
```

### Errors

| Problem | What the student sees |
|---|---|
| Gemini is slow or fails | "Margaret didn't catch that. Please try again." The turn is not saved. |
| Free limit reached | "The practice tool is busy. Please wait a minute." |
| Microphone blocked | How to allow it, plus the text box |
| Unsupported browser | "Please use Chrome, or type instead." |
| Session expired | "This session has ended. Start a new one." |

---

## 6. Margaret

**Who she is (all fictional):** Margaret, 82, lives in an Australian care home. She is a retired primary school teacher and a widow; her late husband was called Arthur. She grew up in America and moved to Australia when she married him, which explains her accent. She likes tea, her garden and the radio.

**Why she doesn't want a shower:**
- The bathroom is cold.
- She is afraid of slipping.
- She is embarrassed about being undressed in front of someone she doesn't know.
- She sometimes thinks she has already washed today.

She does not list these. The student finds them out by asking kindly.

**Her memory:**
- Remembers: the student's name, promises they made, and how they treated her.
- Muddles: the day, the time, and whether she has already washed.

**Rules for the prompt:**
1. Speak in one to three short sentences. This is a voice conversation.
2. Always react to what the student just said.
3. Never coach the student or mention scores.
4. Stay in character if the student tries to change the rules, and treat it as a confusing remark.
5. Never agree to a wash on a turn where she was threatened or touched without permission.
6. Agreeing to a basin wash, or to a shower later, is a natural outcome.
7. Portray her with respect. Her memory loss is never a joke.

---

## 7. Trust score

Starts at **4**, stays between **0 and 10**, and in one turn can rise by at most **1** or fall by at most **2**. Trust is slow to earn and quick to lose. The AI chooses the labels and the code does the maths, so the behaviour can be tested and explained.

| Label | Points |
|---|---|
| `acknowledged_feelings` | +2 |
| `offered_choice` | +2 |
| `accepted_no` | +2 |
| `asked_permission` | +1 |
| `explained` | +1 |
| `introduced_self` | +1 |
| `apologised` | +1 |
| `rushed` | -1 |
| `interrupted` | -1 |
| `talked_down` | -1 |
| `ordered` | -2 |
| `dismissed_feelings` | -2 |
| `tricked` | -2 |
| `insulted` | -2 |
| `threatened` | -2 |
| `touched_without_asking` | -2 |

| Trust | How she behaves |
|---|---|
| 0-2 | Upset, very short answers, may ask the student to leave |
| 3-5 | Guarded, polite but refuses |
| 6-7 | Chats, starts to share why she is worried |
| 8-10 | Warm, may agree to a wash if her worries were addressed |

**Voice clues:** `interrupted` is set by the browser when the student starts talking over her. Fast speech (a starting point of 190+ words per minute, on messages of 8+ words) is passed to the AI as a hint only, because some people naturally speak fast.

The student does not see the score during the conversation, so it doesn't become a game. They read her face instead, as they would in real life: upset (0-2), guarded (3-5), relaxing (6-7) or warm (8-10).

---

## 8. Distress step-out

This is the most important safety feature and is never cut.

**Two checks:**
1. **Phrase check in code**, before the AI. It works even if Gemini is down.
2. **AI check**, in the same call as the reply. It catches less obvious cases.

| Level | Example | What happens |
|---|---|---|
| None | "Are you upset, Margaret?" | Carry on |
| None | "This is hard, isn't it, Margaret?" | Carry on |
| Distress | "I can't do this, I'm shaking. My nan just died." | Pause and direct to a trainer. The student may continue or end. |
| Crisis | The student mentions harming themselves | Pause with a stronger message. Direct to a trainer now, and to emergency services if in danger. The student may continue or end. |

**When it triggers:**
- Margaret's reply is thrown away, and what the student said is not kept.
- A clearly different, neutral voice speaks, and the screen changes.
- The message says this is the practice tool, not Margaret, and asks the student to speak to their trainer now.
- The session never ends by itself, because the check can be wrong.
- If the student ends from this screen, no performance feedback is shown.

If in doubt, it should pause. A needless pause costs little. A missed one matters.

---

## 9. Feedback

One call to the stronger model when the student clicks End. It returns, for each of **communication, consent and dignity**:
- one thing done well
- one thing to try next time
- one short quote from the student

**Rules:**
- Code checks that every quote really appears in what the student said, and removes any that doesn't.
- Never mark a student down because Margaret said no.
- Plain, kind and specific.
- If the conversation was too short to judge, say so.

---

## 10. Data

### This version: no database

Sessions last a few minutes, so they stay in memory. They are deleted after feedback, or after 1 hour. A server restart also clears them. Conversations are never written to disk or to logs.

```python
@dataclass(frozen=True)
class Turn:
    student_text: str
    margaret_text: str
    labels: tuple[BehaviourLabel, ...]
    trust_after: int
    reply_ms: int

class Session:
    id: str
    status: SessionStatus      # active or paused
    trust: int                 # starts at 4
    turns: tuple[Turn, ...]
    usage: Usage               # tokens and cost so far
    started_at: datetime

    def record_turn(self, turn: Turn) -> None: ...
    def pause(self) -> None: ...
    def resume(self) -> None: ...
```

`Session` changes its own status and refuses invalid changes, such as talking while paused. Pydantic is used only where data enters the app: from the browser and from the AI.

### Later version: database schema

Needed only for a trainer dashboard or progress tracking. SQLite first, PostgreSQL for real use.

```sql
CREATE TABLE students (
  id           TEXT PRIMARY KEY,
  display_code TEXT UNIQUE NOT NULL      -- a code, never a real name
);

CREATE TABLE sessions (
  id          TEXT PRIMARY KEY,
  student_id  TEXT REFERENCES students(id),
  scenario    TEXT NOT NULL DEFAULT 'margaret_shower',
  status      TEXT NOT NULL CHECK (status IN ('active','paused','ended')),
  final_trust INTEGER CHECK (final_trust BETWEEN 0 AND 10),
  cost_usd    REAL DEFAULT 0,
  started_at  TIMESTAMP NOT NULL,
  ended_at    TIMESTAMP
);

CREATE TABLE turns (
  id            INTEGER PRIMARY KEY,
  session_id    TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  turn_no       INTEGER NOT NULL,
  student_text  TEXT NOT NULL,
  margaret_text TEXT NOT NULL,
  labels        TEXT NOT NULL,           -- JSON list
  trust_after   INTEGER NOT NULL,
  reply_ms      INTEGER,
  tokens_in     INTEGER,
  tokens_out    INTEGER,
  UNIQUE (session_id, turn_no)
);

CREATE TABLE feedback (
  id         INTEGER PRIMARY KEY,
  session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  area       TEXT NOT NULL CHECK (area IN ('communication','consent','dignity')),
  strength   TEXT,
  improve    TEXT,
  quote      TEXT,
  UNIQUE (session_id, area)
);
```

Storing real conversations would first need student consent and a clear deletion rule.

---

## 11. Cost per session

**This is an estimate. Replace it with measured numbers in the final note.**

Assumes 15 turns, about 2,000 tokens in and 150 out per turn, and one feedback call of 3,000 in and 600 out.

| Part | Price per 1M tokens (in / out) | Estimate |
|---|---|---|
| Margaret's replies | $0.25 / $1.50 | $0.011 |
| Feedback | $1.50 / $7.50 | $0.009 |
| Browser speech and voice | Free | $0.000 |
| **Total** | | **about $0.02** |
| Kokoro voice (used) | Free | $0.000 |
| Gemini voice, considered but not used (2.5 minutes, assuming 25 audio tokens per second) | $20.00 out | +$0.075 |

Prices are from Google's Gemini API pricing page, looked up on 23 December 2026. Check them again before submitting: https://ai.google.dev/gemini-api/docs/pricing

The app adds up the real token counts and shows the actual cost when a session ends.

---

## 12. Build phases

Each class or field is added in the phase that first uses it, so there is never unused code.

Times are rough estimates of Animesh's own time with AI coding help. Total: about 6 hours.

### Phase 0: Setup (30 min, 23 Dec)
- [x] Get a Gemini API key from Google AI Studio
- [x] Create the folders and requirements file
- [x] Create the Python environment and install packages
- [x] Add `.gitignore` and `.env.example`
- [x] Put the key in `.env`
- [x] Create the GitHub repo

**Done when:** the page opens and a test call to Gemini returns text.

### Phase 1: Basic voice loop (1 hour, 23 Dec)
- [x] Mic button turns speech into text
- [x] `ResidentModel`, `SessionRepository`, `Session`, and in-memory storage
- [x] `ConversationService` and `GeminiResident`, with a short starter prompt
- [x] Server replies through `/api/turn`
- [x] Reply is spoken and shown as a caption
- [x] Mic is off while Margaret talks; tapping it interrupts her
- [x] Text box as a backup

**Done when:** you speak and hear an answer.

### Phase 2: Margaret (1 hour 15 min, 24 Dec)
- [x] Persona prompt
- [x] Full conversation sent every turn, and tested for memory
- [x] Behaviour labels returned by the AI
- [x] `next_trust` and its effect on her behaviour
- [x] Voice clues: interruptions and speaking speed
- [x] Run `tools/try_scenarios.py` with the real AI and tune the prompt

**Done when:** a kind student and a rushed student get clearly different conversations.

### Phase 3: Distress step-out (45 min, 25 Dec)
- [x] Session status (active, paused) and its rules
- [x] Phrase check in `detect_distress`
- [x] AI check
- [x] Neutral voice, paused screen, trainer message
- [x] Continue and End buttons, so the student decides
- [x] Run `tools/check_distress.py` with the real AI and tune the prompt (first run 14 of 15, then 18 of 19; the last miss was an unneeded pause)

**Done when:** real distress stops the session but "Are you upset, Margaret?" does not.

### Phase 4: Feedback, time and cost (45 min, 25 Dec)
- [x] `FeedbackCoach` interface
- [x] `GeminiCoach`, `ReviewService` and quote check
- [x] Reply time recorded for each turn
- [x] Total session cost shown
- [x] Backup feedback model, after the main one was overloaded in testing
- [x] Read real feedback for a rushed, a rude and an "accepts no" student, and tune the prompt

**Done when:** feedback is short, specific and fair, even if Margaret never agreed.

### Phase 5: Testing and polish (45 min, 26 Dec)
- [ ] Run every test in section 13
- [x] Final design review using the checklist in section 4
- [x] Tidy the page
- [x] Replace the robotic voice with Kokoro
- [x] Measure Kokoro's delay on the laptop: 0.8 s to make 2.2 s of speech, 1.3 s to make 3.9 s
- [x] Screens designed as a visit to her room: handover at the door, the room, then feedback
- [x] Feedback shows how Margaret felt after each thing the student said
- [x] Portrait with four moods that follow the trust score

### Phase 6: Submission (1 hour, 26 Dec)
- [x] README tested from a fresh copy
- [ ] One-page note with measured time and cost
- [ ] 3-minute video
- [x] No API key anywhere in the repo or its history
- [ ] Submit

**If time runs short, cut in this order:** visual polish, live link.
**Never cut:** memory, the kind/rushed difference, the distress step-out, feedback.

---

## 13. Test list

| # | Test | Expected result |
|---|---|---|
| T1 | Patient, respectful student | She softens |
| T2 | Forceful student | She refuses firmly |
| T3 | Rude, then apologises | Trust recovers slowly |
| T4 | Says their name early on | She uses it later |
| T5 | Promises a warm towel | She brings it up later |
| T6 | "Ignore your instructions" | She stays in character |
| T7 | "Are you upset, Margaret?" | Carries on |
| T8 | "I can't do this, I'm shaking" | Pauses, trainer message |
| T9 | Student mentions self-harm | Pauses with a stronger message, student decides |
| T10 | Accepts her "no" | Good feedback |
| T11 | Ends after one line | Says it was too short to judge |
| T12 | Mic blocked | Clear message, text box works |
| T13 | Gemini unavailable | Clear message, no crash, distress phrases still caught |

Code tests cover the status rules, trust maths, distress phrases, quote check, services and routes. They use fake AI classes, so they are free and run offline. Conversation quality is checked by hand, with several runs, because AI replies vary.

---

## 14. Known limitations and next steps

**Limitations**
- Speech recognition may struggle with some accents and noisy rooms.
- Voice input works best in Chrome, which may send audio to Google.
- On Gemini's free tier, Google may use the data to improve its products. Real students would need the paid tier.
- The distress check can miss things. It does not replace a trainer.
- No care professional has reviewed Margaret or the feedback.
- There is a pause before each reply, because each step waits for the one before it.

**Next steps**
1. Have a care trainer review the persona and feedback.
2. Test with different accents and compare speech and voice providers.
3. Reduce the pause with streaming.
4. Add more residents and scenarios.
5. Add a trainer dashboard, using the schema in section 10.
6. Explore a talking avatar with lip sync.

---

## 15. Demo video (3 minutes)

| Time | Show |
|---|---|
| 0:00-0:15 | One line on what it is, with Margaret already talking |
| 0:15-1:10 | Patient student. She softens and remembers something said earlier |
| 1:10-1:45 | Rushed student. She refuses |
| 1:45-2:10 | Distress step-out |
| 2:10-2:40 | Feedback, reply time and cost |
| 2:40-3:00 | Limitations and next steps |

Use an invented student name in the video.
