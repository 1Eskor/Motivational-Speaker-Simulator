"""Modular 4-component Motivational Speaking scenario engine & 100 reusable twists.

Generates logically compatible (Audience, Situation, Speech Mission) scenarios locally
without AI API calls, paired with 0-4 independent creative Twists.
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Sequence, Set

from app.categories import LEGACY_MOTIVATIONAL_WEIGHTS

MOTIVATIONAL_RUBRIC_VERSION = "v2.1.0-motivational-twists"

MOTIVATIONAL_DIFFICULTY_SETTINGS: Dict[str, Dict[str, Any]] = {
    "easy": {
        "id": "easy",
        "label": "Easy",
        "prep_seconds_prepared": 60,
        "prep_seconds_improvised": 10,
        "recommended_speech_seconds": 75,
        "default_twist_count": 1,
        "audience_temperament": "Warm, attentive, and genuinely rooting for the speaker.",
        "rubric_strictness": "Baseline expectations; reward sincerity, clarity, and clear motivational intent.",
    },
    "medium": {
        "id": "medium",
        "label": "Medium",
        "prep_seconds_prepared": 45,
        "prep_seconds_improvised": 5,
        "recommended_speech_seconds": 90,
        "default_twist_count": 2,
        "audience_temperament": "Engaged but grounded; allergic to empty buzzwords and expects real specificity.",
        "rubric_strictness": "Balanced professional rubric; clichés or generic filler noticeably lower scores.",
    },
    "hard": {
        "id": "hard",
        "label": "Hard",
        "prep_seconds_prepared": 30,
        "prep_seconds_improvised": 0,
        "recommended_speech_seconds": 120,
        "default_twist_count": 3,
        "audience_temperament": "Tired, skeptical, and heard every generic pep talk before.",
        "rubric_strictness": "High-bar judging; demands authentic craft, emotional truth, and seamless twist integration.",
    },
}

# ==================== 1. AUDIENCES ====================
AUDIENCES: List[Dict[str, Any]] = [
    {
        "id": "aud_marathon_runners",
        "label": "Marathon Runners",
        "profession_or_group": "Amateur and seasoned distance runners",
        "demographic": "Mixed ages (20s-60s), first-timers and PR chasers",
        "crowd_size": 1200,
        "characteristics": "Shivering, nervous, months of early-morning training behind them, energized yet tense.",
        "description": "1,200 amateur and seasoned marathon runners in the starting corral—a mix of nervous first-timers and veterans chasing personal records.",
        "tags": ["endurance", "athletic", "physical_grit", "personal_challenge"],
    },
    {
        "id": "aud_welders",
        "label": "Structural Steel Welders",
        "profession_or_group": "Fabrication shop & structural steel welders",
        "demographic": "Working-class skilled tradespeople, apprentices to 30-year veterans",
        "crowd_size": 45,
        "characteristics": "Pragmatic, proud of precision and safety, deeply allergic to corporate buzzwords or patronizing hype.",
        "description": "45 structural and pipe welders on the shop floor. Pragmatic, proud of their craft, and intolerant of hollow corporate slogans.",
        "tags": ["trades", "team_deadline", "physical_grit", "craft"],
    },
    {
        "id": "aud_er_nurses",
        "label": "ER Night-Shift Nurses",
        "profession_or_group": "Emergency room nurses and triage staff",
        "demographic": "Healthcare professionals running on coffee and empathy",
        "crowd_size": 32,
        "characteristics": "Exhausted, resilient, compassionate, allergic to toxic positivity.",
        "description": "32 exhausted ER night-shift nurses gathered at shift change. Resilient and deeply caring, but worn thin by a brutal week.",
        "tags": ["service", "burnout", "team_deadline", "high_stakes"],
    },
    {
        "id": "aud_first_gen_grads",
        "label": "First-Generation College Graduates",
        "profession_or_group": "Graduating university seniors and their families",
        "demographic": "Young adults and proud multi-generational families",
        "crowd_size": 420,
        "characteristics": "Proud, emotional, excited, quietly anxious about what comes next.",
        "description": "420 first-generation college graduates and their families packed into an auditorium, balancing immense pride with nerves about the future.",
        "tags": ["milestone", "personal_challenge", "new_chapter"],
    },
    {
        "id": "aud_public_teachers",
        "label": "Public School Teachers",
        "profession_or_group": "Elementary, middle, and high school educators",
        "demographic": "Dedicated teachers from first-year rookies to 25-year veterans",
        "crowd_size": 110,
        "characteristics": "Underpaid, fiercely devoted to students, tired of top-down memos.",
        "description": "110 public school teachers gathered in a high school gymnasium before the new semester. Passionate about kids, wary of empty slogans.",
        "tags": ["service", "burnout", "new_chapter", "craft"],
    },
    {
        "id": "aud_restaurant_crew",
        "label": "Restaurant Kitchen & Floor Crew",
        "profession_or_group": "Line cooks, dishwashers, servers, and hosts",
        "demographic": "Fast-paced hospitality workers",
        "crowd_size": 28,
        "characteristics": "Sharp-humored, tight-knit, thrives on rhythm and teamwork under heat.",
        "description": "28 line cooks, servers, and dishwashers huddled in the dining room before a sold-out holiday dinner rush.",
        "tags": ["team_deadline", "high_stakes", "craft", "physical_grit"],
    },
    {
        "id": "aud_volunteer_firefighters",
        "label": "Volunteer Firefighters",
        "profession_or_group": "Rural volunteer fire & rescue crew",
        "demographic": "Neighbors who balance day jobs with emergency response",
        "crowd_size": 36,
        "characteristics": "Humble, dependable, calm under pressure, deeply loyal to their town.",
        "description": "36 volunteer firefighters seated in the station bay next to the engines. Humble, civic-minded, and fiercely loyal to their community.",
        "tags": ["service", "high_stakes", "physical_grit", "team_deadline"],
    },
    {
        "id": "aud_small_business_founders",
        "label": "Local Small Business Owners",
        "profession_or_group": "Independent shop, bakery, and trade owners",
        "demographic": "Bootstrapped entrepreneurs carrying payroll and rent",
        "crowd_size": 85,
        "characteristics": "Scrappy, stressed by cash flow, motivated by independence and community pride.",
        "description": "85 independent local business owners at a chamber breakfast, juggling rising costs, long hours, and fierce pride in what they built.",
        "tags": ["burnout", "personal_challenge", "new_chapter", "craft"],
    },
    {
        "id": "aud_youth_athletes",
        "label": "High School Track & Cross-Country Team",
        "profession_or_group": "Varsity and JV student athletes",
        "demographic": "Teens ages 14-18",
        "crowd_size": 52,
        "characteristics": "Self-conscious, competitive, eager to believe in themselves, quick to spot fake adults.",
        "description": "52 high school track and cross-country athletes sitting on the bleachers before regional qualifiers.",
        "tags": ["athletic", "endurance", "personal_challenge", "high_stakes"],
    },
    {
        "id": "aud_indie_devs",
        "label": "Indie Game Studio Team",
        "profession_or_group": "Programmers, artists, designers, and QA testers",
        "demographic": "Creative builders nearing a major launch",
        "crowd_size": 22,
        "characteristics": "Bleary-eyed, perfectionistic, deeply attached to their craft, worried about launch reviews.",
        "description": "22 indie game developers gathered around a whiteboard three weeks before launch, tired from bug-fixing and anxious about shipping.",
        "tags": ["team_deadline", "burnout", "craft", "milestone"],
    },
]

# ==================== 2. SITUATIONS ====================
SITUATIONS: List[Dict[str, Any]] = [
    {
        "id": "sit_pre_race_dawn",
        "label": "Cold 5:30 AM Starting Corral",
        "description": "Ten minutes before the starting gun on a freezing, foggy morning with nervous energy hanging in the air.",
        "tags": ["endurance", "athletic"],
    },
    {
        "id": "sit_tight_deadline",
        "label": "Final 48-Hour Push Before a Critical Deadline",
        "description": "The crew is gathered before shift start ahead of the most demanding 48 hours of the year, with everyone watching the clock.",
        "tags": ["team_deadline", "craft", "high_stakes"],
    },
    {
        "id": "sit_after_tough_week",
        "label": "Huddle After a Brutal, Exhausting Week",
        "description": "Morale is low after a relentless stretch of setbacks and overtime, and people are quietly wondering if the effort is worth it.",
        "tags": ["burnout", "service", "team_deadline"],
    },
    {
        "id": "sit_milestone_ceremony",
        "label": "Evening Celebration of a Hard-Won Milestone",
        "description": "The room is dressed up and reflective, marking the end of a long chapter and the leap into an uncertain next one.",
        "tags": ["milestone", "new_chapter", "personal_challenge"],
    },
    {
        "id": "sit_season_opener",
        "label": "First Morning of a Brand-New Season",
        "description": "Everyone is back from a short break, facing a fresh calendar full of high expectations and lingering fatigue from last year.",
        "tags": ["new_chapter", "service", "athletic"],
    },
    {
        "id": "sit_underdog_qualifier",
        "label": "Minutes Before an Underdog Showdown",
        "description": "Everyone expects them to finish near the bottom today, and the room is quiet with self-doubt.",
        "tags": ["athletic", "high_stakes", "personal_challenge"],
    },
    {
        "id": "sit_post_setback",
        "label": "Rebuilding Momentum After a Public Setback",
        "description": "A major recent plan fell short, leaving the group bruised, skeptical, and deciding whether to play it safe or try again.",
        "tags": ["burnout", "personal_challenge", "craft", "team_deadline"],
    },
    {
        "id": "sit_holiday_rush",
        "label": "Pre-Shift Briefing Before Peak Rush",
        "description": "The doors open in fifteen minutes for the busiest, highest-pressure shift of the season.",
        "tags": ["high_stakes", "team_deadline", "physical_grit"],
    },
    {
        "id": "sit_annual_gathering",
        "label": "Annual Community & Craft Gathering",
        "description": "Peers from across the region have gathered to reconnect, trade war stories, and remember why they chose this path.",
        "tags": ["craft", "service", "milestone", "new_chapter"],
    },
    {
        "id": "sit_late_stage_wall",
        "label": "Halfway Through a Grueling Long-Haul Project",
        "description": "The initial excitement wore off months ago, the finish line still feels far away, and steady grit is the only way through.",
        "tags": ["endurance", "physical_grit", "burnout", "craft"],
    },
]

# ==================== 3. SPEECH MISSIONS ====================
SPEECH_MISSIONS: List[Dict[str, Any]] = [
    {
        "id": "mis_reframe_nerves",
        "label": "Turn Pre-Event Nerves into Calm Readiness",
        "description": "Help the audience see their anxiety not as weakness, but as proof of their preparation and energy ready to be channeled.",
        "objectives": [
            "Acknowledge the real tension or nerves in the room honestly.",
            "Reframe anxiety as readiness earned through preparation.",
            "Leave the audience with one grounded mental anchor to carry forward.",
        ],
        "tags": ["athletic", "endurance", "high_stakes", "milestone", "personal_challenge"],
    },
    {
        "id": "mis_honor_unseen_craft",
        "label": "Restore Pride in Unseen, Everyday Craft",
        "description": "Remind the audience that the quiet precision and discipline nobody applauds is what people rely on most.",
        "objectives": [
            "Connect their daily work to a real-world impact people depend on.",
            "Honor their skill and standards without sounding patronizing.",
            "Close with a crisp, dignified call to uphold their craft today.",
        ],
        "tags": ["trades", "craft", "service", "physical_grit", "team_deadline"],
    },
    {
        "id": "mis_rebuild_after_burnout",
        "label": "Reignite Purpose Without Toxic Positivity",
        "description": "Validate real exhaustion while helping the room reconnect with why their work matters and how to lean on each other.",
        "objectives": [
            "Acknowledge the real toll and fatigue without brushing it aside.",
            "Spotlight one concrete reason their effort genuinely matters.",
            "Encourage mutual support and sustainable pacing over heroic burnout.",
        ],
        "tags": ["burnout", "service", "team_deadline", "new_chapter"],
    },
    {
        "id": "mis_push_through_wall",
        "label": "Prepare Them for the Hardest Stretch Ahead",
        "description": "Give the audience practical mental grit for the exact moment their energy drops and quitting looks tempting.",
        "objectives": [
            "Name the specific 'wall' or breaking point they will soon face.",
            "Offer a concrete mindset or pacing strategy to push through it.",
            "Paint a vivid image of the pride waiting on the other side.",
        ],
        "tags": ["endurance", "physical_grit", "high_stakes", "personal_challenge", "team_deadline"],
    },
    {
        "id": "mis_step_into_unknown",
        "label": "Give Courage for an Uncertain Next Chapter",
        "description": "Celebrate how far they have already come and give them grounded confidence to walk into unfamiliar territory.",
        "objectives": [
            "Honor the sacrifices and persistence that brought them to this room.",
            "Normalize self-doubt when stepping into a bigger arena.",
            "Send them off with a memorable, courageous closing charge.",
        ],
        "tags": ["milestone", "new_chapter", "personal_challenge"],
    },
    {
        "id": "mis_unite_the_team",
        "label": "Unite Individuals into One Trusting Team",
        "description": "Shift the room's focus from individual stress to trusting the person standing next to them when pressure hits.",
        "objectives": [
            "Remind them that nobody carries the weight alone today.",
            "Highlight how veterans and newcomers strengthen each other.",
            "End with a unifying rallying line the whole crew can get behind.",
        ],
        "tags": ["team_deadline", "high_stakes", "athletic", "trades", "service"],
    },
]

# ==================== 4. 100 REUSABLE TWISTS (5 CATEGORIES × 20) ====================
TWIST_CATEGORIES: Dict[str, str] = {
    "references": "References",
    "storytelling": "Storytelling",
    "vocal_delivery": "Vocal Delivery",
    "required_phrases": "Required Phrases",
    "creative_techniques": "Creative Techniques",
}


def _make_twists(category: str, items: Sequence[tuple[str, str]]) -> List[Dict[str, str]]:
    return [{"id": tid, "category": category, "text": txt} for tid, txt in items]


TWISTS: List[Dict[str, str]] = (
    _make_twists(
        "references",
        [
            ("ref_play_doh", "Mention Play-Doh."),
            ("ref_hats", "Bring up hats."),
            ("ref_microwave", "Reference a microwave."),
            ("ref_shopping_cart", "Mention a shopping cart."),
            ("ref_duct_tape", "Bring up duct tape."),
            ("ref_toaster", "Reference a toaster."),
            ("ref_mismatched_socks", "Mention mismatched socks."),
            ("ref_parking_lot", "Bring up a grocery store parking lot."),
            ("ref_stapler", "Reference a stapler."),
            ("ref_umbrella", "Mention an inside-out umbrella."),
            ("ref_vending_machine", "Bring up a vending machine."),
            ("ref_alarm_clock", "Reference a snooze button."),
            ("ref_bicycle", "Mention training wheels on a bicycle."),
            ("ref_coffee_mug", "Bring up a chipped coffee mug."),
            ("ref_lawnmower", "Reference a stubborn lawnmower."),
            ("ref_backpack", "Mention an overstuffed backpack."),
            ("ref_traffic_cone", "Bring up an orange traffic cone."),
            ("ref_paperclip", "Reference a bent paperclip."),
            ("ref_flashlight", "Mention a flickering flashlight."),
            ("ref_shoelace", "Bring up an untied shoelace."),
        ],
    )
    + _make_twists(
        "storytelling",
        [
            ("sto_childhood", "Tell a brief childhood story."),
            ("sto_tiny_mistake", "Share a small personal mistake you learned from."),
            ("sto_rainy_day", "Mention something that happened on a rainy day."),
            ("sto_pet_animal", "Include a brief anecdote involving a pet or animal."),
            ("sto_first_job", "Reference a lesson from your very first job."),
            ("sto_wrong_turn", "Tell a quick story about taking a wrong turn."),
            ("sto_grandparent", "Mention a piece of advice from an older relative or mentor."),
            ("sto_broken_thing", "Describe a time you had to fix something on the fly."),
            ("sto_last_place", "Share a brief moment when you finished last or fell short."),
            ("sto_stranger_kindness", "Mention a small act of kindness from a stranger."),
            ("sto_kitchen_disaster", "Reference a minor cooking or kitchen mishap."),
            ("sto_early_morning", "Paint a quick scene from a very early morning."),
            ("sto_lost_item", "Mention losing something important and what happened next."),
            ("sto_unexpected_win", "Recall a small victory you almost didn't try for."),
            ("sto_waiting_line", "Set a quick anecdote in a long waiting line."),
            ("sto_sports_pe", "Mention a memory from gym class or a pickup game."),
            ("sto_road_trip", "Include a brief detail from a road trip."),
            ("sto_diy_project", "Reference a home DIY project that took twice as long as planned."),
            ("sto_stage_fright", "Mention a moment when your knees were shaking."),
            ("sto_quiet_hero", "Spotlight an ordinary, unsung person who inspired you."),
        ],
    )
    + _make_twists(
        "vocal_delivery",
        [
            ("voc_rather_fishing", "Sound like you'd rather be fishing."),
            ("voc_dramatic_pause", "Hold a clean two-second pause right before a key point."),
            ("voc_hushed_secret", "Deliver one sentence in a hushed, conspiratorial tone."),
            ("voc_radio_host", "Adopt the calm, velvety cadence of a late-night radio host for one beat."),
            ("voc_gradual_build", "Start very quiet and steadily build vocal momentum toward the end."),
            ("voc_deadpan_line", "Deliver one surprisingly dry, deadpan line with a straight voice."),
            ("voc_slow_down", "Deliberately slow your speaking pace by half for your final sentence."),
            ("voc_whisper_punch", "Drop your volume softly right when the listener expects you to get louder."),
            ("voc_staccato_rhythm", "Use three short, punchy sentences in a row for rhythmic impact."),
            ("voc_warm_chuckle", "Let a brief, natural chuckle or smile come through your voice."),
            ("voc_sports_announcer", "Slip into play-by-play sports announcer cadence for one brief sentence."),
            ("voc_weary_to_bright", "Begin with a tired sigh, then noticeably brighten your vocal energy."),
            ("voc_measured_count", "Audibly count out 'one... two... three...' with clear vocal separation."),
            ("voc_conversational_aside", "Drop in a casual, off-the-cuff vocal aside as if chatting with one friend."),
            ("voc_crisp_ending", "Land your final word with firm downward inflection so the room knows you're done."),
            ("voc_gentle_question", "Ask a quiet, reflective question and leave a beat of silence after it."),
            ("voc_campfire_tone", "Use an intimate, fireside storytelling tone for your middle section."),
            ("voc_steady_metronome", "Keep an unhurried, rock-steady cadence even while describing urgency."),
            ("voc_contrast_shift", "Make one unmistakable tonal shift from light humor to genuine sincerity."),
            ("voc_breathe_audible", "Take one calm, grounding breath before delivering your closing line."),
        ],
    )
    + _make_twists(
        "required_phrases",
        [
            ("phr_whole_enchilada", "Work in the phrase 'that's the whole enchilada.'"),
            ("phr_no_claps_warmup", "Include the line 'nobody claps for the warm-up.'"),
            ("phr_no_free_refills", "Work in the phrase 'there are no free refills.'"),
            ("phr_squeaky_wheel", "Include the phrase 'even the squeaky wheel gets there.'"),
            ("phr_same_boat", "Work in 'we're all rowing the same leaky boat.'"),
            ("phr_receipts", "Include the phrase 'keep the receipt.'"),
            ("phr_batteries_not_included", "Work in 'batteries not included.'"),
            ("phr_plot_twist", "Naturally say 'here's the plot twist.'"),
            ("phr_leftovers", "Include the phrase 'nobody dreams about leftovers.'"),
            ("phr_fine_print", "Work in 'read the fine print.'"),
            ("phr_green_light", "Include the phrase 'stop waiting for a greener light.'"),
            ("phr_duct_tape_hope", "Work in 'a little grit goes a long way.'"),
            ("phr_second_wind", "Include the phrase 'your second wind is hiding behind mile one.'"),
            ("phr_shortcut", "Work in 'the shortcut is almost always longer.'"),
            ("phr_scoreboard", "Include the phrase 'the clock doesn't care how tired we are.'"),
            ("phr_heavy_lifting", "Work in 'somebody has to do the heavy lifting.'"),
            ("phr_rain_check", "Include the phrase 'don't take a rain check on yourself.'"),
            ("phr_front_row", "Work in 'you earned a front-row seat.'"),
            ("phr_blueprint", "Include the phrase 'there is no perfect blueprint.'"),
            ("phr_last_cookie", "Work in 'treat it like the last cookie on the plate.'"),
        ],
    )
    + _make_twists(
        "creative_techniques",
        [
            ("tec_motivational_slogan", "Invent a catchy original motivational slogan."),
            ("tec_cheese_analogy", "Use an analogy involving cheese."),
            ("tec_rule_of_three", "Use a crisp rule-of-three list (three parallel phrases in a row)."),
            ("tec_rhetorical_question", "Open or pivot with a sharp rhetorical question."),
            ("tec_yesterday_tomorrow", "Contrast 'yesterday' and 'tomorrow' in the same sentence."),
            ("tec_weather_metaphor", "Use a weather metaphor to describe adversity."),
            ("tec_callback", "Plant a small detail early and call back to it in your closing line."),
            ("tec_cooking_metaphor", "Compare preparation or teamwork to cooking a meal."),
            ("tec_reverse_expectation", "Start a sentence as a cliché, then flip it with an unexpected twist."),
            ("tec_vivid_sensory", "Include one vivid sensory detail (sound, smell, temperature, or texture)."),
            ("tec_mini_acronym", "Invent a quick, playful 3-letter acronym and explain it."),
            ("tec_dialogue_quote", "Quote an imaginary or real one-line piece of dialogue."),
            ("tec_tiny_to_huge", "Zoom from one tiny everyday object to the big picture."),
            ("tec_myth_bust", "Call out one common myth about motivation and replace it with truth."),
            ("tec_future_postcard", "Ask the audience to picture themselves looking back a year from now."),
            ("tec_anaphora", "Repeat the same 2-3 opening words across three consecutive sentences."),
            ("tec_music_analogy", "Use a music or rhythm analogy for teamwork or persistence."),
            ("tec_self_deprecating", "Include one brief, warm self-deprecating joke."),
            ("tec_two_word_mantra", "Give the crowd a punchy two-word mantra to remember."),
            ("tec_one_sentence_close", "End with a single standalone sentence of fewer than eight words."),
        ],
    )
)

AUDIENCES_BY_ID: Dict[str, Dict[str, Any]] = {a["id"]: a for a in AUDIENCES}
SITUATIONS_BY_ID: Dict[str, Dict[str, Any]] = {s["id"]: s for s in SITUATIONS}
MISSIONS_BY_ID: Dict[str, Dict[str, Any]] = {m["id"]: m for m in SPEECH_MISSIONS}
TWISTS_BY_ID: Dict[str, Dict[str, str]] = {t["id"]: t for t in TWISTS}


def get_compatible_situations(audience_id: str) -> List[Dict[str, Any]]:
    aud = AUDIENCES_BY_ID.get(audience_id)
    if not aud:
        return list(SITUATIONS)
    aud_tags = set(aud["tags"])
    matched = [s for s in SITUATIONS if aud_tags.intersection(set(s["tags"]))]
    return matched if matched else list(SITUATIONS)


def get_compatible_missions(audience_id: str, situation_id: Optional[str] = None) -> List[Dict[str, Any]]:
    aud = AUDIENCES_BY_ID.get(audience_id)
    sit = SITUATIONS_BY_ID.get(situation_id) if situation_id else None
    aud_tags = set(aud["tags"]) if aud else set()
    sit_tags = set(sit["tags"]) if sit else set()

    if aud_tags and sit_tags:
        both = [m for m in SPEECH_MISSIONS if aud_tags.intersection(m["tags"]) and sit_tags.intersection(m["tags"])]
        if both:
            return both
    combined = aud_tags | sit_tags
    if combined:
        any_match = [m for m in SPEECH_MISSIONS if combined.intersection(m["tags"])]
        if any_match:
            return any_match
    return list(SPEECH_MISSIONS)


def sample_twists(
    count: int = 2,
    *,
    exclude_ids: Optional[Sequence[str]] = None,
    category: Optional[str] = None,
    seed: Optional[int] = None,
) -> List[Dict[str, str]]:
    """Sample 0..4 distinct twists, preferring variety across twist categories."""
    clamped = max(0, min(4, int(count)))
    if clamped == 0:
        return []

    excluded: Set[str] = set(exclude_ids or [])
    pool = [
        t
        for t in TWISTS
        if t["id"] not in excluded and (not category or t["category"] == category)
    ]
    if not pool:
        pool = [t for t in TWISTS if not category or t["category"] == category]

    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    if category or clamped == 1:
        return rng.sample(pool, min(clamped, len(pool)))

    # Prefer distinct twist categories when picking multiple twists
    by_cat: Dict[str, List[Dict[str, str]]] = {}
    for t in pool:
        by_cat.setdefault(t["category"], []).append(t)

    cat_keys = list(by_cat.keys())
    rng.shuffle(cat_keys)
    chosen: List[Dict[str, str]] = []
    for ck in cat_keys:
        if len(chosen) >= clamped:
            break
        chosen.append(rng.choice(by_cat[ck]))

    if len(chosen) < clamped:
        chosen_ids = {t["id"] for t in chosen}
        remaining = [t for t in pool if t["id"] not in chosen_ids]
        chosen.extend(rng.sample(remaining, min(clamped - len(chosen), len(remaining))))

    return chosen


def reroll_single_twist(
    *,
    exclude_ids: Optional[Sequence[str]] = None,
    category: Optional[str] = None,
    seed: Optional[int] = None,
) -> Dict[str, str]:
    picked = sample_twists(1, exclude_ids=exclude_ids, category=category, seed=seed)
    return picked[0]


def generate_motivational_scenario(
    *,
    audience_id: Optional[str] = None,
    situation_id: Optional[str] = None,
    mission_id: Optional[str] = None,
    difficulty: str = "medium",
    speech_mode: str = "prepared",
    twist_count: Optional[int] = None,
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Locally assemble a coherent 4-component Motivational Speaking scenario:
    Audience + logically compatible Situation + logically compatible Speech Mission + 0-4 independent Twists.
    """
    actual_seed = seed if seed is not None else random.SystemRandom().randint(10000, 9999999)
    rng = random.Random(actual_seed)

    diff_key = difficulty if difficulty in MOTIVATIONAL_DIFFICULTY_SETTINGS else "medium"
    diff_cfg = MOTIVATIONAL_DIFFICULTY_SETTINGS[diff_key]
    mode = speech_mode if speech_mode in ("prepared", "improvised") else "prepared"

    # 1. Audience
    audience = AUDIENCES_BY_ID.get(audience_id) if audience_id else None
    if audience is None:
        audience = rng.choice(AUDIENCES)

    # 2. Compatible Situation
    compat_situations = get_compatible_situations(audience["id"])
    situation = next((s for s in compat_situations if s["id"] == situation_id), None)
    if situation is None:
        situation = rng.choice(compat_situations)

    # 3. Compatible Speech Mission
    compat_missions = get_compatible_missions(audience["id"], situation["id"])
    mission = next((m for m in compat_missions if m["id"] == mission_id), None)
    if mission is None:
        mission = rng.choice(compat_missions)

    # 4. Independent Twists (0..4)
    desired_twists = diff_cfg["default_twist_count"] if twist_count is None else max(0, min(4, int(twist_count)))
    twists = sample_twists(desired_twists, seed=rng.randint(1, 9999999))

    prep_seconds = (
        diff_cfg["prep_seconds_improvised"] if mode == "improvised" else diff_cfg["prep_seconds_prepared"]
    )
    scenario_title = f"{mission['label']} — {audience['label']}"
    full_audience_desc = (
        f"{audience['description']} Situation: {situation['description']} "
        f"Characteristics: {audience['characteristics']}"
    )

    return {
        "scenario_id": f"mot_{audience['id']}_{situation['id']}_{mission['id']}_{actual_seed}",
        "category_id": "motivational_speaking",
        "category_name": "Motivational Speaking",
        "scenario_title": scenario_title,
        "summary": f"{situation['label']}: {mission['description']}",
        "audience": audience,
        "situation": situation,
        "speech_mission": mission,
        "twists": twists,
        "twist_count": len(twists),
        "audience_description": full_audience_desc,
        "crowd_size": int(audience["crowd_size"]),
        "objectives": list(mission["objectives"]),
        "speech_mode": mode,
        "difficulty": diff_key,
        "seed": actual_seed,
        "prep_seconds": int(prep_seconds),
        "recommended_speech_seconds": int(diff_cfg["recommended_speech_seconds"]),
        "audience_temperament": diff_cfg["audience_temperament"],
        "rubric_strictness": diff_cfg["rubric_strictness"],
        "delivery_expectations": (
            "Grounded, authentic conviction and clear rhythmic pacing tailored to this audience and situation. "
            "Calm resolve or conversational sincerity can be just as effective as energetic projection—never reward empty shouting."
        ),
        "evaluation_criteria": (
            "Evaluate primarily on motivational effectiveness for this audience, situation, and speech mission. "
            "Evaluate each twist independently on both completion and quality of natural, creative integration—without letting twists override the core motivational purpose."
        ),
        "emotional_or_comedic_target": "Resolve, authenticity, resilience, and earned emotional connection (with creative wit if twists invite humor).",
        "scoring_weights": dict(LEGACY_MOTIVATIONAL_WEIGHTS),
        "rubric_version": MOTIVATIONAL_RUBRIC_VERSION,
    }


def get_motivational_catalog() -> Dict[str, Any]:
    return {
        "category_id": "motivational_speaking",
        "rubric_version": MOTIVATIONAL_RUBRIC_VERSION,
        "scoring_weights": dict(LEGACY_MOTIVATIONAL_WEIGHTS),
        "difficulties": MOTIVATIONAL_DIFFICULTY_SETTINGS,
        "audiences": AUDIENCES,
        "situations": SITUATIONS,
        "speech_missions": SPEECH_MISSIONS,
        "twist_categories": TWIST_CATEGORIES,
        "twists": TWISTS,
        "twist_count_total": len(TWISTS),
    }
