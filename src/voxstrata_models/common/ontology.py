"""Offline display titles for the identifiers in the liver library."""

import json
from functools import cache
from importlib.resources import files
from urllib.parse import unquote

from pymetadata.ontologies.pbpko import PBPKO
from pymetadata.ontologies.sbo import SBO

# Short display names from the model annotations and the phase vocabulary.
# Always retain the original URI and qualifier alongside a display name.
_TITLES = {
    key.casefold(): label
    for key, label in json.loads(
        files("voxstrata_models.data")
        .joinpath("annotation_titles.json")
        .read_text(encoding="utf-8")
    ).items()
}


def curie(resource: str) -> str:
    """Return a compact ID for CURIEs, MIRIAM URNs and common resolver URLs."""
    value = unquote(resource).removeprefix("urn:miriam:").rstrip("/")
    if "://" in value:
        value = value.split("://", 1)[1].partition("/")[2]
    prefix, _, local = value.rpartition("/")
    if prefix.endswith("obo") and "_" in local:
        return local.replace("_", ":", 1)
    if ":" in local:
        ns, _, suffix = local.partition(":")
        return suffix if suffix.lower().startswith(ns.lower() + ":") else local
    if prefix:
        return f"{prefix.rsplit('/', 1)[-1]}:{local}"
    return local


@cache
def title(resource: str) -> str | None:
    """Resolve locally, including offline SBO and PBPKO labels from pymetadata."""
    key = curie(resource)
    for vocabulary in (SBO, PBPKO):
        if key.upper().startswith(vocabulary.__name__ + ":"):
            return vocabulary.get_name(key.upper())
    return _TITLES.get(key.casefold())
