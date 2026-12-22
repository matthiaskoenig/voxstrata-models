"""The parts of the factories of the tpm cell models.

A factory collects its files as results, one entry per file of the COMBINE archive.
"""

from copy import deepcopy
from pathlib import Path
from typing import Any

from pymetadata.omex import EntryFormat, ManifestEntry, Omex
from sbmlsim.licenses import License, write_license
from sbmlsim_core import OdeSystem, sbml
from sbmlutils.factory import Document, Model
from sbmlutils.io.sbml import validate_sbml, write_sbml

from voxstrata_models.common.cell import declare_calculated_parameters
from voxstrata_models.common.document import INDENT
from voxstrata_models.common.voxel import add_voxel_reference

type Results = dict[str, dict[str, Any]]


def file_result(
    path: Path, location: str, format: EntryFormat, master: bool = False
) -> dict[str, Any]:
    """Get the result of a file: its path and its entry in the COMBINE archive."""
    return {
        "path": path,
        "entry": ManifestEntry(location=location, format=format, master=master),
    }


def license_results(
    directory: Path, years: str, documentation: License = License.CC_BY_SA_4_0
) -> Results:
    """Write the license texts and get their results.

    Args:
        directory: directory of the license texts.
        years: years of the MIT copyright, e.g. `2021-2026`.
        documentation: the Creative Commons license of the documentation.

    Returns:
        The results `cc-by` and `mit`.
    """
    cc_path = write_license(directory, documentation)
    return {
        "cc-by": file_result(cc_path, f"./{cc_path.name}", EntryFormat.TXT),
        "mit": file_result(
            write_license(directory, License.MIT, copyright=f"{years} Matthias König"),
            "./mit.txt",
            EntryFormat.TXT,
        ),
    }


def create_sbml(model: Model | list[Model], output_dir: Path) -> Path:
    """Create the SBML file of a model, of merged models named after the last one.

    Merged models have the notes of the last one.

    The definitions stay as they are: other models merge them, and their files must not
    depend on the factories which ran before. The voxel reference is applied to the
    written model (`common.voxel`).

    Args:
        model: the model or the models to merge.
        output_dir: directory of the SBML file.

    Returns:
        The path of the SBML file.
    """
    parts = deepcopy(model if isinstance(model, list) else [model])
    for part in parts:
        declare_calculated_parameters(part)
    merged = parts[0]
    if len(parts) > 1:
        merged = Model.merge_models(parts)
        # sbmlutils joins the notes of the merged models, which states the terms of
        # use once per model: the merged model is described by its last model
        merged.notes = parts[-1].notes
    created = Document(model=merged, sbml_level=3, sbml_version=2).create_sbml()
    doc = sbml.CompDocument(str(write_sbml(created)))
    # a model with a voxel of its own stays the text sbmlutils wrote
    indent = INDENT if add_voxel_reference(doc) else None
    return write_document(doc, output_dir / f"{parts[-1].sid}.xml", indent)


def write_document(
    doc: sbml.CompDocument, path: Path, indent: int | None = INDENT
) -> Path:
    """Write an SBML document and validate the written file.

    Args:
        doc: the document.
        path: the file.
        indent: the spaces of a level of the written XML, None for the text of the
            document as it is.

    Raises:
        ValueError: if the written file has validation errors.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(doc.to_xml(indent=indent), encoding="utf-8")
    validation = validate_sbml(path)
    if not validation.is_valid():
        raise ValueError(
            f"The SBML written to '{path}' has {validation.error_count} error(s)."
        )
    return path


def add_sbml(results: Results, key: str, path: Path, master: bool = False) -> None:
    """Add an SBML file to the results."""
    results[key] = file_result(
        path, f"./models/{path.name}", EntryFormat.SBML_L3V2, master
    )


def add_odes(results: Results, key: str, sbml_path: Path) -> Path:
    """Write the ODEs of a model next to its SBML file and add them to the results.

    The markdown lists the constructs the ODE system does not express in a section
    of its own, e.g. the random initial value of a distrib function.

    Args:
        results: the results to add the entry `<key>_md` to.
        key: the key of the model.
        sbml_path: path of the SBML file.

    Returns:
        The path of the ODEs.
    """
    md_path = sbml_path.with_suffix(".md")
    OdeSystem.from_sbml(sbml_path).write(md_path)
    results[f"{key}_md"] = file_result(
        md_path, f"./models/{md_path.name}", EntryFormat.MARKDOWN
    )
    return md_path


def write_omex(results: Results, omex_path: Path) -> None:
    """Write the COMBINE archive of the results."""
    omex = Omex()
    for info in results.values():
        omex.add_entry(entry_path=info["path"], entry=info["entry"])
    omex.to_omex(omex_path=omex_path)
