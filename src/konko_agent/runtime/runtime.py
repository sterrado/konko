from __future__ import annotations
import uuid
from typing import TYPE_CHECKING
from konko_agent.config.models import AgentConfig
from konko_agent.state.models import ConversationState, FieldValue, Message
from konko_agent.state.store import StateStore
from konko_agent.types import Action, Role

if TYPE_CHECKING:
    from konko_agent.agent.agent import Agent
    from konko_agent.agent.decision import Decision


class Runtime:
    def __init__(self, config: AgentConfig, store: StateStore, agent: Agent) -> None:
        self.config = config
        self.store = store
        self.agent = agent

    async def start_session(self) -> tuple[str, str]:
        """Create a new session and return (session_id, greeting_message)."""
        session_id = str(uuid.uuid4())
        first_field = self.config.fields[0].id if self.config.fields else None
        state = ConversationState(session_id=session_id, current_field=first_field)
        await self.store.save(session_id, state)
        return session_id, self.config.greeting

    async def process_message(self, session_id: str, user_input: str) -> str:
        """Process one user message and return the agent's response."""
        state = await self.store.load(session_id)

        if state.escalated:
            return "This conversation has been escalated to a human agent. Thank you."

        state.messages.append(Message(role=Role.USER, content=user_input))

        if state.current_field:
            field_cfg = self._get_field_config(state.current_field)
            attempts = state.attempt_counts.get(state.current_field, 0)
            if field_cfg and attempts >= field_cfg.max_attempts:
                state.escalated = True
                state.escalation_reason = f"Max attempts reached for field: {state.current_field}"
                await self.store.save(session_id, state)
                return self._escalation_message(state.escalation_reason)

        decision = await self.agent.decide(state, self.config)
        state = self._apply_decision(state, decision)
        state.messages.append(Message(role=Role.ASSISTANT, content=decision.response))

        await self.store.save(session_id, state)
        return decision.response

    def _apply_decision(self, state: ConversationState, decision: Decision) -> ConversationState:
        """Apply a decision to state. Pure logic — no I/O."""
        if decision.field_update:
            fu = decision.field_update
            state.collected_fields[fu.field_id] = FieldValue(
                value=fu.value,
                validated=fu.validated,
                confidence=fu.confidence,
            )
            state.attempt_counts[fu.field_id] = state.attempt_counts.get(fu.field_id, 0) + 1

        if decision.next_field is not None:
            state.current_field = decision.next_field

        all_field_ids = {f.id for f in self.config.fields}
        if all_field_ids.issubset(state.collected_fields.keys()) and not state.escalated:
            state.escalated = True
            state.escalation_reason = "All required fields have been collected"

        if decision.action == Action.ESCALATE:
            state.escalated = True
            state.escalation_reason = decision.escalation_reason or "User requested escalation"

        return state

    def _get_field_config(self, field_id: str):
        return next((f for f in self.config.fields if f.id == field_id), None)

    def _escalation_message(self, reason: str) -> str:
        return f"Connecting you with a human agent. Reason: {reason}"
