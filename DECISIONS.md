# Decisions

The main thing I wanted to get right was the agent/runtime split. The agent only returns a Decision, it doesn't touch state, doesn't know if it's running in a CLI or a test. The runtime reads that decision and does everything else.

For the agent's output I went with structured output instead of free text. The idea is that the agent communicates with the runtime through a typed schema rather than generating a response the runtime has to interpret.

Prompts live in the config file. I wanted behavior to be configurable without code changes, so the system prompt is a template with variables filled in at runtime from the current state. The personality, tone, and field descriptions all come from config. This allows for prompt versioning as well.

All the string constants are defined in one place as enums so we can reference them everywhere but maintain them in one place.

The state store is behind an abstract interface even though there's only one implementation right now so we can plug in the future different agents easily.

