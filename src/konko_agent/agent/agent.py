from __future__ import annotations
from openai import AsyncOpenAI
from konko_agent.config.models import AgentConfig
from konko_agent.state.models import ConversationState
from konko_agent.types import Role
from .decision import Decision
from .prompts import build_system_prompt


class Agent:
    def __init__(self, client: AsyncOpenAI, model: str = "gpt-4o") -> None:
        self.client = client
        self.model = model

    async def decide(self, state: ConversationState, config: AgentConfig) -> Decision:
        system_prompt = build_system_prompt(state, config)
        messages = self._build_messages(state, system_prompt)

        response = await self.client.beta.chat.completions.parse(
            model=self.model,
            messages=messages,
            response_format=Decision,
        )
        return response.choices[0].message.parsed

    def _build_messages(self, state: ConversationState, system_prompt: str) -> list[dict]:
        msgs = [{"role": Role.SYSTEM, "content": system_prompt}]
        for m in state.messages:
            msgs.append({"role": m.role, "content": m.content})
        return msgs
