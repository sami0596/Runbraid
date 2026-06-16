from __future__ import annotations

from runbraid.models import SafetyLimits


class SafetyViolation(RuntimeError):
    pass


def enforce_prompt_limit(prompt: str, safety: SafetyLimits) -> None:
    if len(prompt) > safety.max_prompt_chars:
        raise SafetyViolation(
            f"prompt has {len(prompt)} characters, limit is {safety.max_prompt_chars}"
        )
