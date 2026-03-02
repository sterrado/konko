import pytest
from konko_agent.state.models import ConversationState, FieldValue, Message
from konko_agent.state.store import InMemoryStateStore
from konko_agent.types import Role


async def test_save_and_load():
    store = InMemoryStateStore()
    state = ConversationState(session_id="abc", current_field="name")
    await store.save("abc", state)
    loaded = await store.load("abc")
    assert loaded.session_id == "abc"
    assert loaded.current_field == "name"


async def test_load_missing_raises():
    store = InMemoryStateStore()
    with pytest.raises(KeyError):
        await store.load("no-such-session")


async def test_exists():
    store = InMemoryStateStore()
    state = ConversationState(session_id="x")
    assert not await store.exists("x")
    await store.save("x", state)
    assert await store.exists("x")


async def test_save_overwrites():
    store = InMemoryStateStore()
    state = ConversationState(session_id="s", current_field="name")
    await store.save("s", state)
    state.current_field = "email"
    await store.save("s", state)
    loaded = await store.load("s")
    assert loaded.current_field == "email"


async def test_message_uses_role_enum():
    msg = Message(role=Role.USER, content="hello")
    assert msg.role == Role.USER
    assert msg.role == "user"  # StrEnum equality with plain string


async def test_field_value_stores_confidence():
    fv = FieldValue(value="alice@example.com", validated=True, confidence=0.95)
    assert fv.confidence == 0.95
    assert fv.validated
