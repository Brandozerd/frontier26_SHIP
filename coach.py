"""Claude helpers for Twin: a plain-English coach, and a parser for messy sleep logs.

Off by default. Set TWIN_AI=1 and ANTHROPIC_API_KEY to switch it on. When off, or when a
call fails, both return None and the app uses the rule-based coach and the regex parser.
"""
import json
import os
from typing import Literal, Optional

import anthropic
from pydantic import BaseModel, Field

MODEL = os.environ.get("TWIN_MODEL", "claude-opus-5-5")
FALLBACK = dict(betas=["server-side-fallback-2026-07-01"], fallbacks="default")

_client = None
last_error = None  # shown on /api/health, never includes the key


def enabled():
    return os.environ.get("TWIN_AI") == "1" and bool(os.environ.get("ANTHROPIC_API_KEY"))


def _get_client():
    global _client
    if _client is None:
        key = os.environ["ANTHROPIC_API_KEY"].strip().strip('"').strip()  # pasted keys often carry spaces or quotes
        _client = anthropic.Anthropic(api_key=key, timeout=25.0, max_retries=1)
    return _client


def _parse(system, user, schema, max_tokens):
    if not enabled():
        return None
    try:
        r = _get_client().beta.messages.parse(
            model=MODEL, max_tokens=max_tokens, system=system,
            messages=[{"role": "user", "content": user}],
            output_format=schema, output_config={"effort": "low"}, **FALLBACK,
        )
    except anthropic.APIError as e:
        global last_error
        last_error = f"{type(e).__name__}: {getattr(e, 'message', str(e))[:200]}"
        return None
    if r.stop_reason in ("refusal", "max_tokens"):
        return None
    return r.parsed_output


# Coach

class CoachOut(BaseModel):
    paragraphs: list[str] = Field(description="2 to 4 short paragraphs, plain text, no markdown")


COACH_SYSTEM = """You are the coach inside Twin, a web app that models a student's body clock from their sleep log
with a published circadian model (Skeldon 2023). You get the model's results as JSON. Times are hours on a
24 hour clock (6.5 means 6:30 am, 23.5 means 11:30 pm). latency_min is minutes lying awake before sleep.

Write to a high school or college student with early school mornings. Explain what their twin sees and what
to do tonight and this week. Lead with the single most useful thing. Use 12 hour times like 11:30 pm.
Only use numbers that are in the JSON, rounded sensibly; never invent a figure. Say plainly when confidence
is low. Short sentences, no jargon (say "melatonin starts" not DLMO), no markdown, no lists.
Twin is a wellness tool, not medical advice: never diagnose, and suggest a doctor only if the log shows
very little sleep for many nights."""


def coach(results):
    out = _parse(COACH_SYSTEM, json.dumps(results, separators=(",", ":")), CoachOut, 1500)
    paras = [p.strip() for p in out.paragraphs if p.strip()] if out else []
    return paras[:4] or None


# Parser fallback

Day = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


class Night(BaseModel):
    day: Optional[Day] = Field(description="The day the night started on, or null if not given")
    bed: float = Field(description="Bedtime as hours on a 24 hour clock, e.g. 23.5 for 11:30 pm, 0.5 for 12:30 am")
    wake: float = Field(description="Wake time as hours on a 24 hour clock, e.g. 6.5 for 6:30 am")
    alarm: bool = Field(description="True if an alarm or school woke them")


class NightsOut(BaseModel):
    nights: list[Night]


PARSE_SYSTEM = """Turn a student's free-text sleep log into nights. One entry per night, in the order given.
Bedtimes written without am or pm are evening or after midnight (\"bed at 12\" is 0.0, \"bed 11\" is 23.0).
Skip anything that is not a night of sleep. If a night has no bedtime or no wake time, leave it out."""


def parse_log(text):
    out = _parse(PARSE_SYSTEM, text, NightsOut, 2000)
    if not out:
        return None
    nights = [n.model_dump() for n in out.nights if 0 <= n.bed < 24 and 0 <= n.wake < 24]
    return nights if len(nights) >= 3 else None
