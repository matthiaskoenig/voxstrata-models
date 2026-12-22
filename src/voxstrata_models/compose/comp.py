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
used. libsbml core is used without the package:

- the models of the instances are libsbml documents (`library`), whose classes,
  attributes and math `plan` reads;
- the notes and the model history of the top model and of the flat model
  (`describe`);
- the flat model, without the prefixes `<instance>__` of the flattening, is a
  libsbml document (`flatten`), which the phases, the fields and the voxel reference
  read and change. libsbml reads `a * b * (c * d)` as a binary tree and writes it as
  `a * b * c * d`: `_keep_math` keeps the math as the members state it.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from textwrap import dedent
from typing import Literal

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
        # a joinable element without a metaid gets one, which the element of the
        # flat model keeps if it replaces a placeholder of the top model
        doc.add_meta_ids(
            f"{instance.id}__meta_", kinds=sorted(JOINABLE_KINDS), model=definition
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
    of a submodel the prefix `<submodel>__`. `CompDocument.remove_id_prefix` removes
    the prefixes from the ids, the unit definitions and the metaids with their
    references. The flat model has no package `comp` and is read by libsbml core,
    whose reading nests the sums and products of a math anew (`_keep_math`).

    Args:
        comp: the comp document.
        instances: the ids of the submodels, whose prefixes are removed.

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
        raise CompositionError(
            [
                error("flatten", f"The composition cannot be flattened: {problem}")
                for problem in problems
            ]
        )
    flat = sbml.CompDocument(text)
    try:
        flat.remove_id_prefix([f"{instance}__" for instance in instances])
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
    document = libsbml.readSBMLFromString(flat.to_xml())
    _keep_math(document.getModel())
    return document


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
    """Keep the nested sums and products of the math of a model libsbml has read.

    This repairs the reading of libsbml core, not the flattening: the flattened
    text has the math of the members as it is.
    """
    for element in model.getListOfAllElements():
        if isinstance(element, MATH) and element.isSetMath():
            math = element.getMath().deepCopy()
            _nary(math)
            element.setMath(math)
