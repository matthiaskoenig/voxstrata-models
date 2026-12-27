"""Directed information flow through the actual SBML equations of a model."""

from xml.etree import ElementTree as ET

MATH = "{http://www.w3.org/1998/Math/MathML}"


def dependencies(xml: str) -> list[tuple[str, str, str]]:
    """Return unique (input, affected symbol, mechanism) edges.

    Read the model's MathML directly. Tokenizing rendered formulas would mistake
    names in numeric units and local parameters for model variables. A reaction
    reads its kinetic law and writes species balances, including reverse fluxes.
    """
    model = ET.fromstring(xml).find("{*}model")
    if model is None:
        return []
    edges: set[tuple[str, str, str]] = set()

    def add(source: str | None, target: str | None, kind: str) -> None:
        if source and target:
            edges.add((source, target, kind))

    def inputs(element: ET.Element) -> set[str]:
        return {
            (node.text or "").strip()
            for node in element.iterfind(f"{MATH}math//{MATH}ci")
        }

    def assign(element: ET.Element, target: str | None, kind: str) -> None:
        for sid in inputs(element):
            add(sid, target, kind)

    for function in model.findall("{*}listOfFunctionDefinitions/{*}functionDefinition"):
        arguments = {
            (node.text or "").strip()
            for node in function.iterfind(
                f"{MATH}math/{MATH}lambda/{MATH}bvar/{MATH}ci"
            )
        }
        for sid in inputs(function) - arguments:
            add(sid, function.get("id"), "function")

    for initial in model.findall("{*}listOfInitialAssignments/{*}initialAssignment"):
        assign(initial, initial.get("symbol"), "initial")

    for rule in model.findall("{*}listOfRules/*"):
        match rule.tag.rsplit("}", 1)[-1]:
            case "assignmentRule":
                assign(rule, rule.get("variable"), "assignment")
            case "rateRule":
                assign(rule, rule.get("variable"), "rate")
            case "algebraicRule":
                # A constraint has no designated output. Keep all coupled terms.
                terms = inputs(rule)
                for target in terms:
                    for source in terms - {target}:
                        add(source, target, "algebraic")

    for event in model.findall("{*}listOfEvents/{*}event"):
        controls = set()
        for tag in ("trigger", "delay", "priority"):
            for part in event.findall("{*}" + tag):
                controls.update(inputs(part))
        for update in event.findall("{*}listOfEventAssignments/{*}eventAssignment"):
            for sid in controls | inputs(update):
                add(sid, update.get("variable"), "event")

    species = {s.get("id"): s for s in model.findall("{*}listOfSpecies/{*}species")}
    truth = {"true", "1"}
    for sid, item in species.items():
        amount = item.get("hasOnlySubstanceUnits") in truth
        if ("initialConcentration" if amount else "initialAmount") in item.attrib:
            add(item.get("compartment"), sid, "initial")

    for reaction in model.findall("{*}listOfReactions/{*}reaction"):
        rate = reaction.get("id")
        law = reaction.find("{*}kineticLaw")
        if law is not None:
            local = {p.get("id") for p in law.findall("{*}listOfLocalParameters/*")}
            for source in inputs(law) - local:
                add(source, rate, "kinetic law")
        for group, role in (("Reactants", "reactant"), ("Products", "product")):
            for ref in reaction.findall(f"{{*}}listOf{group}/{{*}}speciesReference"):
                sid = ref.get("species")
                item = species.get(sid)
                if item is None or any(
                    item.get(key) in truth for key in ("boundaryCondition", "constant")
                ):
                    continue
                add(rate, sid, role)
                add(ref.get("id"), sid, "stoichiometry")
                factor = item.get("conversionFactor", model.get("conversionFactor"))
                add(factor, sid, "conversion")
                if item.get("hasOnlySubstanceUnits") not in truth:
                    add(item.get("compartment"), sid, "concentration")

    return sorted(edges)
