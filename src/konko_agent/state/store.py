from abc import ABC, abstractmethod
from .models import ConversationState


class StateStore(ABC):
    """Abstract interface for session state persistence."""

    @abstractmethod
    async def save(self, session_id: str, state: ConversationState) -> None:
        ...

    @abstractmethod
    async def load(self, session_id: str) -> ConversationState:
        ...

    @abstractmethod
    async def exists(self, session_id: str) -> bool:
        ...


class InMemoryStateStore(StateStore):
    """In-memory implementation. Swap for a DB-backed store in production."""

    def __init__(self) -> None:
        self._sessions: dict[str, ConversationState] = {}

    async def save(self, session_id: str, state: ConversationState) -> None:
        self._sessions[session_id] = state

    async def load(self, session_id: str) -> ConversationState:
        if session_id not in self._sessions:
            raise KeyError(f"Session {session_id!r} not found")
        return self._sessions[session_id]

    async def exists(self, session_id: str) -> bool:
        return session_id in self._sessions
