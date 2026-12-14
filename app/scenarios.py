"""Built-in speaking scenarios, audience profiles, objective pools, and difficulty presets."""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional

DIFFICULTY_PRESETS: Dict[str, Dict[str, Any]] = {
    "easy": {
        "id": "easy",
        "label": "Easy",
        "objective_count": 2,
        "prep_seconds_prepared": 60,
        "prep_seconds_improvised": 10,
        "audience_temperament": "Warm, supportive, and eager to connect with the speaker.",
        "rubric_strictness": "Standard baseline expectations; reward clear intent and genuine connection.",
    },
    "medium": {
        "id": "medium",
        "label": "Medium",
        "objective_count": 3,
        "prep_seconds_prepared": 45,
        "prep_seconds_improvised": 5,
        "audience_temperament": "Attentive but discerning; expects specificity, authenticity, and well-paced delivery.",
        "rubric_strictness": "Balanced professional rubric; clichés or generic filler should noticeably lower scores.",
    },
    "hard": {
        "id": "hard",
        "label": "Hard",
        "objective_count": 4,
        "prep_seconds_prepared": 30,
        "prep_seconds_improvised": 0,
        "audience_temperament": "Skeptical, fatigued, or hard to win over; requires sharp craft, emotional truth, and zero fluff.",
        "rubric_strictness": "Rigorous high-bar judging; hold the speaker to elite rhetorical, structural, and vocal standards.",
    },
}

SCENARIOS: List[Dict[str, Any]] = [
    {
        "id": "marathon_runners",
        "title": "Motivational Speech for Marathon Runners",
        "category": "Athletic Motivation",
        "summary": "Rally endurance runners at the starting corral on a cold pre-dawn morning before a 26.2-mile race.",
        "default_audience_description": (
            "1,200 amateur and seasoned marathon runners shivering in the 5:30 AM starting corral. "
            "Mix of first-timers battling nerves and veterans chasing personal records."
        ),
        "default_crowd_size": 1200,
        "recommended_duration_seconds": 90,
        "delivery_expectations": (
            "Steady, grounded, uplifting energy that respects pre-race nerves. Clear rhythm and "
            "breath control; inspiring without sounding fake or frantic."
        ),
        "evaluation_criteria": (
            "Reward authentic understanding of endurance, pacing, mental walls (mile 20), and the "
            "months of training already completed. Penalize hollow generic hype that ignores the physical reality of a marathon."
        ),
        "emotional_or_comedic_target": "Resolve, grit, pride in preparation, and calm confidence.",
        "objective_pool": [
            "Acknowledge the months of early mornings and unseen training sacrifices.",
            "Give runners a concrete mental anchor for hitting 'the wall' around mile 20.",
            "Reframe pre-race anxiety as readiness and energy.",
            "Remind them to run their own pace rather than getting swept up in the first-mile adrenaline.",
            "Include a vivid sensory image of crossing the finish line.",
            "Celebrate both first-time finishers and time-goal chasers equally.",
        ],
    },
    {
        "id": "welders",
        "title": "Motivational Speech for Welders",
        "category": "Skilled Trades",
        "summary": "Address a fabrication shop crew before a high-stakes structural steel deadline.",
        "default_audience_description": (
            "45 experienced structural and pipe welders gathered on the shop floor before a 6:00 AM shift. "
            "Pragmatic, proud of their craft, allergic to corporate buzzwords and patronizing pep talks."
        ),
        "default_crowd_size": 45,
        "recommended_duration_seconds": 90,
        "delivery_expectations": (
            "Direct, unpretentious, respectful, grounded vocal tone. Conversational authority beats "
            "theatrical shouting; sincerity and plain-spoken rhythm matter most."
        ),
        "evaluation_criteria": (
            "Reward genuine respect for precision, safety, craftsmanship, and the tangible structures "
            "people trust with their lives. Heavily penalize corporate jargon or talking down to tradespeople."
        ),
        "emotional_or_comedic_target": "Craft pride, mutual respect, camaraderie, and quiet determination.",
        "objective_pool": [
            "Connect their welds to the real-world safety and durability of what they are building.",
            "Acknowledge the physical toll, heat, and precision the job demands without sounding patronizing.",
            "Emphasize safety and quality over rushing, even under a tight deadline.",
            "Avoid corporate buzzwords and speak in plain, grounded language.",
            "Recognize the teamwork between veteran fabricators and newer apprentices.",
            "End with a crisp, practical call to action for today's shift.",
        ],
    },
    {
        "id": "football_coach",
        "title": "Football Coach Before a Championship Game",
        "category": "Locker Room Rally",
        "summary": "Deliver the final locker-room speech minutes before kickoff in the championship game.",
        "default_audience_description": (
            "55 varsity/collegiate football players in full pads in a tense, quiet locker room. "
            "Adrenaline is spiking, some players are tight with pressure, and every eye is locked on the coach."
        ),
        "default_crowd_size": 55,
        "recommended_duration_seconds": 90,
        "delivery_expectations": (
            "Commanding presence with purposeful dynamic contrast — starting focused and controlled "
            "before building intensity. Strategic pauses and cadence shifts matter more than constant yelling."
        ),
        "evaluation_criteria": (
            "Reward leadership, brotherhood/team identity, composure under pressure, and clear tactical/mental focus. "
            "Note that controlled intensity and emotional build are far stronger than monotonous screaming."
        ),
        "emotional_or_comedic_target": "Fierce focus, brotherhood, belief, and controlled competitive fire.",
        "objective_pool": [
            "Channel the team's nerves into disciplined execution rather than reckless emotion.",
            "Invoke the bond and trust between teammates on the field.",
            "Reference a specific moment of adversity the team overcame this season.",
            "Emphasize winning the next snap/play rather than staring at the scoreboard.",
            "Build vocal momentum purposefully toward a memorable closing rally line.",
            "Remind seniors or leaders what leaving everything on the field means.",
        ],
    },
    {
        "id": "best_man_wedding",
        "title": "Best Man Wedding Speech",
        "category": "Celebration & Toast",
        "summary": "Deliver a heartfelt, funny, and crowd-pleasing best man toast at a wedding reception.",
        "default_audience_description": (
            "160 wedding guests spanning college friends, coworkers, parents, and grandparents. "
            "Glasses are raised, everyone wants to laugh warmly and tear up just a little."
        ),
        "default_crowd_size": 160,
        "recommended_duration_seconds": 120,
        "delivery_expectations": (
            "Warm, conversational, relaxed timing with room for laughs to land and a sincere shift "
            "in tone when pivoting from humor to heartfelt gratitude."
        ),
        "evaluation_criteria": (
            "Reward balance between affectionate humor and genuine sincerity, inclusion of BOTH partners, "
            "and appropriateness for a multi-generational room. Penalize mean-spirited roasts, inside jokes "
            "nobody understands, or making the speech about the speaker."
        ),
        "emotional_or_comedic_target": "Warm laughter, affection, sincerity, and celebratory joy.",
        "objective_pool": [
            "Share one brief, affectionate story that reveals the groom's character.",
            "Include genuine praise for the partner and how they make the couple stronger together.",
            "Keep the humor clean enough for grandparents while still landing with friends.",
            "Pivot cleanly from a light/funny moment into a sincere emotional tribute.",
            "Thank the hosts, families, or guests who traveled to celebrate.",
            "Close with a clear, well-timed cue to raise glasses for the toast.",
        ],
    },
    {
        "id": "funeral_eulogy",
        "title": "Funeral Eulogy",
        "category": "Memorial & Tribute",
        "summary": "Honor the life of a beloved mentor or family member in front of grieving loved ones.",
        "default_audience_description": (
            "90 grieving family members, close friends, and neighbors seated in a quiet chapel. "
            "Emotions are raw; people are looking for dignity, warmth, and honest remembrance."
        ),
        "default_crowd_size": 90,
        "recommended_duration_seconds": 120,
        "delivery_expectations": (
            "Gentle, unhurried, steady, and respectful delivery. Quietness, natural pauses, and subtle "
            "warmth are strengths here — loudness or forced theatrical energy would be deeply inappropriate."
        ),
        "evaluation_criteria": (
            "Reward specificity, humanity, dignity, gentle pacing, and comfort for the grieving. "
            "Small, vivid personal details beat vague platitudes. Naturally quiet or tender vocal delivery "
            "should be rewarded, never penalized."
        ),
        "emotional_or_comedic_target": "Reverence, tenderness, authentic grief, and comforting remembrance.",
        "objective_pool": [
            "Share a specific, humanizing memory or quirk that captures who they really were.",
            "Acknowledge the shared grief in the room with honesty and grace.",
            "Highlight a lasting lesson or value the person passed on to others.",
            "Speak directly to the immediate family with words of comfort.",
            "Use unhurried pacing and respectful silence between key thoughts.",
            "Close with a dignified, memorable farewell.",
        ],
    },
    {
        "id": "standup_comedy",
        "title": "Stand-Up Comedy Performance",
        "category": "Live Comedy",
        "summary": "Perform a tight open-mic / club set in front of a Friday night comedy crowd.",
        "default_audience_description": (
            "110 Friday-night comedy club patrons with drinks in hand. Friendly enough to laugh, "
            "but quick to tune out if setups drag or punchlines are telegraphed."
        ),
        "default_crowd_size": 110,
        "recommended_duration_seconds": 90,
        "delivery_expectations": (
            "Sharp comedic timing, clean setup-punchline rhythm, vocal inflection/act-outs, and "
            "confidence in pauses (leaving space for laughs without stepping on punchlines)."
        ),
        "evaluation_criteria": (
            "Reward economy of words, surprise/misdirection, relatable premise, callbacks, and rhythmic "
            "delivery. Evaluate comedic effectiveness honestly — if jokes fall flat or ramble, say so constructively."
        ),
        "emotional_or_comedic_target": "Genuine amusement, surprise, rhythm, and playful crowd energy.",
        "objective_pool": [
            "Open with a quick hook or laugh line within the first 15 seconds.",
            "Deliver at least two distinct setup-and-punchline beats with clear misdirection.",
            "Use vocal contrast, timing, or a brief act-out to heighten a joke.",
            "Include a tag (follow-up punchline) or callback to an earlier premise.",
            "Keep setups tight without over-explaining the joke.",
            "Land on a strong closer line instead of trailing off.",
        ],
    },
]

SCENARIOS_BY_ID: Dict[str, Dict[str, Any]] = {s["id"]: s for s in SCENARIOS}


def get_all_scenarios() -> List[Dict[str, Any]]:
    return SCENARIOS


def get_scenario(scenario_id: str) -> Optional[Dict[str, Any]]:
    return SCENARIOS_BY_ID.get(scenario_id)


def sample_objectives(scenario_id: str, difficulty: str = "medium", seed: Optional[int] = None) -> List[str]:
    scenario = SCENARIOS_BY_ID.get(scenario_id)
    if not scenario:
        return []
    preset = DIFFICULTY_PRESETS.get(difficulty, DIFFICULTY_PRESETS["medium"])
    count = min(preset["objective_count"], len(scenario["objective_pool"]))
    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    return rng.sample(scenario["objective_pool"], count)
