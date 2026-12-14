"""Automated unit and end-to-end integration tests for Standing Ovation MVP."""

from __future__ import annotations

import io
import json
import math
import struct
import wave
from pathlib import Path
from typing import Any, Dict

import httpx
import pytest
from fastapi.testclient import TestClient
from openai import OpenAI

from app.config import PricingConfig, ScoringWeights, Settings, normalize_audio_mime_type
from app.evaluator import EvaluationError, build_native_audio_request_payload, evaluate_speech_audio
from app.main import create_app
from app.schemas import SpeechEvaluationAIResponse
from app.scoring import calculate_weighted_score, compute_benchmark_stats, estimate_api_cost


def make_wav_bytes(duration_sec: float = 0.25, sample_rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    n = int(duration_sec * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n):
            val = int(0.2 * 32767 * math.sin(2 * math.pi * 440 * i / sample_rate))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))
    return buf.getvalue()


def sample_ai_response_dict(base_score: int = 80, audience_approval: int = 40) -> Dict[str, Any]:
    return {
        "audience_relevance": {
            "score": base_score,
            "rationale": "Spoke directly to the marathoners' pre-race mindset and training.",
        },
        "objective_completion": {
            "overall_score": base_score + 5,
            "objectives": [
                {
                    "objective": "Acknowledge training sacrifices.",
                    "score": base_score + 5,
                    "completed": True,
                    "supporting_evidence": "Mentioned 5 AM winter long runs.",
                    "timestamp": "0:08-0:15",
                }
            ],
        },
        "structure_and_clarity": {
            "score": base_score - 5,
            "rationale": "Clear opening, middle, and closing call to action.",
        },
        "storytelling_and_rhetoric": {
            "score": base_score,
            "rationale": "Vivid finish-line imagery anchored the message.",
        },
        "vocal_delivery": {
            "score": base_score + 2,
            "rationale": "Steady, grounded pacing suited to a cold pre-race corral.",
            "audible_observations": "Measured cadence with a deliberate 1.5-second pause before the closing line.",
        },
        "emotional_or_comedic_effectiveness": {
            "score": base_score - 2,
            "rationale": "Generated calm resolve and pride without forced shouting.",
        },
        "twist_evaluations": [],
        "audience_simulation": {
            "estimated_engagement": 84,
            "estimated_approval": audience_approval,
            "estimated_boredom": 15,
            "estimated_amusement": 25,
            "estimated_emotional_connection": 81,
            "predicted_audience_reaction": "Runners nod quietly, exhale tension, and clap warmly with gloved hands.",
            "audience_fit_notes": "Low-key confidence resonated well even though approval was artificially varied for test.",
        },
        "strengths": [
            "Strong opening hook referencing pre-dawn training miles.",
            "Natural, unhurried vocal pacing with effective pauses.",
            "Specific, relatable imagery of mile 20 grit.",
        ],
        "improvements": [
            "Tighten the transition between training reflection and race-day pacing.",
            "Include a brief cue for first-time marathoners specifically.",
            "Land the final sentence with slightly firmer vocal finality.",
        ],
        "timestamped_examples": [
            {
                "timestamp": "0:08-0:15",
                "category": "objective",
                "observation": "Directly acknowledged early-morning training runs.",
            },
            {
                "timestamp": "0:28",
                "category": "delivery",
                "observation": "Clean pause before the closing rallying line.",
            },
        ],
        "audio_quality_and_confidence": {
            "audio_quality": "clear",
            "evaluation_confidence": "high",
            "confidence_score": 92,
            "notes_and_uncertainties": "Voice is clear with minimal background noise.",
        },
    }


def test_mime_normalization():
    assert normalize_audio_mime_type("audio/webm;codecs=opus", "clip.webm") == "audio/webm"
    assert normalize_audio_mime_type("audio/x-wav", "clip.wav") == "audio/wav"
    assert normalize_audio_mime_type("audio/mp3", "clip.mp3") == "audio/mpeg"
    assert normalize_audio_mime_type(None, "speech.m4a") == "audio/mp4"
    with pytest.raises(ValueError):
        normalize_audio_mime_type("text/plain", "notes.txt")


def test_weighted_score_excludes_audience_simulation():
    # Two evaluations with identical rubric scores but drastically different audience approval
    ev_high_aud = SpeechEvaluationAIResponse.model_validate(sample_ai_response_dict(80, audience_approval=98))
    ev_low_aud = SpeechEvaluationAIResponse.model_validate(sample_ai_response_dict(80, audience_approval=10))
    weights = ScoringWeights()

    res1 = calculate_weighted_score(ev_high_aud, weights)
    res2 = calculate_weighted_score(ev_low_aud, weights)
    assert res1["final_score"] == res2["final_score"]
    # Expected: 80*0.2 + 85*0.2 + 75*0.15 + 80*0.15 + 82*0.15 + 78*0.15 = 16 + 17 + 11.25 + 12 + 12.3 + 11.7 = 80.25
    assert res1["final_score"] == 80.25


def test_cost_estimation():
    usage = {
        "input_tokens": 1000,
        "cached_input_tokens": 200,
        "output_tokens": 500,
        "reasoning_tokens": 100,
        "total_tokens": 1500,
    }
    cost = estimate_api_cost(usage, PricingConfig(input_per_1m=8.0, cached_input_per_1m=0.4, output_per_1m=40.0))
    # Uncached input: 800/1M * 8 = 0.0064; cached: 200/1M * 0.4 = 0.00008; output: 500/1M * 40 = 0.02
    assert cost["total_cost_usd"] == pytest.approx(0.02648, rel=1e-5)


def test_native_audio_payload_and_mocked_openai_call():
    wav = make_wav_bytes()
    rubric = {
        "scenario_id": "marathon_runners",
        "scenario_title": "Motivational Speech for Marathon Runners",
        "speech_mode": "prepared",
        "difficulty": "medium",
        "audience_description": "Runners at start line",
        "crowd_size": 500,
        "objectives": ["Acknowledge training sacrifices."],
        "rubric_version": "v1.0.0",
    }

    captured: Dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content.decode())
        return httpx.Response(
            200,
            json={
                "id": "resp_mock_1",
                "object": "response",
                "created_at": 1700000000,
                "status": "completed",
                "model": "gpt-6.3-astra-2026-12-01",
                "output": [
                    {
                        "id": "msg_1",
                        "type": "message",
                        "status": "completed",
                        "role": "assistant",
                        "content": [
                            {
                                "type": "output_text",
                                "text": json.dumps(sample_ai_response_dict(80)),
                                "annotations": [],
                            }
                        ],
                    }
                ],
                "usage": {
                    "input_tokens": 600,
                    "input_tokens_details": {"cached_tokens": 0, "audio_tokens": 240},
                    "output_tokens": 350,
                    "output_tokens_details": {"reasoning_tokens": 40},
                    "total_tokens": 950,
                },
            },
        )

    mock_client = OpenAI(api_key="sk-secret-do-not-leak", http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    validated, meta = evaluate_speech_audio(
        audio_bytes=wav,
        mime_type="audio/wav",
        rubric_context=rubric,
        reasoning_effort="low",
        client=mock_client,
    )

    assert captured["url"].endswith("/v1/responses")
    body = captured["body"]
    assert body["model"] == "gpt-6.3-astra"
    assert body["store"] is False
    assert body["reasoning"] == {"effort": "low"}
    content_items = body["input"][0]["content"]
    assert content_items[0]["type"] == "input_audio"
    assert content_items[0]["audio_url"].startswith("data:audio/wav;base64,")
    assert content_items[1]["type"] == "input_text"
    assert body["text"]["format"]["type"] == "json_schema"
    assert body["text"]["format"]["strict"] is True

    assert validated.audience_relevance.score == 80
    assert meta["score_breakdown"]["final_score"] == 80.25
    assert meta["usage"]["reasoning_tokens"] == 40
    assert meta["usage"]["audio_input_tokens"] == 240

    diag = meta["api_diagnostics"]
    assert diag["requested_model"] == "gpt-6.3-astra"
    assert diag["returned_model"] == "gpt-6.3-astra-2026-12-01"
    assert diag["response_id"] == "resp_mock_1"
    assert diag["submitted_raw_audio"] is True
    assert diag["transcription_used"] is False
    assert diag["input_content_types"] == ["input_audio", "input_text"]
    assert diag["audio_mime_type"] == "audio/wav"
    assert diag["audio_size_bytes"] == len(wav)
    assert diag["store_remotely"] is False
    assert "sk-secret-do-not-leak" not in json.dumps(meta)


def test_invalid_model_json_handled_gracefully():
    wav = make_wav_bytes()

    def bad_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "id": "resp_bad",
                "object": "response",
                "created_at": 1700000000,
                "status": "completed",
                "model": "gpt-6.3-astra",
                "output": [
                    {
                        "id": "msg_1",
                        "type": "message",
                        "status": "completed",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": '{"incomplete": true}', "annotations": []}],
                    }
                ],
            },
        )

    mock_client = OpenAI(api_key="sk-test", http_client=httpx.Client(transport=httpx.MockTransport(bad_handler)))
    with pytest.raises(EvaluationError) as exc_info:
        evaluate_speech_audio(
            audio_bytes=wav,
            mime_type="audio/wav",
            rubric_context={"scenario_title": "Test", "objectives": []},
            client=mock_client,
        )
    assert exc_info.value.error_code == "schema_validation_error"
    assert exc_info.value.status_code == 502


def test_end_to_end_fastapi_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    test_settings = Settings(
        openai_api_key="sk-test-key",
        openai_model="gpt-6.3-astra",
        default_reasoning_effort="low",
        rubric_version="v1.0.0-test",
        data_dir=tmp_path,
        recordings_dir=tmp_path / "recordings",
        db_path=tmp_path / "test.db",
    )

    call_counter = {"n": 0}

    def fake_evaluate(
        audio_bytes,
        mime_type,
        rubric_context,
        reasoning_effort=None,
        model_override=None,
        settings=None,
        client=None,
    ):
        call_counter["n"] += 1
        base = 76 + (call_counter["n"] * 2)  # vary slightly to test variance stats
        ai = SpeechEvaluationAIResponse.model_validate(sample_ai_response_dict(base))
        active_weights = rubric_context.get("scoring_weights") or test_settings.weights
        score_breakdown = calculate_weighted_score(ai, active_weights)
        usage = {
            "input_tokens": 500,
            "cached_input_tokens": 0,
            "audio_input_tokens": 200,
            "output_tokens": 300,
            "reasoning_tokens": 30,
            "total_tokens": 800,
        }
        cost = estimate_api_cost(usage, test_settings.pricing)
        resp_id = f"resp_{call_counter['n']}"
        return ai, {
            "model": model_override or "gpt-6.3-astra",
            "response_id": resp_id,
            "reasoning_effort": reasoning_effort or "low",
            "rubric_version": rubric_context["rubric_version"],
            "prompt_hash": rubric_context.get("prompt_hash") or "deadbeef12345678",
            "latency_ms": 1200,
            "usage": usage,
            "cost": cost,
            "score_breakdown": score_breakdown,
            "api_diagnostics": {
                "requested_model": model_override or "gpt-6.3-astra",
                "returned_model": "gpt-6.3-astra-2026-12-01",
                "response_id": resp_id,
                "response_status": "completed",
                "reasoning_effort": reasoning_effort or "low",
                "submitted_raw_audio": True,
                "transcription_used": False,
                "submission_mode": "Direct raw audio (input_audio base64 data URL; no transcription)",
                "input_content_types": ["input_audio", "input_text"],
                "audio_mime_type": mime_type,
                "audio_size_bytes": len(audio_bytes),
                "store_remotely": False,
                "latency_ms": 1200,
                "usage": usage,
                "estimated_cost_usd": cost["total_cost_usd"],
                "cost_breakdown": cost,
            },
        }

    monkeypatch.setattr("app.main.evaluate_speech_audio", fake_evaluate)

    app = create_app(settings=test_settings)
    client = TestClient(app)

    # 1. Health & scenarios
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["model"] == "gpt-6.3-astra"
    assert r.json()["api_key_configured"] is True

    r = client.get("/api/scenarios")
    assert r.status_code == 200
    assert len(r.json()["scenarios"]) == 6

    r = client.get("/api/scenarios/welders/objectives?difficulty=hard")
    assert r.status_code == 200
    assert len(r.json()["objectives"]) == 4

    # 2. Evaluate new recording
    wav = make_wav_bytes()
    r = client.post(
        "/api/evaluate",
        files={"audio": ("speech.wav", wav, "audio/wav")},
        data={
            "scenario_id": "marathon_runners",
            "scenario_title": "Motivational Speech for Marathon Runners",
            "speech_mode": "prepared",
            "difficulty": "medium",
            "audience_description": "Runners at start line",
            "crowd_size": "1200",
            "objectives_json": json.dumps(["Acknowledge training sacrifices."]),
            "duration_seconds": "12.5",
            "reasoning_effort": "low",
        },
    )
    assert r.status_code == 200
    data = r.json()
    rec_id = data["recording"]["id"]
    assert Path(data["recording"]["file_path"]).exists()
    assert data["evaluation"]["model"] == "gpt-6.3-astra"
    assert data["evaluation"]["api_diagnostics"]["requested_model"] == "gpt-6.3-astra"
    assert data["evaluation"]["api_diagnostics"]["returned_model"] == "gpt-6.3-astra-2026-12-01"
    assert data["evaluation"]["api_diagnostics"]["response_id"] == "resp_1"
    assert data["evaluation"]["api_diagnostics"]["submitted_raw_audio"] is True
    assert "sk-test-key" not in r.text

    # 3. Audio playback endpoint
    r = client.get(f"/api/recordings/{rec_id}/audio")
    assert r.status_code == 200
    assert r.content == wav

    # 4. Re-evaluate same recording
    r = client.post(f"/api/recordings/{rec_id}/re-evaluate", json={"reasoning_effort": "medium"})
    assert r.status_code == 200
    assert r.json()["evaluation"]["reasoning_effort"] == "medium"

    # 5. Multi-run benchmark
    r = client.post(f"/api/recordings/{rec_id}/benchmark", json={"runs": 2, "reasoning_effort": "low"})
    assert r.status_code == 200
    bm = r.json()
    assert bm["stats"]["run_count"] == 4
    assert bm["stats"]["final_score"]["stddev"] > 0

    # 6. Manual human rating
    r = client.patch(
        f"/api/recordings/{rec_id}/human-rating",
        json={"human_score": 81.0, "human_notes": "Solid delivery, slightly rushed middle."},
    )
    assert r.status_code == 200
    assert r.json()["recording"]["human_score"] == 81.0
    assert r.json()["stats"]["ai_minus_human"] is not None

    # 7. CSV export
    r = client.get("/api/evaluations/export.csv")
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]
    lines = r.text.strip().splitlines()
    assert len(lines) == 5  # header + 4 runs
    assert "human_score" in lines[0]

    # 8. Safe recording deletion: requires confirm=true and preserves evaluation history!
    file_path = Path(data["recording"]["file_path"])
    r_unconfirmed = client.delete(f"/api/recordings/{rec_id}")
    assert r_unconfirmed.status_code == 400
    assert file_path.exists()

    r = client.delete(f"/api/recordings/{rec_id}?confirm=true")
    assert r.status_code == 200
    body_del = r.json()
    assert body_del["deleted_audio"] is True
    assert body_del["history_preserved"] is True
    assert body_del["preserved_evaluation_count"] == 4
    assert not file_path.exists()

    # Evaluation history & recording metadata are still intact after audio deletion
    r_after = client.get(f"/api/recordings/{rec_id}")
    assert r_after.status_code == 200
    assert r_after.json()["recording"]["audio_deleted"] is True
    assert len(r_after.json()["evaluations"]) == 4

    # Audio playback & re-evaluate fail cleanly since audio file was deleted
    assert client.get(f"/api/recordings/{rec_id}/audio").status_code == 404
    assert client.post(f"/api/recordings/{rec_id}/re-evaluate", json={}).status_code == 404


def test_categories_generator_and_benchmark_locks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    test_settings = Settings(
        openai_api_key="sk-test-key",
        openai_model="gpt-6.3-astra",
        default_reasoning_effort="low",
        rubric_version="v2.0.0-test",
        data_dir=tmp_path,
        recordings_dir=tmp_path / "recordings",
        db_path=tmp_path / "test_v2.db",
    )

    seen_prompts = []

    def fake_evaluate(
        audio_bytes,
        mime_type,
        rubric_context,
        reasoning_effort=None,
        model_override=None,
        settings=None,
        client=None,
    ):
        seen_prompts.append((rubric_context.get("locked_prompt_text"), rubric_context.get("prompt_hash"), reasoning_effort))
        ai = SpeechEvaluationAIResponse.model_validate(sample_ai_response_dict(82))
        score_breakdown = calculate_weighted_score(ai, rubric_context.get("scoring_weights") or test_settings.weights)
        usage = {
            "input_tokens": 400,
            "cached_input_tokens": 0,
            "audio_input_tokens": 150,
            "output_tokens": 250,
            "reasoning_tokens": 25,
            "total_tokens": 650,
        }
        cost = estimate_api_cost(usage, test_settings.pricing)
        return ai, {
            "model": model_override or "gpt-6.3-astra",
            "response_id": "resp_lock_1",
            "reasoning_effort": reasoning_effort or "low",
            "rubric_version": rubric_context["rubric_version"],
            "prompt_hash": rubric_context.get("prompt_hash"),
            "latency_ms": 950,
            "usage": usage,
            "cost": cost,
            "score_breakdown": score_breakdown,
            "api_diagnostics": {
                "requested_model": model_override or "gpt-6.3-astra",
                "returned_model": "gpt-6.3-astra",
                "response_id": "resp_lock_1",
                "response_status": "completed",
                "reasoning_effort": reasoning_effort or "low",
                "submitted_raw_audio": True,
                "transcription_used": False,
                "submission_mode": "Direct raw audio (input_audio base64 data URL; no transcription)",
                "input_content_types": ["input_audio", "input_text"],
                "audio_mime_type": mime_type,
                "audio_size_bytes": len(audio_bytes),
                "store_remotely": False,
                "latency_ms": 950,
                "usage": usage,
                "estimated_cost_usd": cost["total_cost_usd"],
                "cost_breakdown": cost,
            },
        }

    monkeypatch.setattr("app.main.evaluate_speech_audio", fake_evaluate)
    app = create_app(settings=test_settings)
    client = TestClient(app)

    # 1. Verify all 9 categories and 100% weight sums
    r = client.get("/api/categories")
    assert r.status_code == 200
    cats = r.json()["categories"]
    assert len(cats) == 9
    expected_ids = {
        "motivational_speaking",
        "absurd_product_pitch",
        "award_acceptance",
        "ted_style_talk",
        "bedtime_story",
        "wedding_speech",
        "funeral_eulogy",
        "sports_coaching",
        "debate",
    }
    assert {c["id"] for c in cats} == expected_ids
    for c in cats:
        assert abs(sum(c["scoring_weights"].values()) - 1.0) < 1e-4
        assert len(c["audiences"]) >= 2
        assert len(c["topics"]) >= 2
        assert len(c["objectives"]) >= 4
        assert len(c["possible_audience_reactions"]) >= 3

    # 2. Verify procedural scenario generator (deterministic seed + twist count 0..4)
    r1 = client.post(
        "/api/scenarios/generate",
        json={"category_id": "bedtime_story", "difficulty": "medium", "seed": 42},
    )
    r2 = client.post(
        "/api/scenarios/generate",
        json={"category_id": "bedtime_story", "difficulty": "medium", "seed": 42},
    )
    assert r1.status_code == 200
    assert r1.json() == r2.json()
    assert r1.json()["category_id"] == "bedtime_story"

    r_mot = client.post(
        "/api/scenarios/generate",
        json={"category_id": "motivational_speaking", "difficulty": "hard", "twist_count": 4, "seed": 99},
    )
    assert r_mot.status_code == 200
    assert len(r_mot.json()["twists"]) == 4
    assert r_mot.json()["audience"]["id"]
    assert r_mot.json()["situation"]["id"]
    assert r_mot.json()["speech_mission"]["id"]

    # 3. Verify preserved Legacy v1.0.0 Motivational benchmark lock exists and cannot be deleted
    locks = client.get("/api/benchmark-locks").json()["locks"]
    assert any(lk["id"] == "lock_legacy_motivational_v1" and lk["is_legacy_preset"] for lk in locks)
    assert client.delete("/api/benchmark-locks/lock_legacy_motivational_v1").status_code == 400

    # 4. Create a custom Benchmark Lock and run two participants under it
    bedtime_cat = next(c for c in cats if c["id"] == "bedtime_story")
    r_lock = client.post(
        "/api/benchmark-locks",
        json={
            "name": "Bedtime Quiet Delivery Study",
            "category_id": "bedtime_story",
            "scenario_title": "The Night Baker",
            "speech_mode": "prepared",
            "difficulty": "medium",
            "audience_description": "Sleepy 6-year-old",
            "crowd_size": 1,
            "delivery_expectations": bedtime_cat["vocal_delivery_expectations"],
            "evaluation_criteria": bedtime_cat["evaluation_criteria"],
            "emotional_or_comedic_target": bedtime_cat["emotional_or_comedic_target"],
            "objectives": bedtime_cat["objectives"][:2],
            "scoring_weights": bedtime_cat["scoring_weights"],
            "rubric_version": bedtime_cat["rubric_version"],
            "reasoning_effort": "medium",
        },
    )
    assert r_lock.status_code == 200
    lock = r_lock.json()["lock"]
    assert lock["prompt_hash"]

    wav = make_wav_bytes()
    for pid, style in [("P01", "quiet / understated"), ("P02", "warm / soothing")]:
        r_ev = client.post(
            "/api/evaluate",
            files={"audio": (f"{pid}.wav", wav, "audio/wav")},
            data={
                "scenario_title": "SHOULD BE OVERRIDDEN BY LOCK",
                "audience_description": "SHOULD BE OVERRIDDEN",
                "participant_id": pid,
                "delivery_style_label": style,
                "benchmark_lock_id": lock["id"],
                "reasoning_effort": "low",  # should be overridden by lock's 'medium'
            },
        )
        assert r_ev.status_code == 200
        res_data = r_ev.json()
        assert res_data["recording"]["scenario_title"] == "The Night Baker"
        assert res_data["recording"]["participant_id"] == pid
        assert res_data["recording"]["delivery_style_label"] == style
        assert len(res_data["recording"]["audio_sha256"]) == 64
        assert res_data["evaluation"]["reasoning_effort"] == "medium"
        assert res_data["evaluation"]["prompt_hash"] == lock["prompt_hash"]

    # Both participants got the byte-for-byte identical frozen prompt & effort
    assert len(seen_prompts) == 2
    assert seen_prompts[0] == seen_prompts[1]

    # CSV export contains participant_id, delivery_style_label, audio_sha256, benchmark_lock_id, rubric_version
    csv_text = client.get("/api/evaluations/export.csv").text
    assert "participant_id" in csv_text
    assert "delivery_style_label" in csv_text
    assert "audio_sha256" in csv_text
    assert "P01" in csv_text and "P02" in csv_text


def test_unity_api_twists_idempotency_and_blind_delivery_style(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    test_settings = Settings(
        openai_api_key="sk-test-key",
        openai_model="gpt-6.3-astra",
        default_reasoning_effort="low",
        rubric_version="v2.1.0-test",
        data_dir=tmp_path,
        recordings_dir=tmp_path / "recordings",
        db_path=tmp_path / "test_unity.db",
    )

    from app.evaluator import build_judging_prompt

    call_log = []

    def fake_evaluate(
        audio_bytes,
        mime_type,
        rubric_context,
        reasoning_effort=None,
        model_override=None,
        settings=None,
        client=None,
    ):
        prompt = build_judging_prompt(rubric_context)
        call_log.append(prompt)

        ai_dict = sample_ai_response_dict(84)
        twists = rubric_context.get("twists") or []
        ai_dict["twist_evaluations"] = [
            {
                "twist_id": t["id"],
                "twist_text": t["text"],
                "twist_category": t["category"],
                "completed": True,
                "completion_score": 100,
                "integration_quality_score": 88,
                "twist_score": 92,
                "supporting_evidence": f"Integrated '{t['text']}' naturally.",
                "timestamp": "0:18-0:24",
            }
            for t in twists
        ]
        ai = SpeechEvaluationAIResponse.model_validate(ai_dict)
        score_breakdown = calculate_weighted_score(ai, rubric_context.get("scoring_weights") or test_settings.weights)
        usage = {
            "input_tokens": 520,
            "cached_input_tokens": 0,
            "audio_input_tokens": 180,
            "output_tokens": 310,
            "reasoning_tokens": 35,
            "total_tokens": 830,
        }
        cost = estimate_api_cost(usage, test_settings.pricing)
        return ai, {
            "model": model_override or "gpt-6.3-astra",
            "response_id": "resp_unity_1",
            "reasoning_effort": reasoning_effort or "low",
            "rubric_version": rubric_context["rubric_version"],
            "prompt_hash": "abc1234567890def",
            "latency_ms": 1100,
            "usage": usage,
            "cost": cost,
            "score_breakdown": score_breakdown,
            "api_diagnostics": {
                "requested_model": "gpt-6.3-astra",
                "returned_model": "gpt-6.3-astra",
                "response_id": "resp_unity_1",
                "response_status": "completed",
                "reasoning_effort": reasoning_effort or "low",
                "submitted_raw_audio": True,
                "transcription_used": False,
                "submission_mode": "Direct raw audio (input_audio base64 data URL; no transcription)",
                "input_content_types": ["input_audio", "input_text"],
                "audio_mime_type": mime_type,
                "audio_size_bytes": len(audio_bytes),
                "store_remotely": False,
                "latency_ms": 1100,
                "usage": usage,
                "estimated_cost_usd": cost["total_cost_usd"],
                "cost_breakdown": cost,
            },
        }

    monkeypatch.setattr("app.main.evaluate_speech_audio", fake_evaluate)
    app = create_app(settings=test_settings)
    client = TestClient(app)

    # 1. Unity health & catalog (100 twists across 5 categories)
    h = client.get("/api/unity/v1/health")
    assert h.status_code == 200
    assert h.json()["recommended_audio_format"] == "audio/wav"

    cat = client.get("/api/unity/v1/catalog").json()
    assert cat["twist_count_total"] == 100
    assert set(cat["twist_categories"].keys()) == {
        "references",
        "storytelling",
        "vocal_delivery",
        "required_phrases",
        "creative_techniques",
    }

    # 2. Generate 4-component scenario with 0..4 twists + individual reroll
    for tc in (0, 1, 2, 3, 4):
        g = client.post("/api/unity/v1/scenarios/generate", json={"difficulty": "medium", "twist_count": tc})
        assert g.status_code == 200
        assert len(g.json()["twists"]) == tc

    scenario = client.post(
        "/api/unity/v1/scenarios/generate",
        json={"difficulty": "medium", "twist_count": 2, "seed": 777},
    ).json()
    orig_ids = [t["id"] for t in scenario["twists"]]
    rerolled = client.post("/api/unity/v1/twists/reroll", json={"exclude_ids": orig_ids}).json()["twist"]
    assert rerolled["id"] not in orig_ids
    scenario["twists"][0] = rerolled

    # 3. Submit WAV via Unity API with Idempotency-Key & delivery_style_label
    wav = make_wav_bytes()
    idem_key = "unity-attempt-001"
    r1 = client.post(
        "/api/unity/v1/evaluations",
        headers={"Idempotency-Key": idem_key},
        files={"audio": ("unity_speech.wav", wav, "audio/wav")},
        data={
            "scenario_json": json.dumps(scenario),
            "participant_id": "player_42",
            "delivery_style_label": "SECRET_INTENDED_QUIET_STYLE",
            "duration_seconds": "42.5",
        },
    )
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["idempotent_replay"] is False
    assert len(b1["evaluation"]["ai_response"]["twist_evaluations"]) == 2
    assert b1["evaluation"]["score_breakdown"]["twist_summary"]["completed_twists"] == 2
    assert b1["recording"]["delivery_style_label"] == "SECRET_INTENDED_QUIET_STYLE"

    # Verify intended delivery_style_label was NEVER exposed to the AI judge prompt!
    assert len(call_log) == 1
    assert "SECRET_INTENDED_QUIET_STYLE" not in call_log[0]
    assert "player_42" not in call_log[0]

    # 4. Retry with SAME Idempotency-Key -> replayed with ZERO extra paid evaluations!
    r2 = client.post(
        "/api/unity/v1/evaluations",
        headers={"Idempotency-Key": idem_key},
        files={"audio": ("unity_speech.wav", wav, "audio/wav")},
        data={"scenario_json": json.dumps(scenario)},
    )
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["idempotent_replay"] is True
    assert b2["evaluation"]["id"] == b1["evaluation"]["id"]
    assert len(call_log) == 1  # Still only 1 OpenAI call!

    # 5. Status polling endpoint returns completed result
    st = client.get(f"/api/unity/v1/evaluations/{idem_key}/status")
    assert st.status_code == 200
    assert st.json()["status"] == "completed"
    assert st.json()["evaluation"]["id"] == b1["evaluation"]["id"]
