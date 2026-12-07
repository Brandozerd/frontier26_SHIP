"""Twin web app: FastAPI serving the page and the API."""
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from typing import Literal

from pydantic import BaseModel, Field

import coach
import twin

WEB = Path(__file__).parent / "web"
app = FastAPI(title="Twin")


class Night(BaseModel):
    bed: float = Field(ge=0, lt=24)
    wake: float = Field(ge=0, lt=24)
    day: str | None = None
    date: str | None = Field(None, max_length=10)
    alarm: bool = False
    asleep: float | None = Field(None, ge=0, lt=24)
    outside: bool = False


class LogIn(BaseModel):
    text: str = Field("", max_length=4000)
    nights: list[Night] | None = Field(None, max_length=60)
    alarm: float = Field(6.5, ge=0, lt=24)
    need: float = Field(8.5, ge=5, le=11)
    exam_day: Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"] | None = None
    exam_at: float | None = Field(None, ge=5, le=20)
    trip_shift: float | None = Field(None, ge=-12, le=12)


@app.post("/api/twin")
def build_twin(body: LogIn):
    if body.nights is not None:
        if len(body.nights) < 3:
            raise HTTPException(422, {"why": "Log at least three nights", "line": ""})
        return dict(twin.analyze([n.model_dump() for n in body.nights], alarm=body.alarm, need=body.need, exam_day=body.exam_day, exam_at=body.exam_at, trip_shift=body.trip_shift), ai=coach.enabled())
    try:
        nights = twin.parse_log(body.text)
    except twin.ParseError as e:
        nights = coach.parse_log(body.text)  # an open model reads messy logs; None without a key
        if not nights:
            raise HTTPException(422, {"why": e.why, "line": e.line})
    return dict(twin.analyze(nights, alarm=body.alarm, need=body.need, exam_day=body.exam_day, exam_at=body.exam_at, trip_shift=body.trip_shift), ai=coach.enabled())


@app.post("/api/parse")
def parse(body: LogIn):
    try:
        return {"nights": twin.parse_log(body.text), "ai": False}
    except twin.ParseError as e:
        nights = coach.parse_log(body.text)  # an open model reads messy logs; None without a key
        if not nights:
            raise HTTPException(422, {"why": e.why, "line": e.line})
        return {"nights": nights, "ai": True}


@app.post("/api/coach")
def ai_coach(results: dict):
    if len(json.dumps(results)) > 20000:
        raise HTTPException(413, "Too large")
    return {"paragraphs": coach.coach(results)}


@app.get("/api/health")
def health():
    return {"ai_on": coach.enabled(), "models": coach.MODELS, "last_error": coach.last_error}


@app.get("/api/sample")
def sample():
    return {"text": twin.SAMPLE}


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


app.mount("/", StaticFiles(directory=WEB), name="web")
