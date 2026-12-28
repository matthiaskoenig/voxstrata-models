"""The comp document of a composition and its flat model.

The document has a model definition per instance, a submodel per instance and an
element of the top model per join. The submodels are equal members of the top model:
the element of the top model is the definition, a copy of the element of the member
the join takes it from, and replaces the element of every member alike
(`comp:replacedElement`). The rules and initial assignments of the element are
deleted (`comp:deletion`) in every member but the one with the definition. A reaction
or a function definition cannot be copied into the top model, the element of the
member replaces its placeholder (`comp:replacedBy`).

The models of the instances, the comp document and the flat model are `CompDocument`s
of sbmlsim-core (`sbmlsim_core.sbml`), which reads, assembles, checks, validates and
flattens them, and no other SBML library reads or writes them. The flat model has the
math of the members as they state it, e.g. the nested product `a * b * (c * d)` of a
kinetic law.
"""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from textwrap import dedent
from typing import Literal

from pkpdsim.templates import terms_of_use
from sbmlsim_core import CompileError, sbml
from sbmlutils.notes import Notes

from voxstrata_models.common.document import add_math, ids
from voxstrata_models.compose.format import (
    ID_PATTERN,
    AutoJoin,
    Composition,
    CompositionError,
    Instance,
    Level,
    Message,
    error,
)
from voxstrata_models.compose.library import (
    LIBRARY,
    LibraryModel,
    instance_document,
)
from voxstrata_models.compose.units import check_units, unit_profiles

#: the kinds of the elements an instance shares with others, in the order of a model,
#: with their lists in what `sbml.inspect` reads of a model
JOINABLE_LISTS = {
    "compartment": "compartments",
    "species": "species",
    "parameter": "parameters",
    "reaction": "reactions",
    "functionDefinition": "functions",
}
JOINABLE = tuple(JOINABLE_LISTS)
#: what does not define an element: its description
DESCRIPTION = ("notes", "annotation", "meta_id", "sbo_term")
#: what sets a joined element in a member, deleted in all but the kept member
DELETED: tuple[Literal["rule", "initial_assignment"], ...] = (
    "rule",
    "initial_assignment",
)
#: the unit attributes the top model takes from the model of the first instance
UNIT_ATTRIBUTES = (
    "substanceUnits",
    "timeUnits",
    "volumeUnits",
    "areaUnits",
    "lengthUnits",
    "extentUnits",
)


@dataclass
class ResolvedJoin:
    """A join with its members and the kept member resolved.

    Attributes:
        id: the id of the element of the flat model.
        members: the replaced elements, instance to the id of its element.
        keep: the instance whose element is kept.
        automatic: whether the composition names no join of the id.
    """

    id: str
    members: dict[str, str]
    keep: str
    automatic: bool = False
    replacement: str = "auto"
    conversion_factors: dict[str, float] = field(default_factory=dict)


@dataclass
class Plan:
    """What the comp document is built from.

    Attributes:
        composition: the composition.
        documents: the SBML document of every instance, before voxel scaling.
        joins: the joins, the automatic ones included.
        messages: warnings found on the way.
    """

    composition: Composition
    documents: dict[str, sbml.CompDocument]
    joins: list[ResolvedJoin] = field(default_factory=list)
    messages: list[Message] = field(default_factory=list)
    submodels: dict[str, str] = field(default_factory=dict)


def elements(document: sbml.CompDocument) -> dict[str, str]:
    """Get the kinds of the joinable elements of a model by their ids.

    The elements are in the order of the kinds (`JOINABLE`), which is the order the
    automatic joins are made in.
    """
    found = [e for e in document.elements() if e.kind in JOINABLE and e.id]
    found.sort(key=lambda e: JOINABLE.index(e.kind))
    return {e.id: e.kind for e in found if e.id}


def element_definitions(document: sbml.CompDocument) -> dict[str, str]:
    """Get what defines the joinable elements of a model, by their ids.

    An element is defined by its attributes and the math which sets it: its rule
    and its initial assignment. Notes, annotations, metaids and SBO terms do not
    count, names only for species, which say what substance they are.
    """
    model = sbml.inspect(document.to_xml())
    math: dict[str, list[str]] = {}
    for rule in model["rules"]:
        math.setdefault(rule["variable"], []).append(
            f"{rule['kind']}: {rule.get('math')}"
        )
    for assignment in model["assignments"]:
        math.setdefault(assignment["symbol"], []).append(
            f"initial: {assignment.get('math')}"
        )
    defined: dict[str, str] = {}
    for kind, key in JOINABLE_LISTS.items():
        for element in model[key]:
            attributes = {
                name: value
                for name, value in element.items()
                if name not in DESCRIPTION and (name != "name" or kind == "species")
            }
            defined[element["id"]] = json.dumps(
                [kind, attributes, math.get(element["id"], [])], sort_keys=True
            )
    return defined


def _configure(instance: Instance, doc: sbml.CompDocument) -> set[str]:
    """Add local ports and resolve explicit deletions before automatic matching."""
    targets = elements(doc)
    ports = {p.id: p.id_ref for p in doc.ports()}
    for name, sid in instance.ports.items():
        if sid not in targets or sid in ports.values() or name in ports:
            raise ValueError(
                f"Unknown or already exposed target or duplicate port: {name} ({sid})."
            )
        doc.add_port(sbml.Port(name, id_ref=sid))
        ports[name] = sid
    deleted = set()
    for ref in instance.deletions:
        kind, _, target = ref.rpartition(":")
        if kind in ("rule", "initial"):
            if (
                doc.element(
                    target, by="rule" if kind == "rule" else "initial_assignment"
                )
                is None
            ):
                raise ValueError(f"No {kind} for {target}.")
            continue
        sid = ports.get(target) if kind == "port" else target
        if not sid or sid not in targets or sid in deleted or kind not in ("", "port"):
            raise ValueError(f"Unknown or duplicate deletion: {ref}.")
        deleted.add(sid)
    return deleted


def composition_instance(
    entry: LibraryModel, args: dict[str, object] | None = None
) -> sbml.CompDocument:
    """Prepare a fresh instance for both phase matching and composition."""
    document = instance_document(entry, args)
    if document.version == 1:
        document.set_version(2)
    # A PBPK drug may occupy a merged pool alongside separately sized cells
    # and interstitium. Derive that pool before applying prefixes and joins,
    # leaving the standalone model's original PBPK initialization intact.
    if (
        entry.package == "pkdb"
        and document.element("Vtissue", by="initial_assignment") is not None
        and {"Vcell", "Vinterstitial", "Vtissue"} <= set(ids(document, "compartment"))
    ):
        document.remove_element("Vtissue", by="initial_assignment")
        document.set_attribute("Vtissue", "constant", "false")
        add_math(document, {"Vtissue": ("liver tissue", "Vinterstitial + Vcell")}, {})
    return document


def plan(
    composition: Composition, library: Mapping[str, LibraryModel] = LIBRARY
) -> Plan:
    """Resolve the instances and joins of a composition.

    Args:
        composition: the composition.
        library: the models the instances name, the package library by default.

    Raises:
        CompositionError: for unknown models, instances, members or kept instances,
            joins which overlap and automatic joins of differing definitions.
    """
    if not composition.instances:
        # a composition without an instance is a draft: it reads, it does not build
        raise CompositionError(
            [error("instances", "A composition needs an instance: add a model.")]
        )
    messages: list[Message] = []
    documents: dict[str, sbml.CompDocument] = {}
    prefixes: dict[str, str] = {}
    deleted: dict[str, set[str]] = {}
    if not re.fullmatch(ID_PATTERN, composition.id):
        messages.append(error("id", "The top model needs a valid SBML ID."))
    for i in composition.instances:
        if i.prefix:
            if not re.fullmatch(ID_PATTERN, i.prefix) or i.prefix in prefixes.values():
                messages.append(
                    error(
                        "prefix", f"Prefix '{i.prefix}' must be a unique SBML ID.", i.id
                    )
                )
            prefixes[i.id] = i.prefix
    seen: set[str] = set()
    for instance in composition.instances:
        if instance.id in seen:
            messages.append(
                error(
                    "duplicate-instance",
                    f"The instance '{instance.id}' is repeated.",
                    instance.id,
                )
            )
            continue
        seen.add(instance.id)
        if instance.model not in library:
            messages.append(
                error(
                    "unknown-model",
                    f"The model '{instance.model}' of the instance '{instance.id}' is not in the library.",
                    instance.id,
                )
            )
            continue
        try:
            documents[instance.id] = composition_instance(
                library[instance.model], instance.args
            )
        except (TypeError, ValueError) as err:
            messages.append(
                error(
                    "model-args",
                    f"The instance '{instance.id}' cannot be built: {err}",
                    instance.id,
                )
            )
    for item in composition.instances:
        if item.id in documents:
            try:
                deleted[item.id] = _configure(item, documents[item.id])
            except ValueError as err:
                messages.append(error("connector", f"{item.id}: {err}", item.id))
    for sid, document in documents.items():
        if document.model_attribute("id") == composition.id:
            messages.append(
                error(
                    "id",
                    f"The id '{composition.id}' of the composition is the id of the "
                    f"model of the instance '{sid}': the top model needs an id of "
                    "its own.",
                    sid,
                )
            )
    if messages:
        raise CompositionError(messages)

    order = [i.id for i in composition.instances]
    coupling = {i.id for i in composition.instances if library[i.model].kind.couples}
    index = {
        sid: {k: v for k, v in elements(doc).items() if k not in deleted[sid]}
        for sid, doc in documents.items()
    }
    for name, target in composition.ports.items():
        instance, _, sid = target.rpartition(".")
        if instance in deleted and sid in deleted[instance]:
            messages.append(
                error(
                    "deletion",
                    f"Port '{name}' exposes deleted target '{target}'.",
                    target,
                )
            )
    claimed: dict[tuple[str, str], str] = {}
    joins: list[ResolvedJoin] = []

    for join in composition.joins:
        members: dict[str, str] = {}
        refs = join.members or tuple(
            f"{sid}.{join.id}" for sid in order if join.id in index[sid]
        )
        for ref in refs:
            instance, _, sid = ref.partition(".")
            if instance not in index:
                messages.append(
                    error(
                        "unknown-instance",
                        f"The join '{join.id}' names the unknown instance '{instance}'.",
                        ref,
                    )
                )
            elif sid not in index[instance]:
                messages.append(
                    error(
                        "unknown-element",
                        f"The instance '{instance}' has no element '{sid}' to join as '{join.id}'.",
                        ref,
                    )
                )
            elif (instance, sid) in claimed:
                messages.append(
                    error(
                        "joined-twice",
                        f"'{ref}' is a member of the joins '{claimed[instance, sid]}' and '{join.id}'.",
                        ref,
                    )
                )
            elif instance in members:
                messages.append(
                    error(
                        "member-twice",
                        f"The join '{join.id}' has two members of '{instance}'.",
                        ref,
                    )
                )
            else:
                members[instance] = sid
                claimed[instance, sid] = join.id
        if not members:
            messages.append(
                error("empty-join", f"The join '{join.id}' has no member.", join.id)
            )
            continue
        keep = join.keep or next(iter(members))
        if keep not in members:
            messages.append(
                error(
                    "unknown-keep",
                    f"The join '{join.id}' keeps '{keep}', which is no member of it.",
                    join.id,
                )
            )
            continue
        if any(j.id == join.id for j in joins):
            messages.append(
                error("duplicate-join", f"Repeated top element '{join.id}'.", join.id)
            )
        joins.append(
            ResolvedJoin(
                join.id,
                members,
                keep,
                replacement=join.replacement,
                conversion_factors=join.conversion_factors,
            )
        )

    targets = {join.id for join in joins}
    shared: dict[str, list[str]] = {}
    for instance in order:
        if instance in prefixes:
            continue
        for sid in index[instance]:
            if (instance, sid) not in claimed:
                shared.setdefault(sid, []).append(instance)
    differing: list[tuple[str, list[str]]] = []
    defined = (
        {sid: element_definitions(doc) for sid, doc in documents.items()}
        if composition.auto_join == AutoJoin.EQUAL
        else {}
    )
    for sid, holders in shared.items():
        if sid in targets:
            messages.append(
                error(
                    "id-collision",
                    f"The element '{sid}' of {', '.join(holders)} has the id of the join '{sid}': "
                    "make it a member of the join or rename it.",
                    sid,
                )
            )
            continue
        if len(holders) < 2:
            continue
        keep = next((h for h in holders if h not in coupling), holders[0])
        if composition.auto_join == AutoJoin.EQUAL:
            others = [
                h
                for h in holders
                if h not in coupling
                and h != keep
                and defined[h][sid] != defined[keep][sid]
            ]
            if others:
                differing.append((sid, [keep, *others]))
                continue
        joins.append(
            ResolvedJoin(sid, dict.fromkeys(holders, sid), keep, automatic=True)
        )
    messages.extend(
        error(
            "differs",
            f"The definitions of '{sid}' differ between {' and '.join(instances)}: join "
            "them with a kept instance, rename one, or use auto_join 'first'.",
            sid,
        )
        for sid, instances in sorted(differing)
    )
    if messages:
        raise CompositionError(messages)

    if any(len(j.members) > 1 or j.conversion_factors for j in joins):
        profiles = {
            i: unit_profiles(sbml.inspect(d.to_xml())) for i, d in documents.items()
        }
        for join in joins:
            messages.extend(
                check_units(
                    join.id,
                    join.members,
                    join.keep,
                    profiles,
                    join.conversion_factors,
                    index[join.keep][join.members[join.keep]] == "functionDefinition",
                )
            )
        if any(m.level == Level.ERROR for m in messages):
            raise CompositionError(messages)

    # A joined species lives in a compartment of the flat model: pull its kept
    # compartment into a join of its own if no join holds it.
    by_member = {(i, sid): join for join in joins for i, sid in join.members.items()}
    for join in list(joins):
        kept = join.members[join.keep]
        if index[join.keep][kept] == "species":
            compartment = documents[join.keep].attribute(kept, "compartment")
            if compartment and compartment not in index[join.keep]:
                raise CompositionError(
                    [
                        error(
                            "deletion",
                            f"Species '{kept}' needs compartment '{compartment}'.",
                            join.keep,
                        )
                    ]
                )
            if compartment and (join.keep, compartment) not in by_member:
                pulled = ResolvedJoin(
                    f"{prefixes[join.keep]}__{compartment}"
                    if join.keep in prefixes
                    else compartment,
                    {join.keep: compartment},
                    join.keep,
                    True,
                )
                joins.append(pulled)
                by_member[join.keep, compartment] = pulled
    # submodel ids share the namespace of the element ids of the top-level model
    taken = {sid for ids in index.values() for sid in ids} | {j.id for j in joins}
    submodels: dict[str, str] = {}
    for instance in order:
        candidate = prefixes.get(instance, instance)
        while candidate in taken or candidate in submodels.values():
            candidate += "_submodel"
        submodels[instance] = candidate
    return Plan(composition, documents, joins, messages, submodels)


def _describe(
    doc: sbml.CompDocument, composition: Composition, first: sbml.CompDocument
) -> None:
    """Give a model the notes of a composition, the terms of use and a model history.

    Args:
        doc: the document of the top model, changed in place.
        composition: the composition.
        first: the model of the first instance, whose history the model takes.
    """
    doc.set_notes(str(Notes(f"{composition.notes or ''}\n\n{dedent(terms_of_use)}")))
    history = first.history()
    if history is not None:
        doc.set_history(history)


def _top_document(plan: Plan) -> sbml.CompDocument:
    """Get the document of a composition with its top model, without its members."""
    composition = plan.composition
    first = next(iter(plan.documents.values()))
    doc = sbml.CompDocument.new()
    doc.set_model_attribute("metaid", f"meta_{composition.id}")
    doc.set_model_attribute("id", composition.id)
    if composition.name:
        doc.set_model_attribute("name", composition.name)
    _describe(doc, composition, first)
    for attribute in UNIT_ATTRIBUTES:
        units = first.model_attribute(attribute)
        if units is not None:
            doc.set_model_attribute(attribute, units)
    return doc


def _reference(doc: sbml.CompDocument, definition: str, sid: str) -> sbml.SBaseRef:
    """Reference an element of a submodel by its port if it has one, else by its id."""
    port = next((p for p in doc.ports(model=definition) if p.id_ref == sid), None)
    if port is not None:
        return sbml.SBaseRef(port_ref=port.id)
    return sbml.SBaseRef(id_ref=sid)


def _top_element(
    doc: sbml.CompDocument,
    kind: str,
    source: str,
    definition: str,
    sid: str,
    compartment: str | None,
) -> bool:
    """Add the element of the top model of a join and say whether it is the definition.

    A compartment, a species or a parameter of the top model is the definition: a
    copy of the element of the member the join takes the definition from, which
    replaces the element of every member alike (`comp:replacedElement`), so that the
    submodels are equal members of the top model. A reaction or a function
    definition refers to elements of its own submodel, it cannot be copied into the
    top model: its element of the top model is a placeholder, which the element of
    the member replaces (`comp:replacedBy`).

    Args:
        doc: the comp document, changed in place.
        kind: the kind of the element of the member the join takes the definition
            from.
        source: the id of that element.
        definition: the model definition of that member.
        sid: the id of the element of the top model.
        compartment: the compartment of the top model of a species.
    """
    metaid = f"join__{sid}"
    if kind in ("compartment", "species", "parameter"):
        # the copy gets its id as it is added: the id of the member may be taken
        doc.copy_element(source, source_model=definition, id=sid, meta_id=metaid)
        if kind == "species":
            doc.set_attribute(sid, "compartment", compartment)
        return True
    if kind in ("reaction", "functionDefinition"):
        doc.add_element(kind, sid, attributes={"metaid": metaid})
        return False
    raise TypeError(f"An element of the kind '{kind}' cannot be joined.")


def comp_document(plan: Plan) -> sbml.CompDocument:
    """Assemble the comp document of a resolved composition.

    `CompDocument` refuses an edit as it is made, e.g. a submodel whose id is taken
    or a replacement of a class which cannot replace the element (a compartment for
    a species), so that no such document gets to the flattening.

    Raises:
        CompositionError: for a comp document which cannot be assembled (code
            `flatten`).
    """
    try:
        return _comp_document(plan)
    except ValueError as err:
        raise CompositionError(
            [error("flatten", f"The comp document cannot be assembled: {err}")]
        ) from err


def _comp_document(plan: Plan) -> sbml.CompDocument:
    """Assemble the comp document of a resolved composition."""
    doc = _top_document(plan)
    for source in plan.documents.values():
        doc.copy_unit_definitions(source=source)

    definitions: dict[str, str] = {}
    for instance in plan.composition.instances:
        definition = f"{instance.id}__model"
        # the metaids of a model definition get a prefix, they are unique in the document
        doc.add_model_definition(
            plan.documents[instance.id], definition, meta_id_prefix=f"{instance.id}__"
        )
        # a joinable element without a metaid gets one, which the element of the
        # flat model keeps if it replaces a placeholder of the top model
        doc.add_meta_ids(
            f"{instance.id}__meta_", kinds=sorted(JOINABLE), model=definition
        )
        doc.add_submodel(sbml.Submodel(plan.submodels[instance.id], definition))
        definitions[instance.id] = definition

    kept_compartment: dict[tuple[str, str | None], str] = {
        (i, sid): join.id for join in plan.joins for i, sid in join.members.items()
    }
    index = {instance: elements(source) for instance, source in plan.documents.items()}
    kinds = {join.id: index[join.keep][join.members[join.keep]] for join in plan.joins}
    # the compartments first: a species of the top model names its compartment
    ordered = sorted(plan.joins, key=lambda j: kinds[j.id] != "compartment")
    deleted: set[tuple[str, str, str]] = set()

    def delete_rule(
        instance: str, sid: str, by: Literal["rule", "initial_assignment"]
    ) -> None:
        key = (instance, sid, by)
        definition = definitions[instance]
        if key in deleted or doc.element(sid, by=by, model=definition) is None:
            return
        deleted.add(key)
        metaid = f"{instance}__deleted_{len(deleted)}"
        doc.set_attribute(sid, "metaid", metaid, by=by, model=definition)
        doc.add_deletion(plan.submodels[instance], sbml.Deletion(meta_id_ref=metaid))

    for item in plan.composition.instances:
        for ref in item.deletions:
            kind, _, target = ref.rpartition(":")
            if kind in ("rule", "initial"):
                delete_rule(
                    item.id, target, "rule" if kind == "rule" else "initial_assignment"
                )
            else:
                deletion = (
                    sbml.Deletion(port_ref=target)
                    if kind == "port"
                    else sbml.Deletion(id_ref=target)
                )
                doc.add_deletion(plan.submodels[item.id], deletion)
    taken = set(kinds) | set(plan.submodels.values()) | set(definitions.values())
    for item in plan.composition.instances:
        taken.update(item.flat_id(sid) for sid in index[item.id])
    for join in ordered:
        kept = join.members[join.keep]
        compartment = None
        if kinds[join.id] == "species":
            compartment = kept_compartment[
                join.keep, plan.documents[join.keep].attribute(kept, "compartment")
            ]
        is_definition = _top_element(
            doc, kinds[join.id], kept, definitions[join.keep], join.id, compartment
        )
        if join.replacement == "replacedElement" and not is_definition:
            raise ValueError(f"{join.id} requires replacedBy to retain its local math.")
        if join.replacement == "replacedBy":
            is_definition = False
        if not is_definition:
            doc.set_replaced_by(
                join.id,
                sbml.ReplacedBy(
                    plan.submodels[join.keep],
                    _reference(doc, definitions[join.keep], join.members[join.keep]),
                ),
            )
        for instance, sid in join.members.items():
            if instance == join.keep and not is_definition:
                continue
            definition = definitions[instance]
            factor_id = None
            if instance in join.conversion_factors:
                factor_id = f"cf_{join.id}_{instance}"
                while factor_id in taken:
                    factor_id += "_"
                taken.add(factor_id)
                doc.add_element(
                    "parameter",
                    factor_id,
                    attributes={
                        "value": str(join.conversion_factors[instance]),
                        "constant": "true",
                        "units": "dimensionless",
                        "name": f"Unit conversion from {instance}.{sid} to {join.id}",
                    },
                )
            doc.add_replaced_element(
                join.id,
                sbml.ReplacedElement(
                    plan.submodels[instance],
                    _reference(doc, definition, sid),
                    conversion_factor=factor_id,
                ),
            )
            if instance == join.keep:
                # the rules of the member with the definition define the element
                continue
            for by in DELETED:
                delete_rule(instance, sid, by)
    for name, target in plan.composition.ports.items():
        inst, _, sid = target.rpartition(".")
        if inst and inst not in definitions:
            raise ValueError(f"Port {name} names unknown instance {inst}.")
        linked = kept_compartment.get((inst, sid)) if inst else sid
        if linked is not None:
            if linked not in kinds:
                raise ValueError(f"Port {name} needs a top element or instance.symbol.")
            port = sbml.Port(name, id_ref=linked)
        else:
            if sid not in index[inst]:
                raise ValueError(f"Unknown port target {target}.")
            port = sbml.Port(
                name, id_ref=plan.submodels[inst], sbase_ref=sbml.SBaseRef(id_ref=sid)
            )
        doc.add_port(port)
    return doc


def _problems(comp: sbml.CompDocument) -> list[str]:
    """Get what keeps a comp document from being flattened.

    The references which do not resolve and the ids which are stated twice, and for
    a document without these the errors of the validation of SBML and of the
    package, without the checks of units and of modeling practice.
    """
    problems = comp.check()
    if problems:
        return problems
    report = sbml.validate(
        comp.to_xml(),
        options={"units_consistency": False, "modeling_practice": False},
    )
    return [
        f"{finding['code']}: {' '.join(finding['message'].split())[:400]}"
        for finding in report["findings"]
        if finding["severity"] == "error"
    ]


def flatten(
    comp: sbml.CompDocument,
    instances: list[str],
    namespaces: Mapping[str, str] | None = None,
) -> sbml.CompDocument:
    """Flatten a comp document and give its elements the ids of the submodels back.

    The flattening is the one of sbmlsim-core, which gives the ids of the elements
    of a submodel the prefix `<submodel>__`. `CompDocument.remove_id_prefix` removes
    the prefixes from the ids, the unit definitions and the metaids with their
    references. The flat model has no package `comp` and the math of the members as
    it is.

    Args:
        comp: the comp document.
        instances: the ids of the submodels, whose prefixes are removed.
        namespaces: explicit flat namespaces by native submodel ID.

    Raises:
        CompositionError: for a comp document which cannot be flattened (code
            `flatten`), and for elements of different instances which get one id
            (code `id-collision`).
    """
    problems = _problems(comp)
    text = ""
    if not problems:
        try:
            text = comp.flatten()
        except (ValueError, CompileError) as err:
            problems = [" ".join(str(err).split())[:400]]
    if problems:
        # Prefer specific dangling references over the generic package summary.
        problems = [m for m in problems if not m.startswith("1090105:")] or problems
        raise CompositionError(
            [
                error("flatten", f"The composition cannot be flattened: {problem}")
                for problem in problems
            ]
        )
    flat = sbml.CompDocument(text)
    try:
        # Normalize shared units and metaids even for namespaced instances.
        # Shield private symbols and top IDs from recursive prefix stripping.
        rename: dict[str, str] = {}
        restore: dict[str, str] = {}
        reserved = {e.id for e in flat.elements() if e.id}
        top = set(elements(comp))
        longest_first = sorted(instances, key=len, reverse=True)
        for sid in elements(flat):
            owner = next(
                (k for k in longest_first if sid.startswith(k + "__")),
                None,
            )
            if owner is None or (sid not in top and owner not in (namespaces or {})):
                continue
            temp = f"_protected_{len(rename)}"
            while temp in reserved or any(temp.startswith(k + "__") for k in instances):
                temp = "x" + temp
            rename[sid] = temp
            restore[temp] = (
                sid
                if sid in top
                else f"{(namespaces or {})[owner]}__{sid[len(owner) + 2 :]}"
            )
        if rename:
            flat.rename_ids(rename)
        flat.remove_id_prefix([f"{instance}__" for instance in instances])
        if restore:
            flat.rename_ids(restore)
    except ValueError as err:
        raise CompositionError(
            [
                error(
                    "id-collision",
                    f"The elements of the instances do not get their ids back: {err}. "
                    "Join the elements or rename one with a join of one member.",
                )
            ]
        ) from err
    return flat
