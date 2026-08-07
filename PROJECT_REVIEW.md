# PROJECT_REVIEW.md

An honest self-review of the current codebase, written for future contributors (or interviewers) evaluating this as a portfolio piece. Nothing here has been auto-fixed - it's a snapshot for discussion.

## Architecture Review

**Strengths**
- Clean separation between the deterministic prompt-engineering engines (`prompt_generator.py`, `prompt_optimizer.py`, `prompt_evaluator.py`) and the AI-provider integration layer (`ai_service.py`, `prompt_tester.py`). This means the core product works with zero external dependencies and zero API keys, which is unusual and worth calling out in an interview - most "AI wrapper" projects are unusable without a key.
- Pydantic schemas (`schemas.py`) are kept separate from SQLAlchemy models (`models.py`), so the API contract can evolve without a database migration and vice versa.
- Single FastAPI process, single SQLite file - appropriate for the stated scope (single-user portfolio/demo app) and trivially deployable to Render/Railway.

**Weaknesses**
- No authentication or multi-user support. Every visitor to a deployed instance shares one prompt library. This is acceptable for a personal demo but is the single biggest gap before any real "SaaS" use.
- The frontend keeps all view state in a plain JS object (`state` in `app.js`) with no persistence - a page refresh loses filter/tab selections. Given the constraint against `localStorage` in some environments, this is a reasonable tradeoff, but it should be called out rather than assumed.
- `app.py` is a single ~500-line file containing every route. It works at this scale, but a real next step is splitting it into APIRouters (`routers/prompts.py`, `routers/ai.py`, etc.) once the route count grows further.

## Code Quality

- Type hints are used consistently across the Python modules (`str | None`, `list[str]`, etc.).
- Docstrings explain *why*, not just *what*, in the trickier modules (`ai_service.py`, `prompt_optimizer.py`).
- The heuristic scoring in `prompt_evaluator.py` is intentionally simple (regex + word counts) rather than another LLM call - this is a deliberate scope decision, documented in `ARCHITECTURE.md`, not an oversight, but it does mean the scores are a proxy, not ground truth. A "such workflow's numbers may not match human judgment" caveat is fair to raise with a reviewer.
- Frontend JS avoids a framework, which keeps the bundle-free setup honest, but `app.js` is a single large file (~700 lines). Splitting per-view (`library.js`, `generator.js`, etc.) would help now that the file has grown past ~500 lines.

## Security Improvements

Already in place:
- API keys are server-side only, read from environment variables, never returned to the client.
- Parameterized queries via SQLAlchemy ORM (no raw SQL).
- Exported filenames are sanitized against header injection.
- A catch-all exception handler avoids leaking stack traces to clients.

Recommended before any multi-tenant / public production use:
- **Rate limiting** on `/api/test` and `/api/compare` - these are the only routes that spend real money per call, and there is currently no throttling, so a scripted loop could run up provider costs quickly.
- **Authentication** (even a simple API-key-per-user or OAuth) before exposing a public instance, so prompt libraries aren't shared across all visitors.
- **Input length caps** on `system_prompt`/`user_prompt` fields - currently unbounded, which is a minor DoS/cost vector when combined with the Tester.
- **CORS**: `ALLOWED_ORIGINS=*` is fine for local dev but should be set to an explicit domain list in any public deployment (documented in `.env.example`, but worth enforcing at the code level with a startup warning in production mode).
- **HTTPS enforcement** and secure cookies if authentication is added later - currently there's no session/cookie surface, so this is forward-looking, not an active gap.

## Performance Improvements

- `GET /api/dashboard/stats` currently loads full `Prompt` and `HistoryEntry` tables into Python to compute counts (`db.query(models.Prompt.category).all()`, `sum(...)` over all history rows). Fine at hundreds of rows; should move to SQL aggregation (`func.count`, `func.sum`, `GROUP BY`) before the library grows into the thousands.
- Prompt search (`GET /api/prompts`) uses `ilike` wildcard queries - fine for SQLite at small scale, but has no index-friendly prefix optimization. A move to Postgres full-text search (`tsvector`) would be the natural upgrade path.
- The tag filter is applied in Python after the SQL query (`tag in json.loads(p.tags)`) because tags are stored as a JSON-encoded string column rather than a normalized join table. This is simple and fine at small scale but doesn't scale to large libraries or allow efficient "prompts with tag X" queries at the database level.

## Scalability Suggestions

- **Normalize tags** into a `Tag` + `PromptTag` join table once tag-based filtering needs to be fast or faceted.
- **Move to Postgres** (`DATABASE_URL=postgresql://...`) for any deployment expecting concurrent writers - SQLite's single-writer model is a real limit under real traffic, though it's the right choice for this project's current single-user scope.
- **Background job queue** (e.g. Celery, RQ, or FastAPI `BackgroundTasks` at minimum) for the Comparison endpoint, which currently calls three providers sequentially and blocks the request - a queue would let the UI poll for results instead, improving perceived latency.
- **Split `app.py` into routers** as noted above, once the route count or team size grows.

## Future Features

- Streaming responses in the Tester view (Server-Sent Events or WebSocket) instead of waiting for the full completion.
- A/B testing mode: run N variations of a prompt against the same input and rank them automatically.
- Prompt chaining / pipeline builder for multi-step agent workflows, building on the existing Agent/Workflow prompt types.
- Team workspaces with shared, permissioned template libraries.
- Additional providers (Mistral, Cohere, local models via Ollama) - the `ai_service.py` `PROVIDER_FUNCS` dict is already structured to make this a low-friction addition.
- Real usage-based cost tracking pulled from each provider's billing API instead of the current static per-1K-token estimate table.

---

*No code was automatically modified as a result of this review, per project instructions - these are recommendations for a follow-up iteration.*
