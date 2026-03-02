"""
Integration tests: full conversation simulations with a scripted agent mock.
Validates that the runtime, state store, and agent wire together correctly
across multi-turn exchanges.
"""
import pytest
from unittest.mock import AsyncMock
from konko_agent.agent.agent import Agent
from konko_agent.agent.decision import Decision, FieldUpdate
from konko_agent.state.store import InMemoryStateStore
from konko_agent.runtime.runtime import Runtime
from konko_agent.types import Action


async def test_full_conversation_collects_all_fields(default_config):
    fields = [f.id for f in default_config.fields]

    decisions = []
    for i, field_id in enumerate(fields):
        next_f = fields[i + 1] if i + 1 < len(fields) else None
        decisions.append(Decision(
            action=Action.COLLECT_FIELD,
            response=f"Got your {field_id}!",
            field_update=FieldUpdate(field_id=field_id, value=f"value_{field_id}", validated=True, confidence=0.95),
            next_field=next_f,
        ))

    agent = AsyncMock(spec=Agent)
    agent.decide = AsyncMock(side_effect=decisions)

    store = InMemoryStateStore()
    runtime = Runtime(config=default_config, store=store, agent=agent)

    session_id, greeting = await runtime.start_session()
    assert greeting == default_config.greeting

    for field_id in fields:
        await runtime.process_message(session_id, f"here is my {field_id}")

    state = await store.load(session_id)
    assert state.escalated
    assert state.escalation_reason == "All required fields have been collected"
    assert all(f in state.collected_fields for f in fields)


async def test_small_talk_does_not_advance_field(default_config):
    agent = AsyncMock(spec=Agent)
    agent.decide = AsyncMock(return_value=Decision(
        action=Action.HANDLE_SMALL_TALK,
        response="Ha, good one! Anyway, what's your full name?",
    ))

    store = InMemoryStateStore()
    runtime = Runtime(config=default_config, store=store, agent=agent)
    session_id, _ = await runtime.start_session()

    await runtime.process_message(session_id, "what's 2 + 2?")

    state = await store.load(session_id)
    assert not state.escalated
    assert state.current_field == default_config.fields[0].id
    assert len(state.collected_fields) == 0


async def test_agent_escalate_action_ends_session(default_config):
    agent = AsyncMock(spec=Agent)
    agent.decide = AsyncMock(return_value=Decision(
        action=Action.ESCALATE,
        response="Connecting you with a human now.",
        escalation_reason="User requested human agent",
    ))

    store = InMemoryStateStore()
    runtime = Runtime(config=default_config, store=store, agent=agent)
    session_id, _ = await runtime.start_session()

    await runtime.process_message(session_id, "I want to talk to a real person")

    state = await store.load(session_id)
    assert state.escalated
    assert state.escalation_reason == "User requested human agent"

    # Subsequent messages are short-circuited
    response = await runtime.process_message(session_id, "hello again")
    assert "escalated" in response.lower()
    assert agent.decide.call_count == 1  # not called again after escalation


async def test_multiple_sessions_are_independent(default_config):
    agent = AsyncMock(spec=Agent)
    agent.decide = AsyncMock(return_value=Decision(
        action=Action.COLLECT_FIELD,
        response="Got your name!",
        field_update=FieldUpdate(field_id="name", value="Alice", validated=True, confidence=1.0),
        next_field="email",
    ))

    store = InMemoryStateStore()
    runtime = Runtime(config=default_config, store=store, agent=agent)

    session_a, _ = await runtime.start_session()
    session_b, _ = await runtime.start_session()

    await runtime.process_message(session_a, "Alice")

    state_a = await store.load(session_a)
    state_b = await store.load(session_b)

    assert "name" in state_a.collected_fields
    assert "name" not in state_b.collected_fields
