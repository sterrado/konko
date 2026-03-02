from enum import StrEnum


class Action(StrEnum):
    COLLECT_FIELD = "collect_field"
    ACKNOWLEDGE_CORRECTION = "acknowledge_correction"
    HANDLE_SMALL_TALK = "handle_small_talk"
    REDIRECT = "redirect"
    ESCALATE = "escalate"


class Role(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ValidationType(StrEnum):
    TEXT = "text"
    EMAIL = "email"
    PHONE = "phone"


class Formality(StrEnum):
    CASUAL = "casual"
    NEUTRAL = "neutral"
    FORMAL = "formal"
