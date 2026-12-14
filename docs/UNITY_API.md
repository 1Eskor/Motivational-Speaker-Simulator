# Standing Ovation — Unity C# Backend API Guide (`unity-v1`)

This document describes the stable local HTTP API for connecting a **Unity** Motivational Speaker Simulator client to the Python FastAPI backend powered by **GPT-6.3 Astra** native audio understanding.

- **Base URL (local development):** `http://127.0.0.1:8000`
- **API Key Security:** `OPENAI_API_KEY` lives exclusively in the backend `.env` file and is never sent to Unity or the browser.
- **Audio Format:** Unity should record via `Microphone.Start(...)` and export **16-bit PCM mono WAV** (`16 kHz` or `24 kHz`, MIME `audio/wav`). `gpt-6.3-astra` accepts `audio/wav` natively—no lossy transcoding required.
- **Recommended Request Timeout:** `90` seconds on `POST /api/unity/v1/evaluations` (audio reasoning requests typically take 4–20 seconds depending on clip length and reasoning effort).
- **Duplicate-Request Protection:** Always generate a fresh GUID per speech recording (`Guid.NewGuid().ToString("N")`) and pass it as `Idempotency-Key` (header or form field). Retrying the same key after a timeout will **never** trigger a second paid OpenAI call.

---

## Gameplay Loop Mapping

1. **Scenario Briefing:** `POST /api/unity/v1/scenarios/generate` (and optional `POST /api/unity/v1/twists/reroll`)
2. **Preparation:** Use `prep_seconds` from the scenario response for your Unity countdown timer.
3. **Speech Recording:** Record with `Microphone.Start`, encode `AudioClip` samples to 16-bit PCM WAV bytes.
4. **AI Evaluation:** `POST /api/unity/v1/evaluations` with WAV bytes + exact `scenario_json` + `Idempotency-Key`.
5. **Results:** Render `evaluation.final_score`, `evaluation.grade`, rubric dimensions, `twist_evaluations`, `audience_simulation`, `strengths`, and `improvements`.
6. **Next Speech:** Call `POST /api/unity/v1/scenarios/generate` again.

---

## Endpoints

### 1. Health Check
`GET /api/unity/v1/health`

```json
{
  "status": "ok",
  "api_version": "unity-v1",
  "model": "gpt-6.3-astra",
  "default_reasoning_effort": "low",
  "api_key_configured": true,
  "recommended_audio_format": "audio/wav",
  "supported_audio_mime_types": [
    "audio/mp4",
    "audio/mpeg",
    "audio/ogg",
    "audio/pcm",
    "audio/wav",
    "audio/webm"
  ],
  "max_audio_bytes": 36700160,
  "recommended_timeout_seconds": 90,
  "rubric_version": "v2.1.0-motivational-twists"
}
```

---

### 2. Retrieve Full Motivational Catalog (Audiences, Situations, Missions, 100 Twists)
`GET /api/unity/v1/catalog`

Returns all 10 audiences, 10 situations, 6 speech missions, difficulty presets, scoring weights, and all 100 twists across 5 categories (`references`, `storytelling`, `vocal_delivery`, `required_phrases`, `creative_techniques`).

---

### 3. Generate a Logically Compatible Motivational Scenario (Local, Zero AI Cost)
`POST /api/unity/v1/scenarios/generate`

**Request JSON:**
```json
{
  "difficulty": "medium",
  "speech_mode": "prepared",
  "twist_count": 2,
  "audience_id": null,
  "situation_id": null,
  "mission_id": null,
  "seed": null
}
```
- `twist_count`: `0`, `1`, `2`, `3`, or `4` (defaults to difficulty preset if omitted).
- `audience_id`, `situation_id`, `mission_id`, `seed`: all optional.

**Response JSON (abbreviated):**
```json
{
  "scenario_id": "mot_aud_welders_sit_tight_deadline_mis_honor_unseen_craft_482193",
  "category_id": "motivational_speaking",
  "category_name": "Motivational Speaking",
  "scenario_title": "Restore Pride in Unseen, Everyday Craft — Structural Steel Welders",
  "summary": "Final 48-Hour Push Before a Critical Deadline: Remind the audience that the quiet precision and discipline nobody applauds is what people rely on most.",
  "audience": {
    "id": "aud_welders",
    "label": "Structural Steel Welders",
    "crowd_size": 45,
    "description": "45 structural and pipe welders on the shop floor..."
  },
  "situation": {
    "id": "sit_tight_deadline",
    "label": "Final 48-Hour Push Before a Critical Deadline",
    "description": "The crew is gathered before shift start ahead of the most demanding 48 hours of the year..."
  },
  "speech_mission": {
    "id": "mis_honor_unseen_craft",
    "label": "Restore Pride in Unseen, Everyday Craft",
    "objectives": [
      "Connect their daily work to a real-world impact people depend on.",
      "Honor their skill and standards without sounding patronizing.",
      "Close with a crisp, dignified call to uphold their craft today."
    ]
  },
  "twists": [
    { "id": "ref_play_doh", "category": "references", "text": "Mention Play-Doh." },
    { "id": "tec_cheese_analogy", "category": "creative_techniques", "text": "Use an analogy involving cheese." }
  ],
  "twist_count": 2,
  "prep_seconds": 45,
  "recommended_speech_seconds": 90,
  "rubric_version": "v2.1.0-motivational-twists"
}
```

---

### 4. Reroll a Single Twist
`POST /api/unity/v1/twists/reroll`

**Request JSON:**
```json
{
  "exclude_ids": ["ref_play_doh", "tec_cheese_analogy"],
  "category": null
}
```

**Response JSON:**
```json
{
  "twist": {
    "id": "voc_rather_fishing",
    "category": "vocal_delivery",
    "text": "Sound like you'd rather be fishing."
  }
}
```

---

### 5. Submit Recorded Audio for Native AI Evaluation (Idempotent)
`POST /api/unity/v1/evaluations` (`multipart/form-data`)

**Headers:**
- `Idempotency-Key: <unique-guid-per-speech-attempt>` *(recommended; can also be passed as form field `idempotency_key`)*

**Form Fields:**
| Field | Required | Description |
| :--- | :--- | :--- |
| `audio` | Yes | Binary file upload (e.g., `speech.wav`, MIME `audio/wav`) |
| `scenario_json` | Yes | Exact JSON string from `/api/unity/v1/scenarios/generate` (with any rerolled twists applied) |
| `idempotency_key` | Optional | Unique per-attempt ID (if not sent in `Idempotency-Key` header) |
| `duration_seconds` | Optional | Float duration of the recorded clip in seconds |
| `reasoning_effort` | Optional | `"low"` (default), `"medium"`, `"high"`, `"xhigh"`, `"max"` |
| `participant_id` | Optional | Analytics tag (never shown to AI judge) |
| `delivery_style_label` | Optional | Analytics tag (never shown to AI judge) |
| `benchmark_lock_id` | Optional | Freeze rubric/prompt to a saved Benchmark Lock |

**Response JSON (200 OK, abbreviated):**
```json
{
  "idempotency_key": "8f2a9c4b1e7d4021",
  "idempotent_replay": false,
  "status": "completed",
  "recording": {
    "id": "rec_a1b2c3d4e5f6",
    "audio_sha256": "...",
    "rubric_version": "v2.1.0-motivational-twists"
  },
  "evaluation": {
    "id": "eval_9f8e7d6c5b4a",
    "final_score": 82.5,
    "grade": "Commanding",
    "score_breakdown": {
      "final_score": 82.5,
      "grade": "Commanding",
      "twist_summary": {
        "total_twists": 2,
        "completed_twists": 2,
        "average_twist_score": 86.0,
        "average_integration_quality": 84.5
      }
    },
    "ai_response": {
      "audience_relevance": { "score": 84, "rationale": "..." },
      "objective_completion": { "overall_score": 85, "objectives": [] },
      "structure_and_clarity": { "score": 80, "rationale": "..." },
      "storytelling_and_rhetoric": { "score": 83, "rationale": "..." },
      "vocal_delivery": { "score": 81, "rationale": "...", "audible_observations": "..." },
      "emotional_or_comedic_effectiveness": { "score": 82, "rationale": "..." },
      "twist_evaluations": [
        {
          "twist_id": "ref_play_doh",
          "twist_text": "Mention Play-Doh.",
          "twist_category": "references",
          "completed": true,
          "completion_score": 100,
          "integration_quality_score": 88,
          "twist_score": 92,
          "supporting_evidence": "Naturally compared molding steel seams under heat to shaping Play-Doh as a kid.",
          "timestamp": "0:32-0:40"
        }
      ],
      "audience_simulation": {
        "estimated_engagement": 86,
        "estimated_approval": 84,
        "estimated_boredom": 12,
        "estimated_amusement": 68,
        "estimated_emotional_connection": 80,
        "predicted_audience_reaction": "...",
        "audience_fit_notes": "..."
      },
      "strengths": ["...", "...", "..."],
      "improvements": ["...", "...", "..."],
      "timestamped_examples": [],
      "audio_quality_and_confidence": {
        "audio_quality": "clear",
        "evaluation_confidence": "high",
        "confidence_score": 92,
        "notes_and_uncertainties": "..."
      }
    },
    "api_diagnostics": {
      "requested_model": "gpt-6.3-astra",
      "returned_model": "gpt-6.3-astra",
      "submitted_raw_audio": true,
      "response_id": "resp_...",
      "latency_ms": 5420,
      "estimated_cost_usd": 0.0184
    }
  }
}
```

---

### 6. Poll Request Status (Timeout / Retry Recovery)
`GET /api/unity/v1/evaluations/{idempotency_key}/status`

- Returns `status: "in_progress" | "completed" | "failed"`.
- If Unity timed out while the backend was still waiting on OpenAI, poll this endpoint every 2 seconds until `status == "completed"` to retrieve the full `recording` and `evaluation` with **zero additional API cost**.

### Error Codes
| HTTP Status | `error` | Meaning / Unity Action |
| :--- | :--- | :--- |
| `400` | `empty_audio`, `unsupported_audio_format`, `invalid_scenario_json`, `missing_api_key` | Fix client payload or backend `.env` |
| `409` | `request_in_progress` | Same `Idempotency-Key` is still running; poll `/status` |
| `413` | `audio_too_large` | Clip exceeds 35 MB; record mono 16 kHz WAV |
| `429` | `openai_rate_limit` | Display error + retry with backoff |
| `502` / `504` | `schema_validation_error`, `openai_connection_error` | Safe to retry with the same `Idempotency-Key` |

---

## Unity C# Integration Example (`UnityWebRequest`)

```csharp
using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Networking;

public class StandingOvationClient : MonoBehaviour
{
    public string baseUrl = "http://127.0.0.1:8000";

    public IEnumerator SubmitSpeechWav(byte[] wavBytes, string scenarioJson, float durationSec, Action<string> onSuccess, Action<string> onError)
    {
        string idempotencyKey = Guid.NewGuid().ToString("N");
        var form = new List<IMultipartFormSection>
        {
            new MultipartFormFileSection("audio", wavBytes, "speech.wav", "audio/wav"),
            new MultipartFormDataSection("scenario_json", scenarioJson),
            new MultipartFormDataSection("idempotency_key", idempotencyKey),
            new MultipartFormDataSection("duration_seconds", durationSec.ToString("F2")),
            new MultipartFormDataSection("reasoning_effort", "low")
        };

        using var req = UnityWebRequest.Post($"{baseUrl}/api/unity/v1/evaluations", form);
        req.SetRequestHeader("Idempotency-Key", idempotencyKey);
        req.timeout = 90;

        yield return req.SendWebRequest();

        if (req.result == UnityWebRequest.Result.Success)
        {
            onSuccess?.Invoke(req.downloadHandler.text);
        }
        else if (req.responseCode == 409)
        {
            // Already in progress on backend; poll /api/unity/v1/evaluations/{idempotencyKey}/status
            onError?.Invoke($"Request still in progress (409). Poll /api/unity/v1/evaluations/{idempotencyKey}/status");
        }
        else
        {
            onError?.Invoke($"HTTP {req.responseCode}: {req.error} | {req.downloadHandler.text}");
        }
    }
}
```

### Connecting Unity Locally on macOS
1. Start the backend:
   ```bash
   cd /Users/zachstamegna/.gemini/antigravity/scratch/motivational-speaker-simulator
   source .venv/bin/activate
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
2. In Unity **Project Settings → Player → Other Settings**, set **Allow downloads over HTTP** to *Allowed in development builds* (so `http://127.0.0.1:8000` works cleanly in the Editor and local dev builds).
3. Keep the browser UI open at `http://127.0.0.1:8000` anytime as your developer benchmarking & analytics dashboard—every evaluation submitted from Unity is automatically saved to the same local SQLite database and visible in **Benchmark & Analytics**!
