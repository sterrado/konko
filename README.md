# konko-agent

A configurable conversational agent that collects user information via CLI, handles small talk, and escalates to a human agent when appropriate. Agent behavior, personality, fields to collect, and prompt templates are all defined in a YAML config file — no code changes required to reconfigure it.

## Requirements

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`)
- An OpenAI API key

## Setup

```bash
git clone <repo-url>
cd konko-agent
uv sync
cp .env.example .env       # then add your OPENAI_API_KEY
```

Or set the key directly in your shell:

```bash
export OPENAI_API_KEY=sk-...
```

## Running

```bash
# Default config (friendly, casual, emoji)
uv run konko

# Formal config (no emoji, professional tone)
uv run konko --config configs/example_custom.yaml

# Any custom config
uv run konko --config path/to/your/config.yaml
```

Type `quit`, `exit`, or `bye` to end a session. Press Ctrl+C to exit at any time.

## Tests

```bash
uv run pytest tests/ -v
```

All tests run without making real API calls — the OpenAI client is mocked throughout.

## Configuration

Everything lives in a YAML file. Here's what you can control:

```yaml
personality:
  tone: "friendly and warm"       # injected into the system prompt
  style: "conversational"
  formality: casual               # casual | neutral | formal
  use_emoji: true
  emoji_list: ["👋", "😊", "✅"]

greeting: "Hey there! 👋 Let's get started."   # shown at session start, no LLM call

fields:                          # collected one at a time, in order
  - id: email
    label: email address
    validation:
      type: email                # text | email | phone
    max_attempts: 3              # escalate after N failed attempts

escalation_policies:
  - enabled: true
    reason: "All required fields have been collected"

prompts:
  system: |                      # template filled with current state at each turn
    You are a {tone} assistant...
    Current field: {current_field}
    Collected: {collected_fields}
    ...
```

The `prompts.system` field is a Python `str.format()` template. Available variables: `{tone}`, `{style}`, `{formality}`, `{emoji_instruction}`, `{fields_description}`, `{collected_fields}`, `{current_field}`, `{escalated}`.

See `configs/default.yaml` and `configs/example_custom.yaml` for full working examples.

## Project Structure

```
src/konko_agent/
├── types.py          # shared enums: Action, Role, ValidationType, Formality
├── config/
│   ├── models.py     # Pydantic schema for the YAML config
│   └── loader.py     # load_config(path) -> AgentConfig
├── state/
│   ├── models.py     # ConversationState, Message, FieldValue (dataclasses)
│   └── store.py      # StateStore ABC + InMemoryStateStore
├── agent/
│   ├── decision.py   # Decision schema — the structured output the LLM returns
│   ├── prompts.py    # build_system_prompt(state, config) -> str
│   └── agent.py      # Agent.decide(state, config) -> Decision
├── runtime/
│   └── runtime.py    # Runtime: start_session, process_message, _apply_decision
└── cli/
    └── cli.py        # interactive REPL entrypoint

configs/
├── default.yaml
└── example_custom.yaml

tests/
├── test_config.py    # config validation
├── test_state.py     # state store
├── test_agent.py     # agent + prompt builder (mocked OpenAI)
├── test_runtime.py   # runtime logic, state transitions
└── test_flow.py      # full conversation integration tests
```
