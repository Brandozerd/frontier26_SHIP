"""Twin web app: FastAPI serving the page and the API."""
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import coach
import twin

WEB = Path(__file__).parent / "web"
app = FastAPI(title="Twin")


class LogIn(BaseModel):
    text: str = Field(max_length=4000)
    alarm: float = Field(6.5, ge=0, lt=24)
    need: float = Field(8.5, ge=5, le=11)


@app.post("/api/twin")
def build_twin(body: LogIn):
    try:
        nights = twin.parse_log(body.text)
    except twin.ParseError as e:
        nights = coach.parse_log(body.text)  # Claude reads messy logs; None without a key
        if not nights:
            raise HTTPException(422, {"why": e.why, "line": e.line})
    return dict(twin.analyze(nights, alarm=body.alarm, need=body.need), ai=coach.enabled())


@app.post("/api/coach")
def ai_coach(results: dict):
    if len(json.dumps(results)) > 20000:
        raise HTTPException(413, "Too large")
    return {"paragraphs": coach.coach(results)}


@app.get("/api/health")
def health():
    return {"ai_on": coach.enabled(), "model": coach.MODEL, "last_error": coach.last_error}


@app.get("/api/sample")
def sample():
    return {"text": twin.SAMPLE}


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


app.mount("/", StaticFiles(directory=WEB), name="web")
