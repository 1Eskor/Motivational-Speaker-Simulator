"""FastAPI application for Standing Ovation — Modular AI Public Speaking Game Engine."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from app.categories import (
    DELIVERY_STYLE_PRESETS,
    LEGACY_MOTIVATIONAL_RUBRIC_VERSION,
    LEGACY_MOTIVATIONAL_WEIGHTS,
    get_all_categories,
    get_category,
)
from app.config import (
    ALLOWED_REASONING_EFFORTS,
    BASE_DIR,
    CANONICAL_MIME_MAP,
    MAX_AUDIO_UPLOAD_BYTES,
    Settings,
    get_settings,
    normalize_audio_mime_type,
)
from app.evaluator import EvaluationError, evaluate_speech_audio
from app.generator import generate_procedural_scenario
from app.motivational_engine import (
    MOTIVATIONAL_RUBRIC_VERSION,
    generate_motivational_scenario,
    get_motivational_catalog,
    reroll_single_twist,
)
from app.scenarios import DIFFICULTY_PRESETS, get_all_scenarios, get_scenario, sample_objectives
from app.schemas import (
    BenchmarkLockCreate,
    BenchmarkRunRequest,
    HumanRatingUpdate,
    ProceduralGenerateRequest,
    ReEvaluateRequest,
    RecordingMetadataUpdate,
    TwistRerollRequest,
)
from app.scoring import compute_benchmark_stats
from app.storage import LEGACY_BENCHMARK_LOCK_ID, LocalStorage

STATIC_DIR = BASE_DIR / "static"


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    cfg = settings or get_settings()
    storage = LocalStorage(
        db_path=cfg.db_path,
        recordings_dir=cfg.recordings_dir,
        default_model=cfg.openai_model,
    )

    app = FastAPI(
        title="Standing Ovation — Modular AI Public Speaking Game Engine",
        version="2.0.0",
        description="Local native-audio public speaking game engine & benchmark suite powered by GPT-6.3 Astra.",
    )
    app.state.settings = cfg
    app.state.storage = storage

    def _current_settings() -> Settings:
        return settings if settings is not None else get_settings()

    @app.exception_handler(EvaluationError)
    async def evaluation_error_handler(_request: Any, exc: EvaluationError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=exc.to_dict())

    @app.get("/api/health")
    def health() -> Dict[str, Any]:
        s = _current_settings()
        key_configured = bool(s.openai_api_key and s.openai_api_key != "sk-your-openai-api-key-here")
        return {
            "status": "ok",
            "model": s.openai_model,
            "default_reasoning_effort": s.default_reasoning_effort,
            "allowed_reasoning_efforts": list(ALLOWED_REASONING_EFFORTS),
            "rubric_version": s.rubric_version,
            "legacy_rubric_version": LEGACY_MOTIVATIONAL_RUBRIC_VERSION,
            "legacy_benchmark_lock_id": LEGACY_BENCHMARK_LOCK_ID,
            "api_key_configured": key_configured,
            "weights": s.weights.normalized(),
            "pricing": {
                "input_per_1m": s.pricing.input_per_1m,
                "cached_input_per_1m": s.pricing.cached_input_per_1m,
                "output_per_1m": s.pricing.output_per_1m,
            },
        }

    # ==================== CATEGORIES & PROCEDURAL GENERATOR ====================
    @app.get("/api/categories")
    def list_categories() -> Dict[str, Any]:
        return {
            "categories": get_all_categories(),
            "delivery_style_presets": DELIVERY_STYLE_PRESETS,
            "legacy_motivational_benchmark": {
                "lock_id": LEGACY_BENCHMARK_LOCK_ID,
                "rubric_version": LEGACY_MOTIVATIONAL_RUBRIC_VERSION,
                "scoring_weights": LEGACY_MOTIVATIONAL_WEIGHTS,
            },
        }

    @app.post("/api/scenarios/generate")
    def generate_scenario(body: ProceduralGenerateRequest) -> Dict[str, Any]:
        return generate_procedural_scenario(
            category_id=body.category_id,
            difficulty=body.difficulty,
            speech_mode=body.speech_mode,
            twist_count=body.twist_count,
            audience_id=body.audience_id,
            situation_id=body.situation_id,
            mission_id=body.mission_id,
            seed=body.seed,
        )

    @app.get("/api/motivational/catalog")
    def motivational_catalog() -> Dict[str, Any]:
        return get_motivational_catalog()

    @app.post("/api/scenarios/reroll-twist")
    def reroll_twist(body: TwistRerollRequest) -> Dict[str, Any]:
        return {
            "twist": reroll_single_twist(
                exclude_ids=body.exclude_ids,
                category=body.category,
                seed=body.seed,
            )
        }

    # Preserved legacy scenario endpoints for backwards compatibility
    @app.get("/api/scenarios")
    def list_scenarios() -> Dict[str, Any]:
        return {
            "scenarios": get_all_scenarios(),
            "difficulties": DIFFICULTY_PRESETS,
        }

    @app.get("/api/scenarios/{scenario_id}/objectives")
    def get_random_objectives(
        scenario_id: str,
        difficulty: str = Query(default="medium"),
    ) -> Dict[str, Any]:
        scenario = get_scenario(scenario_id)
        if not scenario:
            raise HTTPException(status_code=404, detail=f"Scenario '{scenario_id}' not found.")
        return {
            "scenario_id": scenario_id,
            "difficulty": difficulty,
            "objectives": sample_objectives(scenario_id, difficulty),
        }

    # ==================== BENCHMARK LOCKS ====================
    @app.get("/api/benchmark-locks")
    def list_benchmark_locks() -> Dict[str, Any]:
        return {"locks": storage.list_benchmark_locks()}

    @app.post("/api/benchmark-locks")
    def create_benchmark_lock(body: BenchmarkLockCreate) -> Dict[str, Any]:
        s = _current_settings()
        total_w = sum(body.scoring_weights.values())
        if total_w <= 0 or abs(total_w - 1.0) > 0.01:
            raise HTTPException(
                status_code=400,
                detail=f"Scoring weights must sum to 1.00 (100%). Received sum={round(total_w, 4)}.",
            )
        effort = body.reasoning_effort.strip().lower()
        if effort not in ALLOWED_REASONING_EFFORTS:
            raise HTTPException(status_code=400, detail=f"Invalid reasoning_effort '{effort}'.")

        cat = get_category(body.category_id)
        payload = body.model_dump()
        payload["model"] = (body.model or s.openai_model).strip()
        payload["reasoning_effort"] = effort
        payload["scenario_category"] = cat["name"] if cat else body.category_id
        lock = storage.create_benchmark_lock(payload)
        return {"lock": lock}

    @app.get("/api/benchmark-locks/{lock_id}")
    def get_benchmark_lock_detail(lock_id: str) -> Dict[str, Any]:
        lock = storage.get_benchmark_lock(lock_id)
        if not lock:
            raise HTTPException(status_code=404, detail="Benchmark lock not found.")
        recs = storage.list_recordings(benchmark_lock_id=lock_id)
        evals = storage.list_evaluations(benchmark_lock_id=lock_id)
        stats = compute_benchmark_stats(evals)
        return {
            "lock": lock,
            "recordings": recs,
            "evaluations": evals,
            "stats": stats,
        }

    @app.delete("/api/benchmark-locks/{lock_id}")
    def delete_benchmark_lock(lock_id: str) -> Dict[str, Any]:
        lock = storage.get_benchmark_lock(lock_id)
        if not lock:
            raise HTTPException(status_code=404, detail="Benchmark lock not found.")
        if lock.get("is_legacy_preset"):
            raise HTTPException(
                status_code=400,
                detail="The preserved v1.0.0 Legacy Motivational benchmark lock cannot be deleted.",
            )
        storage.delete_benchmark_lock(lock_id)
        return {"deleted": True, "lock_id": lock_id}

    # ==================== EVALUATION HELPERS ====================
    def _recording_to_rubric_context(rec: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "category_id": rec.get("category_id", "motivational_speaking"),
            "scenario_id": rec["scenario_id"],
            "scenario_title": rec["scenario_title"],
            "scenario_category": rec.get("scenario_category", "Custom"),
            "speech_mode": rec["speech_mode"],
            "difficulty": rec["difficulty"],
            "audience_description": rec["audience_description"],
            "crowd_size": rec["crowd_size"],
            "delivery_expectations": rec.get("delivery_expectations", ""),
            "evaluation_criteria": rec.get("evaluation_criteria", ""),
            "emotional_or_comedic_target": rec.get("emotional_or_comedic_target", ""),
            "objectives": rec.get("objectives", []),
            "rubric_version": rec["rubric_version"],
            "scoring_weights": rec.get("scoring_weights"),
            "locked_prompt_text": rec.get("locked_prompt_text"),
            "prompt_hash": rec.get("prompt_hash"),
            "audience_sentiment_metrics": rec.get("audience_sentiment_metrics"),
            "possible_audience_reactions": rec.get("possible_audience_reactions"),
            "twists": rec.get("twists") or [],
            "situation": rec.get("situation"),
            "speech_mission": rec.get("speech_mission"),
        }

    def _run_evaluation_with_idempotency(
        *,
        idempotency_key: Optional[str],
        audio_bytes: bytes,
        mime_type: str,
        original_filename: Optional[str],
        duration_seconds: Optional[float],
        rubric_context: Dict[str, Any],
        participant_id: Optional[str],
        delivery_style_label: Optional[str],
        active_lock_id: Optional[str],
        effective_effort: Optional[str],
        model_override: Optional[str],
        settings_obj: Settings,
    ) -> Dict[str, Any]:
        key = idempotency_key.strip() if idempotency_key and idempotency_key.strip() else None
        if key:
            claim_status, record = storage.begin_idempotent_request(key)
            if claim_status == "completed":
                rec = storage.get_recording(record["recording_id"]) if record.get("recording_id") else None
                ev = storage.get_evaluation(record["evaluation_id"]) if record.get("evaluation_id") else None
                if rec and ev:
                    return {
                        "idempotency_key": key,
                        "idempotent_replay": True,
                        "status": "completed",
                        "recording": rec,
                        "evaluation": ev,
                    }
            if claim_status == "in_progress":
                raise EvaluationError(
                    f"An evaluation with idempotency_key '{key}' is already in progress.",
                    status_code=409,
                    error_code="request_in_progress",
                    resolution=f"Poll GET /api/unity/v1/evaluations/{key}/status instead of submitting a duplicate request.",
                )

        try:
            recording = storage.save_recording(
                audio_bytes=audio_bytes,
                mime_type=mime_type,
                original_filename=original_filename,
                duration_seconds=duration_seconds,
                rubric_context=rubric_context,
                participant_id=participant_id,
                delivery_style_label=delivery_style_label,
                benchmark_lock_id=active_lock_id,
            )

            validated, metadata = evaluate_speech_audio(
                audio_bytes=audio_bytes,
                mime_type=mime_type,
                rubric_context=rubric_context,
                reasoning_effort=effective_effort,
                model_override=model_override,
                settings=settings_obj,
            )

            evaluation = storage.save_evaluation(
                recording=recording,
                ai_response_dict=validated.model_dump(),
                metadata=metadata,
            )
            if key:
                storage.complete_idempotent_request(key, recording["id"], evaluation["id"])
            return {
                "idempotency_key": key,
                "idempotent_replay": False,
                "status": "completed",
                "recording": recording,
                "evaluation": evaluation,
            }
        except EvaluationError as exc:
            if key:
                storage.fail_idempotent_request(key, exc.to_dict())
            raise
        except Exception as exc:
            if key:
                storage.fail_idempotent_request(key, {"error": "unexpected_error", "message": str(exc)})
            raise

    @app.post("/api/evaluate")
    async def evaluate_new_recording(
        audio: UploadFile = File(...),
        category_id: str = Form("motivational_speaking"),
        scenario_id: str = Form("custom"),
        scenario_title: str = Form(...),
        scenario_category: str = Form("Custom"),
        speech_mode: str = Form("prepared"),
        difficulty: str = Form("medium"),
        audience_description: str = Form(...),
        crowd_size: int = Form(100),
        delivery_expectations: str = Form(""),
        evaluation_criteria: str = Form(""),
        emotional_or_comedic_target: str = Form(""),
        objectives_json: str = Form("[]"),
        twists_json: str = Form("[]"),
        situation_json: Optional[str] = Form(None),
        speech_mission_json: Optional[str] = Form(None),
        scoring_weights_json: Optional[str] = Form(None),
        rubric_version: Optional[str] = Form(None),
        audience_sentiment_metrics_json: Optional[str] = Form(None),
        possible_audience_reactions_json: Optional[str] = Form(None),
        participant_id: Optional[str] = Form(None),
        delivery_style_label: Optional[str] = Form(None),
        benchmark_lock_id: Optional[str] = Form(None),
        duration_seconds: Optional[float] = Form(None),
        reasoning_effort: Optional[str] = Form(None),
        idempotency_key: Optional[str] = Form(None),
        idempotency_key_header: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        s = _current_settings()

        audio_bytes = await audio.read()
        if not audio_bytes:
            raise EvaluationError(
                "Uploaded audio file is empty.",
                status_code=400,
                error_code="empty_audio",
                resolution="Record at least a few seconds of audio or select a non-empty audio file.",
            )
        if len(audio_bytes) > MAX_AUDIO_UPLOAD_BYTES:
            raise EvaluationError(
                f"Audio file exceeds the {MAX_AUDIO_UPLOAD_BYTES // (1024 * 1024)} MB local upload limit.",
                status_code=413,
                error_code="audio_too_large",
                resolution="Use a shorter recording or compressed format (WebM, MP3, M4A, OGG).",
            )

        try:
            mime_type = normalize_audio_mime_type(audio.content_type, audio.filename)
        except ValueError as exc:
            raise EvaluationError(
                str(exc),
                status_code=400,
                error_code="unsupported_audio_format",
                resolution="Record in Chrome/Safari/Firefox or upload a .webm, .wav, .mp3, .m4a, .ogg, or .pcm file.",
            ) from exc

        model_override: Optional[str] = None
        effective_effort = reasoning_effort

        # If a Benchmark Lock is active, enforce its exact frozen scenario, objectives, weights, model, effort & prompt!
        if benchmark_lock_id and benchmark_lock_id.strip():
            lock = storage.get_benchmark_lock(benchmark_lock_id.strip())
            if not lock:
                raise EvaluationError(
                    f"Benchmark lock '{benchmark_lock_id}' not found.",
                    status_code=404,
                    error_code="benchmark_lock_not_found",
                    resolution="Select a valid benchmark lock or unlock before evaluating.",
                )
            cat = get_category(lock["category_id"])
            rubric_context = {
                "category_id": lock["category_id"],
                "scenario_id": lock["scenario_id"],
                "scenario_title": lock["scenario_title"],
                "scenario_category": cat["name"] if cat else lock["category_id"],
                "speech_mode": lock["speech_mode"],
                "difficulty": lock["difficulty"],
                "audience_description": lock["audience_description"],
                "crowd_size": lock["crowd_size"],
                "delivery_expectations": lock["delivery_expectations"],
                "evaluation_criteria": lock["evaluation_criteria"],
                "emotional_or_comedic_target": lock["emotional_or_comedic_target"],
                "objectives": lock["objectives"],
                "scoring_weights": lock["scoring_weights"],
                "rubric_version": lock["rubric_version"],
                "locked_prompt_text": lock["locked_prompt_text"],
                "prompt_hash": lock["prompt_hash"],
                "audience_sentiment_metrics": lock.get("audience_sentiment_metrics"),
                "possible_audience_reactions": lock.get("possible_audience_reactions"),
            }
            model_override = lock["model"]
            effective_effort = lock["reasoning_effort"]
            active_lock_id: Optional[str] = lock["id"]
        else:
            active_lock_id = None
            try:
                objectives = json.loads(objectives_json)
                if not isinstance(objectives, list):
                    objectives = []
                objectives = [str(o).strip() for o in objectives if str(o).strip()]
            except json.JSONDecodeError:
                objectives = []

            parsed_weights: Optional[Dict[str, float]] = None
            if scoring_weights_json:
                try:
                    raw_w = json.loads(scoring_weights_json)
                    if isinstance(raw_w, dict) and raw_w:
                        parsed_weights = {str(k): float(v) for k, v in raw_w.items()}
                except (json.JSONDecodeError, ValueError, TypeError):
                    parsed_weights = None

            parsed_sentiment = None
            if audience_sentiment_metrics_json:
                try:
                    parsed_sentiment = json.loads(audience_sentiment_metrics_json)
                except json.JSONDecodeError:
                    parsed_sentiment = None

            parsed_reactions = None
            if possible_audience_reactions_json:
                try:
                    parsed_reactions = json.loads(possible_audience_reactions_json)
                except json.JSONDecodeError:
                    parsed_reactions = None

            parsed_twists: List[Dict[str, Any]] = []
            try:
                raw_twists = json.loads(twists_json)
                if isinstance(raw_twists, list):
                    parsed_twists = [t for t in raw_twists if isinstance(t, dict) and t.get("text")]
            except json.JSONDecodeError:
                parsed_twists = []

            parsed_situation = None
            if situation_json:
                try:
                    parsed_situation = json.loads(situation_json)
                except json.JSONDecodeError:
                    parsed_situation = None

            parsed_mission = None
            if speech_mission_json:
                try:
                    parsed_mission = json.loads(speech_mission_json)
                except json.JSONDecodeError:
                    parsed_mission = None

            cat = get_category(category_id)
            built_in = get_scenario(scenario_id)
            effective_weights = (
                parsed_weights
                or (cat["scoring_weights"] if cat else None)
                or s.weights.normalized()
            )
            effective_rubric_ver = (
                (rubric_version.strip() if rubric_version and rubric_version.strip() else None)
                or (MOTIVATIONAL_RUBRIC_VERSION if category_id == "motivational_speaking" and parsed_twists else None)
                or (cat["rubric_version"] if cat else None)
                or s.rubric_version
            )
            diff_key = difficulty if difficulty in DIFFICULTY_PRESETS else "medium"
            diff_cfg = cat["difficulty_settings"][diff_key] if cat else DIFFICULTY_PRESETS[diff_key]

            rubric_context = {
                "category_id": cat["id"] if cat else category_id,
                "scenario_id": scenario_id,
                "scenario_title": scenario_title.strip() or (built_in["title"] if built_in else "Custom Speech"),
                "scenario_category": scenario_category.strip()
                or (cat["name"] if cat else (built_in["category"] if built_in else "Custom")),
                "speech_mode": speech_mode if speech_mode in ("prepared", "improvised") else "prepared",
                "difficulty": diff_key,
                "audience_description": audience_description.strip()
                or (built_in["default_audience_description"] if built_in else "General audience"),
                "crowd_size": max(1, int(crowd_size)),
                "delivery_expectations": delivery_expectations.strip()
                or (cat["vocal_delivery_expectations"] if cat else "")
                or (built_in["delivery_expectations"] if built_in else "Context-appropriate, clear, authentic delivery."),
                "evaluation_criteria": evaluation_criteria.strip()
                or (cat["evaluation_criteria"] if cat else "")
                or (built_in["evaluation_criteria"] if built_in else "Audience fit, clarity, and rhetorical effectiveness."),
                "emotional_or_comedic_target": emotional_or_comedic_target.strip()
                or (cat["emotional_or_comedic_target"] if cat else "")
                or (built_in["emotional_or_comedic_target"] if built_in else "Authentic connection appropriate to the room."),
                "objectives": objectives,
                "twists": parsed_twists,
                "situation": parsed_situation,
                "speech_mission": parsed_mission,
                "scoring_weights": effective_weights,
                "rubric_version": effective_rubric_ver,
                "audience_temperament": diff_cfg.get("audience_temperament"),
                "rubric_strictness": diff_cfg.get("rubric_strictness"),
                "audience_sentiment_metrics": parsed_sentiment
                or (cat["audience_sentiment_metrics"] if cat else None),
                "possible_audience_reactions": parsed_reactions
                or (cat["possible_audience_reactions"] if cat else None),
            }

        return _run_evaluation_with_idempotency(
            idempotency_key=idempotency_key or idempotency_key_header,
            audio_bytes=audio_bytes,
            mime_type=mime_type,
            original_filename=audio.filename,
            duration_seconds=duration_seconds,
            rubric_context=rubric_context,
            participant_id=participant_id,
            delivery_style_label=delivery_style_label,
            active_lock_id=active_lock_id,
            effective_effort=effective_effort,
            model_override=model_override,
            settings_obj=s,
        )

    # ==================== UNITY C# CLIENT API (v1) ====================
    @app.get("/api/unity/v1/health")
    def unity_health() -> Dict[str, Any]:
        s = _current_settings()
        key_configured = bool(s.openai_api_key and s.openai_api_key != "sk-your-openai-api-key-here")
        return {
            "status": "ok",
            "api_version": "unity-v1",
            "model": s.openai_model,
            "default_reasoning_effort": s.default_reasoning_effort,
            "api_key_configured": key_configured,
            "recommended_audio_format": "audio/wav",
            "supported_audio_mime_types": sorted(set(CANONICAL_MIME_MAP.values())),
            "max_audio_bytes": MAX_AUDIO_UPLOAD_BYTES,
            "recommended_timeout_seconds": 90,
            "rubric_version": MOTIVATIONAL_RUBRIC_VERSION,
        }

    @app.get("/api/unity/v1/catalog")
    def unity_catalog() -> Dict[str, Any]:
        return get_motivational_catalog()

    @app.post("/api/unity/v1/scenarios/generate")
    def unity_generate_scenario(body: ProceduralGenerateRequest) -> Dict[str, Any]:
        return generate_motivational_scenario(
            audience_id=body.audience_id,
            situation_id=body.situation_id,
            mission_id=body.mission_id,
            difficulty=body.difficulty,
            speech_mode=body.speech_mode,
            twist_count=body.twist_count,
            seed=body.seed,
        )

    @app.post("/api/unity/v1/twists/reroll")
    def unity_reroll_twist(body: TwistRerollRequest) -> Dict[str, Any]:
        return {
            "twist": reroll_single_twist(
                exclude_ids=body.exclude_ids,
                category=body.category,
                seed=body.seed,
            )
        }

    @app.post("/api/unity/v1/evaluations")
    async def unity_evaluate_speech(
        audio: UploadFile = File(...),
        scenario_json: str = Form(...),
        idempotency_key: Optional[str] = Form(None),
        idempotency_key_header: Optional[str] = Header(default=None, alias="Idempotency-Key"),
        participant_id: Optional[str] = Form(None),
        delivery_style_label: Optional[str] = Form(None),
        benchmark_lock_id: Optional[str] = Form(None),
        duration_seconds: Optional[float] = Form(None),
        reasoning_effort: Optional[str] = Form(None),
    ) -> Dict[str, Any]:
        s = _current_settings()
        eff_key = idempotency_key or idempotency_key_header

        audio_bytes = await audio.read()
        if not audio_bytes:
            raise EvaluationError(
                "Uploaded audio file is empty.",
                status_code=400,
                error_code="empty_audio",
                resolution="Export a non-empty 16-bit PCM WAV clip from Unity Microphone.Start before uploading.",
            )
        if len(audio_bytes) > MAX_AUDIO_UPLOAD_BYTES:
            raise EvaluationError(
                f"Audio file exceeds the {MAX_AUDIO_UPLOAD_BYTES // (1024 * 1024)} MB upload limit.",
                status_code=413,
                error_code="audio_too_large",
                resolution="Record at 16 kHz mono 16-bit WAV to keep clips small and crisp.",
            )

        try:
            mime_type = normalize_audio_mime_type(audio.content_type, audio.filename)
        except ValueError as exc:
            raise EvaluationError(
                str(exc),
                status_code=400,
                error_code="unsupported_audio_format",
                resolution="Upload a .wav (recommended for Unity), .mp3, .m4a, .webm, .ogg, or .pcm file.",
            ) from exc

        try:
            sc = json.loads(scenario_json)
            if not isinstance(sc, dict):
                raise ValueError("scenario_json must be a JSON object.")
        except (json.JSONDecodeError, ValueError) as exc:
            raise EvaluationError(
                f"Invalid scenario_json: {exc}",
                status_code=400,
                error_code="invalid_scenario_json",
                resolution="Pass the exact JSON object returned by POST /api/unity/v1/scenarios/generate.",
            ) from exc

        model_override: Optional[str] = None
        effective_effort = reasoning_effort
        active_lock_id: Optional[str] = None

        if benchmark_lock_id and benchmark_lock_id.strip():
            lock = storage.get_benchmark_lock(benchmark_lock_id.strip())
            if not lock:
                raise EvaluationError(
                    f"Benchmark lock '{benchmark_lock_id}' not found.",
                    status_code=404,
                    error_code="benchmark_lock_not_found",
                    resolution="Use a valid benchmark_lock_id or omit it for standard gameplay.",
                )
            rubric_context = {
                "category_id": lock["category_id"],
                "scenario_id": lock["scenario_id"],
                "scenario_title": lock["scenario_title"],
                "scenario_category": "Motivational Speaking",
                "speech_mode": lock["speech_mode"],
                "difficulty": lock["difficulty"],
                "audience_description": lock["audience_description"],
                "crowd_size": lock["crowd_size"],
                "delivery_expectations": lock["delivery_expectations"],
                "evaluation_criteria": lock["evaluation_criteria"],
                "emotional_or_comedic_target": lock["emotional_or_comedic_target"],
                "objectives": lock["objectives"],
                "twists": [],
                "scoring_weights": lock["scoring_weights"],
                "rubric_version": lock["rubric_version"],
                "locked_prompt_text": lock["locked_prompt_text"],
                "prompt_hash": lock["prompt_hash"],
            }
            model_override = lock["model"]
            effective_effort = lock["reasoning_effort"]
            active_lock_id = lock["id"]
        else:
            rubric_context = {
                "category_id": sc.get("category_id") or "motivational_speaking",
                "scenario_id": sc.get("scenario_id") or "unity_custom",
                "scenario_title": sc.get("scenario_title") or "Motivational Speech",
                "scenario_category": sc.get("category_name") or "Motivational Speaking",
                "speech_mode": sc.get("speech_mode") or "prepared",
                "difficulty": sc.get("difficulty") or "medium",
                "audience_description": sc.get("audience_description") or "General audience",
                "crowd_size": int(sc.get("crowd_size") or 100),
                "delivery_expectations": sc.get("delivery_expectations") or "",
                "evaluation_criteria": sc.get("evaluation_criteria") or "",
                "emotional_or_comedic_target": sc.get("emotional_or_comedic_target") or "",
                "objectives": sc.get("objectives") or [],
                "twists": sc.get("twists") or [],
                "situation": sc.get("situation"),
                "speech_mission": sc.get("speech_mission"),
                "scoring_weights": sc.get("scoring_weights") or LEGACY_MOTIVATIONAL_WEIGHTS,
                "rubric_version": sc.get("rubric_version") or MOTIVATIONAL_RUBRIC_VERSION,
                "audience_temperament": sc.get("audience_temperament"),
                "rubric_strictness": sc.get("rubric_strictness"),
            }

        return _run_evaluation_with_idempotency(
            idempotency_key=eff_key,
            audio_bytes=audio_bytes,
            mime_type=mime_type,
            original_filename=audio.filename,
            duration_seconds=duration_seconds,
            rubric_context=rubric_context,
            participant_id=participant_id,
            delivery_style_label=delivery_style_label,
            active_lock_id=active_lock_id,
            effective_effort=effective_effort,
            model_override=model_override,
            settings_obj=s,
        )

    @app.get("/api/unity/v1/evaluations/{idempotency_key}/status")
    def unity_evaluation_status(idempotency_key: str) -> Dict[str, Any]:
        record = storage.get_idempotent_request(idempotency_key)
        if not record:
            raise HTTPException(status_code=404, detail=f"No evaluation found for idempotency_key '{idempotency_key}'.")
        rec = storage.get_recording(record["recording_id"]) if record.get("recording_id") else None
        ev = storage.get_evaluation(record["evaluation_id"]) if record.get("evaluation_id") else None
        return {
            "idempotency_key": record["idempotency_key"],
            "status": record["status"],
            "recording": rec,
            "evaluation": ev,
            "error": record.get("error"),
            "created_at": record["created_at"],
            "updated_at": record["updated_at"],
        }

    @app.post("/api/recordings/{recording_id}/re-evaluate")
    def re_evaluate_recording(recording_id: str, body: ReEvaluateRequest) -> Dict[str, Any]:
        s = _current_settings()
        rec = storage.get_recording(recording_id)
        if not rec:
            raise HTTPException(status_code=404, detail="Recording not found.")
        if rec.get("audio_deleted") or not Path(rec["file_path"]).exists():
            raise EvaluationError(
                "Local audio file for this recording has been deleted (evaluation history is preserved).",
                status_code=404,
                error_code="audio_file_missing",
                resolution="Record or upload a new speech to evaluate.",
            )

        audio_bytes = Path(rec["file_path"]).read_bytes()
        rubric_context = _recording_to_rubric_context(rec)

        model_override = None
        effort = body.reasoning_effort
        if rec.get("benchmark_lock_id"):
            lock = storage.get_benchmark_lock(rec["benchmark_lock_id"])
            if lock:
                model_override = lock["model"]
                effort = effort or lock["reasoning_effort"]

        validated, metadata = evaluate_speech_audio(
            audio_bytes=audio_bytes,
            mime_type=rec["mime_type"],
            rubric_context=rubric_context,
            reasoning_effort=effort,
            model_override=model_override,
            settings=s,
        )
        evaluation = storage.save_evaluation(
            recording=rec,
            ai_response_dict=validated.model_dump(),
            metadata=metadata,
        )
        return {
            "recording": rec,
            "evaluation": evaluation,
        }

    @app.post("/api/recordings/{recording_id}/benchmark")
    def benchmark_recording(recording_id: str, body: BenchmarkRunRequest) -> Dict[str, Any]:
        s = _current_settings()
        rec = storage.get_recording(recording_id)
        if not rec:
            raise HTTPException(status_code=404, detail="Recording not found.")
        if rec.get("audio_deleted") or not Path(rec["file_path"]).exists():
            raise EvaluationError(
                "Local audio file for this recording has been deleted (evaluation history is preserved).",
                status_code=404,
                error_code="audio_file_missing",
                resolution="Upload or record audio again before running new benchmark evaluations.",
            )

        audio_bytes = Path(rec["file_path"]).read_bytes()
        rubric_context = _recording_to_rubric_context(rec)
        model_override = None
        effort = body.reasoning_effort
        if rec.get("benchmark_lock_id"):
            lock = storage.get_benchmark_lock(rec["benchmark_lock_id"])
            if lock:
                model_override = lock["model"]
                effort = effort or lock["reasoning_effort"]

        new_runs: List[Dict[str, Any]] = []
        for _ in range(body.runs):
            validated, metadata = evaluate_speech_audio(
                audio_bytes=audio_bytes,
                mime_type=rec["mime_type"],
                rubric_context=rubric_context,
                reasoning_effort=effort,
                model_override=model_override,
                settings=s,
            )
            ev = storage.save_evaluation(
                recording=rec,
                ai_response_dict=validated.model_dump(),
                metadata=metadata,
            )
            new_runs.append(ev)

        all_evals = storage.list_evaluations(recording_id=recording_id)
        stats = compute_benchmark_stats(all_evals, human_score=rec.get("human_score"))
        return {
            "recording": rec,
            "new_runs": new_runs,
            "evaluations": all_evals,
            "stats": stats,
        }

    @app.get("/api/recordings")
    def list_recordings(
        category_id: Optional[str] = Query(default=None),
        benchmark_lock_id: Optional[str] = Query(default=None),
        participant_id: Optional[str] = Query(default=None),
        rubric_version: Optional[str] = Query(default=None),
    ) -> Dict[str, Any]:
        return {
            "recordings": storage.list_recordings(
                category_id=category_id,
                benchmark_lock_id=benchmark_lock_id,
                participant_id=participant_id,
                rubric_version=rubric_version,
            )
        }

    @app.get("/api/recordings/{recording_id}")
    def get_recording_detail(recording_id: str) -> Dict[str, Any]:
        rec = storage.get_recording(recording_id)
        if not rec:
            raise HTTPException(status_code=404, detail="Recording not found.")
        evals = storage.list_evaluations(recording_id=recording_id)
        stats = compute_benchmark_stats(evals, human_score=rec.get("human_score"))
        return {
            "recording": rec,
            "evaluations": evals,
            "stats": stats,
        }

    @app.get("/api/recordings/{recording_id}/audio")
    def stream_recording_audio(recording_id: str) -> FileResponse:
        rec = storage.get_recording(recording_id)
        if not rec:
            raise HTTPException(status_code=404, detail="Recording not found.")
        audio_path = Path(rec["file_path"])
        if rec.get("audio_deleted") or not audio_path.exists():
            raise HTTPException(status_code=404, detail="Audio file was deleted (evaluation history is preserved).")
        return FileResponse(path=str(audio_path), media_type=rec["mime_type"], filename=rec["filename"])

    @app.patch("/api/recordings/{recording_id}/human-rating")
    def patch_human_rating(recording_id: str, body: HumanRatingUpdate) -> Dict[str, Any]:
        updated = storage.update_human_rating(recording_id, body.human_score, body.human_notes)
        if not updated:
            raise HTTPException(status_code=404, detail="Recording not found.")
        evals = storage.list_evaluations(recording_id=recording_id)
        stats = compute_benchmark_stats(evals, human_score=updated.get("human_score"))
        return {
            "recording": updated,
            "stats": stats,
        }

    @app.patch("/api/recordings/{recording_id}/metadata")
    def patch_recording_metadata(recording_id: str, body: RecordingMetadataUpdate) -> Dict[str, Any]:
        updated = storage.update_recording_metadata(
            recording_id, body.participant_id, body.delivery_style_label
        )
        if not updated:
            raise HTTPException(status_code=404, detail="Recording not found.")
        return {"recording": updated}

    @app.delete("/api/recordings/{recording_id}")
    def delete_recording(
        recording_id: str,
        confirm: bool = Query(default=False, description="Must be true to confirm permanent audio file deletion."),
    ) -> Dict[str, Any]:
        if not confirm:
            raise HTTPException(
                status_code=400,
                detail="Deletion requires explicit confirmation (?confirm=true). Deleting audio preserves evaluation history.",
            )
        updated = storage.delete_recording_audio(recording_id)
        if not updated:
            raise HTTPException(status_code=404, detail="Recording not found.")
        eval_count = len(storage.list_evaluations(recording_id=recording_id))
        return {
            "deleted_audio": True,
            "history_preserved": True,
            "preserved_evaluation_count": eval_count,
            "recording": updated,
        }

    @app.get("/api/evaluations")
    def list_evaluations(
        recording_id: Optional[str] = Query(default=None),
        benchmark_lock_id: Optional[str] = Query(default=None),
        category_id: Optional[str] = Query(default=None),
    ) -> Dict[str, Any]:
        return {
            "evaluations": storage.list_evaluations(
                recording_id=recording_id,
                benchmark_lock_id=benchmark_lock_id,
                category_id=category_id,
            )
        }

    @app.get("/api/evaluations/export.csv")
    def export_csv() -> PlainTextResponse:
        csv_text = storage.export_evaluations_csv()
        return PlainTextResponse(
            content=csv_text,
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="standing_ovation_evaluations.csv"'},
        )

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/")
    def index() -> FileResponse:
        index_path = STATIC_DIR / "index.html"
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="Frontend index.html not found.")
        return FileResponse(str(index_path))

    return app


app = create_app()
