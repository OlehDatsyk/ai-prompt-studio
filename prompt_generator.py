"""
prompt_generator.py

Builds professional, structured prompts (system / user / assistant / agent /
workflow / RAG / function-calling) from a short brief: goal, task
description, target audience, expected output, and complexity level.

This is a deterministic prompt-engineering engine (no external API call
required) so the Generator works even when no AI provider key is configured.
It applies well-established prompt engineering patterns: role assignment,
context framing, explicit task decomposition, output-format constraints,
and complexity-appropriate reasoning instructions.
"""

COMPLEXITY_GUIDANCE = {
    "Beginner": (
        "Keep the language simple and avoid jargon. Explain any necessary "
        "terminology in plain words and prefer short, direct sentences."
    ),
    "Intermediate": (
        "Assume working familiarity with the subject. Be precise, but you "
        "may use standard domain terminology without redefining it."
    ),
    "Advanced": (
        "Assume expert-level familiarity with the subject. Be technically "
        "precise, favor depth over hand-holding, and surface edge cases "
        "and trade-offs where relevant."
    ),
}


def _build_role_line(goal: str, category: str) -> str:
    return f"You are a highly skilled {category.lower()} specialist. Your job is to {goal.strip().rstrip('.')}."


def _build_context_block(task_description: str, target_audience: str) -> list[str]:
    lines = []
    if task_description:
        lines.append(f"## Context\n{task_description.strip()}")
    if target_audience:
        lines.append(f"## Audience\nYour output is intended for: {target_audience.strip()}.")
    return lines


def _build_output_block(expected_output: str) -> str:
    if expected_output:
        return f"## Output Requirements\n{expected_output.strip()}"
    return (
        "## Output Requirements\n"
        "Respond with a clear, well-structured answer. Use headings or bullet "
        "points where they improve readability."
    )


def _build_instructions_block(complexity: str) -> str:
    guidance = COMPLEXITY_GUIDANCE.get(complexity, COMPLEXITY_GUIDANCE["Intermediate"])
    return (
        "## Instructions\n"
        f"- {guidance}\n"
        "- Think step by step internally before answering, but only present the final, "
        "well-organized result unless the user explicitly asks to see your reasoning.\n"
        "- If the request is ambiguous or missing information you need, state your "
        "assumption explicitly and proceed rather than stalling.\n"
        "- Never fabricate facts, sources, or data. If you are not certain, say so."
    )


def _build_constraints_block() -> str:
    return (
        "## Constraints\n"
        "- Stay strictly within the scope of the task described above.\n"
        "- Do not include filler, disclaimers, or meta-commentary about being an AI.\n"
        "- Keep the response focused and avoid unnecessary repetition."
    )


def generate_system_prompt(goal, task_description, target_audience, expected_output, complexity, category) -> str:
    parts = [_build_role_line(goal, category)]
    parts += _build_context_block(task_description, target_audience)
    parts.append(_build_instructions_block(complexity))
    parts.append(_build_output_block(expected_output))
    parts.append(_build_constraints_block())
    return "\n\n".join(parts)


def generate_user_prompt(goal, task_description, expected_output) -> str:
    lines = [f"Please help me with the following: {goal.strip().rstrip('.')}."]
    if task_description:
        lines.append(f"\nHere is the relevant context:\n{task_description.strip()}")
    if expected_output:
        lines.append(f"\nThe output should: {expected_output.strip()}")
    return "\n".join(lines)


def generate_assistant_prompt(goal, expected_output) -> str:
    return (
        f"Understood. I will {goal.strip().rstrip('.')}, and I will "
        f"deliver it in the format you specified"
        + (f": {expected_output.strip()}." if expected_output else ".")
        + " I will ask a clarifying question only if the request cannot be "
        "reasonably completed without one."
    )


def generate_agent_prompt(goal, task_description, expected_output, complexity) -> str:
    guidance = COMPLEXITY_GUIDANCE.get(complexity, COMPLEXITY_GUIDANCE["Intermediate"])
    return (
        f"You are an autonomous agent responsible for: {goal.strip().rstrip('.')}.\n\n"
        "## Operating Loop\n"
        "1. Plan: break the goal into concrete sub-tasks before acting.\n"
        "2. Act: use the tools available to you to complete each sub-task.\n"
        "3. Observe: check the result of each tool call before moving on.\n"
        "4. Reflect: if a step fails or returns unexpected data, revise the plan "
        "instead of repeating the same action.\n"
        "5. Report: summarize what was done and the final outcome.\n\n"
        f"## Context\n{task_description.strip() if task_description else 'No additional context provided.'}\n\n"
        f"## Guidance\n{guidance}\n\n"
        "## Constraints\n"
        "- Never take an irreversible or destructive action without explicit confirmation.\n"
        "- Stop and ask for help if you are blocked after two reasonable attempts.\n"
        f"## Output\n{expected_output.strip() if expected_output else 'Provide a concise final report of actions taken and results.'}"
    )


def generate_workflow_prompt(goal, task_description, expected_output) -> str:
    return (
        f"# Workflow: {goal.strip().rstrip('.')}\n\n"
        "## Stages\n"
        "1. **Intake** - Parse the incoming request and confirm required inputs are present.\n"
        "2. **Processing** - " + (task_description.strip() if task_description else "Execute the core task.") + "\n"
        "3. **Validation** - Check the result against the output requirements before returning it.\n"
        "4. **Delivery** - Return the final result in the specified format.\n\n"
        f"## Output Format\n{expected_output.strip() if expected_output else 'Structured, ready to hand off to the next stage.'}\n\n"
        "## Failure Handling\n"
        "If any stage cannot be completed, report exactly which stage failed and why, "
        "rather than silently skipping it."
    )


def generate_rag_prompt(goal, task_description, expected_output) -> str:
    return (
        f"You are a retrieval-augmented assistant. Your task: {goal.strip().rstrip('.')}.\n\n"
        "## Context Documents\n"
        "{{retrieved_context}}\n\n"
        "## Question\n"
        "{{user_question}}\n\n"
        "## Instructions\n"
        "- Answer using ONLY the information in the context documents above.\n"
        "- If the answer is not contained in the context, say so explicitly instead "
        "of guessing or using outside knowledge.\n"
        "- Cite which part of the context supports each claim (e.g. 'Source 2').\n"
        + (f"- Additional task context: {task_description.strip()}\n" if task_description else "")
        + f"\n## Output Format\n{expected_output.strip() if expected_output else 'A direct answer followed by a short list of cited sources.'}"
    )


def generate_function_calling_prompt(goal, task_description, expected_output) -> str:
    return (
        f"You are an assistant that can call external functions to: {goal.strip().rstrip('.')}.\n\n"
        "## Available Tools\n"
        "{{tool_definitions}}\n\n"
        "## Instructions\n"
        "- Only call a function when it is necessary to complete the user's request.\n"
        "- Choose the single most appropriate function; do not call multiple functions "
        "speculatively.\n"
        "- Populate every required parameter. Never invent a parameter value you were "
        "not given or cannot reasonably infer - ask the user instead.\n"
        "- After receiving a function result, use it to compose your final answer; do "
        "not repeat the raw function output verbatim unless asked to.\n"
        + (f"\n## Context\n{task_description.strip()}\n" if task_description else "")
        + f"\n## Output Format\n{expected_output.strip() if expected_output else 'A natural-language answer grounded in the function result.'}"
    )


GENERATORS = {
    "System Prompt": lambda **kw: generate_system_prompt(
        kw["goal"], kw["task_description"], kw["target_audience"], kw["expected_output"], kw["complexity"], kw["category"]
    ),
    "User Prompt": lambda **kw: generate_user_prompt(kw["goal"], kw["task_description"], kw["expected_output"]),
    "Assistant Prompt": lambda **kw: generate_assistant_prompt(kw["goal"], kw["expected_output"]),
    "Agent Prompt": lambda **kw: generate_agent_prompt(kw["goal"], kw["task_description"], kw["expected_output"], kw["complexity"]),
    "Workflow Prompt": lambda **kw: generate_workflow_prompt(kw["goal"], kw["task_description"], kw["expected_output"]),
    "RAG Prompt": lambda **kw: generate_rag_prompt(kw["goal"], kw["task_description"], kw["expected_output"]),
    "Function Calling Prompt": lambda **kw: generate_function_calling_prompt(kw["goal"], kw["task_description"], kw["expected_output"]),
}


def generate_prompt_pair(goal: str, task_description: str, target_audience: str,
                          expected_output: str, complexity: str, prompt_type: str, category: str) -> dict:
    """Returns a dict with system_prompt, user_prompt, and notes."""
    kwargs = dict(
        goal=goal, task_description=task_description, target_audience=target_audience,
        expected_output=expected_output, complexity=complexity, category=category,
    )
    builder = GENERATORS.get(prompt_type, GENERATORS["System Prompt"])
    primary_output = builder(**kwargs)

    if prompt_type == "System Prompt":
        system_prompt = primary_output
        user_prompt = generate_user_prompt(goal, task_description, expected_output)
    elif prompt_type == "User Prompt":
        system_prompt = ""
        user_prompt = primary_output
    else:
        system_prompt = primary_output
        user_prompt = generate_user_prompt(goal, task_description, expected_output)

    notes = (
        f"Generated as a '{prompt_type}' for category '{category}' at "
        f"'{complexity}' complexity. Review and adjust before production use."
    )
    return {"system_prompt": system_prompt, "user_prompt": user_prompt, "notes": notes}
