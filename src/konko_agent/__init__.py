import os
from openai import AsyncOpenAI
from konko_agent.config.loader import load_config
from konko_agent.state.store import InMemoryStateStore
from konko_agent.agent.agent import Agent
from konko_agent.runtime.runtime import Runtime


def build_runtime(config_path: str) -> Runtime:
    config = load_config(config_path)
    client = AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"])
    agent = Agent(client)
    store = InMemoryStateStore()
    return Runtime(config=config, store=store, agent=agent)
