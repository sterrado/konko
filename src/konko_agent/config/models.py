from pydantic import BaseModel, Field, field_validator
from konko_agent.types import Formality, ValidationType


class PersonalityConfig(BaseModel):
    tone: str
    style: str
    formality: Formality
    use_emoji: bool = False
    emoji_list: list[str] = Field(default_factory=list)


class ValidationConfig(BaseModel):
    type: ValidationType
    min_length: int = 1


class FieldConfig(BaseModel):
    id: str
    label: str
    validation: ValidationConfig
    max_attempts: int = 3


class EscalationPolicy(BaseModel):
    enabled: bool
    reason: str


class PromptConfig(BaseModel):
    system: str


class AgentConfig(BaseModel):
    personality: PersonalityConfig
    greeting: str
    fields: list[FieldConfig]
    escalation_policies: list[EscalationPolicy]
    prompts: PromptConfig

    @field_validator("fields")
    @classmethod
    def at_least_one_field(cls, v: list) -> list:
        if not v:
            raise ValueError("At least one field must be defined")
        return v
