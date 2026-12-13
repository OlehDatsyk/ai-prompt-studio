# AI Prompt Studio

> **Live demo:** [ai-prompt-studio-mlwu.onrender.com](https://ai-prompt-studio-mlwu.onrender.com) · **Repository:** [OlehDatsyk/ai-prompt-studio](https://github.com/OlehDatsyk/ai-prompt-studio)
>
> Hosted on Render's free plan, so the first visit after a quiet spell can take up to a minute while the service wakes up.

**A production-ready AI Prompt Engineering workbench** - create, generate, optimize, test, compare, evaluate, and version prompts across OpenAI, Anthropic Claude, and Google Gemini, in one self-hosted FastAPI application.

![Python](https://img.shields.io/badge/python-3.13-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688) ![License](https://img.shields.io/badge/license-MIT-green)

---

## Overview

AI Prompt Studio is a full-stack SaaS-style platform for the entire lifecycle of a prompt:

1. **Generate** a structured prompt from a plain-language goal.
2. **Optimize** it against prompt-engineering best practices.
3. **Evaluate** its quality across five scored dimensions.
4. **Test** it live against a real model.
5. **Compare** it across three providers side by side.
6. **Save, version, tag, and export** it from a searchable library.

It ships with 20 built-in templates across common use cases (code review, SQL generation, RAG, AI agents, marketing copy, and more), full CRUD prompt management, version history, and Markdown/TXT/JSON/PDF export.

## Features

| Area | Capabilities |
|---|---|
| **Prompt Library** | Create, edit, delete, duplicate, search, tag, favorite, import, and export prompts |
| **Generator** | Builds System / User / Assistant / Agent / Workflow / RAG / Function-Calling prompts from a goal, audience, and expected output |
| **Optimizer** | Rewrites prompts for clarity, specificity, structure, and reliability with a before/after quality score |
| **Evaluator** | Scores Clarity, Completeness, Specificity, Context Quality, and Reliability (0-100) |
| **Tester** | Runs a prompt live against OpenAI, Claude, or Gemini - shows response, latency, tokens, and cost |
| **Comparison** | Runs the same prompt across all three providers at once, ranked by a quality heuristic |
| **Templates** | 20 professional starter templates across 17 categories, plus custom templates |
| **Versioning** | Every content change creates a new version with author, timestamp, and notes |
| **History** | Full audit log of every generate / optimize / evaluate / test / compare run |
| **Dashboard** | Prompt counts, category breakdown, recent activity, and estimated spend |
| **Export** | Markdown, TXT, JSON, and PDF |
| **Dark / Light Mode** | Full theme toggle in Settings |

## Technology Stack

**Backend:** Python 3.13 . FastAPI . Uvicorn . SQLAlchemy . SQLite . Pydantic . Jinja2 . python-dotenv
**AI Providers:** OpenAI (Responses API) . Anthropic Claude . Google Gemini
**Frontend:** HTML5, CSS3 (custom design system, no framework), Vanilla JavaScript - no build step
**Export:** ReportLab (PDF generation)

## Architecture

```
Browser (Vanilla JS SPA-style shell)
        │  fetch() -> REST JSON
        ▼
FastAPI app (app.py)
   ├── prompt_library.py -> CRUD, versioning, export
   ├── prompt_generator.py -> deterministic prompt-engineering templates
   ├── prompt_optimizer.py -> structural rewrite engine
   ├── prompt_evaluator.py -> heuristic 5-dimension scoring
   ├── prompt_tester.py -> single-run + multi-provider comparison
   ├── ai_service.py -> OpenAI / Anthropic / Gemini client wrapper
   └── models.py / database.py -> SQLAlchemy ORM + SQLite
```

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the full breakdown and [`API_DOCUMENTATION.md`](API_DOCUMENTATION.md) for every endpoint.

The Generator, Optimizer, and Evaluator are **fully deterministic** - they use rule-based prompt-engineering heuristics, so they work with **zero AI provider keys configured**. Only the Tester and Comparison views need at least one provider key, since they call a live model.

## Installation

```bash
git clone https://github.com/your-username/ai-prompt-studio.git
cd ai-prompt-studio
python3 -m venv venv
source venv/bin/activate # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env # then edit .env with your API keys (optional)
uvicorn app:app --reload
```

Open **http://localhost:3005** for the landing page, or **http://localhost:3005/app** for the workbench.

Prefer a one-click launch? Use `Start App.bat` (Windows) or `Start App (Mac).command` (macOS/Linux) - see [`INSTRUCTION.md`](INSTRUCTION.md) for a complete beginner's walkthrough.

## Configuration

All configuration is via environment variables (see `.env.example`):

| Variable | Description | Required |
|---|---|---|
| `PORT` | Port to run the server on | No (default `3005`) |
| `ENVIRONMENT` | `development` or `production` | No |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins | No (default `*`) |
| `DATABASE_URL` | SQLAlchemy database URL | No (default local SQLite file) |
| `OPENAI_API_KEY` | OpenAI API key | Only for OpenAI testing |
| `ANTHROPIC_API_KEY` | Anthropic API key | Only for Claude testing |
| `GOOGLE_API_KEY` | Google AI Studio API key | Only for Gemini testing |
| `OPENAI_DEFAULT_MODEL` | Default OpenAI model | No |
| `ANTHROPIC_DEFAULT_MODEL` | Default Claude model | No |
| `GEMINI_DEFAULT_MODEL` | Default Gemini model | No |

**Never commit your real `.env` file.** It's already excluded via `.gitignore`.

## Deployment

### Deploy to Render

1. Push this repository to GitHub.
2. In the Render dashboard: **New -> Blueprint**, point it at your repo (`render.yaml` is auto-detected).
3. After the service is created, open **Environment** and add your real `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, and/or `GOOGLE_API_KEY`.
4. Render builds with `pip install -r requirements.txt` and starts with `uvicorn app:app --host 0.0.0.0 --port $PORT`.

### Deploy to Railway

1. Push this repository to GitHub.
2. In Railway: **New Project -> Deploy from GitHub Repo**. `railway.json` is auto-detected.
3. Add `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY` under **Variables**.
4. Railway builds with Nixpacks and starts with `uvicorn app:app --host 0.0.0.0 --port $PORT`.

### Docker (self-hosted / any cloud)

```bash
docker build -t ai-prompt-studio .
docker run -p 3005:3005 --env-file .env ai-prompt-studio
```

Full step-by-step instructions (including installing Python and Git from scratch) are in [`INSTRUCTION.md`](INSTRUCTION.md).

## Project Structure

```
ai-prompt-studio/
├── app.py # FastAPI application & routes
├── config.py # Environment-driven settings
├── database.py # SQLAlchemy engine/session
├── models.py # ORM models
├── schemas.py # Pydantic request/response schemas
├── ai_service.py # OpenAI / Anthropic / Gemini client wrapper
├── prompt_generator.py # Prompt generation engine
├── prompt_optimizer.py # Prompt optimization engine
├── prompt_evaluator.py # Prompt quality scoring engine
├── prompt_tester.py # Single-run + comparison test runner
├── prompt_library.py # CRUD, versioning, export, built-in templates
├── templates/ # Jinja2 HTML (landing.html, app.html)
├── static/css/style.css # Design system
├── static/js/*.js # Frontend logic (no build step)
├── requirements.txt
├── Dockerfile / render.yaml / railway.json
├── Start App.bat / Start App (Mac).command
└── data/ # SQLite database (created at runtime, gitignored)
```

## Future Improvements

- Multi-user accounts with authentication and per-user libraries
- Prompt A/B testing with statistical significance across many runs
- Streaming responses in the Tester view
- Team workspaces with shared template libraries
- Prompt chaining / pipeline builder for multi-step agent workflows
- Additional providers (Mistral, Cohere, local models via Ollama)

## License

MIT - see [`LICENSE`](LICENSE).
