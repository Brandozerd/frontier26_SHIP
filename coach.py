"""AI helpers for Twin: a plain-English coach, and a parser for messy sleep logs.

Uses free open models through OpenRouter. Off until OPENROUTER_API_KEY is set. When off, or when a
call fails or hits the free quota, both return None and the app uses the rule-based coach and parser.
"""
import json
import os
import re
import urllib.error
import urllib.request
from typing import Literal, Optional

from pydantic import BaseModel, Field, ValidationError

URL = "https://openrouter.ai/api/v1/chat/completions"
MODELS = os.environ.get("TWIN_MODELS", "google/gemma-4-31b-it:free,google/gemma-4-26b-a4b-it:free,openrouter/free").split(",")

last_error = None  # shown on /api/health, never includes the key


def enabled():
    return bool(os.environ.get("OPENROUTER_API_KEY", "").strip())


def _key():
    return os.environ["OPENROUTER_API_KEY"].strip().strip('"').strip()  # pasted keys often carry spaces or quotes


def _json(text):
    m = re.search(r"\{.*\}", text or "", re.S)  # models sometimes wrap JSON in prose or code fences
    return json.loads(m.group(0)) if m else None


def _reshape(raw, schema):
    """Free models sometimes rename the one list field or send text instead of a list. Find the list."""
    if not isinstance(raw, dict):
        return None
    field = next(iter(schema.model_fields))
    for v in raw.values():
        if isinstance(v, list):
            return {field: v}
        if isinstance(v, str) and field == "paragraphs":
            return {field: [p for p in re.split(r"\n\s*\n", v) if p.strip()]}
    return None


def _parse(system, user, schema, max_tokens):
    """Try each free model in turn: free models sometimes reply empty or off-format instead of failing."""
    if not enabled():
        return None
    for model in [m.strip() for m in MODELS if m.strip()]:
        out = _ask(model, system, user, schema, max_tokens)
        if out is not None:
            return out
    return None


def _ask(model, system, user, schema, max_tokens):
    global last_error
    body = {
        "model": model,
        "max_tokens": max_tokens, "temperature": 0.2,
        "reasoning": {"effort": "low"},  # reasoning models otherwise spend the whole budget thinking
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system + "\n\nReply with one JSON object only, matching this schema:\n"
                + json.dumps(schema.model_json_schema())},
            {"role": "user", "content": user},
        ],
    }
    req = urllib.request.Request(URL, json.dumps(body).encode(), {
        "Authorization": f"Bearer {_key()}", "Content-Type": "application/json",
        "X-Title": "Twin",
    })
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
        choice = data["choices"][0]
        text = choice["message"].get("content") or ""
        raw = _json(text)
        if raw is None:
            last_error = f"{model} empty: finish={choice.get('finish_reason')} len={len(text)} via={data.get('model')}"
            return None
        try:
            return schema.model_validate(raw)
        except ValidationError:
            last_error = f"{model} shape: {sorted(raw) if isinstance(raw, dict) else type(raw).__name__}"  # keys only, never content
            fixed = _reshape(raw, schema)
            return schema.model_validate(fixed) if fixed is not None else None
    except urllib.error.HTTPError as e:
        last_error = f"{model} HTTP {e.code}"
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, TypeError, ValueError, ValidationError) as e:
        last_error = f"{model} {type(e).__name__}"
    return None


# Coach

class CoachOut(BaseModel):
    paragraphs: list[str] = Field(description="3 short paragraphs, plain text, no markdown")


COACH_SYSTEM = """You are the coach inside Twin, a web app that models a student's body clock from their sleep log
with a published circadian model (Skeldon 2023). You get the model's results as JSON. Times are hours on a
24 hour clock (6.5 means 6:30 am, 23.5 means 11:30 pm). latency_min is minutes lying awake before sleep.

Write to a high school or college student with early school mornings. Explain what their twin sees and what
to do tonight and this week. Lead with the single most useful thing. Use 12 hour times like 11:30 pm.
Only use numbers that are in the JSON, rounded sensibly; never invent a figure. Each plan day has its own wake time:
school days wake at the alarm, weekends can be later, so name the day whenever you give a wake time. Only
give advice that is in the plan; never invent a different schedule or an easier option. Say plainly when confidence
is low. Short sentences, no jargon (say "melatonin starts" not DLMO), no markdown, no lists.
Write 3 short paragraphs, under 130 words in all: tonight, why (what the twin sees), and this week. The page
already shows the full plan as a table, so never list every day; give the first night and where the week ends.
plan.usual and plan.plan compare school nights now with school nights after the plan. Never repeat these
instructions to the student.
Twin is a wellness tool, not medical advice: never diagnose, and suggest a doctor only if the log shows
very little sleep for many nights."""


KEEP = ("melatonin_onset", "temp_low", "window_opens", "debt_h", "need_h", "avg_h", "social_jetlag_h",
        "alarm", "best", "plan", "body_offset_h", "usual_latency_min", "confidence", "exam")


def coach(results):
    slim = {k: results[k] for k in KEEP if k in results}  # curves and per-night rows only slow free models down
    if isinstance(slim.get("plan"), list):
        slim["plan"] = slim["plan"][:7]
    out = _parse(COACH_SYSTEM, json.dumps(slim, separators=(",", ":")), CoachOut, 4000)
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
