"""
SQLAlchemy ORM models for AI Prompt Studio.
"""
import uuid
from datetime import datetime

from sqlalchemy import Column, String, Text, Boolean, Integer, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from database import Base


def gen_id() -> str:
    return uuid.uuid4().hex[:12]


class Prompt(Base):
    __tablename__ = "prompts"

    id = Column(String, primary_key=True, default=gen_id)
    title = Column(String, nullable=False)
    category = Column(String, default="General", index=True)
    tags = Column(Text, default="[]")  # JSON-encoded list of strings
    system_prompt = Column(Text, default="")
    user_prompt = Column(Text, default="")
    notes = Column(Text, default="")
    target_model = Column(String, default="")
    favorite = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    versions = relationship("PromptVersion", back_populates="prompt", cascade="all, delete-orphan", order_by="desc(PromptVersion.version_number)")
    history = relationship("HistoryEntry", back_populates="prompt", cascade="all, delete-orphan")
    evaluations = relationship("Evaluation", back_populates="prompt", cascade="all, delete-orphan")


class PromptVersion(Base):
    __tablename__ = "prompt_versions"

    id = Column(String, primary_key=True, default=gen_id)
    prompt_id = Column(String, ForeignKey("prompts.id"), nullable=False)
    version_number = Column(Integer, nullable=False)
    title = Column(String)
    system_prompt = Column(Text)
    user_prompt = Column(Text)
    notes = Column(Text, default="")
    author = Column(String, default="You")
    created_at = Column(DateTime, default=datetime.utcnow)

    prompt = relationship("Prompt", back_populates="versions")


class Template(Base):
    __tablename__ = "templates"

    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String, nullable=False)
    category = Column(String, index=True, default="General")
    description = Column(Text, default="")
    system_prompt = Column(Text, default="")
    user_prompt = Column(Text, default="")
    is_builtin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class HistoryEntry(Base):
    __tablename__ = "history"

    id = Column(String, primary_key=True, default=gen_id)
    prompt_id = Column(String, ForeignKey("prompts.id"), nullable=True)
    action = Column(String, nullable=False)  # generate | optimize | test | compare | evaluate
    provider = Column(String, default="")    # openai | anthropic | gemini
    model = Column(String, default="")
    input_text = Column(Text, default="")
    output_text = Column(Text, default="")
    tokens_input = Column(Integer, default=0)
    tokens_output = Column(Integer, default=0)
    cost_estimate = Column(Float, default=0.0)
    latency_ms = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    prompt = relationship("Prompt", back_populates="history")


class Evaluation(Base):
    __tablename__ = "evaluations"

    id = Column(String, primary_key=True, default=gen_id)
    prompt_id = Column(String, ForeignKey("prompts.id"), nullable=True)
    clarity = Column(Float, default=0.0)
    completeness = Column(Float, default=0.0)
    specificity = Column(Float, default=0.0)
    context_quality = Column(Float, default=0.0)
    reliability = Column(Float, default=0.0)
    overall_score = Column(Float, default=0.0)
    feedback = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    prompt = relationship("Prompt", back_populates="evaluations")


class AppSettings(Base):
    __tablename__ = "app_settings"

    key = Column(String, primary_key=True)
    value = Column(Text, default="")
