"""Local procedural scenario generator (Absurd Combo removed; 4-component Motivational Speaking engine primary)."""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional

from app.categories import CATEGORIES, get_category
from app.motivational_engine import generate_motivational_scenario


def _pick_compatible_pair(
    topics: List[Dict[str, Any]],
    audiences: List[Dict[str, Any]],
    rng: random.Random,
) -> tuple[Dict[str, Any], Dict[str, Any]]:
    topic = rng.choice(topics)
    topic_tags = set(topic.get("tags") or [])
    compatible = [a for a in audiences if topic_tags.intersection(set(a.get("tags") or []))]
    audience = rng.choice(compatible if compatible else audiences)
    return topic, audience


def generate_procedural_scenario(
    *,
    category_id: Optional[str] = "motivational_speaking",
    difficulty: str = "medium",
    speech_mode: str = "prepared",
    twist_count: Optional[int] = None,
    audience_id: Optional[str] = None,
    situation_id: Optional[str] = None,
    mission_id: Optional[str] = None,
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Generate a logically compatible scenario locally without AI API calls.
    For motivational_speaking (default MVP focus), uses the 4-component engine
    (Audience + Situation + Speech Mission + 0-4 independent Twists).
    Preserved non-motivational categories use compatible topic/audience pairing.
    """
    if not category_id or category_id == "motivational_speaking":
        return generate_motivational_scenario(
            audience_id=audience_id,
            situation_id=situation_id,
            mission_id=mission_id,
            difficulty=difficulty,
            speech_mode=speech_mode,
            twist_count=twist_count,
            seed=seed,
        )

    actual_seed = seed if seed is not None else random.SystemRandom().randint(10000, 9999999)
    rng = random.Random(actual_seed)

    category = get_category(category_id) or CATEGORIES[0]
    diff_key = difficulty if difficulty in ("easy", "medium", "hard") else "medium"
    diff_cfg = category["difficulty_settings"][diff_key]
    obj_count = int(diff_cfg["objective_count"])

    topic, audience = _pick_compatible_pair(category["topics"], category["audiences"], rng)
    pool = list(category["objectives"])
    selected_objectives = rng.sample(pool, min(obj_count, len(pool)))
    scenario_title = f"{topic['title']} ({audience['label']})"
    summary = f"{topic['prompt_context']} Audience expectation: {audience['expectations']}"
    prep_seconds = (
        diff_cfg["prep_seconds_improvised"]
        if speech_mode == "improvised"
        else diff_cfg["prep_seconds_prepared"]
    )

    return {
        "scenario_id": f"proc_{category['id']}_{actual_seed}",
        "category_id": category["id"],
        "category_name": category["name"],
        "scenario_title": scenario_title,
        "summary": summary,
        "topic_id": topic["id"],
        "topic_title": topic["title"],
        "topic_context": topic["prompt_context"],
        "audience_id": audience["id"],
        "audience_label": audience["label"],
        "audience_description": audience["description"],
        "crowd_size": int(audience["crowd_size"]),
        "speech_mode": speech_mode if speech_mode in ("prepared", "improvised") else "prepared",
        "difficulty": diff_key,
        "seed": actual_seed,
        "objectives": selected_objectives,
        "twists": [],
        "twist_count": 0,
        "delivery_expectations": category["vocal_delivery_expectations"],
        "evaluation_criteria": category["evaluation_criteria"],
        "emotional_or_comedic_target": category["emotional_or_comedic_target"],
        "audience_sentiment_metrics": category["audience_sentiment_metrics"],
        "possible_audience_reactions": category["possible_audience_reactions"],
        "scoring_weights": dict(category["scoring_weights"]),
        "rubric_version": category["rubric_version"],
        "prep_seconds": int(prep_seconds),
        "recommended_speech_seconds": int(diff_cfg["speech_duration_seconds"]),
        "audience_temperament": diff_cfg["audience_temperament"],
        "rubric_strictness": diff_cfg["rubric_strictness"],
    }
