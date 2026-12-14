"""Local SQLite storage for recordings, evaluations, benchmark locks, human ratings, safe audio deletion, and CSV export."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.categories import LEGACY_MOTIVATIONAL_RUBRIC_VERSION, LEGACY_MOTIVATIONAL_WEIGHTS
from app.config import SUPPORTED_AUDIO_MIME_TYPES
from app.evaluator import build_judging_prompt, compute_prompt_hash
from app.scenarios import get_scenario

LEGACY_BENCHMARK_LOCK_ID = "lock_legacy_motivational_v1"


class LocalStorage:
    def __init__(self, db_path: Path, recordings_dir: Path, default_model: str = "gpt-6.3-astra") -> None:
        self.db_path = db_path
        self.recordings_dir = recordings_dir
        self.default_model = default_model
        self._idempotency_lock = threading.Lock()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.recordings_dir.mkdir(parents=True, exist_ok=True)
        self._init_db()
        self._ensure_legacy_motivational_benchmark()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _ensure_columns(self, conn: sqlite3.Connection, table: str, columns: Dict[str, str]) -> None:
        existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        for col_name, col_def in columns.items():
            if col_name not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}")

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS benchmark_locks (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    category_id TEXT NOT NULL,
                    scenario_id TEXT NOT NULL,
                    scenario_title TEXT NOT NULL,
                    speech_mode TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    audience_description TEXT NOT NULL,
                    crowd_size INTEGER NOT NULL,
                    delivery_expectations TEXT,
                    evaluation_criteria TEXT,
                    emotional_or_comedic_target TEXT,
                    objectives_json TEXT NOT NULL,
                    scoring_weights_json TEXT NOT NULL,
                    rubric_version TEXT NOT NULL,
                    model TEXT NOT NULL,
                    reasoning_effort TEXT NOT NULL,
                    locked_prompt_text TEXT NOT NULL,
                    prompt_hash TEXT NOT NULL,
                    audience_sentiment_metrics_json TEXT,
                    possible_audience_reactions_json TEXT,
                    is_legacy_preset INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS recordings (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    mime_type TEXT NOT NULL,
                    file_size_bytes INTEGER NOT NULL,
                    duration_seconds REAL,
                    scenario_id TEXT NOT NULL,
                    scenario_title TEXT NOT NULL,
                    scenario_category TEXT,
                    speech_mode TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    audience_description TEXT NOT NULL,
                    crowd_size INTEGER NOT NULL,
                    delivery_expectations TEXT,
                    evaluation_criteria TEXT,
                    emotional_or_comedic_target TEXT,
                    objectives_json TEXT NOT NULL,
                    rubric_version TEXT NOT NULL,
                    human_score REAL,
                    human_notes TEXT
                );

                CREATE TABLE IF NOT EXISTS evaluations (
                    id TEXT PRIMARY KEY,
                    recording_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    scenario_id TEXT NOT NULL,
                    scenario_title TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    rubric_version TEXT NOT NULL,
                    model TEXT NOT NULL,
                    reasoning_effort TEXT NOT NULL,
                    audio_duration_seconds REAL,
                    final_score REAL NOT NULL,
                    grade TEXT NOT NULL,
                    score_breakdown_json TEXT NOT NULL,
                    ai_response_json TEXT NOT NULL,
                    usage_json TEXT NOT NULL,
                    estimated_cost_usd REAL NOT NULL,
                    cost_breakdown_json TEXT NOT NULL,
                    latency_ms INTEGER NOT NULL,
                    api_diagnostics_json TEXT,
                    FOREIGN KEY (recording_id) REFERENCES recordings(id)
                );

                CREATE INDEX IF NOT EXISTS idx_evaluations_recording_id ON evaluations(recording_id);
                CREATE INDEX IF NOT EXISTS idx_evaluations_created_at ON evaluations(created_at DESC);

                CREATE TABLE IF NOT EXISTS idempotency_requests (
                    idempotency_key TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    recording_id TEXT,
                    evaluation_id TEXT,
                    error_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )

            # Backwards-compatible migrations for existing databases
            self._ensure_columns(
                conn,
                "recordings",
                {
                    "category_id": "TEXT DEFAULT 'motivational_speaking'",
                    "participant_id": "TEXT",
                    "delivery_style_label": "TEXT",
                    "audio_sha256": "TEXT",
                    "benchmark_lock_id": "TEXT",
                    "scoring_weights_json": "TEXT",
                    "locked_prompt_text": "TEXT",
                    "prompt_hash": "TEXT",
                    "audience_sentiment_metrics_json": "TEXT",
                    "possible_audience_reactions_json": "TEXT",
                    "twists_json": "TEXT",
                    "situation_json": "TEXT",
                    "speech_mission_json": "TEXT",
                    "audio_deleted": "INTEGER NOT NULL DEFAULT 0",
                    "audio_deleted_at": "TEXT",
                },
            )
            self._ensure_columns(
                conn,
                "evaluations",
                {
                    "api_diagnostics_json": "TEXT",
                    "category_id": "TEXT DEFAULT 'motivational_speaking'",
                    "participant_id": "TEXT",
                    "delivery_style_label": "TEXT",
                    "audio_sha256": "TEXT",
                    "benchmark_lock_id": "TEXT",
                    "prompt_hash": "TEXT",
                },
            )

    def _ensure_legacy_motivational_benchmark(self) -> None:
        """Preserve the original v1.0.0 Motivational Speaking rubric as a versioned benchmark lock."""
        with self._connect() as conn:
            exists = conn.execute(
                "SELECT id FROM benchmark_locks WHERE id = ?", (LEGACY_BENCHMARK_LOCK_ID,)
            ).fetchone()
            if exists:
                return

            marathon = get_scenario("marathon_runners") or {}
            objectives = [
                "Acknowledge the months of early mornings and unseen training sacrifices.",
                "Give runners a concrete mental anchor for hitting 'the wall' around mile 20.",
                "Reframe pre-race anxiety as readiness and energy.",
            ]
            rubric_ctx = {
                "category_id": "motivational_speaking",
                "scenario_category": "Athletic Motivation",
                "scenario_title": marathon.get("title", "Motivational Speech for Marathon Runners"),
                "speech_mode": "prepared",
                "difficulty": "medium",
                "audience_description": marathon.get(
                    "default_audience_description",
                    "1,200 amateur and seasoned marathon runners shivering in the 5:30 AM starting corral.",
                ),
                "crowd_size": int(marathon.get("default_crowd_size", 1200)),
                "delivery_expectations": marathon.get("delivery_expectations", ""),
                "evaluation_criteria": marathon.get("evaluation_criteria", ""),
                "emotional_or_comedic_target": marathon.get("emotional_or_comedic_target", ""),
                "objectives": objectives,
                "rubric_version": LEGACY_MOTIVATIONAL_RUBRIC_VERSION,
            }
            prompt_text = build_judging_prompt(rubric_ctx)
            prompt_hash = compute_prompt_hash(prompt_text)

            conn.execute(
                """
                INSERT INTO benchmark_locks (
                    id, created_at, name, description, category_id, scenario_id, scenario_title,
                    speech_mode, difficulty, audience_description, crowd_size,
                    delivery_expectations, evaluation_criteria, emotional_or_comedic_target,
                    objectives_json, scoring_weights_json, rubric_version, model, reasoning_effort,
                    locked_prompt_text, prompt_hash, is_legacy_preset
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    LEGACY_BENCHMARK_LOCK_ID,
                    datetime.now(timezone.utc).isoformat(),
                    "Original Motivational Speaking Rubric (v1.0.0 Legacy)",
                    "Preserved v1.0.0 benchmark lock (Marathon Runners, 20/20/15/15/15/15 weights) so historical results remain comparable.",
                    "motivational_speaking",
                    "marathon_runners",
                    rubric_ctx["scenario_title"],
                    "prepared",
                    "medium",
                    rubric_ctx["audience_description"],
                    rubric_ctx["crowd_size"],
                    rubric_ctx["delivery_expectations"],
                    rubric_ctx["evaluation_criteria"],
                    rubric_ctx["emotional_or_comedic_target"],
                    json.dumps(objectives),
                    json.dumps(LEGACY_MOTIVATIONAL_WEIGHTS),
                    LEGACY_MOTIVATIONAL_RUBRIC_VERSION,
                    self.default_model,
                    "low",
                    prompt_text,
                    prompt_hash,
                ),
            )

    # ==================== BENCHMARK LOCKS ====================
    def _row_to_benchmark_lock(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "created_at": row["created_at"],
            "name": row["name"],
            "description": row["description"] or "",
            "category_id": row["category_id"],
            "scenario_id": row["scenario_id"],
            "scenario_title": row["scenario_title"],
            "speech_mode": row["speech_mode"],
            "difficulty": row["difficulty"],
            "audience_description": row["audience_description"],
            "crowd_size": row["crowd_size"],
            "delivery_expectations": row["delivery_expectations"] or "",
            "evaluation_criteria": row["evaluation_criteria"] or "",
            "emotional_or_comedic_target": row["emotional_or_comedic_target"] or "",
            "objectives": json.loads(row["objectives_json"]),
            "scoring_weights": json.loads(row["scoring_weights_json"]),
            "rubric_version": row["rubric_version"],
            "model": row["model"],
            "reasoning_effort": row["reasoning_effort"],
            "locked_prompt_text": row["locked_prompt_text"],
            "prompt_hash": row["prompt_hash"],
            "audience_sentiment_metrics": json.loads(row["audience_sentiment_metrics_json"])
            if row["audience_sentiment_metrics_json"]
            else None,
            "possible_audience_reactions": json.loads(row["possible_audience_reactions_json"])
            if row["possible_audience_reactions_json"]
            else None,
            "is_legacy_preset": bool(row["is_legacy_preset"]),
        }

    def create_benchmark_lock(self, data: Dict[str, Any]) -> Dict[str, Any]:
        lock_id = f"lock_{uuid.uuid4().hex[:10]}"
        created_at = datetime.now(timezone.utc).isoformat()
        prompt_text = (data.get("locked_prompt_text") or "").strip()
        if not prompt_text:
            prompt_text = build_judging_prompt(data)
        prompt_hash = compute_prompt_hash(prompt_text)

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO benchmark_locks (
                    id, created_at, name, description, category_id, scenario_id, scenario_title,
                    speech_mode, difficulty, audience_description, crowd_size,
                    delivery_expectations, evaluation_criteria, emotional_or_comedic_target,
                    objectives_json, scoring_weights_json, rubric_version, model, reasoning_effort,
                    locked_prompt_text, prompt_hash, audience_sentiment_metrics_json,
                    possible_audience_reactions_json, is_legacy_preset
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    lock_id,
                    created_at,
                    data["name"],
                    data.get("description", ""),
                    data.get("category_id", "motivational_speaking"),
                    data.get("scenario_id", "custom"),
                    data["scenario_title"],
                    data.get("speech_mode", "prepared"),
                    data.get("difficulty", "medium"),
                    data["audience_description"],
                    int(data.get("crowd_size", 100)),
                    data.get("delivery_expectations", ""),
                    data.get("evaluation_criteria", ""),
                    data.get("emotional_or_comedic_target", ""),
                    json.dumps(data.get("objectives") or []),
                    json.dumps(data["scoring_weights"]),
                    data.get("rubric_version", "v2.0.0"),
                    data.get("model") or self.default_model,
                    data.get("reasoning_effort", "low"),
                    prompt_text,
                    prompt_hash,
                    json.dumps(data["audience_sentiment_metrics"])
                    if data.get("audience_sentiment_metrics")
                    else None,
                    json.dumps(data["possible_audience_reactions"])
                    if data.get("possible_audience_reactions")
                    else None,
                ),
            )
        return self.get_benchmark_lock(lock_id)  # type: ignore[return-value]

    def get_benchmark_lock(self, lock_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM benchmark_locks WHERE id = ?", (lock_id,)).fetchone()
            return self._row_to_benchmark_lock(row) if row else None

    def list_benchmark_locks(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT bl.*,
                       COUNT(DISTINCT r.id) AS recording_count,
                       COUNT(DISTINCT r.participant_id) AS participant_count,
                       COUNT(e.id) AS eval_count
                FROM benchmark_locks bl
                LEFT JOIN recordings r ON r.benchmark_lock_id = bl.id
                LEFT JOIN evaluations e ON e.benchmark_lock_id = bl.id
                GROUP BY bl.id
                ORDER BY bl.is_legacy_preset DESC, bl.created_at DESC
                """
            ).fetchall()
            out: List[Dict[str, Any]] = []
            for row in rows:
                item = self._row_to_benchmark_lock(row)
                item["recording_count"] = int(row["recording_count"] or 0)
                item["participant_count"] = int(row["participant_count"] or 0)
                item["eval_count"] = int(row["eval_count"] or 0)
                out.append(item)
            return out

    def delete_benchmark_lock(self, lock_id: str) -> bool:
        lock = self.get_benchmark_lock(lock_id)
        if not lock or lock.get("is_legacy_preset"):
            return False
        with self._connect() as conn:
            conn.execute("DELETE FROM benchmark_locks WHERE id = ?", (lock_id,))
        return True

    # ==================== RECORDINGS ====================
    def save_recording(
        self,
        *,
        audio_bytes: bytes,
        mime_type: str,
        original_filename: Optional[str],
        duration_seconds: Optional[float],
        rubric_context: Dict[str, Any],
        participant_id: Optional[str] = None,
        delivery_style_label: Optional[str] = None,
        benchmark_lock_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        recording_id = f"rec_{uuid.uuid4().hex[:12]}"
        ext = SUPPORTED_AUDIO_MIME_TYPES.get(mime_type, ".webm")
        safe_filename = f"{recording_id}{ext}"
        file_path = self.recordings_dir / safe_filename
        file_path.write_bytes(audio_bytes)

        audio_sha256 = hashlib.sha256(audio_bytes).hexdigest()
        created_at = datetime.now(timezone.utc).isoformat()
        scoring_weights = rubric_context.get("scoring_weights")
        locked_prompt_text = rubric_context.get("locked_prompt_text")
        prompt_hash = rubric_context.get("prompt_hash") or (
            compute_prompt_hash(locked_prompt_text) if locked_prompt_text else None
        )

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO recordings (
                    id, created_at, filename, file_path, mime_type, file_size_bytes,
                    duration_seconds, scenario_id, scenario_title, scenario_category,
                    speech_mode, difficulty, audience_description, crowd_size,
                    delivery_expectations, evaluation_criteria, emotional_or_comedic_target,
                    objectives_json, rubric_version, category_id, participant_id,
                    delivery_style_label, audio_sha256, benchmark_lock_id,
                    scoring_weights_json, locked_prompt_text, prompt_hash,
                    audience_sentiment_metrics_json, possible_audience_reactions_json,
                    twists_json, situation_json, speech_mission_json,
                    audio_deleted, audio_deleted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, NULL)
                """,
                (
                    recording_id,
                    created_at,
                    original_filename or safe_filename,
                    str(file_path),
                    mime_type,
                    len(audio_bytes),
                    duration_seconds,
                    rubric_context["scenario_id"],
                    rubric_context["scenario_title"],
                    rubric_context.get("scenario_category", "Custom"),
                    rubric_context.get("speech_mode", "prepared"),
                    rubric_context.get("difficulty", "medium"),
                    rubric_context.get("audience_description", ""),
                    int(rubric_context.get("crowd_size", 100)),
                    rubric_context.get("delivery_expectations", ""),
                    rubric_context.get("evaluation_criteria", ""),
                    rubric_context.get("emotional_or_comedic_target", ""),
                    json.dumps(rubric_context.get("objectives") or []),
                    rubric_context.get("rubric_version", "v1.0.0"),
                    rubric_context.get("category_id", "motivational_speaking"),
                    participant_id.strip() if participant_id and participant_id.strip() else None,
                    delivery_style_label.strip() if delivery_style_label and delivery_style_label.strip() else None,
                    audio_sha256,
                    benchmark_lock_id,
                    json.dumps(scoring_weights) if scoring_weights else None,
                    locked_prompt_text,
                    prompt_hash,
                    json.dumps(rubric_context["audience_sentiment_metrics"])
                    if rubric_context.get("audience_sentiment_metrics")
                    else None,
                    json.dumps(rubric_context["possible_audience_reactions"])
                    if rubric_context.get("possible_audience_reactions")
                    else None,
                    json.dumps(rubric_context.get("twists") or []),
                    json.dumps(rubric_context["situation"]) if rubric_context.get("situation") else None,
                    json.dumps(rubric_context["speech_mission"]) if rubric_context.get("speech_mission") else None,
                ),
            )
        return self.get_recording(recording_id)  # type: ignore[return-value]

    def _row_to_recording(self, row: sqlite3.Row) -> Dict[str, Any]:
        keys = set(row.keys())
        file_path = Path(row["file_path"])
        audio_deleted = bool(row["audio_deleted"]) if "audio_deleted" in keys else False
        return {
            "id": row["id"],
            "created_at": row["created_at"],
            "filename": row["filename"],
            "file_path": row["file_path"],
            "audio_exists": (not audio_deleted) and file_path.exists(),
            "audio_deleted": audio_deleted,
            "audio_deleted_at": row["audio_deleted_at"] if "audio_deleted_at" in keys else None,
            "mime_type": row["mime_type"],
            "file_size_bytes": row["file_size_bytes"],
            "duration_seconds": row["duration_seconds"],
            "category_id": (row["category_id"] if "category_id" in keys else None) or "motivational_speaking",
            "scenario_id": row["scenario_id"],
            "scenario_title": row["scenario_title"],
            "scenario_category": row["scenario_category"],
            "speech_mode": row["speech_mode"],
            "difficulty": row["difficulty"],
            "audience_description": row["audience_description"],
            "crowd_size": row["crowd_size"],
            "delivery_expectations": row["delivery_expectations"],
            "evaluation_criteria": row["evaluation_criteria"],
            "emotional_or_comedic_target": row["emotional_or_comedic_target"],
            "objectives": json.loads(row["objectives_json"]),
            "rubric_version": row["rubric_version"],
            "participant_id": row["participant_id"] if "participant_id" in keys else None,
            "delivery_style_label": row["delivery_style_label"] if "delivery_style_label" in keys else None,
            "audio_sha256": row["audio_sha256"] if "audio_sha256" in keys else None,
            "benchmark_lock_id": row["benchmark_lock_id"] if "benchmark_lock_id" in keys else None,
            "scoring_weights": json.loads(row["scoring_weights_json"])
            if ("scoring_weights_json" in keys and row["scoring_weights_json"])
            else None,
            "locked_prompt_text": row["locked_prompt_text"] if "locked_prompt_text" in keys else None,
            "prompt_hash": row["prompt_hash"] if "prompt_hash" in keys else None,
            "audience_sentiment_metrics": json.loads(row["audience_sentiment_metrics_json"])
            if ("audience_sentiment_metrics_json" in keys and row["audience_sentiment_metrics_json"])
            else None,
            "possible_audience_reactions": json.loads(row["possible_audience_reactions_json"])
            if ("possible_audience_reactions_json" in keys and row["possible_audience_reactions_json"])
            else None,
            "twists": json.loads(row["twists_json"])
            if ("twists_json" in keys and row["twists_json"])
            else [],
            "situation": json.loads(row["situation_json"])
            if ("situation_json" in keys and row["situation_json"])
            else None,
            "speech_mission": json.loads(row["speech_mission_json"])
            if ("speech_mission_json" in keys and row["speech_mission_json"])
            else None,
            "human_score": row["human_score"],
            "human_notes": row["human_notes"],
        }

    def _row_to_evaluation(self, row: sqlite3.Row) -> Dict[str, Any]:
        keys = set(row.keys())
        diag_raw = row["api_diagnostics_json"] if "api_diagnostics_json" in keys else None
        return {
            "id": row["id"],
            "recording_id": row["recording_id"],
            "created_at": row["created_at"],
            "category_id": (row["category_id"] if "category_id" in keys else None) or "motivational_speaking",
            "scenario_id": row["scenario_id"],
            "scenario_title": row["scenario_title"],
            "difficulty": row["difficulty"],
            "rubric_version": row["rubric_version"],
            "participant_id": row["participant_id"] if "participant_id" in keys else None,
            "delivery_style_label": row["delivery_style_label"] if "delivery_style_label" in keys else None,
            "audio_sha256": row["audio_sha256"] if "audio_sha256" in keys else None,
            "benchmark_lock_id": row["benchmark_lock_id"] if "benchmark_lock_id" in keys else None,
            "prompt_hash": row["prompt_hash"] if "prompt_hash" in keys else None,
            "model": row["model"],
            "reasoning_effort": row["reasoning_effort"],
            "audio_duration_seconds": row["audio_duration_seconds"],
            "final_score": row["final_score"],
            "grade": row["grade"],
            "score_breakdown": json.loads(row["score_breakdown_json"]),
            "ai_response": json.loads(row["ai_response_json"]),
            "usage": json.loads(row["usage_json"]),
            "estimated_cost_usd": row["estimated_cost_usd"],
            "cost_breakdown": json.loads(row["cost_breakdown_json"]),
            "latency_ms": row["latency_ms"],
            "api_diagnostics": json.loads(diag_raw) if diag_raw else None,
        }

    def get_recording(self, recording_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM recordings WHERE id = ?", (recording_id,)).fetchone()
            return self._row_to_recording(row) if row else None

    def list_recordings(
        self,
        *,
        category_id: Optional[str] = None,
        benchmark_lock_id: Optional[str] = None,
        participant_id: Optional[str] = None,
        rubric_version: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if category_id:
            clauses.append("r.category_id = ?")
            params.append(category_id)
        if benchmark_lock_id:
            clauses.append("r.benchmark_lock_id = ?")
            params.append(benchmark_lock_id)
        if participant_id:
            clauses.append("r.participant_id = ?")
            params.append(participant_id)
        if rubric_version:
            clauses.append("r.rubric_version = ?")
            params.append(rubric_version)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT r.*,
                       COUNT(e.id) AS eval_count,
                       AVG(e.final_score) AS avg_score,
                       MAX(e.created_at) AS last_evaluated_at
                FROM recordings r
                LEFT JOIN evaluations e ON e.recording_id = r.id
                {where_sql}
                GROUP BY r.id
                ORDER BY r.created_at DESC
                """,
                params,
            ).fetchall()
            result: List[Dict[str, Any]] = []
            for row in rows:
                item = self._row_to_recording(row)
                item["eval_count"] = int(row["eval_count"] or 0)
                item["avg_score"] = round(float(row["avg_score"]), 2) if row["avg_score"] is not None else None
                item["last_evaluated_at"] = row["last_evaluated_at"]
                result.append(item)
            return result

    def update_human_rating(
        self,
        recording_id: str,
        human_score: Optional[float],
        human_notes: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE recordings SET human_score = ?, human_notes = ? WHERE id = ?",
                (human_score, human_notes, recording_id),
            )
            if cur.rowcount == 0:
                return None
        return self.get_recording(recording_id)

    def update_recording_metadata(
        self,
        recording_id: str,
        participant_id: Optional[str],
        delivery_style_label: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        pid = participant_id.strip() if participant_id and participant_id.strip() else None
        style = delivery_style_label.strip() if delivery_style_label and delivery_style_label.strip() else None
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE recordings SET participant_id = ?, delivery_style_label = ? WHERE id = ?",
                (pid, style, recording_id),
            )
            if cur.rowcount == 0:
                return None
            conn.execute(
                "UPDATE evaluations SET participant_id = ?, delivery_style_label = ? WHERE recording_id = ?",
                (pid, style, recording_id),
            )
        return self.get_recording(recording_id)

    def delete_recording_audio(self, recording_id: str) -> Optional[Dict[str, Any]]:
        """
        Delete ONLY the local audio file on disk and mark the recording as audio_deleted=1.
        Evaluation history, scores, and benchmark analytics remain completely intact.
        """
        rec = self.get_recording(recording_id)
        if not rec:
            return None
        file_path = Path(rec["file_path"])
        if file_path.exists():
            try:
                file_path.unlink()
            except OSError:
                pass
        deleted_at = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                "UPDATE recordings SET audio_deleted = 1, audio_deleted_at = ? WHERE id = ?",
                (deleted_at, recording_id),
            )
        return self.get_recording(recording_id)

    # ==================== IDEMPOTENCY (DUPLICATE-REQUEST PROTECTION) ====================
    def _row_to_idempotency(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "idempotency_key": row["idempotency_key"],
            "status": row["status"],
            "recording_id": row["recording_id"],
            "evaluation_id": row["evaluation_id"],
            "error": json.loads(row["error_json"]) if row["error_json"] else None,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def get_idempotent_request(self, key: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM idempotency_requests WHERE idempotency_key = ?", (key,)
            ).fetchone()
            return self._row_to_idempotency(row) if row else None

    def begin_idempotent_request(self, key: str) -> Tuple[str, Dict[str, Any]]:
        """
        Atomically claim an idempotency key.
        Returns ('claimed', rec), ('completed', rec), or ('in_progress', rec).
        Failed keys may be retried cleanly.
        """
        now = datetime.now(timezone.utc).isoformat()
        with self._idempotency_lock:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT * FROM idempotency_requests WHERE idempotency_key = ?", (key,)
                ).fetchone()
                if row is not None:
                    existing = self._row_to_idempotency(row)
                    if existing["status"] == "completed":
                        return "completed", existing
                    if existing["status"] == "in_progress":
                        return "in_progress", existing
                    # Previously failed -> reset to in_progress for retry
                    conn.execute(
                        "UPDATE idempotency_requests SET status = 'in_progress', error_json = NULL, updated_at = ? WHERE idempotency_key = ?",
                        (now, key),
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO idempotency_requests (
                            idempotency_key, status, recording_id, evaluation_id, error_json, created_at, updated_at
                        ) VALUES (?, 'in_progress', NULL, NULL, NULL, ?, ?)
                        """,
                        (key, now, now),
                    )
                fresh = conn.execute(
                    "SELECT * FROM idempotency_requests WHERE idempotency_key = ?", (key,)
                ).fetchone()
                return "claimed", self._row_to_idempotency(fresh)

    def complete_idempotent_request(self, key: str, recording_id: str, evaluation_id: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._idempotency_lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    UPDATE idempotency_requests
                    SET status = 'completed', recording_id = ?, evaluation_id = ?, error_json = NULL, updated_at = ?
                    WHERE idempotency_key = ?
                    """,
                    (recording_id, evaluation_id, now, key),
                )

    def fail_idempotent_request(self, key: str, error_dict: Dict[str, Any]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._idempotency_lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    UPDATE idempotency_requests
                    SET status = 'failed', error_json = ?, updated_at = ?
                    WHERE idempotency_key = ?
                    """,
                    (json.dumps(error_dict), now, key),
                )

    # ==================== EVALUATIONS ====================
    def save_evaluation(
        self,
        *,
        recording: Dict[str, Any],
        ai_response_dict: Dict[str, Any],
        metadata: Dict[str, Any],
    ) -> Dict[str, Any]:
        eval_id = f"eval_{uuid.uuid4().hex[:12]}"
        created_at = datetime.now(timezone.utc).isoformat()
        score_breakdown = metadata["score_breakdown"]
        cost = metadata["cost"]
        api_diagnostics = metadata.get("api_diagnostics")

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO evaluations (
                    id, recording_id, created_at, category_id, scenario_id, scenario_title, difficulty,
                    rubric_version, participant_id, delivery_style_label, audio_sha256,
                    benchmark_lock_id, prompt_hash, model, reasoning_effort, audio_duration_seconds,
                    final_score, grade, score_breakdown_json, ai_response_json,
                    usage_json, estimated_cost_usd, cost_breakdown_json, latency_ms,
                    api_diagnostics_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    eval_id,
                    recording["id"],
                    created_at,
                    recording.get("category_id", "motivational_speaking"),
                    recording["scenario_id"],
                    recording["scenario_title"],
                    recording["difficulty"],
                    metadata["rubric_version"],
                    recording.get("participant_id"),
                    recording.get("delivery_style_label"),
                    metadata.get("audio_sha256") or recording.get("audio_sha256"),
                    recording.get("benchmark_lock_id"),
                    metadata.get("prompt_hash") or recording.get("prompt_hash"),
                    metadata["model"],
                    metadata["reasoning_effort"],
                    recording.get("duration_seconds"),
                    float(score_breakdown["final_score"]),
                    score_breakdown["grade"],
                    json.dumps(score_breakdown),
                    json.dumps(ai_response_dict),
                    json.dumps(metadata["usage"]),
                    float(cost["total_cost_usd"]),
                    json.dumps(cost),
                    int(metadata["latency_ms"]),
                    json.dumps(api_diagnostics) if api_diagnostics is not None else None,
                ),
            )
        return self.get_evaluation(eval_id)  # type: ignore[return-value]

    def get_evaluation(self, eval_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM evaluations WHERE id = ?", (eval_id,)).fetchone()
            return self._row_to_evaluation(row) if row else None

    def list_evaluations(
        self,
        *,
        recording_id: Optional[str] = None,
        benchmark_lock_id: Optional[str] = None,
        category_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if recording_id:
            clauses.append("recording_id = ?")
            params.append(recording_id)
        if benchmark_lock_id:
            clauses.append("benchmark_lock_id = ?")
            params.append(benchmark_lock_id)
        if category_id:
            clauses.append("category_id = ?")
            params.append(category_id)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM evaluations {where_sql} ORDER BY created_at DESC",
                params,
            ).fetchall()
            return [self._row_to_evaluation(r) for r in rows]

    def export_evaluations_csv(self) -> str:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT e.*, r.speech_mode, r.crowd_size, r.human_score, r.human_notes, r.audio_deleted
                FROM evaluations e
                LEFT JOIN recordings r ON r.id = e.recording_id
                ORDER BY e.created_at DESC
                """
            ).fetchall()

        output = io.StringIO()
        fieldnames = [
            "evaluation_id",
            "recording_id",
            "created_at",
            "category_id",
            "scenario_id",
            "scenario_title",
            "speech_mode",
            "difficulty",
            "crowd_size",
            "rubric_version",
            "benchmark_lock_id",
            "prompt_hash",
            "participant_id",
            "delivery_style_label",
            "audio_sha256",
            "audio_deleted",
            "model",
            "reasoning_effort",
            "audio_duration_seconds",
            "final_score",
            "grade",
            "human_score",
            "ai_minus_human",
            "audience_relevance",
            "objective_completion",
            "structure_and_clarity",
            "storytelling_and_rhetoric",
            "vocal_delivery",
            "emotional_or_comedic_effectiveness",
            "audience_engagement",
            "audience_approval",
            "audience_boredom",
            "audience_amusement",
            "audience_emotional_connection",
            "predicted_audience_reaction",
            "audio_quality",
            "evaluation_confidence",
            "confidence_score",
            "input_tokens",
            "cached_input_tokens",
            "audio_input_tokens",
            "output_tokens",
            "reasoning_tokens",
            "total_tokens",
            "estimated_cost_usd",
            "latency_ms",
            "human_notes",
        ]
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()

        for row in rows:
            keys = set(row.keys())
            ai = json.loads(row["ai_response_json"])
            usage = json.loads(row["usage_json"])
            aud = ai.get("audience_simulation", {})
            aq = ai.get("audio_quality_and_confidence", {})
            human_score = row["human_score"]
            delta = round(float(row["final_score"]) - float(human_score), 2) if human_score is not None else ""

            writer.writerow(
                {
                    "evaluation_id": row["id"],
                    "recording_id": row["recording_id"],
                    "created_at": row["created_at"],
                    "category_id": (row["category_id"] if "category_id" in keys else "") or "",
                    "scenario_id": row["scenario_id"],
                    "scenario_title": row["scenario_title"],
                    "speech_mode": row["speech_mode"],
                    "difficulty": row["difficulty"],
                    "crowd_size": row["crowd_size"],
                    "rubric_version": row["rubric_version"],
                    "benchmark_lock_id": (row["benchmark_lock_id"] if "benchmark_lock_id" in keys else "") or "",
                    "prompt_hash": (row["prompt_hash"] if "prompt_hash" in keys else "") or "",
                    "participant_id": (row["participant_id"] if "participant_id" in keys else "") or "",
                    "delivery_style_label": (row["delivery_style_label"] if "delivery_style_label" in keys else "") or "",
                    "audio_sha256": (row["audio_sha256"] if "audio_sha256" in keys else "") or "",
                    "audio_deleted": bool(row["audio_deleted"]) if "audio_deleted" in keys else False,
                    "model": row["model"],
                    "reasoning_effort": row["reasoning_effort"],
                    "audio_duration_seconds": row["audio_duration_seconds"],
                    "final_score": row["final_score"],
                    "grade": row["grade"],
                    "human_score": human_score if human_score is not None else "",
                    "ai_minus_human": delta,
                    "audience_relevance": ai.get("audience_relevance", {}).get("score", ""),
                    "objective_completion": ai.get("objective_completion", {}).get("overall_score", ""),
                    "structure_and_clarity": ai.get("structure_and_clarity", {}).get("score", ""),
                    "storytelling_and_rhetoric": ai.get("storytelling_and_rhetoric", {}).get("score", ""),
                    "vocal_delivery": ai.get("vocal_delivery", {}).get("score", ""),
                    "emotional_or_comedic_effectiveness": ai.get("emotional_or_comedic_effectiveness", {}).get(
                        "score", ""
                    ),
                    "audience_engagement": aud.get("estimated_engagement", ""),
                    "audience_approval": aud.get("estimated_approval", ""),
                    "audience_boredom": aud.get("estimated_boredom", ""),
                    "audience_amusement": aud.get("estimated_amusement", ""),
                    "audience_emotional_connection": aud.get("estimated_emotional_connection", ""),
                    "predicted_audience_reaction": aud.get("predicted_audience_reaction", ""),
                    "audio_quality": aq.get("audio_quality", ""),
                    "evaluation_confidence": aq.get("evaluation_confidence", ""),
                    "confidence_score": aq.get("confidence_score", ""),
                    "input_tokens": usage.get("input_tokens", 0),
                    "cached_input_tokens": usage.get("cached_input_tokens", 0),
                    "audio_input_tokens": usage.get("audio_input_tokens", "") if usage.get("audio_input_tokens") is not None else "",
                    "output_tokens": usage.get("output_tokens", 0),
                    "reasoning_tokens": usage.get("reasoning_tokens", 0),
                    "total_tokens": usage.get("total_tokens", 0),
                    "estimated_cost_usd": row["estimated_cost_usd"],
                    "latency_ms": row["latency_ms"],
                    "human_notes": row["human_notes"] or "",
                }
            )
        return output.getvalue()
