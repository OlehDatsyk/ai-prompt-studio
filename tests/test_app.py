import pytest

from tests.conftest import claude_reply, gemini_reply, openai_reply

PROMPT = {"title": "Release notes", "category": "Writing", "tags": ["docs", "release"],
          "system_prompt": "You write release notes.", "user_prompt": "Summarize {{changes}}"}


def create(client, **overrides):
    response = client.post("/api/prompts", json={**PROMPT, **overrides})
    assert response.status_code == 200
    return response.json()


# -- pages and health ----------------------------------------------------------

@pytest.mark.parametrize("path", ["/", "/app", "/static/js/app.js", "/static/js/api.js"])
def test_pages_render(client, path):
    assert client.get(path).status_code == 200


def test_health_reports_configured_providers(client):
    body = client.get("/health").json()
    assert body["providers"] == {"openai": True, "anthropic": True, "gemini": True}


# -- library -------------------------------------------------------------------

def test_prompt_lifecycle_and_versions(client):
    prompt = create(client)
    assert prompt["tags"] == ["docs", "release"]

    updated = client.put(f"/api/prompts/{prompt['id']}",
                         json={"user_prompt": "Summarize {{changes}} for users", "version_note": "wording"}).json()
    assert updated["user_prompt"] == "Summarize {{changes}} for users"
    assert len(client.get(f"/api/prompts/{prompt['id']}/versions").json()) == 2

    copy = client.post(f"/api/prompts/{prompt['id']}/duplicate").json()
    assert copy["id"] != prompt["id"]

    assert client.delete(f"/api/prompts/{prompt['id']}").json() == {"deleted": True, "id": prompt["id"]}
    assert client.get(f"/api/prompts/{prompt['id']}").status_code == 404


def test_prompt_filters(client):
    create(client, title="Alpha", tags=["a"], favorite=True)
    create(client, title="Beta", category="Coding", tags=["b"])
    titles = lambda **params: sorted(p["title"] for p in client.get("/api/prompts", params=params).json())  # noqa: E731
    assert titles() == ["Alpha", "Beta"]
    assert titles(search="alp") == ["Alpha"]
    assert titles(category="Coding") == ["Beta"]
    assert titles(tag="a") == ["Alpha"]
    assert titles(favorite=True) == ["Alpha"]


def test_create_prompt_requires_a_title(client):
    assert client.post("/api/prompts", json={"title": ""}).status_code == 422


@pytest.mark.parametrize("title", ["Release notes", "Промпт для листа", "邮件 提示", "Café", "???"])
@pytest.mark.parametrize("fmt", ["md", "txt", "json", "pdf"])
def test_export_any_title(client, title, fmt):
    prompt = create(client, title=title)
    response = client.get(f"/api/prompts/{prompt['id']}/export", params={"format": fmt})
    assert response.status_code == 200
    assert "filename*=UTF-8''" in response.headers["content-disposition"]


def test_export_rejects_unknown_format(client):
    assert client.get(f"/api/prompts/{create(client)['id']}/export", params={"format": "exe"}).status_code == 422


def test_import_round_trip(client):
    exported = client.get(f"/api/prompts/{create(client)['id']}/export", params={"format": "json"}).json()
    imported = client.post("/api/prompts/import", json=exported).json()
    for field in ("title", "category", "tags", "system_prompt", "user_prompt"):
        assert imported[field] == PROMPT[field]


def test_import_accepts_comma_separated_tags(client):
    imported = client.post("/api/prompts/import", json={"title": "Shared", "tags": "email, sales"}).json()
    assert imported["tags"] == ["email", "sales"]
    assert client.get("/api/prompts").status_code == 200


@pytest.mark.parametrize("body", [{"title": 5}, {"title": "X", "user_prompt": ["a"]}, {"title": "X", "tags": [1]}])
def test_import_rejects_bad_files_and_keeps_the_library_working(client, body):
    response = client.post("/api/prompts/import", json=body)
    assert response.status_code == 422
    assert response.json()["detail"].startswith("Not a valid prompt file")
    assert client.get("/api/prompts").status_code == 200


# -- templates -----------------------------------------------------------------

def test_templates_seeded_and_usable(client):
    templates = client.get("/api/templates").json()
    assert templates
    prompt = client.post(f"/api/templates/{templates[0]['id']}/use").json()
    assert prompt["title"]
    assert client.get(f"/api/prompts/{prompt['id']}").status_code == 200


# -- local tools (no AI) -------------------------------------------------------

def test_generate_and_save(client):
    result = client.post("/api/generate", json={"goal": "Write onboarding emails", "save": True}).json()
    assert result["system_prompt"] and result["saved_prompt_id"]
    assert client.get(f"/api/prompts/{result['saved_prompt_id']}").json()["title"] == "Write onboarding emails"


def test_optimize_and_evaluate(client):
    prompt = create(client)
    optimized = client.post("/api/optimize", json={"prompt_id": prompt["id"]}).json()
    assert optimized["optimized_system_prompt"]
    evaluation = client.post("/api/evaluate", json={"prompt_id": prompt["id"]}).json()
    assert 0 <= evaluation["overall_score"] <= 100
    assert client.post("/api/evaluate", json={}).status_code == 400
    assert {h["action"] for h in client.get("/api/history").json()} == {"optimize", "evaluate"}


# -- providers -----------------------------------------------------------------

def test_openai_test_run(client, ai_http):
    requests, replies = ai_http
    replies["openai"] = (200, openai_reply("Shipped dark mode."))

    result = client.post("/api/test", json={"provider": "openai", "system_prompt": "Be brief",
                                            "user_prompt": "Summarize", "temperature": 0.2}).json()

    assert (result["output"], result["tokens_input"], result["tokens_output"], result["error"]) == \
        ("Shipped dark mode.", 11, 7, None)
    _, _, body = requests[0]
    assert (body["model"], body["instructions"], body["input"], body["temperature"]) == \
        ("gpt-4o-mini", "Be brief", "Summarize", 0.2)
    assert client.get("/api/history", params={"action": "test"}).json()[0]["provider"] == "openai"


def test_claude_test_run(client, ai_http):
    requests, replies = ai_http
    replies["anthropic"] = (200, claude_reply("Shipped dark mode."))

    result = client.post("/api/test", json={"provider": "anthropic", "user_prompt": "Summarize",
                                            "max_tokens": 512}).json()

    assert (result["output"], result["model"], result["error"]) == ("Shipped dark mode.", "claude-opus-5-6", None)
    _, headers, body = requests[0]
    assert body["model"] == "claude-opus-5-6" and body["max_tokens"] == 16000
    assert "temperature" not in body and body["fallbacks"] == "default"
    assert headers["anthropic-beta"] == "server-side-fallback-2026-07-01"


@pytest.mark.parametrize(("reply", "error"), [
    (claude_reply("", stop_reason="refusal"), "Claude declined the request."),
    (claude_reply("", stop_reason="max_tokens"), "Claude returned an empty response (stop reason: max_tokens)."),
])
def test_claude_refusals_and_empty_replies_are_errors(client, ai_http, reply, error):
    _, replies = ai_http
    replies["anthropic"] = (200, reply)
    assert client.post("/api/test", json={"provider": "anthropic", "user_prompt": "x"}).json()["error"] == error


def test_gemini_test_run(client, ai_http):
    requests, replies = ai_http
    replies["gemini"] = (200, gemini_reply("Shipped dark mode."))

    result = client.post("/api/test", json={"provider": "gemini", "system_prompt": "Be brief",
                                            "user_prompt": "Summarize", "temperature": 0.3}).json()

    assert (result["output"], result["model"], result["tokens_input"], result["tokens_output"]) == \
        ("Shipped dark mode.", "gemini-3.8-flash", 10, 25)
    _, _, body = requests[0]
    assert body["generationConfig"] == {"temperature": 0.3, "maxOutputTokens": 16000}
    assert body["systemInstruction"]["parts"] == [{"text": "Be brief"}]


def test_compare_runs_every_provider_and_reports_errors(client, ai_http):
    _, replies = ai_http
    replies["openai"] = (200, openai_reply("From GPT"))
    replies["anthropic"] = (401, {"type": "error", "error": {"type": "authentication_error", "message": "bad key"}})
    replies["gemini"] = (200, gemini_reply("From Gemini"))

    results = client.post("/api/compare", json={"providers": ["openai", "anthropic", "gemini", "nope"],
                                                "user_prompt": "Hi"}).json()["results"]

    by_provider = {r["provider"]: r for r in results}
    assert by_provider["openai"]["output"] == "From GPT"
    assert "bad key" in by_provider["anthropic"]["error"]
    assert by_provider["gemini"]["output"] == "From Gemini"
    assert by_provider["nope"]["error"] == "Unknown provider 'nope'."


# -- history, settings, stats --------------------------------------------------

def test_history_delete_and_clear(client):
    client.post("/api/generate", json={"goal": "First goal"})
    client.post("/api/generate", json={"goal": "Second goal"})
    entries = client.get("/api/history").json()
    assert client.delete(f"/api/history/{entries[0]['id']}").json()["deleted"] is True
    assert client.delete("/api/history/nope").status_code == 404
    assert client.delete("/api/history").json() == {"deleted_count": 1}


def test_settings_round_trip(client):
    assert client.get("/api/settings").json()["default_provider"] == "openai"
    settings = client.put("/api/settings", json={"default_provider": "anthropic", "theme": "light"}).json()
    assert (settings["default_provider"], settings["theme"], settings["gemini_configured"]) == ("anthropic", "light", True)


def test_dashboard_stats(client):
    create(client, favorite=True)
    stats = client.get("/api/dashboard/stats").json()
    assert stats["total_prompts"] == 1 and stats["favorites"] == 1
