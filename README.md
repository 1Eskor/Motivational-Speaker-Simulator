# Standing Ovation — Motivational Speaker Simulator (AI Speech Evaluation MVP)

A local browser-based prototype for **Motivational Speaker Simulator** designed to validate **GPT-6.3 Astra**'s native audio understanding for evaluating real human speeches—both spoken content and audible delivery—without pre-transcribing the audio.

## Key Capabilities

- **Direct Native Audio Evaluation**: Submits raw browser microphone recordings (`MediaRecorder`) or uploaded audio files (`.webm`, `.wav`, `.mp3`, `.m4a`, `.ogg`, `.pcm`) directly to `gpt-6.3-astra` via the OpenAI Responses API (`input_audio` with base64 `audio_url` + `input_text`), with `store=False` so recordings are not retained remotely.
- **6 Built-in Scenarios + Custom Scenario Editor**:
  1. Motivational speech for marathon runners
  2. Motivational speech for welders
  3. Football coach before a championship game
  4. Best man wedding speech
  5. Funeral eulogy
  6. Stand-up comedy performance
- **Configurable Modes & Difficulty**: Prepared vs. Improvised modes, Easy / Medium / Hard difficulty, randomized speech objectives, editable audience description & crowd size, preparation countdown, live speech timer, and Web Audio microphone level meter.
- **Structured AI Judging + Separate Audience Simulation**:
  - Strict JSON Schema validation via Pydantic + OpenAI Structured Outputs.
  - Deterministic backend-calculated final score using fixed configurable weights (audience simulation scores are kept separate from the judging score).
  - Context-appropriate delivery evaluation, accessibility/fairness guardrails (never penalizing accents, dialects, speech impediments, or naturally quiet styles), prompt-injection defense against spoken instructions in audio, and honest uncertainty reporting.
- **Local Analytics & Consistency Benchmark**:
  - Local SQLite database (`data/evaluations.db`) and local audio storage (`data/recordings/`).
  - **Re-evaluate** the exact same recording and rubric at any time.
  - **Benchmark & Analytics** page to run multiple evaluations on the same recording, compare score variance (mean, min, max, range, standard deviation), record manual human ratings, delete local recordings, and export all results to CSV.

---

## Installation & Setup (macOS)

### Prerequisites
- macOS with **Python 3.9+** (`python3 --version`)
- A modern browser (Chrome, Edge, Safari, or Firefox)
- An OpenAI API key with access to `gpt-6.3-astra` on the Responses API

### 1. Create a virtual environment and install dependencies

```bash
cd /Users/zachstamegna/.gemini/antigravity/scratch/motivational-speaker-simulator
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Configure your OpenAI API key

```bash
cp .env.example .env
```

Open `.env` in your editor and set your real OpenAI API key:

```env
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-6.3-astra
DEFAULT_REASONING_EFFORT=low
```

> **Security:** `.env` is gitignored and `OPENAI_API_KEY` is only ever read by the Python FastAPI backend—never exposed to the frontend.

### 3. Verify native audio connectivity with GPT-6.3 Astra (optional smoke test)

```bash
source .venv/bin/activate
python scripts/verify_openai_audio.py
```

This generates a 1-second WAV tone in memory and sends a minimal native-audio `input_audio` request to `gpt-6.3-astra`. If `gpt-6.3-astra` is unavailable for your key, the script prints the exact OpenAI API error without silently substituting a transcription model.

### 4. Launch the application locally

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Then open **[http://127.0.0.1:8000](http://127.0.0.1:8000)** in your browser.

> **Microphone Note:** Browsers allow microphone access (`getUserMedia` / `MediaRecorder`) on `http://127.0.0.1` and `http://localhost` without HTTPS.

---

## Configuration (`.env`)

All scoring weights, pricing estimates, rubric version tags, and default reasoning effort are configurable in `.env` (see `.env.example`):

| Variable | Default | Description |
| :--- | :--- | :--- |
| `OPENAI_API_KEY` | *(required)* | OpenAI API key |
| `OPENAI_MODEL` | `gpt-6.3-astra` | Native audio Responses API model |
| `DEFAULT_REASONING_EFFORT` | `low` | Default reasoning effort (`low`, `medium`, `high`, `xhigh`, `max`) |
| `RUBRIC_VERSION` | `v1.0.0` | Version tag saved with every evaluation |
| `PRICE_INPUT_PER_1M` | `8.00` | Input token USD price per 1M tokens |
| `PRICE_CACHED_INPUT_PER_1M` | `0.40` | Cached input token USD price per 1M tokens |
| `PRICE_OUTPUT_PER_1M` | `40.00` | Output token USD price per 1M tokens |
| `WEIGHT_*` | `0.20 / 0.20 / 0.15 × 4` | Fixed rubric weights used by backend score calculation |

---

## Running Automated Tests

```bash
source .venv/bin/activate
pytest -v
```
