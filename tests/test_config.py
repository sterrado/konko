import pytest
from pydantic import ValidationError
from konko_agent.config.models import AgentConfig
from konko_agent.types import Formality


def test_default_config_loads(default_config):
    assert default_config.greeting
    assert len(default_config.fields) >= 4
    assert default_config.personality.formality in (Formality.CASUAL, Formality.NEUTRAL, Formality.FORMAL)


def test_custom_config_loads():
    from pathlib import Path
    from konko_agent.config.loader import load_config
    config = load_config(Path(__file__).parent.parent / "configs" / "example_custom.yaml")
    assert config.personality.formality == Formality.FORMAL
    assert not config.personality.use_emoji


def test_config_requires_greeting():
    with pytest.raises(ValidationError):
        AgentConfig.model_validate({
            "personality": {"tone": "t", "style": "s", "formality": "casual"},
            "fields": [{"id": "name", "label": "name", "validation": {"type": "text"}}],
            "escalation_policies": [],
            "prompts": {"system": "hello"},
        })


def test_config_requires_at_least_one_field():
    with pytest.raises(ValidationError):
        AgentConfig.model_validate({
            "personality": {"tone": "t", "style": "s", "formality": "casual"},
            "greeting": "hi",
            "fields": [],
            "escalation_policies": [],
            "prompts": {"system": "hello"},
        })


def test_formality_must_be_valid_enum():
    with pytest.raises(ValidationError):
        AgentConfig.model_validate({
            "personality": {"tone": "t", "style": "s", "formality": "very_formal"},
            "greeting": "hi",
            "fields": [{"id": "name", "label": "name", "validation": {"type": "text"}}],
            "escalation_policies": [],
            "prompts": {"system": "hello"},
        })


def test_validation_type_must_be_valid_enum():
    with pytest.raises(ValidationError):
        AgentConfig.model_validate({
            "personality": {"tone": "t", "style": "s", "formality": "casual"},
            "greeting": "hi",
            "fields": [{"id": "name", "label": "name", "validation": {"type": "fax"}}],
            "escalation_policies": [],
            "prompts": {"system": "hello"},
        })


def test_escalation_policies_can_be_empty(default_config):
    # policies are optional in practice — just verify the structure
    assert isinstance(default_config.escalation_policies, list)
    for policy in default_config.escalation_policies:
        assert isinstance(policy.enabled, bool)
        assert policy.reason
