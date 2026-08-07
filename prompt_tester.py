"""
prompt_tester.py

Runs a single prompt against one AI provider, or against several providers
at once for side-by-side comparison. Delegates the actual network call to
ai_service.py and adds a lightweight output-quality heuristic for the
Comparison view.
"""
import re

import ai_service


def _quality_heuristic(output: str) -> float:
    """A rough 0-100 proxy for output quality used only for comparison ranking."""
    if not output or not output.strip():
        return 0.0
    words = len(re.findall(r"\b\w+\b", output))
    length_score = min(60, words / 3)               # reward substantive answers, capped
    structure_score = 20 if re.search(r"(^|\n)\s*([-*#]|\d+\.)", output) else 0
    sentences = [s for s in re.split(r"[.!?]+", output) if s.strip()]
    variety_score = 20 if len(sentences) >= 2 else 5
    return round(min(100, length_score + structure_score + variety_score), 1)


def run_single_test(provider: str, system_prompt: str, user_prompt: str, model: str | None,
                     temperature: float, max_tokens: int) -> dict:
    result = ai_service.call_provider(
        provider, system_prompt, user_prompt, model=model,
        temperature=temperature, max_tokens=max_tokens,
    )
    return result.as_dict()


def run_comparison(providers: list[str], system_prompt: str, user_prompt: str,
                    temperature: float, max_tokens: int) -> list[dict]:
    results = []
    for provider in providers:
        result = ai_service.call_provider(
            provider, system_prompt, user_prompt,
            temperature=temperature, max_tokens=max_tokens,
        )
        data = result.as_dict()
        data["quality_score"] = _quality_heuristic(result.output)
        results.append(data)
    return results
