"""The comp document of a composition and its flat model.

The document has a model definition per instance, a submodel per instance and an
element of the top model per join. The submodels are equal members of the top model:
the element of the top model is the definition, a copy of the element of the member
the join takes it from, and replaces the element of every member alike
(`comp:replacedElement`). The rules and initial assignments of the element are
deleted (`comp:deletion`) in every member but the one with the definition. A reaction
or a function definition cannot be copied into the top model, the element of the
member replaces its placeholder (`comp:replacedBy`). libsbml flattens the document;
the flat model gets the ids of the submodels back, without the prefixes
`<instance>__` of the flattening.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field

import libsbml

from voxstrata_models.compose.format import (
    AutoJoin,
    Composition,
    CompositionError,
    Message,
    error,
)
from voxstrata_models.compose.library import (
    LIBRARY,
    LibraryModel,
    instance_document,
)

#: the classes of the elements an instance shares with others
JOINABLE = (
    libsbml.Compartment,
    libsbml.Species,
    libsbml.Parameter,
    libsbml.Reaction,
    libsbml.FunctionDefinition,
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
    documents: dict[str, libsbml.SBMLDocument]
    joins: list[ResolvedJoin] = field(default_factory=list)
    messages: list[Message] = field(default_factory=list)
    submodels: dict[str, str] = field(default_factory=dict)


def elements(document: libsbml.SBMLDocument) -> dict[str, libsbml.SBase]:
    """Get the joinable elements of a model by their ids."""
    model = document.getModel()
    return {
        element.getId(): element
        for elements in (
            model.getListOfCompartments(),
            model.getListOfSpecies(),
            model.getListOfParameters(),
            model.getListOfReactions(),
            model.getListOfFunctionDefinitions(),
        )
        for element in elements
    }


def definition(element: libsbml.SBase, model: libsbml.Model) -> str:
    """Get what defines an element: its attributes and the math which sets it.

    Notes, annotations, metaids and SBO terms do not count, names only for species,
    which say what substance they are.
    """
    copy = element.clone()
    copy.unsetNotes()
    copy.unsetAnnotation()
    copy.unsetMetaId()
    copy.unsetSBOTerm()
    if not isinstance(copy, libsbml.Species):
        copy.unsetName()
    sid = element.getId()
    math = [
        f"{rule.getElementName()}: {libsbml.formulaToL3String(rule.getMath())}"
        for rule in model.getListOfRules()
        if rule.getVariable() == sid
    ]
    math.extend(
        f"initialAssignment: {libsbml.formulaToL3String(a.getMath())}"
        for a in model.getListOfInitialAssignments()
        if a.getSymbol() == sid
    )
    return "\n".join([copy.toSBML(), *math])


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
    documents: dict[str, libsbml.SBMLDocument] = {}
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
            documents[instance.id] = instance_document(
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
    if messages:
        raise CompositionError(messages)

    order = [i.id for i in composition.instances]
    coupling = {i.id for i in composition.instances if library[i.model].kind.couples}
    index = {sid: elements(doc) for sid, doc in documents.items()}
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
        joins.append(ResolvedJoin(join.id, members, keep))

    targets = {join.id for join in joins}
    shared: dict[str, list[str]] = {}
    for instance in order:
        for sid in index[instance]:
            if (instance, sid) not in claimed:
                shared.setdefault(sid, []).append(instance)
    differing: list[tuple[str, list[str]]] = []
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
            reference = definition(index[keep][sid], documents[keep].getModel())
            others = [
                h
                for h in holders
                if h not in coupling
                and h != keep
                and definition(index[h][sid], documents[h].getModel()) != reference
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

    # A joined species lives in a compartment of the flat model: pull its kept
    # compartment into a join of its own if no join holds it.
    by_member = {(i, sid): join for join in joins for i, sid in join.members.items()}
    for join in list(joins):
        element = index[join.keep][join.members[join.keep]]
        if isinstance(element, libsbml.Species):
            compartment = element.getCompartment()
            if (join.keep, compartment) not in by_member:
                pulled = ResolvedJoin(
                    compartment, {join.keep: compartment}, join.keep, True
                )
                joins.append(pulled)
                by_member[join.keep, compartment] = pulled
    # submodel ids share the namespace of the element ids of the top-level model
    taken = {sid for ids in index.values() for sid in ids}
    submodels = {
        instance: instance if instance not in taken else f"{instance}_submodel"
        for instance in order
    }
    return Plan(composition, documents, joins, messages, submodels)


def _prefix_metaids(definition: libsbml.Model, prefix: str) -> None:
    """Make the metaids of a model definition unique in the document.

    A joinable element without a metaid gets one: comp requires a metaid on an
    element which replaces one with a metaid.
    """
    for element in [definition, *definition.getListOfAllElements()]:
        if not element.isSetMetaId():
            if isinstance(element, JOINABLE):
                element.setMetaId(f"{prefix}__meta_{element.getId()}")
            continue
        old = element.getMetaId()
        annotation = element.getAnnotationString() if element.isSetAnnotation() else ""
        element.setMetaId(f"{prefix}__{old}")
        if annotation:
            element.setAnnotation(
                annotation.replace(f'"#{old}"', f'"#{prefix}__{old}"')
            )


def _reference(
    sbase_ref: libsbml.SBaseRef, definition: libsbml.Model, sid: str
) -> None:
    """Reference an element of a submodel by its port if it has one, else by its id."""
    ports = definition.getPlugin("comp").getListOfPorts()
    port = next((p for p in ports if p.getIdRef() == sid), None)
    if port is not None:
        sbase_ref.setPortRef(port.getId())
    else:
        sbase_ref.setIdRef(sid)


def _top_element(
    top: libsbml.Model, element: libsbml.SBase, sid: str, compartment: str | None
) -> tuple[libsbml.SBase, bool]:
    """Add the element of the top model of a join and say whether it is the definition.

    A compartment, a species or a parameter of the top model is the definition: a
    copy of the element of the member the join takes the definition from, which
    replaces the element of every member alike (`comp:replacedElement`), so that the
    submodels are equal members of the top model. A reaction or a function
    definition refers to elements of its own submodel, it cannot be copied into the
    top model: its element of the top model is a placeholder, which the element of
    the member replaces (`comp:replacedBy`).
    """
    metaid = f"join__{sid}"
    copied = isinstance(
        element, (libsbml.Compartment, libsbml.Species, libsbml.Parameter)
    )
    result: libsbml.SBase
    if copied:
        # the copy gets its id before it is added: the id of the member may be taken
        copy = element.clone()
        copy.setId(sid)
        copy.setMetaId(metaid)
        if isinstance(copy, libsbml.Compartment):
            top.addCompartment(copy)
            result = top.getCompartment(sid)
        elif isinstance(copy, libsbml.Species):
            copy.setCompartment(compartment)
            top.addSpecies(copy)
            result = top.getSpecies(sid)
        else:
            top.addParameter(copy)
            result = top.getParameter(sid)
        if result.getPlugin("comp") is None:
            # the copy of an element of a document without comp
            result.enablePackageInternal(
                libsbml.CompExtension.getXmlnsL3V1V1(), "comp", True
            )
    elif isinstance(element, libsbml.Reaction):
        result = top.createReaction()
        result.setReversible(False)
    elif isinstance(element, libsbml.FunctionDefinition):
        result = top.createFunctionDefinition()
        result.setMath(element.getMath())
    else:
        raise TypeError(f"An element of {type(element).__name__} cannot be joined.")
    result.setId(sid)
    result.setMetaId(metaid)
    return result, copied


def comp_document(plan: Plan) -> libsbml.SBMLDocument:
    """Assemble the comp document of a resolved composition."""
    composition = plan.composition
    doc = libsbml.SBMLDocument(3, 2)
    namespaces = doc.getSBMLNamespaces().getNamespaces()
    for source in plan.documents.values():
        source_namespaces = source.getSBMLNamespaces().getNamespaces()
        for k in range(source_namespaces.getNumNamespaces()):
            uri, prefix = source_namespaces.getURI(k), source_namespaces.getPrefix(k)
            if prefix and not namespaces.hasURI(uri):
                doc.enablePackage(uri, prefix, True)
                doc.setPackageRequired(prefix, source.getPackageRequired(prefix))
    if not namespaces.hasURI(libsbml.CompExtension.getXmlnsL3V1V1()):
        doc.enablePackage(libsbml.CompExtension.getXmlnsL3V1V1(), "comp", True)
    doc.setPackageRequired("comp", True)

    top = doc.createModel()
    top.setId(composition.id)
    top.setMetaId(f"meta_{composition.id}")
    if composition.name:
        top.setName(composition.name)
    first = next(iter(plan.documents.values())).getModel()
    for attribute in (
        "TimeUnits",
        "SubstanceUnits",
        "ExtentUnits",
        "VolumeUnits",
        "AreaUnits",
        "LengthUnits",
    ):
        if getattr(first, f"isSet{attribute}")():
            getattr(top, f"set{attribute}")(getattr(first, f"get{attribute}")())
    for source in plan.documents.values():
        for unit in source.getModel().getListOfUnitDefinitions():
            if top.getUnitDefinition(unit.getId()) is None:
                top.addUnitDefinition(unit)

    comp_doc = doc.getPlugin("comp")
    comp_top = top.getPlugin("comp")
    definitions: dict[str, libsbml.ModelDefinition] = {}
    for instance in composition.instances:
        definition = libsbml.ModelDefinition(plan.documents[instance.id].getModel())
        definition.setId(f"{instance.id}__model")
        _prefix_metaids(definition, instance.id)
        comp_doc.addModelDefinition(definition)
        definitions[instance.id] = comp_doc.getModelDefinition(f"{instance.id}__model")
        submodel = comp_top.createSubmodel()
        submodel.setId(plan.submodels[instance.id])
        submodel.setModelRef(f"{instance.id}__model")

    kept_compartment = {
        (i, sid): join.id for join in plan.joins for i, sid in join.members.items()
    }
    ordered = sorted(
        plan.joins,
        key=lambda j: (
            not isinstance(
                elements(plan.documents[j.keep])[j.members[j.keep]], libsbml.Compartment
            )
        ),
    )
    deletion = 0
    for join in ordered:
        kept = elements(plan.documents[join.keep])[join.members[join.keep]]
        compartment = None
        if isinstance(kept, libsbml.Species):
            compartment = kept_compartment[join.keep, kept.getCompartment()]
        element, is_definition = _top_element(top, kept, join.id, compartment)
        plugin = element.getPlugin("comp")
        if not is_definition:
            replaced_by = plugin.createReplacedBy()
            replaced_by.setSubmodelRef(plan.submodels[join.keep])
            _reference(replaced_by, definitions[join.keep], join.members[join.keep])
        for instance, sid in join.members.items():
            if instance == join.keep and not is_definition:
                continue
            replaced = plugin.createReplacedElement()
            replaced.setSubmodelRef(plan.submodels[instance])
            _reference(replaced, definitions[instance], sid)
            if instance == join.keep:
                # the rules of the member with the definition define the element
                continue
            definition = definitions[instance]
            doomed = [r for r in definition.getListOfRules() if r.getVariable() == sid]
            doomed.extend(
                a
                for a in definition.getListOfInitialAssignments()
                if a.getSymbol() == sid
            )
            for element in doomed:
                deletion += 1
                metaid = f"{instance}__deleted_{deletion}"
                element.setMetaId(metaid)
                removal = comp_top.getSubmodel(
                    plan.submodels[instance]
                ).createDeletion()
                removal.setMetaIdRef(metaid)
    return doc


def _errors(doc: libsbml.SBMLDocument) -> list[str]:
    """Get the errors of a document."""
    return [
        f"{doc.getError(k).getErrorId()}: {doc.getError(k).getShortMessage()}: "
        f"{' '.join(doc.getError(k).getMessage().split())[:400]}"
        for k in range(doc.getNumErrors())
        if doc.getError(k).getSeverity() >= libsbml.LIBSBML_SEV_ERROR
    ]


def flatten(comp: libsbml.SBMLDocument, instances: list[str]) -> libsbml.SBMLDocument:
    """Flatten a comp document and give its elements the ids of the submodels back.

    Raises:
        CompositionError: for a comp document libsbml cannot flatten, and for
            elements of different instances which get one id.
    """
    flat = comp.clone()
    flat.setConsistencyChecks(libsbml.LIBSBML_CAT_UNITS_CONSISTENCY, False)
    flat.setConsistencyChecks(libsbml.LIBSBML_CAT_MODELING_PRACTICE, False)
    properties = libsbml.ConversionProperties()
    properties.addOption("flatten comp", True)
    properties.addOption("leave_ports", False)
    properties.addOption("performValidation", True)
    status = flat.convert(properties)
    errors = _errors(flat)
    if status != libsbml.LIBSBML_OPERATION_SUCCESS or errors:
        raise CompositionError(
            [
                error("flatten", f"libsbml cannot flatten the composition: {e}")
                for e in errors
            ]
            or [
                error(
                    "flatten",
                    f"libsbml cannot flatten the composition (status {status}).",
                )
            ]
        )
    if flat.isPackageEnabled("comp"):
        flat.enablePackage(libsbml.CompExtension.getXmlnsL3V1V1(), "comp", False)
    _restore_ids(flat.getModel(), instances)
    return flat


def _restore_ids(model: libsbml.Model, instances: list[str]) -> None:
    """Remove the prefixes `<instance>__` the flattening gives the ids and metaids."""
    prefix = re.compile(rf"^(?:(?:{'|'.join(map(re.escape, instances))})__)+")
    all_elements = [model, *model.getListOfAllElements()]

    units = {u.getId(): u for u in model.getListOfUnitDefinitions()}
    unit_renames: dict[str, str] = {}
    duplicates: list[str] = []
    for sid, unit in units.items():
        stripped = prefix.sub("", sid)
        if stripped == sid:
            continue
        existing = units.get(stripped)
        if existing is None and stripped not in unit_renames.values():
            unit_renames[sid] = stripped
        elif existing is not None and libsbml.UnitDefinition.areIdentical(
            existing, unit
        ):
            unit_renames[sid] = stripped
            duplicates.append(sid)
        elif existing is None:
            first = next(old for old, new in unit_renames.items() if new == stripped)
            if not libsbml.UnitDefinition.areIdentical(units[first], unit):
                raise CompositionError(
                    [
                        error(
                            "id-collision",
                            f"The units '{first}' and '{sid}' differ but get one id.",
                        )
                    ]
                )
            unit_renames[sid] = stripped
            duplicates.append(sid)
        else:
            raise CompositionError(
                [
                    error(
                        "id-collision",
                        f"The units '{sid}' and '{stripped}' differ but get one id.",
                    )
                ]
            )
    for old, new in unit_renames.items():
        for element in all_elements:
            element.renameUnitSIdRefs(old, new)
    for sid in duplicates:
        model.removeUnitDefinition(sid)
    for old, new in unit_renames.items():
        if old not in duplicates:
            model.getUnitDefinition(old).setId(new)

    all_elements = [model, *model.getListOfAllElements()]
    ids: dict[str, libsbml.SBase] = {}
    renames: dict[str, str] = {}
    for element in all_elements:
        if isinstance(element, libsbml.UnitDefinition) or not element.isSetId():
            continue
        if isinstance(element, (libsbml.SpeciesReference, libsbml.Unit)):
            continue
        sid = element.getId()
        stripped = prefix.sub("", sid)
        if stripped != sid:
            renames[sid] = stripped
        else:
            ids[sid] = element
    collisions = [
        f"'{old}' and '{new}'" if new in ids else f"'{old}'"
        for old, new in renames.items()
        if new in ids or list(renames.values()).count(new) > 1
    ]
    if collisions:
        raise CompositionError(
            [
                error(
                    "id-collision",
                    f"Elements of different instances get one id: {', '.join(sorted(collisions))}. "
                    "Join them or rename one with a join of one member.",
                )
            ]
        )
    for old, new in renames.items():
        for element in all_elements:
            element.renameSIdRefs(old, new)
    for element in all_elements:
        if element.isSetId() and element.getId() in renames:
            element.setId(renames[element.getId()])

    metaids = {e.getMetaId() for e in all_elements if e.isSetMetaId()}
    for element in all_elements:
        if not element.isSetMetaId():
            continue
        old = element.getMetaId()
        new = prefix.sub("", old)
        if new == old or new in metaids:
            continue
        annotation = element.getAnnotationString() if element.isSetAnnotation() else ""
        element.setMetaId(new)
        metaids.discard(old)
        metaids.add(new)
        if annotation:
            element.setAnnotation(annotation.replace(f'"#{old}"', f'"#{new}"'))
