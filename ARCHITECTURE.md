# ARCHITECTURE.md

## High-level design

AI Prompt Studio is a monolithic FastAPI application: one Python process serves both the REST API and the server-rendered HTML shell, with all interactivity handled by vanilla JavaScript making `fetch()` calls. There is no separate frontend build step, no Node toolchain, and no client-side framework - this keeps the repository small, dependency-light, and easy to deploy anywhere that runs Python.

```
┌─────────────────────────────────────────────────────────────┐
│                          Browser                             │
│  templates/landing.html   templates/app.html                 │
│  static/js/landing.js     static/js/app.js + api.js          │
└───────────────────────────┬───────────────────────────────────┘
                             │ fetch() -> JSON over HTTPS
┌───────────────────────────▼───────────────────────────────────┐
│                        FastAPI (app.py)                       │
│  Page routes (/, /app)        REST routes (/api/*)            │
├─────────────────────────────────────────────────────────────┤
│  prompt_generator.py │ prompt_optimizer.py │ prompt_evaluator │
│  (deterministic prompt-engineering heuristics, no API needed) │
├─────────────────────────────────────────────────────────────┤
│  prompt_tester.py -> ai_service.py -> OpenAI / Anthropic /      │
│                                      Gemini SDKs               │
├─────────────────────────────────────────────────────────────┤
│  prompt_library.py (CRUD, versioning, export)                 │
│  models.py (SQLAlchemy ORM) -> database.py -> SQLite            │
└─────────────────────────────────────────────────────────────┘
```

## Why this shape

**Deterministic core, optional AI calls.** The Generator, Optimizer, and Evaluator never call an external AI provider - they're built on explicit prompt-engineering heuristics (role assignment, output-format detection, constraint/guardrail presence, sentence-length analysis, vague-language detection). This means:
- The core product works immediately with zero configuration - good for a portfolio demo where a reviewer won't have API keys on hand.
- Behavior is predictable and testable (no LLM non-determinism in the core loop).
- Only the Tester and Comparison views, which are explicitly about *calling a live model*, need provider keys.

**Single FastAPI process.** Given the SQLite storage layer and the target deployment platforms (Render, Railway - both single-service friendly), a monolith avoids the operational overhead of a separate frontend deploy, a second CORS surface, and duplicated environment configuration. `main.py`/`app.py` mounts static files, serves two Jinja2 page shells, and exposes a REST API from the same process.

**SQLite by default, swappable via `DATABASE_URL`.** SQLAlchemy is used as the ORM layer specifically so `DATABASE_URL` can be pointed at Postgres/MySQL in production without touching `models.py` or route code - only `connect_args` in `database.py` is SQLite-specific.

## Module responsibilities

| Module | Responsibility |
|---|---|
| `config.py` | Loads and types all environment variables in one place |
| `database.py` | SQLAlchemy engine, session factory, `get_db()` FastAPI dependency, `init_db()` |
| `models.py` | ORM models: `Prompt`, `PromptVersion`, `Template`, `HistoryEntry`, `Evaluation`, `AppSettings` |
| `schemas.py` | Pydantic request/response contracts - kept separate from ORM models so the API surface can evolve independently of storage |
| `ai_service.py` | Provider-agnostic wrapper around the OpenAI, Anthropic, and Gemini SDKs; normalizes responses to a single `AIResult` shape and never raises - failures become `{"error": "..."}` |
| `prompt_generator.py` | Builds System/User/Assistant/Agent/Workflow/RAG/Function-Calling prompts from a structured brief |
| `prompt_optimizer.py` | Analyzes a prompt against the same heuristics as the evaluator and rewrites missing structure back in |
| `prompt_evaluator.py` | Scores five quality dimensions (0-100) from prompt text alone |
| `prompt_tester.py` | Thin orchestration layer: single test vs. multi-provider comparison, plus an output-quality heuristic for ranking |
| `prompt_library.py` | CRUD + versioning helpers, built-in template seed data, and Markdown/TXT/JSON/PDF export |
| `app.py` | Wires everything into FastAPI routes, handles CORS, logging, and startup seeding |

## Data model

```
Prompt 1───* PromptVersion
Prompt 1───* HistoryEntry
Prompt 1───* Evaluation
Template (independent; built-in rows seeded on first boot, is_builtin=True)
AppSettings (single key/value table for lightweight preferences)
```

Every content-changing `PUT /api/prompts/{id}` call snapshots the previous state into `PromptVersion` before applying the update, giving free version history without a separate audit-log system.

## Request flow example: Optimizer

1. Browser posts `{ prompt_id }` or raw prompt text to `POST /api/optimize`.
2. `app.py` resolves the prompt (if `prompt_id` given) via `prompt_library`/`models`.
3. `prompt_optimizer.optimize_prompt()` runs the deterministic rewrite passes, using `prompt_evaluator.evaluate_prompt()` internally for the before/after score.
4. The call is logged to `HistoryEntry` for the History view and Dashboard activity feed.
5. JSON response renders in `static/js/app.js`'s Optimizer view: score delta, change list, and editable optimized text with a "Save as New Prompt" action.

## Frontend architecture

`templates/app.html` is a single-page shell: every feature "view" is a `<section>` toggled via `display`/class, not a separate page load. `static/js/app.js` owns:
- **Navigation** - `switchView()` toggles visibility and lazy-loads data for the target view.
- **State** - a small in-memory `state` object (current view, active filters, selected providers) - intentionally not persisted to `localStorage`/`sessionStorage` per platform constraints; it resets on reload, which is acceptable for a workbench tool.
- **API access** - `static/js/api.js`'s `API` object wraps `fetch()`, centralizing error parsing and JSON handling.
- **Rendering** - small `*Html()` functions build HTML strings for cards/rows; there's no virtual DOM, since the UI's update surface is small and targeted.

## Security notes

- API keys live only in server-side environment variables - never sent to or stored in the browser.
- CORS origins are configurable via `ALLOWED_ORIGINS`; default `*` is intended for local development only - set an explicit origin list in production.
- All Pydantic schemas validate and coerce input types before touching the database.
- SQLAlchemy's parameterized queries (via the ORM) prevent SQL injection; there is no raw SQL string interpolation anywhere in the codebase.
- Exported filenames are sanitized (`export_prompt` in `app.py`) to prevent path/header injection via prompt titles.
- A global exception handler logs unhandled errors server-side and returns a generic message to the client, avoiding stack-trace leakage.

See `PROJECT_REVIEW.md` for a candid list of further hardening steps recommended before a multi-tenant production launch.
