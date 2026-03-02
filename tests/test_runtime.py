import pytest
from konko_agent.state.models import ConversationState, FieldValue
from konko_agent.state.store import InMemoryStateStore
from konko_agent.agent.decision import Decision, FieldUpdate
from konko_agent.runtime.runtime import Runtime
from konko_agent.types import Action


def make_runtime(config, agent_mock):
    store = InMemoryStateStore()
    return Runtime(config=config, store=store, agent=agent_mock)


async def test_start_session_returns_greeting(default_config, mocker):
    agent_mock = mocker.MagicMock()
    runtime = make_runtime(default_config, agent_mock)
    session_id, greeting = await runtime.start_session()
    assert greeting == default_config.greeting
    assert await runtime.store.exists(session_id)


async def test_start_session_sets_first_field(default_config, mocker):
    agent_mock = mocker.MagicMock()
    runtime = make_runtime(default_config, agent_mock)
    session_id, _ = await runtime.start_session()
    state = await runtime.store.load(session_id)
    assert state.current_field == default_config.fields[0].id


async def test_apply_decision_updates_field(default_config, mocker):
    agent_mock = mocker.MagicMock()
    runtime = make_runtime(default_config, agent_mock)
    state = ConversationState(session_id="s1", current_field="name")

    decision = Decision(
        action=Action.COLLECT_FIELD,
        response="Got it!",
        field_update=FieldUpdate(field_id="name", value="Alice", validated=True, confidence=0.99),
        next_field="email",
    )
    updated = runtime._apply_decision(state, decision)

    assert "name" in updated.collected_fields
    assert updated.collected_fields["name"].value == "Alice"
    assert updated.current_field == "email"
    assert not updated.escalated


async def test_apply_decision_increments_attempt_count(default_config, mocker):
    agent_mock = mocker.MagicMock()
    runtime = make_runtime(default_config, agent_mock)
    state = ConversationState(session_id="s1", current_field="name")

    decision = Decision(
        action=Action.COLLECT_FIELD,
        response="ok",
        field_update=FieldUpdate(field_id="name", value="Alice", validated=True, confidence=0.9),
        next_field="email",
    )
    runtime._apply_decision(state, decision)
    runtime._apply_decision(state, decision)

    assert state.attempt_counts["name"] == 2


async def test_apply_decision_escalate_action(default_config, mocker):
    agent_mock = mocker.MagicMock()
    runtime = make_runtime(default_config, agent_mock)
    state = ConversationState(session_id="s2")

    decision = Decision(
        action=Action.ESCALATE,
        response="Connecting you now.",
        escalation_reason="User requested human",
    )
    updated = runtime._apply_decision(state, decision)

    assert updated.escalated
    assert updated.escalation_reason == "User requested human"


async def test_escalation_on_all_fields_collected(default_config, mocker):
    agent_mock = mocker.AsyncMock()
    agent_mock.decide.return_value = Decision(
        action=Action.COLLECT_FIELD,
        response="Got your address!",
        field_update=FieldUpdate(field_id="address", value="123 Main St", validated=True, confidence=0.9),
        next_field=None,
    )

    store = InMemoryStateStore()
    runtime = Runtime(config=default_config, store=store, agent=agent_mock)
    session_id, _ = await runtime.start_session()

    state = await store.load(session_id)
    state.collected_fields = {
        "name": FieldValue(value="Alice", validated=True, confidence=1.0),
        "email": FieldValue(value="a@b.com", validated=True, confidence=1.0),
        "phone": FieldValue(value="5551234567", validated=True, confidence=1.0),
    }
    state.current_field = "address"
    await store.save(session_id, state)

    await runtime.process_message(session_id, "123 Main St")

    final_state = await store.load(session_id)
    assert final_state.escalated
    assert "collected" in final_state.escalation_reason.lower()


async def test_escalated_session_short_circuits(default_config, mocker):
    agent_mock = mocker.AsyncMock()
    store = InMemoryStateStore()
    runtime = Runtime(config=default_config, store=store, agent=agent_mock)
    session_id, _ = await runtime.start_session()

    state = await store.load(session_id)
    state.escalated = True
    state.escalation_reason = "test"
    await store.save(session_id, state)

    response = await runtime.process_message(session_id, "hello")
    assert "escalated" in response.lower()
    agent_mock.decide.assert_not_called()


async def test_max_attempts_triggers_escalation(default_config, mocker):
    agent_mock = mocker.AsyncMock()
    # Return an invalid value every time so attempt count climbs
    agent_mock.decide.return_value = Decision(
        action=Action.COLLECT_FIELD,
        response="That doesn't look right, try again.",
        field_update=FieldUpdate(field_id="email", value="notanemail", validated=False, confidence=0.2),
        next_field="email",
    )

    store = InMemoryStateStore()
    runtime = Runtime(config=default_config, store=store, agent=agent_mock)
    session_id, _ = await runtime.start_session()

    # Manually set state to be on email with attempts already at max
    state = await store.load(session_id)
    state.current_field = "email"
    state.attempt_counts["email"] = default_config.fields[1].max_attempts  # email is index 1
    await store.save(session_id, state)

    response = await runtime.process_message(session_id, "bad input again")

    final_state = await store.load(session_id)
    assert final_state.escalated
    assert "email" in final_state.escalation_reason.lower()
    assert "escalat" in response.lower() or "human" in response.lower()
    agent_mock.decide.assert_not_called()


async def test_correction_overwrites_field(default_config, mocker):
    agent_mock = mocker.AsyncMock()
    agent_mock.decide.return_value = Decision(
        action=Action.ACKNOWLEDGE_CORRECTION,
        response="Updated your email!",
        field_update=FieldUpdate(field_id="email", value="correct@example.com", validated=True, confidence=0.99),
        next_field="phone",
    )

    store = InMemoryStateStore()
    runtime = Runtime(config=default_config, store=store, agent=agent_mock)
    session_id, _ = await runtime.start_session()

    state = await store.load(session_id)
    state.collected_fields["email"] = FieldValue(value="wrong@example.com", validated=True, confidence=0.8)
    state.current_field = "phone"
    await store.save(session_id, state)

    await runtime.process_message(session_id, "wait, my email is correct@example.com")

    final_state = await store.load(session_id)
    assert final_state.collected_fields["email"].value == "correct@example.com"
