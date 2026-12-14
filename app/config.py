"""Application configuration loaded from environment / local .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Tuple

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

ALLOWED_REASONING_EFFORTS: Tuple[str, ...] = ("low", "medium", "high", "xhigh", "max")

SUPPORTED_AUDIO_MIME_TYPES: Dict[str, str] = {
    "audio/webm": ".webm",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/wave": ".wav",
    "audio/mpeg": ".mp3",
    "audio/mp3": ".mp3",
    "audio/mp4": ".m4a",
    "audio/x-m4a": ".m4a",
    "audio/m4a": ".m4a",
    "audio/ogg": ".ogg",
    "audio/pcm": ".pcm",
}

# Canonical MIME types accepted by OpenAI Responses API input_audio audio_url
CANONICAL_MIME_MAP: Dict[str, str] = {
    "audio/webm": "audio/webm",
    "audio/wav": "audio/wav",
    "audio/x-wav": "audio/wav",
    "audio/wave": "audio/wav",
    "audio/mpeg": "audio/mpeg",
    "audio/mp3": "audio/mpeg",
    "audio/mp4": "audio/mp4",
    "audio/x-m4a": "audio/mp4",
    "audio/m4a": "audio/mp4",
    "audio/ogg": "audio/ogg",
    "audio/pcm": "audio/pcm",
}

EXTENSION_TO_MIME: Dict[str, str] = {
    ".webm": "audio/webm",
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
    ".mp4": "audio/mp4",
    ".ogg": "audio/ogg",
    ".pcm": "audio/pcm",
}

# OpenAI inline base64 data URL limit is 50 MiB; keep raw upload safely under ~35 MiB
MAX_AUDIO_UPLOAD_BYTES = 35 * 1024 * 1024


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class PricingConfig:
    input_per_1m: float = field(default_factory=lambda: _env_float("PRICE_INPUT_PER_1M", 8.00))
    cached_input_per_1m: float = field(default_factory=lambda: _env_float("PRICE_CACHED_INPUT_PER_1M", 0.40))
    output_per_1m: float = field(default_factory=lambda: _env_float("PRICE_OUTPUT_PER_1M", 40.00))


@dataclass(frozen=True)
class ScoringWeights:
    audience_relevance: float = field(default_factory=lambda: _env_float("WEIGHT_AUDIENCE_RELEVANCE", 0.20))
    objective_completion: float = field(default_factory=lambda: _env_float("WEIGHT_OBJECTIVE_COMPLETION", 0.20))
    structure_and_clarity: float = field(default_factory=lambda: _env_float("WEIGHT_STRUCTURE_CLARITY", 0.15))
    storytelling_and_rhetoric: float = field(default_factory=lambda: _env_float("WEIGHT_STORYTELLING_RHETORIC", 0.15))
    vocal_delivery: float = field(default_factory=lambda: _env_float("WEIGHT_VOCAL_DELIVERY", 0.15))
    emotional_or_comedic_effectiveness: float = field(
        default_factory=lambda: _env_float("WEIGHT_EMOTIONAL_COMEDIC", 0.15)
    )

    def as_dict(self) -> Dict[str, float]:
        return {
            "audience_relevance": self.audience_relevance,
            "objective_completion": self.objective_completion,
            "structure_and_clarity": self.structure_and_clarity,
            "storytelling_and_rhetoric": self.storytelling_and_rhetoric,
            "vocal_delivery": self.vocal_delivery,
            "emotional_or_comedic_effectiveness": self.emotional_or_comedic_effectiveness,
        }

    def normalized(self) -> Dict[str, float]:
        raw = self.as_dict()
        total = sum(raw.values())
        if total <= 0:
            equal = 1.0 / len(raw)
            return {k: equal for k in raw}
        return {k: v / total for k, v in raw.items()}


@dataclass(frozen=True)
class Settings:
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", "").strip())
    openai_model: str = field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-6.3-astra").strip())
    default_reasoning_effort: str = field(
        default_factory=lambda: os.getenv("DEFAULT_REASONING_EFFORT", "low").strip().lower()
    )
    rubric_version: str = field(default_factory=lambda: os.getenv("RUBRIC_VERSION", "v1.0.0").strip())
    host: str = field(default_factory=lambda: os.getenv("HOST", "127.0.0.1").strip())
    port: int = field(default_factory=lambda: int(os.getenv("PORT", "8000")))
    data_dir: Path = field(default_factory=lambda: BASE_DIR / "data")
    recordings_dir: Path = field(default_factory=lambda: BASE_DIR / "data" / "recordings")
    db_path: Path = field(default_factory=lambda: BASE_DIR / "data" / "evaluations.db")
    pricing: PricingConfig = field(default_factory=PricingConfig)
    weights: ScoringWeights = field(default_factory=ScoringWeights)


def get_settings() -> Settings:
    # Reload .env so changes made without restarting still get picked up if desired
    load_dotenv(BASE_DIR / ".env", override=False)
    return Settings()


def normalize_audio_mime_type(content_type: str | None, filename: str | None = None) -> str:
    """Normalize browser/upload MIME types (e.g. 'audio/webm;codecs=opus') to canonical OpenAI MIME types."""
    if content_type:
        base = content_type.split(";")[0].strip().lower()
        if base in CANONICAL_MIME_MAP:
            return CANONICAL_MIME_MAP[base]
    if filename:
        ext = Path(filename).suffix.lower()
        if ext in EXTENSION_TO_MIME:
            return EXTENSION_TO_MIME[ext]
    raise ValueError(
        f"Unsupported audio format (content_type={content_type!r}, filename={filename!r}). "
        "Supported formats: WebM (.webm), WAV (.wav), MP3 (.mp3), M4A/MP4 (.m4a), OGG (.ogg), PCM (.pcm)."
    )
