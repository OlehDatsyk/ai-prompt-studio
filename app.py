"""
app.py

AI Prompt Studio - main FastAPI application.
Wires together the database, page routes, and the REST API used by the
vanilla-JS frontend in static/js/.
"""
import json
import logging
from datetime import datetime
from urllib.parse import quote

from fastapi import FastAPI, Depends, HTTPException, Request, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy.orm import Session
from sqlalchemy import or_

import ai_service
import models
import prompt_evaluator
import prompt_generator
import prompt_library
import prompt_optimizer
import prompt_tester
import schemas
from config import settings
from database import get_db, init_db, SessionLocal

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("prompt_studio")

app = FastAPI(
    title="AI Prompt Studio API",
    description="Backend API for creating, testing, optimizing, and evaluating AI prompts.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.on_event("startup")
def on_startup():
    init_db()
    db = SessionLocal()
    try:
        prompt_library.seed_builtin_templates(db)
    finally:
        db.close()
    logger.info("AI Prompt Studio started. Environment=%s", settings.ENVIRONMENT)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "An unexpected server error occurred."})


# ---------------------------------------------------------------------------
# Page routes
# ---------------------------------------------------------------------------

@app.get("/")
def landing_page(request: Request):
    return templates.TemplateResponse("landing.html", {"request": request})


@app.get("/app")
def app_shell(request: Request):
    return templates.TemplateResponse("app.html", {"request": request})


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "time": datetime.utcnow().isoformat(),
        "providers": ai_service.provider_status(),
    }


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

def _get_prompt_or_404(db: Session, prompt_id: str) -> models.Prompt:
    prompt = db.query(models.Prompt).filter(models.Prompt.id == prompt_id).first()
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found.")
    return prompt


@app.get("/api/prompts", response_model=list[schemas.PromptOut])
def list_prompts(
    db: Session = Depends(get_db),
    search: str | None = None,
    category: str | None = None,
    tag: str | None = None,
    favorite: bool | None = None,
    sort: str = "updated_desc",
):
    query = db.query(models.Prompt)
    if search:
        like = f"%{search}%"
        query = query.filter(or_(models.Prompt.title.ilike(like),
                                  models.Prompt.system_prompt.ilike(like),
                                  models.Prompt.user_prompt.ilike(like)))
    if category and category != "All":
        query = query.filter(models.Prompt.category == category)
    if favorite is not None:
        query = query.filter(models.Prompt.favorite == favorite)

    prompts = query.all()
    if tag:
        prompts = [p for p in prompts if tag in json.loads(p.tags or "[]")]

    reverse = "desc" in sort
    key = "created_at" if "created" in sort else "updated_at"
    prompts.sort(key=lambda p: getattr(p, key), reverse=reverse)

    return [prompt_library.prompt_to_dict(p) for p in prompts]


@app.post("/api/prompts", response_model=schemas.PromptOut)
def create_prompt(payload: schemas.PromptCreate, db: Session = Depends(get_db)):
    prompt = prompt_library.create_prompt(db, payload.model_dump())
    return prompt_library.prompt_to_dict(prompt)


@app.get("/api/prompts/{prompt_id}", response_model=schemas.PromptOut)
def get_prompt(prompt_id: str, db: Session = Depends(get_db)):
    prompt = _get_prompt_or_404(db, prompt_id)
    return prompt_library.prompt_to_dict(prompt)


@app.put("/api/prompts/{prompt_id}", response_model=schemas.PromptOut)
def update_prompt(prompt_id: str, payload: schemas.PromptUpdate, db: Session = Depends(get_db)):
    prompt = _get_prompt_or_404(db, prompt_id)
    data = payload.model_dump(exclude_unset=True)
    prompt = prompt_library.update_prompt(db, prompt, data)
    return prompt_library.prompt_to_dict(prompt)


@app.delete("/api/prompts/{prompt_id}")
def delete_prompt(prompt_id: str, db: Session = Depends(get_db)):
    prompt = _get_prompt_or_404(db, prompt_id)
    db.delete(prompt)
    db.commit()
    return {"deleted": True, "id": prompt_id}


@app.post("/api/prompts/{prompt_id}/duplicate", response_model=schemas.PromptOut)
def duplicate_prompt(prompt_id: str, db: Session = Depends(get_db)):
    prompt = _get_prompt_or_404(db, prompt_id)
    new_prompt = prompt_library.duplicate_prompt(db, prompt)
    return prompt_library.prompt_to_dict(new_prompt)


@app.get("/api/prompts/{prompt_id}/versions", response_model=list[schemas.PromptVersionOut])
def get_prompt_versions(prompt_id: str, db: Session = Depends(get_db)):
    prompt = _get_prompt_or_404(db, prompt_id)
    return prompt.versions


@app.post("/api/prompts/import", response_model=schemas.PromptOut)
def import_prompt(payload: dict, db: Session = Depends(get_db)):
    # The file comes from anywhere (an export, another tool, a hand edit), so
    # it goes through the same schema as a prompt created in the app. Without
    # that, a value of the wrong type was saved and then broke every listing.
    tags = payload.get("tags") or []
    if isinstance(tags, str):  # "email, sales"
        tags = [tag.strip() for tag in tags.split(",") if tag.strip()]
    data = {
        "title": payload.get("title") or "Imported Prompt",
        "category": payload.get("category") or "General",
        "tags": tags,
        "system_prompt": payload.get("system_prompt") or "",
        "user_prompt": payload.get("user_prompt") or "",
        "notes": payload.get("notes") or "",
        "target_model": payload.get("target_model") or "",
        "favorite": False,
    }
    try:
        prompt_in = schemas.PromptCreate.model_validate(data)
    except ValidationError as exc:
        problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        raise HTTPException(status_code=422, detail=f"Not a valid prompt file - {problems}")
    prompt = prompt_library.create_prompt(db, prompt_in.model_dump())
    return prompt_library.prompt_to_dict(prompt)


def _attachment(title: str, extension: str) -> str:
    """Content-Disposition for a download named after the prompt.

    Header values are sent as latin-1, so a title such as "Café" or
    "Промпт" can't go into filename="..." as is. Browsers use the UTF-8
    filename* (RFC 6266 / RFC 5987); filename="..." is an ASCII fallback.
    """
    name = "".join(c if c.isalnum() or c in "-_ " else "_" for c in title).strip()
    if not any(c.isalnum() for c in name):
        name = "prompt"
    fallback = "".join(c if c.isascii() else "_" for c in name)
    if not any(c.isalnum() for c in fallback):
        fallback = "prompt"
    return (f'attachment; filename="{fallback}.{extension}"; '
            f"filename*=UTF-8''{quote(f'{name}.{extension}', safe='')}")


@app.get("/api/prompts/{prompt_id}/export")
def export_prompt(prompt_id: str, format: str = Query("md", pattern="^(md|txt|json|pdf)$"),
                   db: Session = Depends(get_db)):
    prompt = _get_prompt_or_404(db, prompt_id)

    if format == "md":
        content = prompt_library.export_markdown(prompt)
        return Response(content=content, media_type="text/markdown",
                         headers={"Content-Disposition": _attachment(prompt.title, "md")})
    if format == "txt":
        content = prompt_library.export_txt(prompt)
        return Response(content=content, media_type="text/plain",
                         headers={"Content-Disposition": _attachment(prompt.title, "txt")})
    if format == "json":
        content = json.dumps(prompt_library.export_json(prompt), indent=2, default=str)
        return Response(content=content, media_type="application/json",
                         headers={"Content-Disposition": _attachment(prompt.title, "json")})
    if format == "pdf":
        content = prompt_library.export_pdf(prompt)
        return Response(content=content, media_type="application/pdf",
                         headers={"Content-Disposition": _attachment(prompt.title, "pdf")})
    raise HTTPException(status_code=400, detail="Unsupported export format.")


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------

@app.get("/api/templates", response_model=list[schemas.TemplateOut])
def list_templates(db: Session = Depends(get_db), category: str | None = None, search: str | None = None):
    query = db.query(models.Template)
    if category and category != "All":
        query = query.filter(models.Template.category == category)
    if search:
        like = f"%{search}%"
        query = query.filter(or_(models.Template.name.ilike(like), models.Template.description.ilike(like)))
    return query.order_by(models.Template.category, models.Template.name).all()


@app.post("/api/templates", response_model=schemas.TemplateOut)
def create_template(payload: schemas.TemplateCreate, db: Session = Depends(get_db)):
    template = models.Template(**payload.model_dump(), is_builtin=False)
    db.add(template)
    db.commit()
    db.refresh(template)
    return template


@app.delete("/api/templates/{template_id}")
def delete_template(template_id: str, db: Session = Depends(get_db)):
    template = db.query(models.Template).filter(models.Template.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found.")
    if template.is_builtin:
        raise HTTPException(status_code=400, detail="Built-in templates cannot be deleted.")
    db.delete(template)
    db.commit()
    return {"deleted": True, "id": template_id}


@app.post("/api/templates/{template_id}/use", response_model=schemas.PromptOut)
def use_template(template_id: str, db: Session = Depends(get_db)):
    template = db.query(models.Template).filter(models.Template.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found.")
    prompt = prompt_library.create_prompt(db, {
        "title": template.name,
        "category": template.category,
        "tags": ["from-template"],
        "system_prompt": template.system_prompt,
        "user_prompt": template.user_prompt,
        "notes": f"Created from template: {template.name}",
    })
    return prompt_library.prompt_to_dict(prompt)


# ---------------------------------------------------------------------------
# Generator / Optimizer / Evaluator
# ---------------------------------------------------------------------------

@app.post("/api/generate", response_model=schemas.GenerateResponse)
def generate(payload: schemas.GenerateRequest, db: Session = Depends(get_db)):
    result = prompt_generator.generate_prompt_pair(
        goal=payload.goal, task_description=payload.task_description,
        target_audience=payload.target_audience, expected_output=payload.expected_output,
        complexity=payload.complexity, prompt_type=payload.prompt_type, category=payload.category,
    )

    saved_id = None
    if payload.save:
        prompt = prompt_library.create_prompt(db, {
            "title": payload.goal[:80],
            "category": payload.category,
            "tags": [payload.prompt_type.lower().replace(" ", "-")],
            "system_prompt": result["system_prompt"],
            "user_prompt": result["user_prompt"],
            "notes": result["notes"],
        })
        saved_id = prompt.id

    db.add(models.HistoryEntry(
        prompt_id=saved_id, action="generate", provider="", model="",
        input_text=payload.goal, output_text=result["system_prompt"][:2000],
    ))
    db.commit()

    return {**result, "saved_prompt_id": saved_id}


@app.post("/api/optimize", response_model=schemas.OptimizeResponse)
def optimize(payload: schemas.OptimizeRequest, db: Session = Depends(get_db)):
    system_prompt, user_prompt = payload.system_prompt, payload.user_prompt

    if payload.prompt_id and not (system_prompt or user_prompt):
        prompt = _get_prompt_or_404(db, payload.prompt_id)
        system_prompt, user_prompt = prompt.system_prompt, prompt.user_prompt

    if not system_prompt.strip() and not user_prompt.strip():
        raise HTTPException(status_code=400, detail="Provide a system_prompt, user_prompt, or prompt_id to optimize.")

    result = prompt_optimizer.optimize_prompt(system_prompt, user_prompt, payload.focus_areas)

    db.add(models.HistoryEntry(
        prompt_id=payload.prompt_id, action="optimize", provider="", model="",
        input_text=(system_prompt + "\n" + user_prompt)[:2000],
        output_text=result["optimized_system_prompt"][:2000],
    ))
    db.commit()

    return result


@app.post("/api/evaluate", response_model=schemas.EvaluateResponse)
def evaluate(payload: schemas.EvaluateRequest, db: Session = Depends(get_db)):
    system_prompt, user_prompt = payload.system_prompt, payload.user_prompt

    if payload.prompt_id and not (system_prompt or user_prompt):
        prompt = _get_prompt_or_404(db, payload.prompt_id)
        system_prompt, user_prompt = prompt.system_prompt, prompt.user_prompt

    if not system_prompt.strip() and not user_prompt.strip():
        raise HTTPException(status_code=400, detail="Provide a system_prompt, user_prompt, or prompt_id to evaluate.")

    result = prompt_evaluator.evaluate_prompt(system_prompt, user_prompt)

    if payload.prompt_id:
        db.add(models.Evaluation(prompt_id=payload.prompt_id, **result))

    db.add(models.HistoryEntry(
        prompt_id=payload.prompt_id, action="evaluate", provider="", model="",
        input_text=(system_prompt + "\n" + user_prompt)[:2000],
        output_text=f"Overall score: {result['overall_score']}",
    ))
    db.commit()

    return result


# ---------------------------------------------------------------------------
# Tester / Comparison
# ---------------------------------------------------------------------------

@app.post("/api/test", response_model=schemas.TestResponse)
def test_prompt(payload: schemas.TestRequest, db: Session = Depends(get_db)):
    system_prompt = payload.system_prompt
    user_prompt = payload.user_prompt

    if payload.prompt_id and not system_prompt:
        prompt = _get_prompt_or_404(db, payload.prompt_id)
        system_prompt = prompt.system_prompt

    result = prompt_tester.run_single_test(
        payload.provider, system_prompt, user_prompt, payload.model,
        payload.temperature, payload.max_tokens,
    )

    db.add(models.HistoryEntry(
        prompt_id=payload.prompt_id, action="test", provider=result["provider"], model=result["model"],
        input_text=user_prompt[:2000], output_text=(result.get("output") or "")[:2000],
        tokens_input=result["tokens_input"], tokens_output=result["tokens_output"],
        cost_estimate=result["cost_estimate"], latency_ms=result["latency_ms"],
    ))
    db.commit()

    return result


@app.post("/api/compare", response_model=schemas.CompareResponse)
def compare_prompt(payload: schemas.CompareRequest, db: Session = Depends(get_db)):
    system_prompt = payload.system_prompt
    user_prompt = payload.user_prompt

    if payload.prompt_id and not system_prompt:
        prompt = _get_prompt_or_404(db, payload.prompt_id)
        system_prompt = prompt.system_prompt

    results = prompt_tester.run_comparison(
        payload.providers, system_prompt, user_prompt, payload.temperature, payload.max_tokens,
    )

    for r in results:
        db.add(models.HistoryEntry(
            prompt_id=payload.prompt_id, action="compare", provider=r["provider"], model=r["model"],
            input_text=user_prompt[:2000], output_text=(r.get("output") or "")[:2000],
            tokens_input=r["tokens_input"], tokens_output=r["tokens_output"],
            cost_estimate=r["cost_estimate"], latency_ms=r["latency_ms"],
        ))
    db.commit()

    return {"results": results}


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------

@app.get("/api/history", response_model=list[schemas.HistoryOut])
def list_history(db: Session = Depends(get_db), action: str | None = None,
                  prompt_id: str | None = None, limit: int = 100):
    query = db.query(models.HistoryEntry)
    if action:
        query = query.filter(models.HistoryEntry.action == action)
    if prompt_id:
        query = query.filter(models.HistoryEntry.prompt_id == prompt_id)
    return query.order_by(models.HistoryEntry.created_at.desc()).limit(limit).all()


@app.delete("/api/history/{entry_id}")
def delete_history_entry(entry_id: str, db: Session = Depends(get_db)):
    entry = db.query(models.HistoryEntry).filter(models.HistoryEntry.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="History entry not found.")
    db.delete(entry)
    db.commit()
    return {"deleted": True, "id": entry_id}


@app.delete("/api/history")
def clear_history(db: Session = Depends(get_db)):
    count = db.query(models.HistoryEntry).delete()
    db.commit()
    return {"deleted_count": count}


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

def _get_setting(db: Session, key: str, default: str) -> str:
    row = db.query(models.AppSettings).filter(models.AppSettings.key == key).first()
    return row.value if row else default


@app.get("/api/settings", response_model=schemas.SettingsOut)
def get_settings(db: Session = Depends(get_db)):
    status = ai_service.provider_status()
    return {
        "default_provider": _get_setting(db, "default_provider", "openai"),
        "theme": _get_setting(db, "theme", "dark"),
        "openai_configured": status["openai"],
        "anthropic_configured": status["anthropic"],
        "gemini_configured": status["gemini"],
    }


@app.put("/api/settings", response_model=schemas.SettingsOut)
def update_settings(payload: schemas.SettingsUpdate, db: Session = Depends(get_db)):
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        if value is None:
            continue
        row = db.query(models.AppSettings).filter(models.AppSettings.key == key).first()
        if row:
            row.value = str(value)
        else:
            db.add(models.AppSettings(key=key, value=str(value)))
    db.commit()
    return get_settings(db)


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@app.get("/api/dashboard/stats")
def dashboard_stats(db: Session = Depends(get_db)):
    total_prompts = db.query(models.Prompt).count()
    total_templates = db.query(models.Template).count()
    total_tests = db.query(models.HistoryEntry).filter(models.HistoryEntry.action.in_(["test", "compare"])).count()
    favorites = db.query(models.Prompt).filter(models.Prompt.favorite == True).count()  # noqa: E712

    categories = {}
    for (cat,) in db.query(models.Prompt.category).all():
        categories[cat] = categories.get(cat, 0) + 1

    recent = db.query(models.HistoryEntry).order_by(models.HistoryEntry.created_at.desc()).limit(8).all()
    recent_prompts = db.query(models.Prompt).order_by(models.Prompt.updated_at.desc()).limit(6).all()

    total_cost = sum(h.cost_estimate for h in db.query(models.HistoryEntry).all())

    return {
        "total_prompts": total_prompts,
        "total_templates": total_templates,
        "total_tests": total_tests,
        "favorites": favorites,
        "categories": categories,
        "total_cost_estimate": round(total_cost, 4),
        "recent_history": [schemas.HistoryOut.model_validate(h).model_dump() for h in recent],
        "recent_prompts": [prompt_library.prompt_to_dict(p) for p in recent_prompts],
        "providers": ai_service.provider_status(),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=settings.PORT, reload=settings.ENVIRONMENT == "development")
