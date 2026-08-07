"""
prompt_evaluator.py

Deterministic, heuristic-based prompt quality scoring so evaluation works
without calling any external AI provider. Scores five dimensions on a
0-100 scale:

  - Clarity            : sentence structure, vague-word density
  - Completeness       : presence of role, task, output format, constraints
  - Specificity        : concrete nouns/numbers vs vague qualifiers
  - Context Quality     : background/context section present and non-trivial
  - Reliability         : presence of guardrails (don't-guess / cite / verify)
"""
import re

VAGUE_WORDS = {
    "stuff", "things", "somehow", "maybe", "kind of", "sort of", "etc",
    "good", "nice", "better", "some", "various", "several", "a lot",
}

ROLE_MARKERS = ["you are", "act as", "your role", "as a"]
OUTPUT_MARKERS = ["output", "format", "respond with", "return", "structure"]
CONSTRAINT_MARKERS = ["do not", "never", "must", "only", "avoid", "constraint"]
RELIABILITY_MARKERS = ["do not fabricate", "if you are not certain", "do not guess",
                       "cite", "source", "verify", "if unsure", "ask a clarifying question"]
CONTEXT_MARKERS = ["context", "background", "audience", "given that"]


def _word_count(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def _score_clarity(text: str) -> float:
    if not text.strip():
        return 0.0
    sentences = [s for s in re.split(r"[.!?\n]+", text) if s.strip()]
    if not sentences:
        return 20.0
    avg_len = sum(_word_count(s) for s in sentences) / len(sentences)
    # Ideal average sentence length: 8-22 words
    length_score = 100 - min(100, abs(avg_len - 15) * 4)
    vague_hits = sum(text.lower().count(w) for w in VAGUE_WORDS)
    vague_penalty = min(40, vague_hits * 8)
    has_structure = 10 if re.search(r"(^|\n)\s*([-*#]|\d+\.)", text) else 0
    score = max(0, min(100, length_score - vague_penalty + has_structure))
    return round(score, 1)


def _score_completeness(text: str) -> float:
    if not text.strip():
        return 0.0
    low = text.lower()
    checks = [
        any(m in low for m in ROLE_MARKERS),
        any(m in low for m in OUTPUT_MARKERS),
        any(m in low for m in CONSTRAINT_MARKERS),
        _word_count(text) > 25,
        any(m in low for m in CONTEXT_MARKERS),
    ]
    return round((sum(checks) / len(checks)) * 100, 1)


def _score_specificity(text: str) -> float:
    if not text.strip():
        return 0.0
    low = text.lower()
    numbers = len(re.findall(r"\b\d+\b", text))
    vague_hits = sum(low.count(w) for w in VAGUE_WORDS)
    concrete_bonus = min(30, numbers * 10)
    length_bonus = min(30, _word_count(text) / 5)
    vague_penalty = min(50, vague_hits * 10)
    score = 40 + concrete_bonus + length_bonus - vague_penalty
    return round(max(0, min(100, score)), 1)


def _score_context(text: str) -> float:
    if not text.strip():
        return 0.0
    low = text.lower()
    has_context_section = any(m in low for m in CONTEXT_MARKERS)
    length_bonus = min(40, _word_count(text) / 4)
    score = (40 if has_context_section else 10) + length_bonus
    return round(max(0, min(100, score)), 1)


def _score_reliability(text: str) -> float:
    if not text.strip():
        return 0.0
    low = text.lower()
    hits = sum(1 for m in RELIABILITY_MARKERS if m in low)
    score = min(100, hits * 25 + 15)
    return round(score, 1)


def _feedback(clarity, completeness, specificity, context_quality, reliability) -> str:
    tips = []
    if clarity < 60:
        tips.append("Shorten long sentences and cut vague qualifiers (e.g. 'good', 'various') for clearer instructions.")
    if completeness < 60:
        tips.append("Add a clear role assignment, explicit output format, and at least one constraint.")
    if specificity < 60:
        tips.append("Replace vague terms with concrete details, numbers, or named examples.")
    if context_quality < 60:
        tips.append("Add a short context/background section so the model understands the situation, not just the task.")
    if reliability < 60:
        tips.append("Add guardrails such as 'do not fabricate information' or 'ask a clarifying question if unsure'.")
    if not tips:
        tips.append("This prompt is well-structured. Consider adding a concrete example (few-shot) to push quality further.")
    return " ".join(tips)


def evaluate_prompt(system_prompt: str, user_prompt: str) -> dict:
    combined = f"{system_prompt}\n{user_prompt}"
    clarity = _score_clarity(combined)
    completeness = _score_completeness(combined)
    specificity = _score_specificity(combined)
    context_quality = _score_context(combined)
    reliability = _score_reliability(combined)
    overall = round((clarity + completeness + specificity + context_quality + reliability) / 5, 1)
    feedback = _feedback(clarity, completeness, specificity, context_quality, reliability)
    return {
        "clarity": clarity,
        "completeness": completeness,
        "specificity": specificity,
        "context_quality": context_quality,
        "reliability": reliability,
        "overall_score": overall,
        "feedback": feedback,
    }
