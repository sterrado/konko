from __future__ import annotations
from pydantic import BaseModel, Field
from konko_agent.types import Action


class FieldUpdate(BaseModel):
    field_id: str
    value: str
    validated: bool
    confidence: float = Field(ge=0.0, le=1.0)


class Decision(BaseModel):
    action: Action
    response: str
    field_update: FieldUpdate | None = None
    next_field: str | None = None
    escalation_reason: str | None = None
