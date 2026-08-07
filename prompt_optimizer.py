"""
prompt_optimizer.py

Analyzes a prompt (system + user) and rewrites it to improve clarity,
specificity, structure, and reliability, using the same heuristics as
prompt_evaluator.py to measure before/after quality.

This is a deterministic rewrite engine: it augments the prompt with
missing structural sections rather than trying to rephrase content it
can't understand semantically. This keeps behavior predictable and
means the Optimizer works with no AI provider key configured.
"""
import re

from prompt_evaluator import evaluate_prompt, ROLE_MARKERS, OUTPUT_MARKERS, CONSTRAINT_MARKERS, RELIABILITY_MARKERS, CONTEXT_MARKERS

VAGUE_REPLACEMENTS = {
    r"\bstuff\b": "the specified material",
    r"\bthings\b": "the relevant items",
    r"\ba lot of\b": "a substantial amount of",
    r"\bkind of\b": "",
    r"\bsort of\b": "",
    r"\bsomehow\b": "using a clearly stated method",
    r"\bmaybe\b": "if applicable,",
    r"\bgood\b": "high-quality",
    r"\bnice\b": "well-structured",
}


def _clean_vague_language(text: str) -> tuple[str, list[str]]:
    changes = []
    new_text = text
    for pattern, replacement in VAGUE_REPLACEMENTS.items():
        if re.search(pattern, new_text, flags=re.IGNORECASE):
            new_text = re.sub(pattern, replacement, new_text, flags=re.IGNORECASE)
            changes.append(f"Replaced vague language matching '{pattern.strip(chr(92)+'b')}' with more precise wording.")
    new_text = re.sub(r"[ \t]{2,}", " ", new_text)
    return new_text.strip(), changes


def _ensure_role(text: str, changes: list[str]) -> str:
    low = text.lower()
    if not any(m in low for m in ROLE_MARKERS):
        text = "You are an expert assistant for this task.\n\n" + text
        changes.append("Added an explicit role assignment at the start of the prompt.")
    return text


def _ensure_output_format(text: str, changes: list[str]) -> str:
    low = text.lower()
    if not any(m in low for m in OUTPUT_MARKERS):
        text = text.rstrip() + (
            "\n\n## Output Requirements\n"
            "Respond with a clearly structured answer using headings or bullet points "
            "where useful."
        )
        changes.append("Added a missing Output Requirements section.")
    return text


def _ensure_constraints(text: str, changes: list[str]) -> str:
    low = text.lower()
    if not any(m in low for m in CONSTRAINT_MARKERS):
        text = text.rstrip() + (
            "\n\n## Constraints\n"
            "- Stay strictly within the scope of the task.\n"
            "- Do not include filler or unnecessary repetition."
        )
        changes.append("Added a Constraints section to tighten scope and reduce filler output.")
    return text


def _ensure_reliability(text: str, changes: list[str]) -> str:
    low = text.lower()
    if not any(m in low for m in RELIABILITY_MARKERS):
        text = text.rstrip() + (
            "\n\n## Reliability\n"
            "- Do not fabricate facts, sources, or data.\n"
            "- If you are not certain, say so explicitly instead of guessing."
        )
        changes.append("Added reliability guardrails (no fabrication, flag uncertainty).")
    return text


def _ensure_context(text: str, changes: list[str], has_dedicated_user_prompt: bool) -> str:
    low = text.lower()
    if not any(m in low for m in CONTEXT_MARKERS) and not has_dedicated_user_prompt:
        text = text.rstrip() + (
            "\n\n## Context\n"
            "(Add relevant background information here so the model understands the "
            "situation, not just the isolated task.)"
        )
        changes.append("Added a placeholder Context section - fill in real background details.")
    return text


def _tighten_structure(text: str, changes: list[str]) -> str:
    # Collapse 3+ blank lines, ensure headings have blank line before them
    new_text = re.sub(r"\n{3,}", "\n\n", text)
    if new_text != text:
        changes.append("Cleaned up excess blank lines for tighter structure.")
    return new_text.strip()


def optimize_prompt(system_prompt: str, user_prompt: str, focus_areas: list[str] | None = None) -> dict:
    focus_areas = [f.lower() for f in (focus_areas or [])]
    before = evaluate_prompt(system_prompt, user_prompt)

    changes: list[str] = []
    optimized_system = system_prompt or ""
    optimized_user = user_prompt or ""

    if optimized_system.strip():
        optimized_system, vague_changes = _clean_vague_language(optimized_system)
        changes += vague_changes
        if not focus_areas or "clarity" in focus_areas or "structure" in focus_areas:
            optimized_system = _ensure_role(optimized_system, changes)
        if not focus_areas or "structure" in focus_areas or "output quality" in focus_areas:
            optimized_system = _ensure_output_format(optimized_system, changes)
        if not focus_areas or "reliability" in focus_areas or "consistency" in focus_areas:
            optimized_system = _ensure_constraints(optimized_system, changes)
            optimized_system = _ensure_reliability(optimized_system, changes)
        if not focus_areas or "accuracy" in focus_areas or "specificity" in focus_areas:
            optimized_system = _ensure_context(optimized_system, changes, bool(optimized_user.strip()))
        optimized_system = _tighten_structure(optimized_system, changes)

    if optimized_user.strip():
        optimized_user, vague_changes_u = _clean_vague_language(optimized_user)
        changes += vague_changes_u
        optimized_user = _tighten_structure(optimized_user, changes)

    if not changes:
        changes.append("No structural issues detected - prompt already follows solid prompt-engineering practices.")

    after = evaluate_prompt(optimized_system, optimized_user)

    # de-duplicate change descriptions while preserving order
    seen = set()
    unique_changes = []
    for c in changes:
        if c not in seen:
            seen.add(c)
            unique_changes.append(c)

    return {
        "optimized_system_prompt": optimized_system,
        "optimized_user_prompt": optimized_user,
        "summary_of_changes": unique_changes,
        "before_score": before["overall_score"],
        "after_score": after["overall_score"],
    }
