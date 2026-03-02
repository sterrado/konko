from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from konko_agent.types import Role


@dataclass
class Message:
    role: Role
    content: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class FieldValue:
    value: str
    validated: bool
    confidence: float


@dataclass
class ConversationState:
    session_id: str
    messages: list[Message] = field(default_factory=list)
    collected_fields: dict[str, FieldValue] = field(default_factory=dict)
    current_field: str | None = None
    escalated: bool = False
    escalation_reason: str | None = None
    attempt_counts: dict[str, int] = field(default_factory=dict)
