"""Modular configurable category system for Standing Ovation public speaking engine.

Preserves the original v1.0.0 Motivational Speaking rubric as a versioned benchmark
alongside 8 independently configured speaking categories.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

# Preserved original v1.0.0 Motivational Speaking rubric weights (sum = 1.00)
LEGACY_MOTIVATIONAL_RUBRIC_VERSION = "v1.0.0-motivational-legacy"
LEGACY_MOTIVATIONAL_WEIGHTS: Dict[str, float] = {
    "audience_relevance": 0.20,
    "objective_completion": 0.20,
    "structure_and_clarity": 0.15,
    "storytelling_and_rhetoric": 0.15,
    "vocal_delivery": 0.15,
    "emotional_or_comedic_effectiveness": 0.15,
}

# Standard delivery-style labels for benchmark fairness & style tracking
DELIVERY_STYLE_PRESETS: List[str] = [
    "conversational",
    "quiet / understated",
    "warm / soothing",
    "high-energy / intense",
    "deadpan / dry",
    "storyteller / rhythmic",
    "formal / measured",
    "theatrical / expressive",
]


def _validate_weights(category_id: str, weights: Dict[str, float]) -> Dict[str, float]:
    total = round(sum(weights.values()), 6)
    if abs(total - 1.0) > 1e-4:
        raise ValueError(f"Category '{category_id}' scoring_weights must sum to 1.00, got {total}")
    return weights


CATEGORIES: List[Dict[str, Any]] = [
    {
        "id": "motivational_speaking",
        "name": "Motivational Speaking",
        "tagline": "Inspire grit, perspective, and purposeful action for real-world challenges.",
        "rubric_version": "v2.0.0-motivational",
        "legacy_rubric_version": LEGACY_MOTIVATIONAL_RUBRIC_VERSION,
        "scoring_weights": _validate_weights(
            "motivational_speaking",
            {
                "audience_relevance": 0.20,
                "objective_completion": 0.20,
                "structure_and_clarity": 0.15,
                "storytelling_and_rhetoric": 0.15,
                "vocal_delivery": 0.15,
                "emotional_or_comedic_effectiveness": 0.15,
            },
        ),
        "vocal_delivery_expectations": (
            "Grounded, authentic conviction and clear rhythmic pacing. Calm resolve or conversational sincerity "
            "can be just as motivating as energetic projection—do NOT reward empty shouting or forced hype."
        ),
        "evaluation_criteria": (
            "Reward specificity to the audience's real struggles, earned optimism, concrete mental anchors, "
            "and memorable imagery. Penalize hollow clichés, corporate buzzwords, or generic platitudes."
        ),
        "emotional_or_comedic_target": "Resolve, resilience, pride in effort, and genuine belief.",
        "audience_sentiment_metrics": {
            "engagement": "Active attention and lean-in focus",
            "approval": "Respect and buy-in for the speaker's message",
            "boredom": "Tuning out due to clichés or rambling",
            "amusement": "Light, human moments of warmth or dry humor",
            "emotional_connection": "Feeling genuinely understood and energized",
        },
        "possible_audience_reactions": [
            "Quiet, determined nods followed by sustained applause.",
            "Restless shifting and polite, lukewarm clapping.",
            "Spontaneous cheers and people turning to high-five teammates.",
            "Skeptical silence if the speech feels patronizing or generic.",
        ],
        "difficulty_settings": {
            "easy": {
                "objective_count": 2,
                "prep_seconds_prepared": 60,
                "prep_seconds_improvised": 10,
                "speech_duration_seconds": 90,
                "audience_temperament": "Warm, supportive, and eager to be encouraged.",
                "rubric_strictness": "Baseline expectations; reward clear intent and sincerity.",
            },
            "medium": {
                "objective_count": 3,
                "prep_seconds_prepared": 45,
                "prep_seconds_improvised": 5,
                "speech_duration_seconds": 90,
                "audience_temperament": "Attentive but allergic to hollow clichés; expects real specificity.",
                "rubric_strictness": "Professional standard; generic motivational filler reduces scores.",
            },
            "hard": {
                "objective_count": 4,
                "prep_seconds_prepared": 30,
                "prep_seconds_improvised": 0,
                "speech_duration_seconds": 120,
                "audience_temperament": "Exhausted, skeptical, and heard every pep talk before.",
                "rubric_strictness": "Elite standard; demands sharp craft, honesty, and zero fluff.",
            },
        },
        "preparation_and_speech_duration": {"prep_seconds": 45, "speech_seconds": 90},
        "audiences": [
            {
                "id": "marathon_corral",
                "label": "Pre-Dawn Marathon Runners",
                "description": "1,200 amateur and seasoned marathon runners shivering in the 5:30 AM starting corral, battling nerves and chasing finish-line dreams.",
                "crowd_size": 1200,
                "expectations": "Respect the months of training, address mile-20 grit, and calm first-mile adrenaline.",
                "tags": ["endurance", "grit", "physical", "general"],
            },
            {
                "id": "fabrication_welders",
                "label": "Structural Steel Welders",
                "description": "45 experienced structural and pipe welders on a 6:00 AM shop floor before a critical deadline. Pragmatic, proud of their craft, allergic to corporate jargon.",
                "crowd_size": 45,
                "expectations": "Plain-spoken respect for precision, safety, and real craftsmanship—no patronizing fluff.",
                "tags": ["trades", "grit", "craft", "physical"],
            },
            {
                "id": "night_shift_nurses",
                "label": "ER Night-Shift Nurses",
                "description": "30 exhausted hospital nurses gathered at shift change after a brutal winter week.",
                "crowd_size": 30,
                "expectations": "Acknowledge real burnout without toxic positivity; honor their quiet heroism.",
                "tags": ["service", "grit", "general"],
            },
            {
                "id": "first_gen_grads",
                "label": "First-Generation College Graduates",
                "description": "400 graduating seniors and their proud families packed into an auditorium.",
                "crowd_size": 400,
                "expectations": "Celebrate sacrifice, family pride, and courage stepping into the unknown.",
                "tags": ["milestone", "general"],
            },
        ],
        "topics": [
            {
                "id": "mile_20_wall",
                "title": "Conquering Mile 20 Before the Gun Fires",
                "prompt_context": "Give runners a grounded mental anchor for when their legs fail late in the race.",
                "tags": ["endurance", "grit", "physical"],
            },
            {
                "id": "invisible_craft",
                "title": "The Strength Nobody Sees Until It Matters",
                "prompt_context": "Honor the hidden precision, discipline, and safety behind work that holds the world up.",
                "tags": ["trades", "craft", "grit"],
            },
            {
                "id": "showing_up_tired",
                "title": "Showing Up When the Tank Is Already Low",
                "prompt_context": "Reframe fatigue and self-doubt into steady, sustainable resolve.",
                "tags": ["grit", "service", "general"],
            },
            {
                "id": "small_promises",
                "title": "Keeping the Quiet Promises You Made to Yourself",
                "prompt_context": "Build momentum from small daily discipline rather than flashy overnight breakthroughs.",
                "tags": ["general", "milestone", "endurance"],
            },
        ],
        "objectives": [
            "Acknowledge the unseen preparation and sacrifice already completed.",
            "Give the audience one concrete mental anchor to use when things get hard.",
            "Avoid hollow corporate clichés and speak in grounded, specific language.",
            "Reframe nervousness or fatigue as proof that the moment matters.",
            "Include a vivid sensory image of finishing strong.",
            "End with a crisp, memorable call to action for today.",
        ],
    },
    {
        "id": "absurd_product_pitch",
        "name": "Absurd Product Sales Pitches",
        "tagline": "Sell an utterly ridiculous invention with total commitment, sharp wit, and persuasive flair.",
        "rubric_version": "v2.0.0-absurd-pitch",
        "scoring_weights": _validate_weights(
            "absurd_product_pitch",
            {
                "audience_relevance": 0.15,
                "objective_completion": 0.20,
                "structure_and_clarity": 0.15,
                "storytelling_and_rhetoric": 0.20,
                "vocal_delivery": 0.10,
                "emotional_or_comedic_effectiveness": 0.20,
            },
        ),
        "vocal_delivery_expectations": (
            "Playful commitment to the bit—whether delivered with deadpan Silicon Valley seriousness, "
            "smooth late-night infomercial charm, or dry understated confidence. Deadpan restraint is just as valid as high energy."
        ),
        "evaluation_criteria": (
            "Reward comedic logic (treating an absurd premise seriously), clear problem-solution pitch structure, "
            "creative fake features/testimonials, and crisp comedic timing. Penalize breaking character or explaining why it's funny."
        ),
        "emotional_or_comedic_target": "Delightful absurdity, sharp satire, surprise, and mock-persuasive charm.",
        "audience_sentiment_metrics": {
            "engagement": "Curiosity and play-along energy",
            "approval": "Appreciation for the wit and pitch craft",
            "boredom": "Dragging setups or repetitive jokes",
            "amusement": "Genuine laughs, chuckles, and delight at the absurdity",
            "emotional_connection": "Charm and likability of the pitch persona",
        },
        "possible_audience_reactions": [
            "Bursts of laughter as the speaker deadpans a ridiculous warranty clause.",
            "Playful applause and someone shouting 'Take my money!'",
            "Confused silence if the product concept isn't clearly explained.",
            "Amused groans at a clever infomercial pun followed by warm clapping.",
        ],
        "difficulty_settings": {
            "easy": {
                "objective_count": 2,
                "prep_seconds_prepared": 60,
                "prep_seconds_improvised": 15,
                "speech_duration_seconds": 75,
                "audience_temperament": "Playful crowd ready to laugh and play along with a goofy pitch.",
                "rubric_strictness": "Reward creative commitment and clear pitch arc.",
            },
            "medium": {
                "objective_count": 3,
                "prep_seconds_prepared": 45,
                "prep_seconds_improvised": 10,
                "speech_duration_seconds": 90,
                "audience_temperament": "Mock venture-capital panel who love sharp wit and tight pacing.",
                "rubric_strictness": "Expect clean problem/solution/CTA pitch structure plus genuine comedic escalation.",
            },
            "hard": {
                "objective_count": 4,
                "prep_seconds_prepared": 30,
                "prep_seconds_improvised": 0,
                "speech_duration_seconds": 90,
                "audience_temperament": "Stone-faced sharks who only crack for airtight deadpan logic and killer punchlines.",
                "rubric_strictness": "High comedic and rhetorical bar; rambling or breaking character costs points.",
            },
        },
        "preparation_and_speech_duration": {"prep_seconds": 45, "speech_seconds": 90},
        "audiences": [
            {
                "id": "vc_sharks",
                "label": "Over-Caffeinated Venture Capitalists",
                "description": "18 hoodie-wearing Silicon Valley investors who will fund anything if you call it 'disruptive' with enough conviction.",
                "crowd_size": 18,
                "expectations": "Pitch a 'massive market problem', a bold valuation, and an absurdly confident demo.",
                "tags": ["startup", "absurd", "sales"],
            },
            {
                "id": "late_night_shoppers",
                "label": "3 AM Infomercial Studio Audience",
                "description": "85 sleep-deprived studio audience members holding foam clappers under bright TV lights.",
                "crowd_size": 85,
                "expectations": "Classic 'Has this ever happened to you?' energy, absurdly low pricing, and a bonus offer.",
                "tags": ["infomercial", "absurd", "sales"],
            },
            {
                "id": "medieval_merchants",
                "label": "Skeptical 14th-Century Town Square",
                "description": "120 medieval villagers and merchants squinting at your suspiciously modern gadget.",
                "crowd_size": 120,
                "expectations": "Translate absurd modern convenience into terms that won't get you accused of witchcraft.",
                "tags": ["historical", "absurd"],
            },
        ],
        "topics": [
            {
                "id": "solar_flashlight",
                "title": "The Solar-Powered Flashlight (Zero Battery Edition)",
                "prompt_context": "Pitch a flashlight that only works in direct sunlight as a revolutionary sustainability breakthrough.",
                "tags": ["startup", "infomercial", "absurd", "sales"],
            },
            {
                "id": "inflatable_anchor",
                "title": "AeroAnchor: The Ultralight Inflatable Boat Anchor",
                "prompt_context": "Sell a buoyant inflatable anchor to sailors and investors as the future of lightweight marine gear.",
                "tags": ["startup", "infomercial", "absurd", "sales"],
            },
            {
                "id": "pre_chewed_gum",
                "title": "VelvetChew: Artisanal Pre-Softened Chewing Gum",
                "prompt_context": "Market pre-chewed gum as a luxury time-saving product for busy executives.",
                "tags": ["startup", "absurd", "sales"],
            },
            {
                "id": "bluetooth_rock",
                "title": "PebbleOS: The Smart Pet Rock with Subscription Updates",
                "prompt_context": "Pitch an ordinary granite rock with a $19.99/month wellness subscription.",
                "tags": ["startup", "historical", "absurd"],
            },
        ],
        "objectives": [
            "Frame a hilariously dramatic 'everyday problem' that the product supposedly solves.",
            "Maintain complete mock-serious conviction without breaking character.",
            "Include at least one absurd technical specification or fake customer testimonial.",
            "Address an obvious flaw in the product by spinning it as a premium feature.",
            "Close with a ridiculous pricing tier, limited-time bonus, or investment ask.",
        ],
    },
    {
        "id": "award_acceptance",
        "name": "Award Acceptance Speeches",
        "tagline": "Accept a major (or delightfully quirky) honor with grace, gratitude, humor, and brevity.",
        "rubric_version": "v2.0.0-award",
        "scoring_weights": _validate_weights(
            "award_acceptance",
            {
                "audience_relevance": 0.15,
                "objective_completion": 0.20,
                "structure_and_clarity": 0.15,
                "storytelling_and_rhetoric": 0.15,
                "vocal_delivery": 0.15,
                "emotional_or_comedic_effectiveness": 0.20,
            },
        ),
        "vocal_delivery_expectations": (
            "Warm, poised, unhurried, and genuinely moved without sounding rehearsed or self-important. "
            "Natural humility, brief pauses to take in the moment, and clean pacing beat dramatic overacting."
        ),
        "evaluation_criteria": (
            "Reward authentic gratitude toward collaborators/mentors, a brief vivid story behind the achievement, "
            "self-deprecating charm, and a crisp finish before the orchestra plays them off. Penalize endless name-lists or arrogance."
        ),
        "emotional_or_comedic_target": "Humility, warmth, gratitude, lighthearted charm, and quiet pride.",
        "audience_sentiment_metrics": {
            "engagement": "Warm attention across the ballroom",
            "approval": "Admiration for the speaker's grace and generosity",
            "boredom": "Glazing over during a dry laundry list of names",
            "amusement": "Chuckles at witty humility or charming remarks",
            "emotional_connection": "Genuine warmth and shared celebration",
        },
        "possible_audience_reactions": [
            "Warm laughter at a humble joke followed by heartfelt applause.",
            "Peers nodding appreciatively when collaborators are credited.",
            "Polite restlessness if the speaker reads an endless list of names.",
            "Standing ovation for a concise, deeply human tribute to a mentor.",
        ],
        "difficulty_settings": {
            "easy": {
                "objective_count": 2,
                "prep_seconds_prepared": 60,
                "prep_seconds_improvised": 10,
                "speech_duration_seconds": 75,
                "audience_temperament": "Celebratory peers and loved ones rooting for you.",
                "rubric_strictness": "Reward genuine warmth, gratitude, and clear closing.",
            },
            "medium": {
                "objective_count": 3,
                "prep_seconds_prepared": 45,
                "prep_seconds_improvised": 5,
                "speech_duration_seconds": 75,
                "audience_temperament": "Black-tie gala crowd enjoying a long ceremony; values wit and brevity.",
                "rubric_strictness": "Expect tight structure, authentic emotion, and zero rambling.",
            },
            "hard": {
                "objective_count": 4,
                "prep_seconds_prepared": 20,
                "prep_seconds_improvised": 0,
                "speech_duration_seconds": 60,
                "audience_temperament": "Televised awards room with a strict 60-second play-off clock.",
                "rubric_strictness": "Every second counts; must balance gratitude, story, and punchy close.",
            },
        },
        "preparation_and_speech_duration": {"prep_seconds": 45, "speech_seconds": 75},
        "audiences": [
            {
                "id": "film_gala",
                "label": "Black-Tie Arts & Film Gala",
                "description": "600 actors, directors, crew members, and press in a glittering theater with cameras rolling.",
                "crowd_size": 600,
                "expectations": "Graceful, witty, memorable, and generous to the behind-the-scenes team.",
                "tags": ["gala", "creative", "formal"],
            },
            {
                "id": "community_hero_banquet",
                "label": "Local Community Impact Banquet",
                "description": "180 neighbors, teachers, volunteers, and local leaders in a cozy civic hall.",
                "crowd_size": 180,
                "expectations": "Down-to-earth gratitude that spotlights the community rather than personal ego.",
                "tags": ["community", "warm"],
            },
            {
                "id": "quirky_office_dundies",
                "label": "Annual Office Superlative Awards",
                "description": "65 coworkers at a lively restaurant celebrating hilariously specific workplace awards.",
                "crowd_size": 65,
                "expectations": "Self-aware humor, affectionate shout-outs, and playful pride.",
                "tags": ["office", "comedic"],
            },
        ],
        "topics": [
            {
                "id": "lifetime_craft",
                "title": "Lifetime Achievement in Quiet Excellence",
                "prompt_context": "Accept a career honor while crediting the mentors and failures that shaped you.",
                "tags": ["gala", "community", "formal", "warm"],
            },
            {
                "id": "breakthrough_project",
                "title": "Best Original Project Against All Odds",
                "prompt_context": "Celebrate a team project that nearly fell apart three times before succeeding.",
                "tags": ["gala", "creative", "community"],
            },
            {
                "id": "microwave_etiquette",
                "title": "Golden Trophy for 'Most Likely to Reply-All with a Meme'",
                "prompt_context": "Accept a ridiculously trivial office award as if it were the Nobel Prize.",
                "tags": ["office", "comedic"],
            },
        ],
        "objectives": [
            "Open with genuine surprise, grace, or a charming icebreaker.",
            "Credit a specific person or team with a concrete detail rather than a generic 'thanks everyone'.",
            "Share a brief moment of doubt or failure that makes the win feel earned.",
            "Connect the award to a larger purpose or dedicate it meaningfully.",
            "Finish cleanly and memorably without trailing off.",
        ],
    },
    {
        "id": "ted_style_talk",
        "name": "TED-Style Talks",
        "tagline": "Deliver one big, clear idea worth spreading through curiosity, story, and crisp structure.",
        "rubric_version": "v2.0.0-ted",
        "scoring_weights": _validate_weights(
            "ted_style_talk",
            {
                "audience_relevance": 0.15,
                "objective_completion": 0.15,
                "structure_and_clarity": 0.25,
                "storytelling_and_rhetoric": 0.20,
                "vocal_delivery": 0.15,
                "emotional_or_comedic_effectiveness": 0.10,
            },
        ),
        "vocal_delivery_expectations": (
            "Curious, articulate, conversational intelligence. Thoughtful pauses before key insights, "
            "natural emphasis on contrasting ideas, and calm confidence—never shouty or salesy."
        ),
        "evaluation_criteria": (
            "Reward a single clear thesis ('idea worth spreading'), an intriguing opening hook, accessible explanation "
            "without jargon, a concrete illustrative story/analogy, and a resonant takeaway."
        ),
        "emotional_or_comedic_target": "Intellectual curiosity, 'aha!' wonder, and thoughtful inspiration.",
        "audience_sentiment_metrics": {
            "engagement": "Intellectual focus and curiosity",
            "approval": "Sense that the idea is genuinely insightful",
            "boredom": "Lost in jargon, meandering tangents, or obvious points",
            "amusement": "Clever, understated wit that illuminates the idea",
            "emotional_connection": "Human relatability behind the concept",
        },
        "possible_audience_reactions": [
            "Audible 'hmm's and quiet nods as the central analogy clicks into place.",
            "Warm chuckles at a relatable everyday observation.",
            "Thoughtful, enthusiastic applause as the final takeaway reframes the opening question.",
            "Polite zoning out if the talk lacks a clear throughline.",
        ],
        "difficulty_settings": {
            "easy": {
                "objective_count": 2,
                "prep_seconds_prepared": 75,
                "prep_seconds_improvised": 15,
                "speech_duration_seconds": 120,
                "audience_temperament": "Curious conference attendees eager to learn something fresh.",
                "rubric_strictness": "Reward clear thesis and accessible storytelling.",
            },
            "medium": {
                "objective_count": 3,
                "prep_seconds_prepared": 60,
                "prep_seconds_improvised": 10,
                "speech_duration_seconds": 120,
                "audience_temperament": "Smart generalist audience expecting clarity, surprise, and crisp pacing.",
                "rubric_strictness": "Expect strong structure, clear throughline, and memorable framing.",
            },
            "hard": {
                "objective_count": 4,
                "prep_seconds_prepared": 45,
                "prep_seconds_improvised": 0,
                "speech_duration_seconds": 150,
                "audience_temperament": "Main-stage TED audience accustomed to world-class thinkers.",
                "rubric_strictness": "Rigorous standard for originality, clarity, rhetorical polish, and vocal poise.",
            },
        },
        "preparation_and_speech_duration": {"prep_seconds": 60, "speech_seconds": 120},
        "audiences": [
            {
                "id": "mainstage_curious",
                "label": "Main-Stage Idea Conference",
                "description": "900 curious scientists, designers, educators, and lifelong learners seated in a darkened red-circle theater.",
                "crowd_size": 900,
                "expectations": "One sharp idea, human storytelling, zero academic jargon, and a memorable closing shift.",
                "tags": ["ideas", "general", "science", "culture"],
            },
            {
                "id": "high_school_assembly",
                "label": "Curious High Schoolers",
                "description": "350 sharp teenagers who spot pretension instantly but light up for genuinely mind-bending ideas.",
                "crowd_size": 350,
                "expectations": "Relatable examples, respect for their intelligence, and zero lecturing.",
                "tags": ["youth", "ideas", "culture"],
            },
        ],
        "topics": [
            {
                "id": "boredom_engine",
                "title": "Why Being Bored for 15 Minutes Makes You Smarter",
                "prompt_context": "Argue that unstructured boredom is an endangered engine of creativity.",
                "tags": ["ideas", "general", "youth"],
            },
            {
                "id": "bad_first_drafts",
                "title": "The Hidden Architecture of Terrible First Drafts",
                "prompt_context": "Reframe perfectionism by showing how messy prototypes unlock breakthroughs.",
                "tags": ["ideas", "general", "culture"],
            },
            {
                "id": "micro_kindness",
                "title": "How 10-Second Conversations with Strangers Reshape Cities",
                "prompt_context": "Explore the surprising social psychology of tiny everyday interactions.",
                "tags": ["ideas", "science", "culture", "general"],
            },
        ],
        "objectives": [
            "Open with a surprising question, paradox, or vivid 15-second scene.",
            "State one clear, memorable central thesis in plain language.",
            "Use a concrete analogy or personal story to make an abstract idea tangible.",
            "Challenge one common assumption the audience holds.",
            "Loop back to your opening image or question in the final takeaway.",
        ],
    },
    {
        "id": "bedtime_story",
        "name": "Bedtime Stories",
        "tagline": "Weave a gentle, imaginative, soothing tale that quiets busy minds and invites sleep.",
        "rubric_version": "v2.0.0-bedtime",
        "scoring_weights": _validate_weights(
            "bedtime_story",
            {
                "audience_relevance": 0.15,
                "objective_completion": 0.15,
                "structure_and_clarity": 0.10,
                "storytelling_and_rhetoric": 0.25,
                "vocal_delivery": 0.25,
                "emotional_or_comedic_effectiveness": 0.10,
            },
        ),
        "vocal_delivery_expectations": (
            "SOFT, unhurried, soothing, and reassuring vocal cadence. Quietness, gentle pacing, soft pauses, "
            "and a gradual slowing/calming arc toward the end are HUGE STRENGTHS here. Loudness, high speed, "
            "or jarring excitement should be penalized as inappropriate for bedtime."
        ),
        "evaluation_criteria": (
            "Reward cozy sensory imagery (warmth, moonlight, soft sounds), gentle rhythmic repetition, "
            "whimsical yet low-stakes conflict that resolves peacefully, and a vocal delivery that genuinely relaxes the listener."
        ),
        "emotional_or_comedic_target": "Comfort, cozy wonder, safety, and peaceful sleepiness.",
        "audience_sentiment_metrics": {
            "engagement": "Gentle, dreamy absorption in the story",
            "approval": "Sense of warmth, comfort, and safety",
            "boredom": "Restlessness or losing interest (note: peaceful sleepiness is POSITIVE, not boredom!)",
            "amusement": "Soft, whimsical smiles",
            "emotional_connection": "Feeling tucked-in, calm, and comforted",
        },
        "possible_audience_reactions": [
            "Deep, contented sighs as eyelids grow heavy and breathing slows.",
            "A soft giggle at a sleepy animal character before snuggling deeper under the blanket.",
            "Wide-eyed restlessness if the story gets too loud, frantic, or scary.",
            "Peaceful stillness as the final sentence fades into a whisper.",
        ],
        "difficulty_settings": {
            "easy": {
                "objective_count": 2,
                "prep_seconds_prepared": 60,
                "prep_seconds_improvised": 10,
                "speech_duration_seconds": 90,
                "audience_temperament": "Sleepy, cozy listener already half-ready to drift off.",
                "rubric_strictness": "Reward gentle tone, cozy imagery, and peaceful ending.",
            },
            "medium": {
                "objective_count": 3,
                "prep_seconds_prepared": 45,
                "prep_seconds_improvised": 5,
                "speech_duration_seconds": 120,
                "audience_temperament": "Curiously awake 6-year-old who needs whimsical magic that gradually winds down.",
                "rubric_strictness": "Expect strong soothing pacing, sensory detail, and calm narrative arc.",
            },
            "hard": {
                "objective_count": 4,
                "prep_seconds_prepared": 20,
                "prep_seconds_improvised": 0,
                "speech_duration_seconds": 120,
                "audience_temperament": "Overstimulated mind fighting sleep; requires masterful soothing rhythm and zero jarring spikes.",
                "rubric_strictness": "High bar for vocal gentleness, lyrical imagery, and calming cadence.",
            },
        },
        "preparation_and_speech_duration": {"prep_seconds": 45, "speech_seconds": 120},
        "audiences": [
            {
                "id": "sleepy_child",
                "label": "Six-Year-Old Under a Starry Ceiling",
                "description": "A curious 6-year-old tucked under a patchwork quilt with a stuffed bear, asking for 'just one quiet story'.",
                "crowd_size": 1,
                "expectations": "Gentle wonder, cozy details, friendly characters, and a peaceful, sleepy resolution.",
                "tags": ["child", "cozy", "fantasy"],
            },
            {
                "id": "insomniac_adult",
                "label": "Restless Adult Listener at Midnight",
                "description": "120 listeners streaming a midnight sleep podcast, trying to quiet racing thoughts.",
                "crowd_size": 120,
                "expectations": "Rich, unhurried sensory description, soft steady voice, zero sudden energy spikes.",
                "tags": ["adult", "cozy", "calm"],
            },
        ],
        "topics": [
            {
                "id": "cloud_bakery",
                "title": "The Night Baker Who Made Pillows Out of Clouds",
                "prompt_context": "Tell a quiet tale of a gentle baker floating across the night sky delivering soft dreams.",
                "tags": ["child", "cozy", "fantasy"],
            },
            {
                "id": "lighthouse_lantern",
                "title": "The Sleepy Lighthouse That Counted Passing Ships",
                "prompt_context": "Describe a calm coastal night where waves, mist, and warm lantern light lull the harbor to sleep.",
                "tags": ["adult", "cozy", "calm", "child"],
            },
            {
                "id": "lost_firefly",
                "title": "The Tiny Firefly Looking for a Dimmed Leaf",
                "prompt_context": "Follow a gentle firefly winding down after a long summer evening.",
                "tags": ["child", "cozy", "fantasy"],
            },
        ],
        "objectives": [
            "Paint at least two calming sensory details (soft sounds, warm light, cozy textures).",
            "Maintain a gentle, unhurried vocal pace that gradually slows toward the ending.",
            "Include a soft repeating phrase or comforting rhythm.",
            "Resolve any tiny story problem peacefully without sudden loudness or tension.",
            "End with a quiet, restful closing line that invites sleep.",
        ],
    },
    {
        "id": "wedding_speech",
        "name": "Wedding Speeches",
        "tagline": "Deliver a warm, funny, heartfelt toast that delights every generation in the room.",
        "rubric_version": "v2.0.0-wedding",
        "scoring_weights": _validate_weights(
            "wedding_speech",
            {
                "audience_relevance": 0.20,
                "objective_completion": 0.15,
                "structure_and_clarity": 0.15,
                "storytelling_and_rhetoric": 0.20,
                "vocal_delivery": 0.10,
                "emotional_or_comedic_effectiveness": 0.20,
            },
        ),
        "vocal_delivery_expectations": (
            "Warm, conversational, celebratory timing with space for laughs to breathe and an audible, "
            "sincere shift in tone when moving from lighthearted humor to heartfelt tribute."
        ),
        "evaluation_criteria": (
            "Reward affectionate (never mean) humor, inclusion of BOTH partners, multi-generational appropriateness, "
            "a vivid personal anecdote, and a clear toast cue. Penalize embarrassing inside jokes or self-centered rambling."
        ),
        "emotional_or_comedic_target": "Warm laughter, affection, sincerity, and celebratory joy.",
        "audience_sentiment_metrics": {
            "engagement": "Smiling faces and glasses ready",
            "approval": "Warmth across both families and friend groups",
            "boredom": "Tuning out during long rambling stories",
            "amusement": "Affectionate laughs that include the whole room",
            "emotional_connection": "Happy tears and genuine love for the couple",
        },
        "possible_audience_reactions": [
            "Big warm laughs from friends and grandparents alike, followed by an audible 'aww'.",
            "Glasses rising enthusiastically as the room cheers 'To the happy couple!'",
            "Awkward polite chuckles if a joke lands too edgy or excludes half the room.",
            "Happy tears from the couple and parents during the sincere pivot.",
        ],
        "difficulty_settings": {
            "easy": {
                "objective_count": 2,
                "prep_seconds_prepared": 60,
                "prep_seconds_improvised": 10,
                "speech_duration_seconds": 120,
                "audience_temperament": "Joyful, affectionate wedding guests ready to laugh and cheer.",
                "rubric_strictness": "Reward warmth, inclusion of both partners, and clear toast.",
            },
            "medium": {
                "objective_count": 3,
                "prep_seconds_prepared": 45,
                "prep_seconds_improvised": 5,
                "speech_duration_seconds": 120,
                "audience_temperament": "Mixed multi-generational room spanning college friends and traditional grandparents.",
                "rubric_strictness": "Expect clean humor-to-heart pivot and zero awkward inside jokes.",
            },
            "hard": {
                "objective_count": 4,
                "prep_seconds_prepared": 30,
                "prep_seconds_improvised": 0,
                "speech_duration_seconds": 120,
                "audience_temperament": "Large formal reception where two very different families are meeting for the first time.",
                "rubric_strictness": "High bar for tact, storytelling craft, comedic timing, and emotional payoff.",
            },
        },
        "preparation_and_speech_duration": {"prep_seconds": 45, "speech_seconds": 120},
        "audiences": [
            {
                "id": "reception_ballroom",
                "label": "Multi-Generational Wedding Reception",
                "description": "160 wedding guests spanning college roommates, coworkers, parents, and grandparents with champagne flutes in hand.",
                "crowd_size": 160,
                "expectations": "Clean laughs, genuine love for both partners, and a crisp toast.",
                "tags": ["wedding", "celebration", "family"],
            },
            {
                "id": "backyard_intimate",
                "label": "Intimate Backyard String-Light Dinner",
                "description": "45 closest family members and lifelong friends seated at long wooden tables under warm lights.",
                "crowd_size": 45,
                "expectations": "Intimate, deeply personal, unhurried, and heartfelt.",
                "tags": ["wedding", "intimate", "family"],
            },
        ],
        "topics": [
            {
                "id": "best_man_toast",
                "title": "Best Man Reception Toast",
                "prompt_context": "Balance affectionate teasing of your lifelong friend with genuine admiration for their partner.",
                "tags": ["wedding", "celebration", "family"],
            },
            {
                "id": "maid_of_honor_toast",
                "title": "Maid of Honor Tribute",
                "prompt_context": "Share the moment you knew the couple was meant to be and welcome the partner into the family.",
                "tags": ["wedding", "celebration", "intimate", "family"],
            },
            {
                "id": "sibling_toast",
                "title": "Sibling Toast Welcoming a New Family Member",
                "prompt_context": "Tell one vivid childhood story that connects cleanly to who your sibling has become with their partner.",
                "tags": ["wedding", "intimate", "family"],
            },
        ],
        "objectives": [
            "Share one brief, affectionate story that reveals a partner's true character.",
            "Include genuine, specific praise for BOTH partners and how they fit together.",
            "Keep humor warm and clean enough for grandparents while still landing with friends.",
            "Pivot cleanly from a light/funny moment into a sincere emotional tribute.",
            "Close with a clear, well-timed cue to raise glasses for the toast.",
        ],
    },
    {
        "id": "funeral_eulogy",
        "name": "Funeral Eulogies",
        "tagline": "Honor a life with dignity, honest humanity, tender pacing, and comfort for the grieving.",
        "rubric_version": "v2.0.0-eulogy",
        "scoring_weights": _validate_weights(
            "funeral_eulogy",
            {
                "audience_relevance": 0.20,
                "objective_completion": 0.15,
                "structure_and_clarity": 0.15,
                "storytelling_and_rhetoric": 0.20,
                "vocal_delivery": 0.15,
                "emotional_or_comedic_effectiveness": 0.15,
            },
        ),
        "vocal_delivery_expectations": (
            "Gentle, unhurried, steady, and deeply respectful delivery. Naturally quiet voices, tender pauses, "
            "and subtle emotional restraint are STRENGTHS here. Loudness, rushed pacing, or theatrical hype "
            "are strictly inappropriate."
        ),
        "evaluation_criteria": (
            "Reward small, vivid, humanizing details over vague platitudes; honest acknowledgment of grief; "
            "graceful comfort for immediate family; and dignified pacing."
        ),
        "emotional_or_comedic_target": "Reverence, tenderness, authentic remembrance, and gentle comfort.",
        "audience_sentiment_metrics": {
            "engagement": "Quiet, reverent stillness in the room",
            "approval": "Gratitude for honoring the person truthfully",
            "boredom": "Detachment if the tribute feels generic or impersonal",
            "amusement": "Gentle, affectionate smiles at a fond quirk (optional, never forced)",
            "emotional_connection": "Deep comfort and shared remembrance",
        },
        "possible_audience_reactions": [
            "Quiet tears, gentle nods, and comforting hands placed on shoulders.",
            "A soft, loving ripple of smiles when a beloved personal quirk is remembered.",
            "Deep, reverent silence as the final farewell settles over the chapel.",
            "Polite distance if the speech relies on impersonal clichés.",
        ],
        "difficulty_settings": {
            "easy": {
                "objective_count": 2,
                "prep_seconds_prepared": 75,
                "prep_seconds_improvised": 15,
                "speech_duration_seconds": 120,
                "audience_temperament": "Loving family and friends seeking warmth and honest remembrance.",
                "rubric_strictness": "Reward sincerity, specificity, and respectful tone.",
            },
            "medium": {
                "objective_count": 3,
                "prep_seconds_prepared": 60,
                "prep_seconds_improvised": 10,
                "speech_duration_seconds": 120,
                "audience_temperament": "Quiet chapel of grieving loved ones hoping to feel the person's true spirit.",
                "rubric_strictness": "Expect vivid human detail, gentle pacing, and dignity.",
            },
            "hard": {
                "objective_count": 4,
                "prep_seconds_prepared": 45,
                "prep_seconds_improvised": 0,
                "speech_duration_seconds": 150,
                "audience_temperament": "Deeply grieving room after a sudden loss; requires extraordinary grace and honesty.",
                "rubric_strictness": "High bar for emotional truth, restraint, specificity, and comforting craft.",
            },
        },
        "preparation_and_speech_duration": {"prep_seconds": 60, "speech_seconds": 120},
        "audiences": [
            {
                "id": "quiet_chapel",
                "label": "Quiet Memorial Chapel",
                "description": "90 grieving family members, close friends, and neighbors seated in a quiet chapel seeking dignity and warmth.",
                "crowd_size": 90,
                "expectations": "Honest humanity, gentle pacing, specific memories, and comfort.",
                "tags": ["memorial", "family", "solemn"],
            },
            {
                "id": "celebration_of_life",
                "label": "Community Celebration of Life",
                "description": "140 former students, coworkers, and loved ones remembering a beloved teacher and mentor.",
                "crowd_size": 140,
                "expectations": "Warm remembrance of their lasting impact, with room for a tender smile.",
                "tags": ["memorial", "mentor", "community"],
            },
        ],
        "topics": [
            {
                "id": "beloved_grandparent",
                "title": "Remembering a Steadfast Grandparent",
                "prompt_context": "Honor the quiet everyday rituals, kitchen wisdom, and unconditional warmth they gave everyone.",
                "tags": ["memorial", "family", "solemn"],
            },
            {
                "id": "mentor_teacher",
                "title": "Tribute to a Life-Changing Mentor",
                "prompt_context": "Capture the lessons, patience, and specific small gestures that outlive them in others.",
                "tags": ["memorial", "mentor", "community"],
            },
        ],
        "objectives": [
            "Share a specific, humanizing memory or quirk that captures who they truly were.",
            "Acknowledge the shared grief in the room with honesty and grace.",
            "Highlight one lasting value or lesson they passed on to others.",
            "Offer direct, gentle words of comfort to the immediate family.",
            "Use unhurried pacing and close with a dignified, memorable farewell.",
        ],
    },
    {
        "id": "sports_coaching",
        "name": "Sports Coaching",
        "tagline": "Command the locker room, sharpen tactical focus, and ignite disciplined competitive fire.",
        "rubric_version": "v2.0.0-coaching",
        "scoring_weights": _validate_weights(
            "sports_coaching",
            {
                "audience_relevance": 0.20,
                "objective_completion": 0.20,
                "structure_and_clarity": 0.10,
                "storytelling_and_rhetoric": 0.10,
                "vocal_delivery": 0.20,
                "emotional_or_comedic_effectiveness": 0.20,
            },
        ),
        "vocal_delivery_expectations": (
            "Commanding leadership and purposeful dynamic contrast—starting focused and composed, using "
            "strategic pauses, and building intensity intentionally. Controlled, credible authority beats "
            "mindless nonstop screaming."
        ),
        "evaluation_criteria": (
            "Reward team identity/brotherhood, composure under pressure, clear mental/tactical focus (next play, "
            "discipline), and earned emotional build. Penalize reckless hype that ignores execution."
        ),
        "emotional_or_comedic_target": "Fierce focus, team trust, composure, and controlled competitive fire.",
        "audience_sentiment_metrics": {
            "engagement": "Locked-in eyes across the locker room",
            "approval": "Trust in the coach's leadership and game plan",
            "boredom": "Players tuning out during unfocused rambling",
            "amusement": "Brief tension-breaking grit or dry locker-room humor (if used)",
            "emotional_connection": "Unity, pride, and readiness to fight for teammates",
        },
        "possible_audience_reactions": [
            "Dead silence as players lock eyes, followed by an explosive roar breaking the huddle.",
            "Nervous shoulders dropping as players settle into focused, disciplined confidence.",
            "Scattered glances if the speech feels canned or overly theatrical without tactical grounding.",
            "Captains pounding pads and echoing the coach's closing rallying phrase.",
        ],
        "difficulty_settings": {
            "easy": {
                "objective_count": 2,
                "prep_seconds_prepared": 60,
                "prep_seconds_improvised": 10,
                "speech_duration_seconds": 90,
                "audience_temperament": "Motivated team eager for a clear rally before taking the field.",
                "rubric_strictness": "Reward clear leadership, team unity, and strong closing.",
            },
            "medium": {
                "objective_count": 3,
                "prep_seconds_prepared": 45,
                "prep_seconds_improvised": 5,
                "speech_duration_seconds": 90,
                "audience_temperament": "Tense championship locker room battling high-stakes nerves.",
                "rubric_strictness": "Expect dynamic vocal control, tactical discipline, and authentic brotherhood.",
            },
            "hard": {
                "objective_count": 4,
                "prep_seconds_prepared": 20,
                "prep_seconds_improvised": 0,
                "speech_duration_seconds": 90,
                "audience_temperament": "Down by two scores at halftime; rattled, fatigued, and doubting themselves.",
                "rubric_strictness": "Elite coaching standard; must restore belief and discipline without hollow yelling.",
            },
        },
        "preparation_and_speech_duration": {"prep_seconds": 45, "speech_seconds": 90},
        "audiences": [
            {
                "id": "championship_football",
                "label": "Championship Football Locker Room",
                "description": "55 football players in full pads minutes before championship kickoff. Adrenaline is spiking and every eye is locked on you.",
                "crowd_size": 55,
                "expectations": "Channel nerves into disciplined execution, honor teammates, and build a commanding finish.",
                "tags": ["football", "championship", "team"],
            },
            {
                "id": "halftime_underdogs",
                "label": "Halftime Underdog Basketball Squad",
                "description": "14 exhausted players sitting quietly in the locker room, trailing by 12 points at halftime of the tournament.",
                "crowd_size": 14,
                "expectations": "Steady their composure, simplify the adjustment, and reignite belief in each other.",
                "tags": ["basketball", "halftime", "underdog", "team"],
            },
        ],
        "topics": [
            {
                "id": "championship_kickoff",
                "title": "Minutes Before Championship Kickoff",
                "prompt_context": "Deliver the final pre-game rally balancing disciplined execution with fierce team belief.",
                "tags": ["football", "championship", "team"],
            },
            {
                "id": "halftime_comeback",
                "title": "Down 12 at Halftime: Reset and Attack",
                "prompt_context": "Calm a rattled squad, refocus on one possession at a time, and spark a disciplined comeback.",
                "tags": ["basketball", "halftime", "underdog", "team"],
            },
        ],
        "objectives": [
            "Channel pre-game nerves into disciplined execution rather than reckless emotion.",
            "Invoke the trust and bond between teammates.",
            "Reference a specific moment of adversity the team already overcame this season.",
            "Emphasize winning the very next play/possession instead of staring at the scoreboard.",
            "Build vocal momentum purposefully toward a memorable closing rally line.",
        ],
    },
    {
        "id": "debate",
        "name": "Debate",
        "tagline": "Build a razor-sharp case, anticipate counterarguments fairly, and persuade a skeptical room.",
        "rubric_version": "v2.0.0-debate",
        "scoring_weights": _validate_weights(
            "debate",
            {
                "audience_relevance": 0.15,
                "objective_completion": 0.20,
                "structure_and_clarity": 0.25,
                "storytelling_and_rhetoric": 0.20,
                "vocal_delivery": 0.10,
                "emotional_or_comedic_effectiveness": 0.10,
            },
        ),
        "vocal_delivery_expectations": (
            "Composed, articulate, incisive pacing with deliberate pauses before key claims and rebuttals. "
            "Calm analytical authority and clear signposting beat shouting, condescension, or frantic speed."
        ),
        "evaluation_criteria": (
            "Reward a clear thesis, logical structure, concrete evidence or real-world examples, fair engagement "
            "with the strongest opposing argument (steelmanning), and a persuasive closing synthesis. Penalize "
            "strawmanning, ad hominem attacks, or unsupported assertions."
        ),
        "emotional_or_comedic_target": "Intellectual credibility, persuasive clarity, composure, and earned conviction.",
        "audience_sentiment_metrics": {
            "engagement": "Alert, analytical attention to the argument's logic",
            "approval": "Persuasiveness and credibility of the speaker's position",
            "boredom": "Tuning out during circular reasoning or muddled structure",
            "amusement": "Sharp, respectful wit or dry rhetorical turns (optional)",
            "emotional_connection": "Moral or human resonance behind the policy/principle",
        },
        "possible_audience_reactions": [
            "Undecided listeners nodding thoughtfully as a strong counterargument is cleanly dismantled.",
            "Murmurs of appreciation for a sharp, well-timed rhetorical contrast.",
            "Skeptical frowns if the speaker dodges the opponent's strongest point or relies on slogans.",
            "Crisp, respectful applause as the closing summary ties evidence back to core principles.",
        ],
        "difficulty_settings": {
            "easy": {
                "objective_count": 2,
                "prep_seconds_prepared": 75,
                "prep_seconds_improvised": 15,
                "speech_duration_seconds": 120,
                "audience_temperament": "Open-minded civic forum willing to be persuaded by clear logic.",
                "rubric_strictness": "Reward clear stance, structured reasons, and respectful rebuttal.",
            },
            "medium": {
                "objective_count": 3,
                "prep_seconds_prepared": 60,
                "prep_seconds_improvised": 10,
                "speech_duration_seconds": 120,
                "audience_temperament": "Split debate hall with undecided voters scrutinizing evidence and trade-offs.",
                "rubric_strictness": "Expect clean signposting, real counterargument engagement, and concrete support.",
            },
            "hard": {
                "objective_count": 4,
                "prep_seconds_prepared": 30,
                "prep_seconds_improvised": 0,
                "speech_duration_seconds": 150,
                "audience_temperament": "Tough parliamentary chamber inclined to disagree unless every premise holds up.",
                "rubric_strictness": "Elite debate standard; logical gaps, strawmen, or vague rhetoric heavily penalized.",
            },
        },
        "preparation_and_speech_duration": {"prep_seconds": 60, "speech_seconds": 120},
        "audiences": [
            {
                "id": "oxford_chamber",
                "label": "Parliamentary Debate Chamber",
                "description": "320 students, scholars, and undecided floor voters seated in tiered wooden benches ready to vote on the motion.",
                "crowd_size": 320,
                "expectations": "Crisp thesis, fair steelmanning of the opposition, rhetorical poise, and zero cheap shots.",
                "tags": ["policy", "ethics", "academic", "general"],
            },
            {
                "id": "town_hall_voters",
                "label": "Undecided Town Hall Voters",
                "description": "180 local residents across the political spectrum weighing practical trade-offs for their community.",
                "crowd_size": 180,
                "expectations": "Plain-spoken logic, real-world consequences, empathy for dissenters, and zero jargon.",
                "tags": ["policy", "civic", "general"],
            },
            {
                "id": "championship_panel",
                "label": "Championship Debate Adjudicators",
                "description": "7 veteran debate judges taking rapid notes on clash, weighing mechanisms, and logical rigor.",
                "crowd_size": 7,
                "expectations": "Explicit structure, direct clash with opposing premises, and clear weighing of impacts.",
                "tags": ["academic", "ethics", "policy"],
            },
        ],
        "topics": [
            {
                "id": "four_day_workweek",
                "title": "Motion: A 4-Day Workweek Should Become the Standard",
                "prompt_context": "Argue for or against adopting a 4-day workweek while addressing productivity, wages, and essential services.",
                "tags": ["policy", "civic", "general"],
            },
            {
                "id": "algorithmic_feeds_minors",
                "title": "Motion: Algorithmic Social Media Feeds Should Be Banned for Minors",
                "prompt_context": "Weigh youth mental health and attention against free expression, parental autonomy, and enforcement realities.",
                "tags": ["policy", "ethics", "civic", "general"],
            },
            {
                "id": "space_vs_oceans",
                "title": "Motion: Humanity Should Prioritize Deep-Ocean Research Over Mars Colonization",
                "prompt_context": "Make a principled and pragmatic case comparing planetary survival, climate science, and exploration.",
                "tags": ["academic", "ethics", "general"],
            },
            {
                "id": "mandatory_civic_service",
                "title": "Motion: Every Young Adult Should Complete One Year of Civic Service",
                "prompt_context": "Debate social cohesion and shared responsibility versus individual liberty and economic cost.",
                "tags": ["policy", "civic", "ethics"],
            },
        ],
        "objectives": [
            "State your exact position on the motion cleanly within the first 20 seconds.",
            "Present at least two distinct, clearly signposted supporting arguments with concrete examples.",
            "Steelman the strongest counterargument from the opposing side before rebutting it fairly.",
            "Weigh the real-world trade-offs honestly instead of pretending there are no downsides.",
            "Close with a sharp, memorable summary explaining why your side carries the greater weight.",
        ],
    },
]

CATEGORIES_BY_ID: Dict[str, Dict[str, Any]] = {c["id"]: c for c in CATEGORIES}


def get_all_categories() -> List[Dict[str, Any]]:
    return CATEGORIES


def get_category(category_id: str) -> Optional[Dict[str, Any]]:
    return CATEGORIES_BY_ID.get(category_id)
