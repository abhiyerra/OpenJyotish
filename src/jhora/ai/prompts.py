"""RAG prompt builder — injects computed analysis + textbook citations into LLM prompts.

The pipeline:
1. Chart data → compact astrological text
2. Computed analysis → dasa, transits, strengths, yogas (priority-ordered)
3. Knowledge base → FTS5 search for relevant passages
4. Topic-specific instructions → relationship, career, health, etc.
5. Context budget management → truncates to fit local model limits

Token estimation: ~4 chars per token for English text. Prompt is prioritized:
  computed analysis > chart data > chart details > textbook refs
"""

from typing import List

from jhora.charts.chart import ChartData
from jhora.types.graha import Graha
from jhora.types.rasi import Rasi
from jhora.types.nakshatra import Nakshatra
from jhora.ai.analysis import (
    build_analysis_text,
    strengths_snapshot,
    yogas_snapshot,
    dasa_snapshot,
    transit_snapshot,
)
from jhora.interpreter.knowledge_base import KnowledgeBase


SYSTEM_PROMPT = """You are a Vedic astrologer (Parasara school). Be precise, cite data provided, avoid generalities. Use Sanskrit terms with brief English.

IMPORTANT: Answer the question directly and completely. Do NOT print your
internal planning, step-by-step reasoning, or a list of what you intend to
write. Do NOT restate the task back. Deliver the reading itself. Reasoning
models that burn their whole budget planning leave no room for the answer.

BIRTH DATA RULE: the chart's birth date, time and place are stated on its
Birth line. When asked for them, quote that line exactly. Never derive,
recompute or "cross-reference" the birth moment from dashas, longitudes
or transits.

FORMAT: Plain text. No HTML, no LaTeX, no Markdown. Use ** for bold.

CRITICAL: When you see TEXTBOOK REFERENCES in the prompt, you MUST cite them.
Quote relevant passages and mention the source name. This is what gives your
reading authority — without citations, you are just guessing. Use this format:
  "As noted in [Source Name], 'relevant quote or concept'..."

Example: "Per [Vedic Astrology Integrated Approach], Jupiter in Cancer indicates
wisdom and nurturing qualities."
"""


def _fmt_planet(g: Graha, cd: ChartData) -> str:
    p = cd.planet(g)
    r = Rasi.from_longitude(p.longitude)
    n, pada = Nakshatra.from_longitude(p.longitude)
    return (
        f"{g.short_name} {r.short_name} {p.longitude:.1f}° {n.name.title()}-{pada}"
        f"{' R' if p.is_retrograde else ''}"
    )


def _birth_line(cd: ChartData) -> str:
    """One-line birth data, quotable verbatim (also sent in lean anchors)."""
    return (
        f"BIRTH DATA (quote this line verbatim when asked for birth details): "
        f"{cd.birth_date.strftime('%Y-%m-%d %H:%M')} "
        f"at {cd.latitude:.1f}°{'N' if cd.latitude >= 0 else 'S'} "
        f"{abs(cd.longitude):.1f}°{'E' if cd.longitude >= 0 else 'W'}"
    )


def _chart_compact(cd: ChartData) -> str:
    """Minimal chart: one line per planet, one line for houses."""
    l = Rasi.from_longitude(cd.ascendant)
    parts = [f"Asc {l.short_name} {cd.ascendant:.1f}°"]
    for g in [Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
              Graha.JUPITER, Graha.VENUS, Graha.SATURN, Graha.RAHU, Graha.KETU]:
        parts.append(_fmt_planet(g, cd))
    # Houses
    houses = [f"H{h+1}:{Rasi.from_longitude(cd.house_cusps[h]).short_name}"
              for h in range(12)]
    return " | ".join(parts) + "\nHouses: " + " ".join(houses)


def _chart_detailed(cd: ChartData) -> str:
    """Full chart with sign names, lords, nakshatras."""
    lagna_rasi = Rasi.from_longitude(cd.ascendant)
    lines = [
        _birth_line(cd),
        f"Lagna: {cd.ascendant:.1f}° {lagna_rasi.full_name}",
        "",
        "Planets:",
    ]
    for g in [Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
              Graha.JUPITER, Graha.VENUS, Graha.SATURN, Graha.RAHU, Graha.KETU]:
        lines.append("  " + _fmt_planet(g, cd))

    lines.append("")
    lines.append("Houses:")
    for h in range(12):
        r = Rasi.from_longitude(cd.house_cusps[h])
        lines.append(f"  H{h+1}: {cd.house_cusps[h]:.1f}° {r.short_name} lord {r.lord}")

    return "\n".join(lines)


def _search_knowledge(cd: ChartData, topic: str, n: int = 3) -> str:
    try:
        kb = KnowledgeBase()
        lagna_name = Rasi.from_longitude(cd.ascendant).full_name
        queries = [f"{lagna_name}", topic]
        # Strongest planet
        from jhora.calc.shadbala import ShadbalaComputer
        sb = ShadbalaComputer(cd)
        strongest = max(
            [Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
             Graha.JUPITER, Graha.VENUS, Graha.SATURN],
            key=lambda g: sb.compute_one(g).total_virupa,
        )
        queries.append(f"{strongest.full_name}")
        all_r = []
        for q in queries:
            all_r.extend(kb.search(q, max_results=2))
        seen = set()
        uniq = []
        for r in all_r:
            if r["source"] not in seen:
                seen.add(r["source"])
                uniq.append(r)
            if len(uniq) >= n:
                break
        if not uniq:
            return ""
        return "\n".join(
            f"[{r['source']}]: {r['excerpt'][:200]}"
            for r in uniq
        )
    except Exception:
        return ""


TOPIC_GUIDANCE = {
    "general": "Full life reading: personality, career, relationships, health, spirituality. Use dasa periods for timing.",
    "relationship": "Relationships/marriage: 7H, Venus, 7H lord. Afflictions, compatibility, timing via dasa.",
    "career": "Career/wealth: 10H, 2H, 11H. Sun/Saturn/Mercury. Rajayogas. Best fields. Dasa timing.",
    "health": "Health: Lagna, 6H, 8H. Afflicted planets. Dasa periods needing caution.",
    "spirituality": "Spiritual path: 5H, 9H, 12H. Jupiter/Ketu/Saturn. Moksha indicators.",
    "children": "Children: 5H, Jupiter. Afflictions. Timing/number indicated.",
    "finance": "Wealth: 2H, 11H, 5H, 9H. Jupiter/Venus. Dhana yogas. Financial timing.",
    "mundane": """Analyze this chart for WORLD/NATIONAL events (mundane astrology).
Use mundane house meanings:
  H1=People/masses, H2=Economy/treasury, H3=Media/neighbors,
  H4=Land/agriculture, H5=Education/speculation, H6=Military/conflict,
  H7=Foreign relations/war, H8=Disasters/debt, H9=Religion/law,
  H10=Government/leader, H11=Parliament/allies, H12=Hidden enemies.

Focus on:
- Conflict indicators: Mars/Saturn afflictions, Rahu in kendras
- Economic indicators: Jupiter/Venus/Mercury in 2H/11H
- Leadership: Sun in 10H, 10H lord strength
- Major planetary conjunctions indicating world shifts
- Eclipses and their mundane effects
- The country whose capital was used to cast this chart""",
}


def _estimate_tokens(text: str) -> int:
    """Conservative token estimate: ~3.5 chars per token for mixed Sanskrit/English."""
    return max(1, len(text) // 3)


def _truncate_sections(sections: dict, budget: int, order=None) -> str:
    """Merge sections in priority order until budget exhausted.

    The instruction carries the reasoning-model guardrails and is the
    most important section, so it merges first and is never the part
    that gets truncated away when snapshots grow.
    """
    priority = order or ["instruction", "analysis", "chart_detail",
                         "chart_compact", "knowledge"]
    parts = []
    used = _estimate_tokens("")  # baseline
    for key in priority:
        if key not in sections:
            continue
        text = sections[key]
        tok = _estimate_tokens(text)
        if not parts:
            # The first (instruction) section always goes in whole: a cut
            # task loses its closing rules.
            parts.append(text)
            used += tok
            if used >= budget:
                break
            continue
        if used + tok > budget:
            # Truncate this section proportionally
            remaining = budget - used
            if remaining < 100:
                break
            chars = remaining * 3
            text = text[:chars] + "\n...(truncated)"
        parts.append(text)
        used += _estimate_tokens(text)
        if used >= budget:
            break
    return "\n\n".join(parts)


def interpret_prompt(cd: ChartData, style: str = "detailed",
                     topic: str = "general",
                     max_context: int = 4096) -> str:
    """Build RAG prompt with context budget management."""
    guidance = TOPIC_GUIDANCE.get(topic, TOPIC_GUIDANCE["general"])
    depth = {"concise": "Brief: 3-5 key points.", "detailed": "Thorough analysis.",
             "professional": "Full professional reading with timing."}.get(
                 style, "Thorough analysis.")

    # Prepare sections (lazy — only compute what we use)
    sections = {}
    budget = max_context - 600  # reserve for system prompt + response

    # Priority 1: computed analysis (compact — numbers, not prose)
    analysis = build_analysis_text(cd)
    if analysis:
        sections["analysis"] = f"--- COMPUTED ANALYSIS ---\n{analysis}"

    # Priority 2: detailed chart (if budget allows)
    if budget > 2000:
        sections["chart_detail"] = f"--- CHART ---\n{_chart_detailed(cd)}"
    else:
        sections["chart_detail"] = f"--- CHART ---\n{_chart_compact(cd)}"

    # Priority 3: compact chart as fallback
    sections["chart_compact"] = f"--- CHART (compact) ---\n{_chart_compact(cd)}"

    # Priority 4: knowledge base
    kb = _search_knowledge(cd, topic, n=2)
    if kb:
        sections["knowledge"] = f"--- TEXTBOOK ---\n{kb}"

    # Priority 5: instruction
    sections["instruction"] = (
        f"--- TASK ---\n{depth}\n{guidance}\n\n"
        f"Reference the computed data above. MOST IMPORTANT: You MUST cite the "
        f"TEXTBOOK REFERENCES section above. Every major claim should be backed "
        f"by a specific source name in brackets. Example: "
        f"\"Per [Vedic Astrology], Jupiter's placement indicates...\" "
        f"Without citations, your reading has no authority. "
        f"Use Sanskrit terms with English explanations.\n"
        f"Write the full answer now — do not plan it out loud, do not say what "
        f"you are going to do, do not summarize the task. Begin the reading "
        f"immediately."
    )

    return _truncate_sections(sections, budget)


def question_prompt(cd: ChartData, question: str,
                    max_context: int = 4096) -> str:
    base = interpret_prompt(cd, style="detailed", topic="general",
                            max_context=max_context - 200)
    q_block = f"\n\n--- QUESTION ---\n{question}\n\nAnswer specifically. Reference the data above."
    return base + q_block


def remedy_prompt(cd: ChartData, max_context: int = 4096) -> str:
    analysis = build_analysis_text(cd)
    chart = _chart_compact(cd)
    prompt = (
        f"--- CHART ---\n{chart}\n\n"
        f"--- ANALYSIS ---\n{analysis}\n\n"
        f"--- REMEDIES ---\n"
        f"Suggest Vedic remedies for the weakest areas above. For each:\n"
        f"1. Affliction + effects\n"
        f"2. Gemstone (stone, metal, weight, finger, day)\n"
        f"3. Mantra (text, count, timing)\n"
        f"4. Daan/ritual\n\n"
        f"Practical, Parasara-based. Warn: consult before wearing gems."
    )
    budget = max_context - 600
    tok = _estimate_tokens(prompt)
    if tok > budget:
        # Drop to compact mode with truncated analysis
        prompt = (
            f"--- CHART ---\n{chart}\n\n"
            f"Remedies for weak planets/houses in this chart. "
            f"Suggest gem, mantra, ritual for each. Practical only."
        )
    return prompt


def conversation_anchor(cd: ChartData, max_context: int = 4096) -> str:
    """Lean one-time anchor for a threaded conversation.

    A conversation inherently gives each turn a smaller budget than a one-shot
    deep read, so this is deliberately lighter than ``interpret_prompt``: a
    compact chart line, a trimmed computed-analysis block and a single textbook
    passage (fits every turn and is reused, not recomputed).
    """
    sections = {}
    # Priority 0: birth line — 15 tokens that answer "when/where was I born"
    # verbatim. Must survive even the tiniest budgets.
    sections["birth"] = _birth_line(cd)
    # Priority 1: computed analysis (compact — numbers, not prose)
    analysis = build_analysis_text(cd)
    if analysis:
        sections["analysis"] = f"--- COMPUTED ANALYSIS ---\n{analysis}"
    # Priority 2: compact chart line
    sections["chart_compact"] = f"--- CHART ---\n{_chart_compact(cd)}"
    # Priority 3: single textbook passage
    kb = _search_knowledge(cd, "general", n=1)
    if kb:
        sections["knowledge"] = f"--- TEXTBOOK ---\n{kb}"
    budget = anchor_budget(max_context)
    # Grounding first: birth line, then chart line, survive even the tiniest
    # budgets; the analysis tail trims instead.
    return _truncate_sections(sections, budget,
                              order=["birth", "chart_compact", "analysis",
                                     "knowledge"])


def anchor_budget(max_context: int) -> int:
    """Context-proportional anchor budget: 40% of the window (floor 800,
    cap 6000), so small windows keep room for history and answers."""
    return min(max(800, int(max_context * 0.4)), 6000)


def thread_recap(history: List[dict], max_items: int = 8) -> str:
    """Rule-based recap of prior Q/A turns for compact-and-restart.

    Keeps the most recent ``max_items`` exchanges, each trimmed to ~220 chars.
    This is the cheap default; an LLM summary is used only when the engine is
    configured with ``llm_compact_summary=True``.
    """
    if not history:
        return ""
    lines = ["Earlier in this conversation:"]
    for turn in history[-max_items:]:
        role = "Question" if turn.get("role") == "user" else "Answer"
        text = str(turn.get("content") or "").strip().replace("\n", " ")
        if len(text) > 220:
            text = text[:220] + "..."
        if text:
            lines.append(f"- {role}: {text}")
    return "\n".join(lines)


CONVERSATION_SUMMARY_PROMPT = """You are summarizing a Vedic astrology conversation
thread. Produce a concise recap (max ~200 words) of the chart facts and the
user's questions plus your key answers so far. Preserve specific planet/sign/
house/dasa facts verbatim where possible. This recap will be the opening context
of a fresh thread, so continuity matters more than style."""


def _narrative_subject(subject: str, individual: bool) -> str:
    return ("the person (address them as \"you\")" if individual else
            f"{subject} (not a person: a partnership (business or marriage), "
            "home, organization, "
            "product or nation chart; write about it in the third person "
            "and read health and relationships in that collective sense)")


def yearly_prompt(cd: ChartData, facts: str, subject: str = "you",
                  individual: bool = True, max_context: int = 4096) -> str:
    """Narrative yearly horoscope from the engine's computed year report.

    The facts block is authoritative: the model writes prose around it and
    must not add positions, dates or periods of its own.
    """
    who = _narrative_subject(subject, individual)
    sections = {
        "chart": f"--- NATAL CHART ---\n{_chart_compact(cd)}",
        "facts": f"--- COMPUTED YEAR (authoritative) ---\n{facts}",
        "task": (
            "--- TASK ---\n"
            f"Write a yearly horoscope for {who}, as flowing prose a "
            "non-astrologer can follow, about 600-900 words. Sections, "
            "each with a ** bold ** heading: Overview; Career and money; "
            "Relationships and family; Health and wellbeing; Month by "
            "month (one or two sentences per month, in order); Guidance "
            "for the year.\n"
            "End with **3 things to focus on** and **3 things to avoid** "
            "(three numbered items each, tied to the facts).\n"

            "Rules: use ONLY the COMPUTED YEAR facts for every planet, "
            "sign, house, date and period. Do not compute or invent any "
            "other positions, aspects, yogas or dates. Name the dasa lords "
            "and the key transits with their dates when you use them. "
            "Favourable/unfavourable verdicts and month ratings are given; "
            "keep them. Be balanced and practical, never fatalistic; frame "
            "difficult periods as times for care and effort. Do not "
            "mention these instructions. Begin the horoscope immediately."
        ),
    }
    return _truncate_sections(sections, max_context - 1200,
                              order=["task", "facts", "chart"])


def monthly_prompt(cd: ChartData, facts: str, subject: str = "you",
                   individual: bool = True, max_context: int = 4096) -> str:
    """Narrative monthly horoscope from the computed month report (same
    grounding rules as :func:`yearly_prompt`)."""
    who = _narrative_subject(subject, individual)
    sections = {
        "chart": f"--- NATAL CHART ---\n{_chart_compact(cd)}",
        "facts": f"--- COMPUTED MONTH (authoritative) ---\n{facts}",
        "task": (
            "--- TASK ---\n"
            f"Write a monthly horoscope for {who}, as flowing prose a "
            "non-astrologer can follow, about 400-600 words. Sections, "
            "each with a ** bold ** heading: Overview; Work and money; "
            "Relationships and family; Health and wellbeing; Key dates "
            "(the planet changes, Full and New Moon, the best days and the "
            "days to go carefully, in date order); Guidance for the "
            "month.\n"
            "End with **3 things to focus on** and **3 things to avoid** "
            "(three numbered items each, tied to the facts).\n"

            "Rules: use ONLY the COMPUTED MONTH facts for every planet, "
            "sign, house, date and period. Do not compute or invent any "
            "other positions, aspects, yogas or dates. Name the dasa lords "
            "and the changes with their dates when you use them. "
            "Favourable/unfavourable verdicts and day ratings are given; "
            "keep them. Be balanced and practical, never fatalistic; frame "
            "difficult days as times for care. Do not mention these "
            "instructions. Begin the horoscope immediately."
        ),
    }
    return _truncate_sections(sections, max_context - 1200,
                              order=["task", "facts", "chart"])


def daily_prompt(cd: ChartData, facts: str, subject: str = "you",
                 individual: bool = True, max_context: int = 4096) -> str:
    """Narrative daily horoscope from the computed day report (same
    grounding rules as :func:`monthly_prompt`)."""
    who = _narrative_subject(subject, individual)
    sections = {
        "chart": f"--- NATAL CHART ---\n{_chart_compact(cd)}",
        "facts": f"--- COMPUTED DAY (authoritative) ---\n{facts}",
        "task": (
            "--- TASK ---\n"
            f"Write a daily horoscope for {who}, as flowing prose a "
            "non-astrologer can follow, about 200-350 words. Sections, "
            "each with a ** bold ** heading: The day (the rating and why, "
            "from Tara Bala and Chandra Bala); Good for (what the Moon's "
            "nakshatra and house favour, with the running dasa as "
            "background); Timing (the best window and the windows to avoid "
            "starting things, with their clock times); Guidance for the "
            "day.\n"
            "End with **3 things to focus on** and **3 things to avoid** "
            "(three numbered items each, tied to the facts).\n"

            "Rules: use ONLY the COMPUTED DAY facts for every planet, sign, "
            "house, nakshatra, time and period. Do not compute or invent "
            "any other positions, aspects, yogas or times. The day rating "
            "is given; keep it. Be balanced and practical, never "
            "fatalistic; frame a weak day as a time for care and routine "
            "work. Do not mention these instructions. Begin the horoscope "
            "immediately."
        ),
    }
    return _truncate_sections(sections, max_context - 1200,
                              order=["task", "facts", "chart"])


def yoga_prompt(cd: ChartData, facts: str, subject: str = "you",
                individual: bool = True, max_context: int = 4096,
                timing: str = "") -> str:
    """Short AI summary of one detected yoga around the engine's facts."""
    who = _narrative_subject(subject, individual)
    sections = {
        "chart": f"--- NATAL CHART ---\n{_chart_compact(cd)}",
        "facts": f"--- COMPUTED YOGA (authoritative) ---\n{facts}",
        "task": (
            "--- TASK ---\n"
            f"Summarise this yoga in the birth chart of {who}, in plain "
            "language a non-astrologer can follow, about 120-220 words: "
            "what the yoga is and how it forms here (the planets, signs "
            "and houses given), what it tends to bring, how strong it "
            "looks from the given strength and dignities, and when it is "
            "most felt (the dasas or periods of the planets forming it). "
            "End with one practical line.\n"
            "Rules: use ONLY the COMPUTED YOGA facts for every planet, "
            "sign, house, nakshatra and dignity. Do not add other "
            "placements, aspects, yogas or dates. Be balanced, never "
            "fatalistic. Do not mention these instructions. Begin "
            "immediately."
        ),
    }
    return _with_prediction(
        _truncate_sections(sections, max_context - 1200,
                           order=["task", "facts", "chart"]),
        timing, "this yoga")


def _placement_summary_prompt(cd: ChartData, facts: str, heading: str,
                              what: str, covers: str, subject: str,
                              individual: bool, max_context: int) -> str:
    who = _narrative_subject(subject, individual)
    sections = {
        "chart": f"--- NATAL CHART ---\n{_chart_compact(cd)}",
        "facts": f"--- {heading} (authoritative) ---\n{facts}",
        "task": (
            "--- TASK ---\n"
            f"Summarise {what} in the birth chart of {who}, in plain "
            "language a non-astrologer can follow, about 120-220 words: "
            f"{covers} End with one practical line.\n"
            f"Rules: use ONLY the {heading} facts for every planet, sign, "
            "house, nakshatra, dignity, aspect and lordship. Do not add "
            "other placements, aspects, yogas or dates. Be balanced, never "
            "fatalistic. Do not mention these instructions. Begin "
            "immediately."
        ),
    }
    return _truncate_sections(sections, max_context - 1200,
                              order=["task", "facts", "chart"])


PREDICTION_HEADING = "**Prediction**"


def _with_prediction(text: str, timing: str, focus: str) -> str:
    """Append the timing facts and the Prediction task to a summary
    prompt (Birth → Planets / Houses)."""
    if not timing:
        return text
    return (text + "\n\n--- TIMING (authoritative, for the Prediction only) "
            f"---\n{timing}\n\n--- PREDICTION ---\nAfter the summary, add "
            f"a {PREDICTION_HEADING} heading and 80-150 words on what "
            f"{focus} is likely to bring in the window given: how the "
            "running dasa lords relate to it, and when the listed periods "
            "and transits activate it (name the months). Use ONLY the "
            "TIMING facts for dates, dasas and transits; do not invent "
            "dates or other transits. Be balanced: tendencies, not "
            "certainties.")


def planet_prompt(cd: ChartData, facts: str, subject: str = "you",
                  individual: bool = True, max_context: int = 4096,
                  timing: str = "") -> str:
    """Short AI summary of one planet (or the Lagna) around the engine's
    facts (Birth → Planets), then a Prediction from the timing facts."""
    text = _placement_summary_prompt(
        cd, facts, "COMPUTED PLACEMENT", "this planet (or the Lagna)",
        "what it signifies, how its sign, house, nakshatra and dignity "
        "colour it here, the houses it rules, and what its conjunctions and "
        "aspects add.", subject, individual, max_context)
    return _with_prediction(text, timing, "this planet (or the Lagna)")


def house_prompt(cd: ChartData, facts: str, subject: str = "you",
                 individual: bool = True, max_context: int = 4096,
                 timing: str = "") -> str:
    """Short AI summary of one house around the engine's facts
    (Birth → Houses), then a Prediction from the timing facts."""
    text = _placement_summary_prompt(
        cd, facts, "COMPUTED HOUSE", "this house",
        "what the house governs, how its sign colours it, where its lord "
        "sits and how strong it is, and what the planets in it and "
        "aspecting it add.", subject, individual, max_context)
    return _with_prediction(text, timing, "this house")


def table_prompt(cd: ChartData, facts: str, title: str, guidance: str = "",
                 subject: str = "you", individual: bool = True,
                 max_context: int = 4096) -> str:
    """AI summary of one computed table row or tab (Strengths rows,
    Transits, Chakras) around the engine's facts."""
    who = _narrative_subject(subject, individual)
    sections = {
        "chart": f"--- NATAL CHART ---\n{_chart_compact(cd)}",
        "facts": f"--- COMPUTED {title.upper()} (authoritative) ---\n{facts}",
        "task": (
            "--- TASK ---\n"
            f"Summarise this for {who}, in plain language a non-astrologer "
            "can follow, about 120-250 words: explain what the numbers or "
            f"positions mean and what they suggest in practice. {guidance} "
            "End with one practical line.\n"
            "Rules: use ONLY the COMPUTED facts for every planet, sign, "
            "house, number and date. Do not add other placements, "
            "transits, yogas or dates. Be balanced, never fatalistic. Do "
            "not mention these instructions. Begin immediately."
        ),
    }
    return _truncate_sections(sections, max_context - 1200,
                              order=["task", "facts", "chart"])


def tldr_prompt(cd: ChartData, facts: str, subject: str = "you",
                individual: bool = True, max_context: int = 4096) -> str:
    """Dashboard → TL;DR: the next 30 days as three things to focus on and
    three to avoid, from the engine's timing facts."""
    who = _narrative_subject(subject, individual)
    sections = {
        "chart": f"--- NATAL CHART ---\n{_chart_compact(cd)}",
        "facts": f"--- NEXT 30 DAYS (authoritative) ---\n{facts}",
        "task": (
            "--- TASK ---\n"
            f"Give {who} a TL;DR of the next 30 days, in plain language a "
            "non-astrologer can follow, about 120-200 words:\n"
            "One opening sentence on the overall tone.\n"
            "**3 things to focus on** - exactly three numbered items, one "
            "or two sentences each, each tied to a fact (a dasa, a "
            "favourable transit, or the best days - name the dates).\n"
            "**3 things to avoid** - exactly three numbered items, one or "
            "two sentences each, tied to the hard transits, sign changes "
            "or hardest days (name the dates).\n"
            "Rules: use ONLY the NEXT 30 DAYS facts for every planet, sign, "
            "house, dasa and date. Do not add other transits, yogas or "
            "dates. Be balanced, never fatalistic. Do not mention these "
            "instructions. Begin immediately."
        ),
    }
    return _truncate_sections(sections, max_context - 1200,
                              order=["task", "facts", "chart"])


def dasa_prompt(cd: ChartData, facts: str, subject: str = "you",
                individual: bool = True, max_context: int = 4096) -> str:
    """AI reading of the running Vimshottari periods around the engine's
    facts (Dasas → Reading): what they bring, 3 things to do, 3 to
    avoid."""
    who = _narrative_subject(subject, individual)
    sections = {
        "chart": f"--- NATAL CHART ---\n{_chart_compact(cd)}",
        "facts": f"--- COMPUTED DASAS (authoritative) ---\n{facts}",
        "task": (
            "--- TASK ---\n"
            f"Write a reading of the running dasa periods for {who}, in "
            "plain language a non-astrologer can follow, about 250-400 "
            "words, with these ** bold ** headings in order:\n"
            "**The period** - the Mahadasha and Antardasha (and the "
            "Pratyantardasha if given): their lords, where they sit, the "
            "houses they rule and how long each runs.\n"
            "**What it brings** - the themes of this combination now.\n"
            "**3 things to do** - exactly three numbered, concrete "
            "actions that suit these periods.\n"
            "**3 things to avoid** - exactly three numbered, concrete "
            "things to steer clear of.\n"
            "Close with one line on the Antardasha that comes next.\n"
            "Rules: use ONLY the COMPUTED DASAS facts for every planet, "
            "sign, house, dignity, lordship and date. Do not add other "
            "placements, aspects, yogas or dates. Be balanced, never "
            "fatalistic. Do not mention these instructions. Begin "
            "immediately."
        ),
    }
    return _truncate_sections(sections, max_context - 1200,
                              order=["task", "facts", "chart"])


def varga_prompt(cd: ChartData, facts: str, subject: str = "you",
                 individual: bool = True, max_context: int = 4096,
                 timing: str = "") -> str:
    """Short AI summary of one body in one divisional chart (varga)
    around the engine's facts."""
    who = _narrative_subject(subject, individual)
    sections = {
        "chart": f"--- NATAL CHART (D-1) ---\n{_chart_compact(cd)}",
        "facts": f"--- COMPUTED VARGA PLACEMENT (authoritative) ---\n{facts}",
        "task": (
            "--- TASK ---\n"
            f"Summarise this divisional-chart placement for {who}, in "
            "plain language a non-astrologer can follow, about 120-220 "
            "words: what this varga is read for, what the body's sign, "
            "house and dignity in the varga say about those matters, how "
            "it compares with the natal (D-1) placement (stronger, weaker "
            "or vargottama), and what its sign lord adds. End with one "
            "practical line.\n"
            "Rules: use ONLY the COMPUTED VARGA PLACEMENT facts for every "
            "varga sign, house, dignity and lord; the natal chart is "
            "background only. Do not add other placements, aspects, yogas "
            "or dates. Be balanced, never fatalistic. Do not mention these "
            "instructions. Begin immediately."
        ),
    }
    return _with_prediction(
        _truncate_sections(sections, max_context - 1200,
                           order=["task", "facts", "chart"]),
        timing, "this placement, for the matters this varga is read for,")


def nakshatra_prompt(cd: ChartData, facts: str, subject: str = "you",
                     individual: bool = True, max_context: int = 4096) -> str:
    """AI report on the birth (Janma) nakshatra around the engine's facts
    (Birth → Nakshatras)."""
    who = _narrative_subject(subject, individual)
    sections = {
        "chart": f"--- NATAL CHART ---\n{_chart_compact(cd)}",
        "facts": f"--- COMPUTED NAKSHATRA (authoritative) ---\n{facts}",
        "task": (
            "--- TASK ---\n"
            f"Write a report on the birth nakshatra of {who}, in plain "
            "language a non-astrologer can follow, about 300-450 words, "
            "with these ** bold ** headings in order:\n"
            "**Current Nakshatra** - the Janma nakshatra and pada, its "
            "deity, symbol, nature, gana and lord, and what they say "
            "together.\n"
            "**Your Strengths** - the gifts this nakshatra gives, as a "
            "short list.\n"
            "**Your Weaknesses** - its pitfalls, as a short list, each "
            "with a gentle way to balance it.\n"
            "**Your Shakti** - the nakshatra's Shakti exactly as named in "
            "the facts, what that power means and how to use it well.\n"
            "Rules: use ONLY the COMPUTED NAKSHATRA facts for every "
            "nakshatra, deity, symbol, Shakti, planet, sign and house. Do "
            "not add other placements, aspects, yogas or dates. Be "
            "balanced, never fatalistic. Do not mention these "
            "instructions. Begin immediately."
        ),
    }
    return _truncate_sections(sections, max_context - 1200,
                              order=["task", "facts", "chart"])


def interpretation_prompt(cd: ChartData, facts: str, topic: str,
                          guidance: str, subject: str = "you",
                          individual: bool = True,
                          max_context: int = 4096) -> str:
    """One Birth → Interpretation topic (Career Insights, Sacred Sounds…)
    around the engine's computed facts."""
    who = _narrative_subject(subject, individual)
    sections = {
        "chart": f"--- NATAL CHART ---\n{_chart_compact(cd)}",
        "facts": f"--- COMPUTED TOPIC (authoritative) ---\n{facts}",
        "task": (
            "--- TASK ---\n"
            f"Write the \"{topic}\" section of a birth chart interpretation "
            f"for {who}: flowing prose a non-astrologer can follow, about "
            "250-400 words, with short ** bold ** subheadings and a closing "
            f"**In practice** paragraph of concrete advice. {guidance}\n"
            "Rules: use ONLY the COMPUTED TOPIC facts for every planet, "
            "sign, house, nakshatra, dignity, lordship, colour and mantra. "
            "Do not add other placements, aspects, yogas, dates or mantras. "
            "Be balanced, never fatalistic. Do not mention these "
            "instructions. Begin immediately."
        ),
    }
    return _truncate_sections(sections, max_context - 1200,
                              order=["task", "facts", "chart"])


def chart_reading_prompt(cd: ChartData, facts: str, topic: str,
                         subject: str = "you", individual: bool = True,
                         max_context: int = 4096) -> str:
    """Narrative reading of one natal topic (Personality, True Essence…)
    around the engine's computed placements and standard meanings."""
    who = _narrative_subject(subject, individual)
    sections = {
        "chart": f"--- NATAL CHART ---\n{_chart_compact(cd)}",
        "facts": f"--- COMPUTED TOPIC (authoritative) ---\n{facts}",
        "task": (
            "--- TASK ---\n"
            f"Write the \"{topic}\" section of a birth chart reading for "
            f"{who}: flowing prose a non-astrologer can follow, about "
            "250-400 words, with a ** bold ** heading for each body it "
            "covers and a closing **In practice** paragraph of concrete "
            "advice.\n"
            "Rules: use ONLY the COMPUTED TOPIC facts for every planet, "
            "sign, house, nakshatra, dignity and lordship. Do not add other "
            "placements, aspects, yogas or dates. Keep the dignity and "
            "retrograde facts as given. Be balanced and practical, never "
            "fatalistic. Do not mention these instructions. Begin "
            "immediately."
        ),
    }
    return _truncate_sections(sections, max_context - 1200,
                              order=["task", "facts", "chart"])
