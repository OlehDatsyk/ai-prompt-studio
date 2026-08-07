"""
Pydantic schemas used for request validation and response serialization.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


# ---------- Prompt ----------

class PromptBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    category: str = "General"
    tags: list[str] = []
    system_prompt: str = ""
    user_prompt: str = ""
    notes: str = ""
    target_model: str = ""
    favorite: bool = False


class PromptCreate(PromptBase):
    pass


class PromptUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[list[str]] = None
    system_prompt: Optional[str] = None
    user_prompt: Optional[str] = None
    notes: Optional[str] = None
    target_model: Optional[str] = None
    favorite: Optional[bool] = None
    version_note: Optional[str] = None


class PromptOut(BaseModel):
    id: str
    title: str
    category: str
    tags: list[str]
    system_prompt: str
    user_prompt: str
    notes: str
    target_model: str
    favorite: bool
    created_at: datetime
    updated_at: datetime
    version_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class PromptVersionOut(BaseModel):
    id: str
    version_number: int
    title: Optional[str] = None
    system_prompt: Optional[str] = None
    user_prompt: Optional[str] = None
    notes: str
    author: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- Templates ----------

class TemplateOut(BaseModel):
    id: str
    name: str
    category: str
    description: str
    system_prompt: str
    user_prompt: str
    is_builtin: bool

    model_config = ConfigDict(from_attributes=True)


class TemplateCreate(BaseModel):
    name: str
    category: str = "General"
    description: str = ""
    system_prompt: str = ""
    user_prompt: str = ""


# ---------- Generator ----------

class GenerateRequest(BaseModel):
    goal: str = Field(..., min_length=3)
    task_description: str = ""
    target_audience: str = ""
    expected_output: str = ""
    complexity: str = "Intermediate"  # Beginner | Intermediate | Advanced
    prompt_type: str = "System Prompt"
    category: str = "General"
    save: bool = False


class GenerateResponse(BaseModel):
    system_prompt: str
    user_prompt: str
    notes: str
    saved_prompt_id: Optional[str] = None


# ---------- Optimizer ----------

class OptimizeRequest(BaseModel):
    system_prompt: str = ""
    user_prompt: str = ""
    focus_areas: list[str] = []  # e.g. Clarity, Specificity, Structure
    prompt_id: Optional[str] = None


class OptimizeResponse(BaseModel):
    optimized_system_prompt: str
    optimized_user_prompt: str
    summary_of_changes: list[str]
    before_score: float
    after_score: float


# ---------- Tester ----------

class TestRequest(BaseModel):
    provider: str  # openai | anthropic | gemini
    model: Optional[str] = None
    system_prompt: str = ""
    user_prompt: str
    temperature: float = 0.7
    max_tokens: int = 1024
    prompt_id: Optional[str] = None


class TestResponse(BaseModel):
    provider: str
    model: str
    output: str
    latency_ms: int
    tokens_input: int
    tokens_output: int
    cost_estimate: float
    error: Optional[str] = None


# ---------- Comparison ----------

class CompareRequest(BaseModel):
    providers: list[str]  # subset of openai, anthropic, gemini
    system_prompt: str = ""
    user_prompt: str
    temperature: float = 0.7
    max_tokens: int = 1024
    prompt_id: Optional[str] = None


class CompareResult(BaseModel):
    provider: str
    model: str
    output: str
    latency_ms: int
    tokens_input: int
    tokens_output: int
    cost_estimate: float
    quality_score: float
    error: Optional[str] = None


class CompareResponse(BaseModel):
    results: list[CompareResult]


# ---------- Evaluator ----------

class EvaluateRequest(BaseModel):
    system_prompt: str = ""
    user_prompt: str = ""
    prompt_id: Optional[str] = None


class EvaluateResponse(BaseModel):
    clarity: float
    completeness: float
    specificity: float
    context_quality: float
    reliability: float
    overall_score: float
    feedback: str


# ---------- History ----------

class HistoryOut(BaseModel):
    id: str
    prompt_id: Optional[str]
    action: str
    provider: str
    model: str
    input_text: str
    output_text: str
    tokens_input: int
    tokens_output: int
    cost_estimate: float
    latency_ms: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- Settings ----------

class SettingsUpdate(BaseModel):
    default_provider: Optional[str] = None
    theme: Optional[str] = None


class SettingsOut(BaseModel):
    default_provider: str = "openai"
    theme: str = "dark"
    openai_configured: bool = False
    anthropic_configured: bool = False
    gemini_configured: bool = False
