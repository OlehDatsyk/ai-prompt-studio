"""
ai_service.py

Unified interface for calling OpenAI (Responses API), Anthropic Claude,
and Google Gemini. Every function returns a plain dict so callers never
need to know provider-specific response shapes.

All network/SDK errors are caught and returned as {"error": "..."} so a
missing API key or a transient failure never crashes a request.
"""
import time
from dataclasses import dataclass, field

from config import settings

# ----- Rough per-1K-token pricing (USD) for cost estimates ------------------
# These are illustrative estimates for the Prompt Studio UI, not guaranteed
# to match a provider's live pricing page.
PRICING = {
    "openai": {"input": 0.00015, "output": 0.0006},       # gpt-4o-mini class
    "anthropic": {"input": 0.004, "output": 0.020},        # claude-opus-5-6 ($4 / $20 per 1M)
    "gemini": {"input": 0.000075, "output": 0.0003},       # gemini-1.5-flash class
}


@dataclass
class AIResult:
    provider: str
    model: str
    output: str = ""
    tokens_input: int = 0
    tokens_output: int = 0
    latency_ms: int = 0
    cost_estimate: float = 0.0
    error: str | None = None

    def as_dict(self) -> dict:
        return {
            "provider": self.provider,
            "model": self.model,
            "output": self.output,
            "tokens_input": self.tokens_input,
            "tokens_output": self.tokens_output,
            "latency_ms": self.latency_ms,
            "cost_estimate": self.cost_estimate,
            "error": self.error,
        }


def _estimate_cost(provider: str, tokens_in: int, tokens_out: int) -> float:
    rates = PRICING.get(provider, {"input": 0.0, "output": 0.0})
    return round((tokens_in / 1000) * rates["input"] + (tokens_out / 1000) * rates["output"], 6)


def provider_status() -> dict:
    return {
        "openai": bool(settings.OPENAI_API_KEY),
        "anthropic": bool(settings.ANTHROPIC_API_KEY),
        "gemini": bool(settings.GOOGLE_API_KEY),
    }


def call_openai(system_prompt: str, user_prompt: str, model: str | None = None,
                 temperature: float = 0.7, max_tokens: int = 1024) -> AIResult:
    model = model or settings.OPENAI_DEFAULT_MODEL
    if not settings.OPENAI_API_KEY:
        return AIResult(provider="openai", model=model, error="OpenAI API key is not configured.")

    start = time.perf_counter()
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        response = client.responses.create(
            model=model,
            instructions=system_prompt or None,
            input=user_prompt,
            temperature=temperature,
            max_output_tokens=max_tokens,
        )
        latency_ms = int((time.perf_counter() - start) * 1000)

        output_text = getattr(response, "output_text", "") or ""
        usage = getattr(response, "usage", None)
        tokens_in = getattr(usage, "input_tokens", 0) if usage else 0
        tokens_out = getattr(usage, "output_tokens", 0) if usage else 0

        return AIResult(
            provider="openai",
            model=model,
            output=output_text,
            tokens_input=tokens_in,
            tokens_output=tokens_out,
            latency_ms=latency_ms,
            cost_estimate=_estimate_cost("openai", tokens_in, tokens_out),
        )
    except Exception as exc:  # noqa: BLE001
        latency_ms = int((time.perf_counter() - start) * 1000)
        return AIResult(provider="openai", model=model, latency_ms=latency_ms, error=str(exc))


# Current Claude models think before they answer, and the thinking counts
# toward max_tokens even though it is not returned. The studio's limits are
# sized for the visible answer, so never send less than this.
ANTHROPIC_MIN_MAX_TOKENS = 16000


def call_anthropic(system_prompt: str, user_prompt: str, model: str | None = None,
                    temperature: float = 0.7, max_tokens: int = 1024) -> AIResult:
    model = model or settings.ANTHROPIC_DEFAULT_MODEL
    if not settings.ANTHROPIC_API_KEY:
        return AIResult(provider="anthropic", model=model, error="Anthropic API key is not configured.")

    start = time.perf_counter()
    try:
        import anthropic
        # Thinking makes long answers slower than the SDK's default timeout suits.
        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY, timeout=120.0)

        # Current Claude models reject sampling parameters, so `temperature`
        # is not sent. "default" fallbacks let the API re-run a request that a
        # safety classifier declines on the model Anthropic recommends for it.
        response = client.beta.messages.create(
            model=model,
            system=system_prompt or "",
            messages=[{"role": "user", "content": user_prompt}],
            max_tokens=max(max_tokens, ANTHROPIC_MIN_MAX_TOKENS),
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        latency_ms = int((time.perf_counter() - start) * 1000)

        if response.stop_reason == "refusal":
            return AIResult(provider="anthropic", model=model, latency_ms=latency_ms,
                            error="Claude declined the request.")
        # Only text blocks hold the answer; a reply can also carry thinking blocks.
        output_text = "".join(
            block.text for block in response.content if getattr(block, "type", "") == "text"
        )
        if not output_text.strip():
            return AIResult(provider="anthropic", model=model, latency_ms=latency_ms,
                            error=f"Claude returned an empty response (stop reason: {response.stop_reason}).")
        tokens_in = response.usage.input_tokens if response.usage else 0
        tokens_out = response.usage.output_tokens if response.usage else 0

        return AIResult(
            provider="anthropic",
            model=model,
            output=output_text,
            tokens_input=tokens_in,
            tokens_output=tokens_out,
            latency_ms=latency_ms,
            cost_estimate=_estimate_cost("anthropic", tokens_in, tokens_out),
        )
    except Exception as exc:  # noqa: BLE001
        latency_ms = int((time.perf_counter() - start) * 1000)
        return AIResult(provider="anthropic", model=model, latency_ms=latency_ms, error=str(exc))


def call_gemini(system_prompt: str, user_prompt: str, model: str | None = None,
                 temperature: float = 0.7, max_tokens: int = 1024) -> AIResult:
    model = model or settings.GEMINI_DEFAULT_MODEL
    if not settings.GOOGLE_API_KEY:
        return AIResult(provider="gemini", model=model, error="Google Gemini API key is not configured.")

    start = time.perf_counter()
    try:
        import google.generativeai as genai
        genai.configure(api_key=settings.GOOGLE_API_KEY)

        gen_model = genai.GenerativeModel(
            model_name=model,
            system_instruction=system_prompt or None,
        )
        response = gen_model.generate_content(
            user_prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens,
            ),
        )
        latency_ms = int((time.perf_counter() - start) * 1000)

        output_text = response.text or ""
        usage = getattr(response, "usage_metadata", None)
        tokens_in = getattr(usage, "prompt_token_count", 0) if usage else 0
        tokens_out = getattr(usage, "candidates_token_count", 0) if usage else 0

        return AIResult(
            provider="gemini",
            model=model,
            output=output_text,
            tokens_input=tokens_in,
            tokens_output=tokens_out,
            latency_ms=latency_ms,
            cost_estimate=_estimate_cost("gemini", tokens_in, tokens_out),
        )
    except Exception as exc:  # noqa: BLE001
        latency_ms = int((time.perf_counter() - start) * 1000)
        return AIResult(provider="gemini", model=model, latency_ms=latency_ms, error=str(exc))


PROVIDER_FUNCS = {
    "openai": call_openai,
    "anthropic": call_anthropic,
    "gemini": call_gemini,
}


def call_provider(provider: str, system_prompt: str, user_prompt: str, model: str | None = None,
                   temperature: float = 0.7, max_tokens: int = 1024) -> AIResult:
    func = PROVIDER_FUNCS.get(provider)
    if not func:
        return AIResult(provider=provider, model=model or "", error=f"Unknown provider '{provider}'.")
    return func(system_prompt, user_prompt, model=model, temperature=temperature, max_tokens=max_tokens)
