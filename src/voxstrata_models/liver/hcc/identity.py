"""Physical ownership and biological semantics of the illustrative HCC model."""

from pathlib import Path

from voxstrata_models.identities import CompositionDefinition

COMPOSITION_PATH = Path(__file__).with_name("composition.json")
COMPOSITION = CompositionDefinition.from_json(COMPOSITION_PATH.read_text("utf-8"))
