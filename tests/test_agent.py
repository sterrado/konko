import pytest
from unittest.mock import AsyncMock, MagicMock
from konko_agent.agent.agent import Agent
from konko_agent.agent.decision import Decision, FieldUpdate
from konko_agent.agent.prompts import build_system_prompt
from konko_agent.state.models import ConversationState, FieldValue
from konko_agent.types import Action, Role


def make_mock_openai_response(decision: Decision):
    msg = MagicMock()
    msg.parsed = decision
    choice = MagicMock()
    choice.message = msg
    response = MagicMock()
    response.choices = [choice]
    return response


async def test_agent_returns_decision(default_config):
    expected = Decision(
        action=Action.COLLECT_FIELD,
        response="What's your name?",
        next_field="name",
    )

    client = AsyncMock()
    client.beta.chat.completions.parse = AsyncMock(
        return_value=make_mock_openai_response(expected)
    )

    agent = Agent(client=client)
    state = ConversationState(session_id="x", current_field="name")
    decision = await agent.decide(state, default_config)

    assert decision.action == Action.COLLECT_FIELD
    assert decision.response == "What's your name?"
    client.beta.chat.completions.parse.assert_called_once()


async def test_agent_passes_model_to_openai(default_config):
    client = AsyncMock()
    client.beta.chat.completions.parse = AsyncMock(
        return_value=make_mock_openai_response(
            Decision(action=Action.REDIRECT, response="stay on topic")
        )
    )

    agent = Agent(client=client, model="gpt-4o-mini")
    state = ConversationState(session_id="x", current_field="name")
    await agent.decide(state, default_config)

    call_kwargs = client.beta.chat.completions.parse.call_args
    assert call_kwargs.kwargs["model"] == "gpt-4o-mini"


async def test_agent_includes_history_in_messages(default_config):
    from konko_agent.state.models import Message

    client = AsyncMock()
    client.beta.chat.completions.parse = AsyncMock(
        return_value=make_mock_openai_response(
            Decision(action=Action.COLLECT_FIELD, response="ok")
        )
    )

    agent = Agent(client=client)
    state = ConversationState(session_id="x", current_field="name")
    state.messages = [
        Message(role=Role.USER, content="hello"),
        Message(role=Role.ASSISTANT, content="hi there"),
    ]
    await agent.decide(state, default_config)

    messages = client.beta.chat.completions.parse.call_args.kwargs["messages"]
    roles = [m["role"] for m in messages]
    assert roles[0] == Role.SYSTEM
    assert Role.USER in roles
    assert Role.ASSISTANT in roles


def test_build_system_prompt_fills_all_variables(default_config):
    state = ConversationState(session_id="x", current_field="email")
    state.collected_fields["name"] = FieldValue(value="Alice", validated=True, confidence=1.0)
    prompt = build_system_prompt(state, default_config)
    assert "email" in prompt
    assert "Alice" in prompt
    assert "friendly" in prompt


def test_build_system_prompt_no_emoji_instruction(default_config):
    default_config.personality.use_emoji = False
    state = ConversationState(session_id="x", current_field="name")
    prompt = build_system_prompt(state, default_config)
    assert "Do not use emojis" in prompt


def test_build_system_prompt_shows_all_collected(default_config):
    state = ConversationState(session_id="x", current_field="phone")
    state.collected_fields = {
        "name": FieldValue(value="Bob", validated=True, confidence=1.0),
        "email": FieldValue(value="bob@x.com", validated=True, confidence=1.0),
    }
    prompt = build_system_prompt(state, default_config)
    assert "Bob" in prompt
    assert "bob@x.com" in prompt
