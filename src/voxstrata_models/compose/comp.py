"""The comp document of a composition and its flat model.

The document has a model definition per instance, a submodel per instance and an
element of the top model per join. The submodels are equal members of the top model:
the element of the top model is the definition, a copy of the element of the member
the join takes it from, and replaces the element of every member alike
(`comp:replacedElement`). The rules and initial assignments of the element are
deleted (`comp:deletion`) in every member but the one with the definition. A reaction
or a function definition cannot be copied into the top model, the element of the
member replaces its placeholder (`comp:replacedBy`).

The document is a `CompDocument` of sbmlsim-core (`sbmlsim_core.sbml`), which
assembles, checks, validates and flattens it; the comp package of libsbml is not
used. libsbml core is used where `CompDocument` has no equivalent yet:

- the models of the instances are libsbml documents (`library`), whose classes,
  attributes and math `plan` reads;
- the notes and the model history of the top model (`_top_document`);
- the flat model is read by libsbml to rename its ids, without the prefixes
  `<instance>__` of the flattening (`_restore_ids`). Reading it needs three
  repairs, of the prefixes of the packages (`_flat_document`), of the RDF
  annotations (`_read_annotations`) and of nested sums and products (`_keep_math`),
  which go with the renaming once `CompDocument` renames ids.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from textwrap import dedent
from typing import Literal
from xml.etree import ElementTree

import libsbml
from pkpdsim.templates import terms_of_use
from sbmlsim_core import CompileError, sbml
from sbmlutils.notes import Notes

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
#: the classes of the elements with a math
MATH = (
    libsbml.FunctionDefinition,
    libsbml.InitialAssignment,
    libsbml.Rule,
    libsbml.Constraint,
    libsbml.KineticLaw,
    libsbml.Trigger,
    libsbml.Delay,
    libsbml.Priority,
    libsbml.EventAssignment,
)
#: the prefixes of the namespaces of an RDF annotation, as libsbml reads them
for _prefix, _uri in {
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "dcterms": "http://purl.org/dc/terms/",
    "vCard": "http://www.w3.org/2001/vcard-rdf/3.0#",
    "vCard4": "http://www.w3.org/2006/vcard/ns#",
    "bqbiol": "http://biomodels.net/biology-qualifiers/",
    "bqmodel": "http://biomodels.net/model-qualifiers/",
}.items():
    ElementTree.register_namespace(_prefix, _uri)
#: what sets a joined element in a member, deleted in all but the kept member
DELETED: tuple[Literal["rule", "initial_assignment"], ...] = (
    "rule",
    "initial_assignment",
)
#: the kinds of these elements in a `CompDocument`
JOINABLE_KINDS = frozenset(
    {"compartment", "species", "parameter", "reaction", "functionDefinition"}
)
#: the unit attributes the top model takes from the model of the first instance
UNIT_ATTRIBUTES = (
    "TimeUnits",
    "SubstanceUnits",
    "ExtentUnits",
    "VolumeUnits",
    "AreaUnits",
    "LengthUnits",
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


def describe(
    model: libsbml.Model, composition: Composition, first: libsbml.Model
) -> None:
    """Give a model the notes of a composition, the terms of use and a model history.

    Args:
        model: the top model or the flat model, changed in place.
        composition: the composition.
        first: the model of the first instance, whose history the model takes.
    """
    model.setNotes(Notes(f"{composition.notes or ''}\n\n{dedent(terms_of_use)}").xml)
    if first.isSetModelHistory():
        model.setModelHistory(first.getModelHistory())


def _top_document(plan: Plan) -> sbml.CompDocument:
    """Get the document of a composition with its top model, without its members.

    The notes and the model history of the top model are written with libsbml core:
    `CompDocument` sets attributes, but no notes and no model history.
    """
    composition = plan.composition
    first = next(iter(plan.documents.values())).getModel()
    described = libsbml.SBMLDocument(3, 2)
    top = described.createModel()
    top.setMetaId(f"meta_{composition.id}")
    describe(top, composition, first)
    doc = sbml.CompDocument(libsbml.writeSBMLToString(described))
    doc.set_model_attribute("id", composition.id)
    if composition.name:
        doc.set_model_attribute("name", composition.name)
    for attribute in UNIT_ATTRIBUTES:
        if getattr(first, f"isSet{attribute}")():
            doc.set_model_attribute(
                f"{attribute[0].lower()}{attribute[1:]}",
                getattr(first, f"get{attribute}")(),
            )
    return doc


def _reference(doc: sbml.CompDocument, definition: str, sid: str) -> sbml.SBaseRef:
    """Reference an element of a submodel by its port if it has one, else by its id."""
    port = next((p for p in doc.ports(model=definition) if p.id_ref == sid), None)
    if port is not None:
        return sbml.SBaseRef(port_ref=port.id)
    return sbml.SBaseRef(id_ref=sid)


def _top_element(
    doc: sbml.CompDocument,
    element: libsbml.SBase,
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
        element: the element of the member the join takes the definition from.
        definition: the model definition of that member.
        sid: the id of the element of the top model.
        compartment: the compartment of the top model of a species.
    """
    metaid = f"join__{sid}"
    if isinstance(element, (libsbml.Compartment, libsbml.Species, libsbml.Parameter)):
        # the copy gets its id as it is added: the id of the member may be taken
        doc.copy_element(
            element.getId(), source_model=definition, id=sid, meta_id=metaid
        )
        if isinstance(element, libsbml.Species):
            doc.set_attribute(sid, "compartment", compartment)
        return True
    if isinstance(element, libsbml.Reaction):
        doc.add_element("reaction", sid, attributes={"metaid": metaid})
    elif isinstance(element, libsbml.FunctionDefinition):
        doc.add_element("functionDefinition", sid, attributes={"metaid": metaid})
    else:
        raise TypeError(f"An element of {type(element).__name__} cannot be joined.")
    return False


def comp_document(plan: Plan) -> sbml.CompDocument:
    """Assemble the comp document of a resolved composition.

    Raises:
        CompositionError: for a comp document which cannot be assembled.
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
    sources = {
        instance: libsbml.writeSBMLToString(source)
        for instance, source in plan.documents.items()
    }
    for source in sources.values():
        doc.copy_unit_definitions(source=source)

    definitions: dict[str, str] = {}
    for instance in plan.composition.instances:
        definition = f"{instance.id}__model"
        # the metaids of a model definition get a prefix, they are unique in the document
        doc.add_model_definition(
            sources[instance.id], definition, meta_id_prefix=f"{instance.id}__"
        )
        for element in doc.elements(model=definition):
            # a joinable element without a metaid gets one, which the element of the
            # flat model keeps if it replaces a placeholder of the top model
            if (
                element.kind in JOINABLE_KINDS
                and element.id is not None
                and element.meta_id is None
            ):
                doc.set_attribute(
                    element.id,
                    "metaid",
                    f"{instance.id}__meta_{element.id}",
                    model=definition,
                )
        doc.add_submodel(sbml.Submodel(plan.submodels[instance.id], definition))
        definitions[instance.id] = definition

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
        is_definition = _top_element(
            doc, kept, definitions[join.keep], join.id, compartment
        )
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
            doc.add_replaced_element(
                join.id,
                sbml.ReplacedElement(
                    plan.submodels[instance], _reference(doc, definition, sid)
                ),
            )
            if instance == join.keep:
                # the rules of the member with the definition define the element
                continue
            for by in DELETED:
                # a rule and an initial assignment have no id: the deletion names
                # the metaid they get
                if doc.element(sid, by=by, model=definition) is None:
                    continue
                deletion += 1
                metaid = f"{instance}__deleted_{deletion}"
                doc.set_attribute(sid, "metaid", metaid, by=by, model=definition)
                doc.add_deletion(
                    plan.submodels[instance], sbml.Deletion(meta_id_ref=metaid)
                )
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


def flatten(comp: sbml.CompDocument, instances: list[str]) -> libsbml.SBMLDocument:
    """Flatten a comp document and give its elements the ids of the submodels back.

    The flattening is the one of sbmlsim-core, which gives the ids of the elements
    of a submodel the prefix `<submodel>__`.

    Raises:
        CompositionError: for a comp document which cannot be flattened, and for
            elements of different instances which get one id.
    """
    problems = _problems(comp)
    text = ""
    if not problems:
        try:
            text = comp.flatten()
        except (ValueError, CompileError) as err:
            problems = [" ".join(str(err).split())[:400]]
    if problems:
        raise CompositionError(
            [
                error("flatten", f"The composition cannot be flattened: {problem}")
                for problem in problems
            ]
        )
    flat = _flat_document(text, comp)
    model = flat.getModel()
    _read_annotations(model)
    _keep_math(model)
    _restore_ids(model, instances)
    return flat


def _flat_document(text: str, comp: sbml.CompDocument) -> libsbml.SBMLDocument:
    """Read a flattened model into a document with the packages of the comp document.

    The flattening declares the namespace of a package with a prefix of its own
    (`a0`), which libsbml keeps and writes. The model is set in a new document, which
    declares the packages with the prefixes of the comp document.
    """
    read = libsbml.readSBMLFromString(text)
    flat = libsbml.SBMLDocument(read.getLevel(), read.getVersion())
    for prefix, uri, required in comp.packages():
        if read.getNamespaces().hasURI(uri):
            flat.enablePackage(uri, prefix, True)
            flat.setPackageRequired(prefix, required)
    flat.setModel(read.getModel())
    return flat


def _read_annotations(model: libsbml.Model) -> None:
    """Make libsbml read the RDF annotations of a flattened model.

    The flattening writes an annotation without the prefixes of its namespaces (an
    `RDF` element in a default namespace), in which libsbml finds no terms and no
    model history. The annotation is set again with the prefixes libsbml expects.
    """
    for element in [model, *model.getListOfAllElements()]:
        if element.isSetAnnotation():
            root = ElementTree.fromstring(element.getAnnotationString())
            element.setAnnotation(
                "".join(ElementTree.tostring(c, encoding="unicode") for c in root)
            )


def _nary(node: libsbml.ASTNode) -> None:
    """Make the sums and products of a math n-ary again, in place.

    libsbml reads `a * b * (c * d)` as the binary tree `((a * b) * (c * d))` and
    writes a nested sum or product as a single one, `a * b * c * d`, which is
    evaluated in another order. The left operand of a sum or a product which is one
    itself is the part libsbml nested: its operands are lifted, so that the math is
    written as it was read.
    """
    for k in range(node.getNumChildren()):
        _nary(node.getChild(k))
    if node.getType() not in (libsbml.AST_PLUS, libsbml.AST_TIMES):
        return
    left = node.getChild(0)
    if left is None or left.getType() != node.getType():
        return
    operands = [left.getChild(k).deepCopy() for k in range(left.getNumChildren())]
    node.removeChild(0, True)
    for k, operand in enumerate(operands):
        node.insertChild(k, operand)


def _keep_math(model: libsbml.Model) -> None:
    """Keep the sums and products of the math of a model which libsbml has read."""
    for element in model.getListOfAllElements():
        if isinstance(element, MATH) and element.isSetMath():
            math = element.getMath().deepCopy()
            _nary(math)
            element.setMath(math)


def _restore_ids(model: libsbml.Model, instances: list[str]) -> None:
    """Remove the prefixes `<instance>__` the flattening gives the ids and metaids.

    The ids are renamed with libsbml core, which renames their references in math
    and attributes with them: `CompDocument` cannot rename an id yet.
    """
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
