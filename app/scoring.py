"""Deterministic backend scoring, API cost estimation, and benchmark variance statistics."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Union

from app.config import PricingConfig, ScoringWeights
from app.schemas import SpeechEvaluationAIResponse


def _normalize_weights_input(weights: Union[ScoringWeights, Dict[str, float]]) -> Dict[str, float]:
    if isinstance(weights, ScoringWeights):
        return weights.normalized()
    total = sum(float(v) for v in weights.values())
    if total <= 0:
        equal = 1.0 / len(weights)
        return {k: equal for k in weights}
    return {k: float(v) / total for k, v in weights.items()}


def calculate_weighted_score(
    evaluation: SpeechEvaluationAIResponse,
    weights: Union[ScoringWeights, Dict[str, float]],
) -> Dict[str, Any]:
    """
    Calculate the final game score deterministically in backend code using fixed configurable weights.
    Audience simulation scores are intentionally excluded from this calculation.
    """
    norm_weights = _normalize_weights_input(weights)

    # If individual objectives exist, keep overall objective_completion anchored to them if valid,
    # while preserving the model's reported objective_completion.overall_score.
    dimension_scores: Dict[str, float] = {
        "audience_relevance": float(evaluation.audience_relevance.score),
        "objective_completion": float(evaluation.objective_completion.overall_score),
        "structure_and_clarity": float(evaluation.structure_and_clarity.score),
        "storytelling_and_rhetoric": float(evaluation.storytelling_and_rhetoric.score),
        "vocal_delivery": float(evaluation.vocal_delivery.score),
        "emotional_or_comedic_effectiveness": float(evaluation.emotional_or_comedic_effectiveness.score),
    }

    contributions: Dict[str, float] = {}
    total = 0.0
    for key, weight in norm_weights.items():
        contrib = dimension_scores[key] * weight
        contributions[key] = round(contrib, 2)
        total += contrib

    final_score = round(max(0.0, min(100.0, total)), 2)

    twists = evaluation.twist_evaluations or []
    twist_summary: Dict[str, Any] = {
        "total_twists": len(twists),
        "completed_twists": sum(1 for t in twists if t.completed),
        "average_twist_score": round(sum(t.twist_score for t in twists) / len(twists), 2) if twists else None,
        "average_integration_quality": round(
            sum(t.integration_quality_score for t in twists) / len(twists), 2
        )
        if twists
        else None,
    }

    return {
        "final_score": final_score,
        "grade": score_to_grade(final_score),
        "weights": {k: round(v, 4) for k, v in norm_weights.items()},
        "dimension_scores": dimension_scores,
        "weighted_contributions": contributions,
        "twist_summary": twist_summary,
    }


def score_to_grade(score: float) -> str:
    if score >= 92:
        return "Standing Ovation"
    if score >= 82:
        return "Commanding"
    if score >= 70:
        return "Solid Delivery"
    if score >= 55:
        return "Developing"
    return "Rough Set"


def estimate_api_cost(usage: Dict[str, Any], pricing: PricingConfig) -> Dict[str, float]:
    """Estimate API cost in USD from Responses API usage counters and configurable pricing."""
    input_tokens = int(usage.get("input_tokens") or 0)
    cached_tokens = int(usage.get("cached_input_tokens") or 0)
    output_tokens = int(usage.get("output_tokens") or 0)

    uncached_input = max(0, input_tokens - cached_tokens)
    input_cost = (uncached_input / 1_000_000.0) * pricing.input_per_1m
    cached_cost = (cached_tokens / 1_000_000.0) * pricing.cached_input_per_1m
    output_cost = (output_tokens / 1_000_000.0) * pricing.output_per_1m
    total_cost = input_cost + cached_cost + output_cost

    return {
        "input_cost_usd": round(input_cost, 6),
        "cached_input_cost_usd": round(cached_cost, 6),
        "output_cost_usd": round(output_cost, 6),
        "total_cost_usd": round(total_cost, 6),
    }


def _summarize_series(values: List[float]) -> Dict[str, Optional[float]]:
    if not values:
        return {"count": 0, "mean": None, "min": None, "max": None, "range": None, "stddev": None}
    n = len(values)
    mean = sum(values) / n
    min_v = min(values)
    max_v = max(values)
    variance = sum((v - mean) ** 2 for v in values) / n if n > 1 else 0.0
    stddev = math.sqrt(variance)
    return {
        "count": n,
        "mean": round(mean, 2),
        "min": round(min_v, 2),
        "max": round(max_v, 2),
        "range": round(max_v - min_v, 2),
        "stddev": round(stddev, 2),
    }


def compute_benchmark_stats(evaluations: List[Dict[str, Any]], human_score: Optional[float] = None) -> Dict[str, Any]:
    """Compute variance statistics across multiple evaluations of the same recording."""
    final_scores = [float(ev["final_score"]) for ev in evaluations if ev.get("final_score") is not None]
    latencies = [float(ev["latency_ms"]) for ev in evaluations if ev.get("latency_ms") is not None]
    costs = [float(ev["estimated_cost_usd"]) for ev in evaluations if ev.get("estimated_cost_usd") is not None]

    dimension_keys = [
        "audience_relevance",
        "objective_completion",
        "structure_and_clarity",
        "storytelling_and_rhetoric",
        "vocal_delivery",
        "emotional_or_comedic_effectiveness",
    ]
    audience_keys = [
        "estimated_engagement",
        "estimated_approval",
        "estimated_boredom",
        "estimated_amusement",
        "estimated_emotional_connection",
    ]

    dim_series: Dict[str, List[float]] = {k: [] for k in dimension_keys}
    aud_series: Dict[str, List[float]] = {k: [] for k in audience_keys}

    for ev in evaluations:
        ai = ev.get("ai_response") or {}
        if "audience_relevance" in ai:
            dim_series["audience_relevance"].append(float(ai["audience_relevance"]["score"]))
        if "objective_completion" in ai:
            dim_series["objective_completion"].append(float(ai["objective_completion"]["overall_score"]))
        if "structure_and_clarity" in ai:
            dim_series["structure_and_clarity"].append(float(ai["structure_and_clarity"]["score"]))
        if "storytelling_and_rhetoric" in ai:
            dim_series["storytelling_and_rhetoric"].append(float(ai["storytelling_and_rhetoric"]["score"]))
        if "vocal_delivery" in ai:
            dim_series["vocal_delivery"].append(float(ai["vocal_delivery"]["score"]))
        if "emotional_or_comedic_effectiveness" in ai:
            dim_series["emotional_or_comedic_effectiveness"].append(
                float(ai["emotional_or_comedic_effectiveness"]["score"])
            )
        aud = ai.get("audience_simulation") or {}
        for k in audience_keys:
            if k in aud:
                aud_series[k].append(float(aud[k]))

    final_summary = _summarize_series(final_scores)
    human_delta = None
    if human_score is not None and final_summary["mean"] is not None:
        human_delta = round(final_summary["mean"] - float(human_score), 2)

    return {
        "run_count": len(evaluations),
        "final_score": final_summary,
        "human_score": human_score,
        "ai_minus_human": human_delta,
        "latency_ms": _summarize_series(latencies),
        "total_cost_usd": round(sum(costs), 6) if costs else 0.0,
        "dimensions": {k: _summarize_series(v) for k, v in dim_series.items()},
        "audience_simulation": {k: _summarize_series(v) for k, v in aud_series.items()},
    }
