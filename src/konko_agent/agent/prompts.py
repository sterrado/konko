from __future__ import annotations
from konko_agent.config.models import AgentConfig
from konko_agent.state.models import ConversationState


def build_system_prompt(state: ConversationState, config: AgentConfig) -> str:
    """Fill in the YAML prompt template with current state and config values."""
    p = config.personality

    emoji_instruction = (
        f"Use emojis naturally. Available: {' '.join(p.emoji_list)}"
        if p.use_emoji
        else "Do not use emojis."
    )

    fields_description = "\n".join(
        f"  - {f.id}: {f.label} (max {f.max_attempts} attempts)"
        for f in config.fields
    )

    collected = (
        ", ".join(f"{k}={v.value!r}" for k, v in state.collected_fields.items())
        or "none"
    )

    return config.prompts.system.format(
        tone=p.tone,
        style=p.style,
        formality=p.formality,
        emoji_instruction=emoji_instruction,
        fields_description=fields_description,
        collected_fields=collected,
        current_field=state.current_field or "all collected",
        escalated=state.escalated,
    )
