import pytest
from pathlib import Path
from konko_agent.config.loader import load_config

CONFIGS_DIR = Path(__file__).parent.parent / "configs"


@pytest.fixture
def default_config():
    return load_config(CONFIGS_DIR / "default.yaml")
