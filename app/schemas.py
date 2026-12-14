"""Pydantic schemas and strict JSON Schema for OpenAI Responses API structured outputs."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class ObjectiveResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    objective: str = Field(description="The exact speech objective being evaluated.")
    score: int = Field(ge=0, le=100, description="Objective completion score from 0 to 100.")
    completed: bool = Field(description="Whether the speaker meaningfully achieved this objective.")
    supporting_evidence: str = Field(
        description="Concrete evidence from the audio (quotes, paraphrases, or audible cues), or explicit uncertainty."
    )
    timestamp: Optional[str] = Field(
        default=None,
        description="Approximate timestamp (e.g. '0:18-0:29') where this objective was addressed, or null if not addressed/uncertain.",
    )


class ObjectiveCompletionSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    overall_score: int = Field(ge=0, le=100, description="Overall objective completion score from 0 to 100.")
    objectives: List[ObjectiveResult] = Field(description="Individual evaluation for each assigned objective.")


class TwistEvaluationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    twist_id: str = Field(description="Identifier of the twist (or 'custom').")
    twist_text: str = Field(description="Exact text of the creative twist constraint.")
    twist_category: str = Field(description="Category of the twist (references, storytelling, vocal_delivery, required_phrases, creative_techniques).")
    completed: bool = Field(description="Whether the speaker incorporated or attempted this twist.")
    completion_score: int = Field(ge=0, le=100, description="0-100 score for whether the twist was completed.")
    integration_quality_score: int = Field(
        ge=0,
        le=100,
        description="0-100 score for how naturally and creatively the twist was integrated (mere mention = ~35-55; seamless creative integration = 80-100).",
    )
    twist_score: int = Field(
        ge=0,
        le=100,
        description="Combined 0-100 score for this twist balancing completion and integration quality.",
    )
    supporting_evidence: str = Field(
        description="Concrete evidence from the audio of how the twist was handled, or why it was missed/uncertain."
    )
    timestamp: Optional[str] = Field(
        default=None,
        description="Approximate timestamp (e.g. '0:24-0:31') where the twist appeared, or null if missed/uncertain.",
    )


class ScoredDimension(BaseModel):
    model_config = ConfigDict(extra="forbid")

    score: int = Field(ge=0, le=100, description="Score from 0 to 100.")
    rationale: str = Field(description="Specific, evidence-based explanation for this score.")


class VocalDeliverySection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    score: int = Field(ge=0, le=100, description="Vocal delivery effectiveness in context (0 to 100).")
    rationale: str = Field(
        description="Assessment of pacing, pauses, vocal dynamics, clarity, and tone fit for this specific scenario."
    )
    audible_observations: str = Field(
        description="Specific audible observations (pace, pauses, inflection, energy arc) without penalizing accent, dialect, speech impediments, or naturally quiet style."
    )


class AudienceSimulationSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    estimated_engagement: int = Field(ge=0, le=100, description="Estimated audience engagement (0 to 100).")
    estimated_approval: int = Field(ge=0, le=100, description="Estimated audience approval (0 to 100).")
    estimated_boredom: int = Field(ge=0, le=100, description="Estimated audience boredom (0 to 100; higher = more bored).")
    estimated_amusement: int = Field(ge=0, le=100, description="Estimated audience amusement (0 to 100).")
    estimated_emotional_connection: int = Field(
        ge=0, le=100, description="Estimated audience emotional connection (0 to 100)."
    )
    predicted_audience_reaction: str = Field(
        description="Vivid, realistic description of how this specific audience reacts during and right after the speech."
    )
    audience_fit_notes: str = Field(
        description="Why this specific crowd reacted this way (kept distinct from technical speaking skill)."
    )


class TimestampedExample(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timestamp: str = Field(description="Approximate timestamp or range (e.g. '0:12', '0:42-0:55', or 'uncertain').")
    category: Literal["strength", "improvement", "delivery", "audience_moment", "objective"] = Field(
        description="Category of the observed moment."
    )
    observation: str = Field(description="What happened in the audio at this moment and why it mattered.")


class AudioQualityAndConfidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    audio_quality: Literal["clear", "fair", "noisy", "poor", "unintelligible"] = Field(
        description="Observed technical quality of the audio recording."
    )
    evaluation_confidence: Literal["high", "medium", "low"] = Field(
        description="Confidence in the accuracy of this evaluation."
    )
    confidence_score: int = Field(ge=0, le=100, description="Numeric evaluation confidence (0 to 100).")
    notes_and_uncertainties: str = Field(
        description="Report any clipping, background noise, short length, or audio characteristics that could not be reliably evaluated."
    )


class SpeechEvaluationAIResponse(BaseModel):
    """Strict structured evaluation returned by GPT-6.3 Astra."""

    model_config = ConfigDict(extra="forbid")

    audience_relevance: ScoredDimension
    objective_completion: ObjectiveCompletionSection
    structure_and_clarity: ScoredDimension
    storytelling_and_rhetoric: ScoredDimension
    vocal_delivery: VocalDeliverySection
    emotional_or_comedic_effectiveness: ScoredDimension
    twist_evaluations: List[TwistEvaluationResult] = Field(
        description="Independent evaluation for each assigned creative twist (empty list if 0 twists were assigned)."
    )
    audience_simulation: AudienceSimulationSection
    strengths: List[str] = Field(min_length=3, max_length=3, description="Exactly three specific strengths.")
    improvements: List[str] = Field(min_length=3, max_length=3, description="Exactly three specific improvements.")
    timestamped_examples: List[TimestampedExample] = Field(
        description="Timestamped examples from the recording where possible (empty list if audio is too short/unintelligible)."
    )
    audio_quality_and_confidence: AudioQualityAndConfidence


def _enforce_openai_strict_schema(schema: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure Pydantic JSON schema conforms to OpenAI Responses API strict json_schema rules."""

    def _walk(node: Any) -> Any:
        if isinstance(node, dict):
            # Remove unsupported keywords if any
            node = {k: _walk(v) for k, v in node.items() if k not in ("default", "title")}
            if node.get("type") == "object" and "properties" in node:
                node["additionalProperties"] = False
                node["required"] = list(node["properties"].keys())
            return node
        if isinstance(node, list):
            return [_walk(item) for item in node]
        return node

    raw = schema.copy()
    cleaned = _walk(raw)
    return cleaned


def get_openai_json_schema() -> Dict[str, Any]:
    return _enforce_openai_strict_schema(SpeechEvaluationAIResponse.model_json_schema())


class HumanRatingUpdate(BaseModel):
    human_score: Optional[float] = Field(default=None, ge=0, le=100)
    human_notes: Optional[str] = Field(default=None, max_length=2000)


class RecordingMetadataUpdate(BaseModel):
    participant_id: Optional[str] = Field(default=None, max_length=120)
    delivery_style_label: Optional[str] = Field(default=None, max_length=120)


class ReEvaluateRequest(BaseModel):
    reasoning_effort: Optional[str] = Field(default=None)


class BenchmarkRunRequest(BaseModel):
    runs: int = Field(default=3, ge=1, le=10)
    reasoning_effort: Optional[str] = Field(default=None)


class ProceduralGenerateRequest(BaseModel):
    category_id: Optional[str] = Field(default="motivational_speaking")
    difficulty: str = Field(default="medium")
    speech_mode: str = Field(default="prepared")
    twist_count: Optional[int] = Field(default=None, ge=0, le=4)
    audience_id: Optional[str] = Field(default=None)
    situation_id: Optional[str] = Field(default=None)
    mission_id: Optional[str] = Field(default=None)
    seed: Optional[int] = Field(default=None)


class TwistRerollRequest(BaseModel):
    exclude_ids: List[str] = Field(default_factory=list)
    category: Optional[str] = Field(default=None)
    seed: Optional[int] = Field(default=None)


class BenchmarkLockCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: Optional[str] = Field(default="", max_length=1000)
    category_id: str = Field(default="motivational_speaking")
    scenario_id: str = Field(default="custom")
    scenario_title: str = Field(min_length=1, max_length=240)
    speech_mode: str = Field(default="prepared")
    difficulty: str = Field(default="medium")
    audience_description: str = Field(min_length=1)
    crowd_size: int = Field(default=100, ge=1)
    delivery_expectations: str = Field(default="")
    evaluation_criteria: str = Field(default="")
    emotional_or_comedic_target: str = Field(default="")
    objectives: List[str] = Field(default_factory=list)
    scoring_weights: Dict[str, float]
    rubric_version: str = Field(default="v2.0.0")
    model: Optional[str] = Field(default=None)
    reasoning_effort: str = Field(default="low")
    audience_sentiment_metrics: Optional[Dict[str, str]] = Field(default=None)
    possible_audience_reactions: Optional[List[str]] = Field(default=None)
    locked_prompt_text: Optional[str] = Field(default=None)
