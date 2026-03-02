from __future__ import annotations
import asyncio
import os
from pathlib import Path
import konko_agent


DEFAULT_CONFIG = Path(__file__).resolve().parents[3] / "configs" / "default.yaml"


def _load_env() -> None:
    """Load key=value pairs from .env if it exists. No external dependency."""
    env_file = Path.cwd() / ".env"
    if not env_file.exists():
        return
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


async def run(config_path: str) -> None:
    runtime = konko_agent.build_runtime(config_path)
    session_id, greeting = await runtime.start_session()

    print(f"\n{greeting}\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break

        if not user_input:
            continue

        if user_input.lower() in {"quit", "exit", "bye"}:
            print("Agent: Goodbye!")
            break

        response = await runtime.process_message(session_id, user_input)
        print(f"\nAgent: {response}\n")

        state = await runtime.store.load(session_id)
        if state.escalated:
            print("[Conversation escalated. Session ended.]\n")
            break


def main() -> None:
    import argparse

    _load_env()

    parser = argparse.ArgumentParser(description="Konko conversational agent")
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG),
        help="Path to agent config YAML (default: configs/default.yaml)",
    )
    args = parser.parse_args()

    asyncio.run(run(args.config))
