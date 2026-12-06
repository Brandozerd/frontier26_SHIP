import io
import json
import urllib.error

import pytest

import coach


def reply(content):
    return io.BytesIO(json.dumps({"choices": [{"message": {"content": content}}]}).encode())


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", " sk-test ")


def test_off_without_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert not coach.enabled()
    assert coach.coach({"a": 1}) is None and coach.parse_log("x") is None


def test_reads_json_wrapped_in_prose(key, monkeypatch):
    nights = [{"day": d, "bed": 1.0, "wake": 6.75, "alarm": True} for d in ("mon", "tue", "wed")]
    seen = {}
    def fake(req, timeout):
        seen["body"] = json.loads(req.data)
        seen["auth"] = req.headers["Authorization"]
        return reply("Sure! ```json\n" + json.dumps({"nights": nights}) + "\n```")
    monkeypatch.setattr(coach.urllib.request, "urlopen", fake)
    assert coach.parse_log("crashed around 1ish, alarm 6:45, three nights") == nights
    assert seen["auth"] == "Bearer sk-test"
    assert seen["body"]["model"].endswith(":free")


def test_bad_or_failed_replies_fall_back(key, monkeypatch):
    monkeypatch.setattr(coach.urllib.request, "urlopen", lambda req, timeout: reply('{"nights": [{"bed": "late"}]}'))
    assert coach.parse_log("x") is None
    def quota(req, timeout):
        raise urllib.error.HTTPError(coach.URL, 429, "rate limited", {}, None)
    monkeypatch.setattr(coach.urllib.request, "urlopen", quota)
    assert coach.coach({"a": 1}) is None and coach.last_error.endswith("HTTP 429")


def test_coach_paragraphs(key, monkeypatch):
    monkeypatch.setattr(coach.urllib.request, "urlopen", lambda req, timeout: reply('{"paragraphs": ["One.", " ", "Two."]}'))
    assert coach.coach({"a": 1}) == ["One.", "Two."]


def test_coach_accepts_renamed_or_text_shapes(key, monkeypatch):
    monkeypatch.setattr(coach.urllib.request, "urlopen", lambda req, timeout: reply('{"coach": ["One.", "Two."]}'))
    assert coach.coach({"a": 1}) == ["One.", "Two."]
    monkeypatch.setattr(coach.urllib.request, "urlopen", lambda req, timeout: reply('{"text": "One.\\n\\nTwo."}'))
    assert coach.coach({"a": 1}) == ["One.", "Two."]


def test_empty_reply_tries_next_model(key, monkeypatch):
    calls = []
    def fake(req, timeout):
        calls.append(json.loads(req.data)["model"])
        return reply("" if len(calls) == 1 else '{"paragraphs": ["Backup."]}')
    monkeypatch.setattr(coach.urllib.request, "urlopen", fake)
    assert coach.coach({"a": 1}) == ["Backup."]
    assert calls == coach.MODELS[:2]
