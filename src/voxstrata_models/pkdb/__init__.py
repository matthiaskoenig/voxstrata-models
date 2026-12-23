"""PBPK sources, isolated liver models and coupled organs from pkdb_models."""

import os
from pathlib import Path

#: the environment variable with the checkout of pkdb_models
ENVIRONMENT = "PKDB_MODELS"


def default_source() -> Path:
    """Get the checkout of pkdb_models: of the environment, else next to this one."""
    if os.environ.get(ENVIRONMENT):
        return Path(os.environ[ENVIRONMENT])
    return Path(__file__).parents[4] / "pkdb_models"
