import yaml
from pathlib import Path
from .models import AgentConfig


def load_config(path: str | Path) -> AgentConfig:
    with open(path) as f:
        raw = yaml.safe_load(f)
    return AgentConfig.model_validate(raw)
