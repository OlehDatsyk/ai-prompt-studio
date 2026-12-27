"""Shared fixtures: a throwaway SQLite database and the real provider SDKs
(openai, anthropic, google-genai) with only their HTTP transport faked."""
import importlib
import json
import os
import tempfile

import pytest

# config.py reads the environment when it is imported, so set it first.
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(prefix="prompt-studio-tests-"), "t.db")
os.environ["OPENAI_API_KEY"] = "sk-test"
os.environ["ANTHROPIC_API_KEY"] = "sk-ant-test"
os.environ["GOOGLE_API_KEY"] = "g-test"

from fastapi.testclient import TestClient  # noqa: E402

import app as app_module  # noqa: E402
import prompt_library  # noqa: E402
from database import Base, SessionLocal, engine  # noqa: E402


@pytest.fixture()
def client():
    """A test client on an empty database with the built-in templates seeded."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        prompt_library.seed_builtin_templates(db)
    finally:
        db.close()
    with TestClient(app_module.app) as test_client:
        yield test_client


def openai_reply(text):
    return {
        "id": "resp_1", "object": "response", "created_at": 0, "status": "completed", "model": "gpt-4o-mini",
        "parallel_tool_calls": True, "tool_choice": "auto", "tools": [],
        "output": [{"type": "message", "id": "msg_1", "status": "completed", "role": "assistant",
                    "content": [{"type": "output_text", "text": text, "annotations": []}]}],
        "usage": {"input_tokens": 11, "output_tokens": 7, "total_tokens": 18,
                  "input_tokens_details": {"cached_tokens": 0}, "output_tokens_details": {"reasoning_tokens": 0}},
    }


def claude_reply(text, stop_reason="end_turn"):
    content = [{"type": "thinking", "thinking": "", "signature": "sig"}]
    if text:
        content.append({"type": "text", "text": text})
    return {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6",
            "content": content, "stop_reason": stop_reason, "stop_sequence": None,
            "usage": {"input_tokens": 20, "output_tokens": 300}}


def gemini_reply(text):
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": text}]}, "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5, "thoughtsTokenCount": 20,
                              "totalTokenCount": 35}}


@pytest.fixture()
def ai_http(monkeypatch):
    """Answer the SDKs from `replies` and record (key, headers, body) of each request.

    Keys: "openai" (/v1/responses), "anthropic" (/v1/messages) and "gemini"
    (...:generateContent); a value is (status, json).
    """
    requests, replies = [], {}

    def key_for(path):
        if path.endswith("/responses"):
            return "openai"
        if path.endswith("/messages"):
            return "anthropic"
        if path.endswith(":generateContent"):
            return "gemini"
        raise AssertionError(f"unexpected request to {path}")

    for name in ("httpx", "httpx2"):
        try:
            module = importlib.import_module(name)
        except ImportError:
            continue

        def handle_request(self, request, _response=module.Response):
            key = key_for(request.url.path)
            requests.append((key, dict(request.headers), json.loads(request.content or b"{}")))
            status, body = replies[key]
            return _response(status, json=body)

        monkeypatch.setattr(module.HTTPTransport, "handle_request", handle_request)
    return requests, replies
