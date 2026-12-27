"""Trace SBML inputs and outputs after composition and voxel sizing."""

from pathlib import Path

from voxstrata_models.compose.dependencies import dependencies
from voxstrata_models.compose.service import Service
from voxstrata_models.compose.studies import injury_example


def test_composed_dependencies(tmp_path: Path) -> None:
    result = Service(tmp_path).composition_build(
        {"composition": injury_example().to_json()}
    )
    edges = result["flat"]["dependencies"]
    assert ("T_threshold", "necrosis_cause_spt", "assignment") in edges
    assert ("necrosis_cause_spt", "necrosis_trigger", "assignment") in edges
    assert ("necrosis_trigger", "tumor", "rate") in edges
    assert ("necrosis_trigger", "necrosis", "rate") in edges
    assert ("necrosis", "SIM", "kinetic law") in edges
    assert ("SIM", "S", "product") in edges
    assert ("Vvoxel", "Vcell", "initial") in edges
    assert ("Vcell", "S", "concentration") in edges
    assert ("S", "SIM", "kinetic law") in edges


def test_mathml_scope_boundaries_and_events() -> None:
    xml = """
    <sbml xmlns="http://www.sbml.org/sbml/level3/version2/core"><model>
      <listOfSpecies>
        <species id="input" compartment="V" boundaryCondition="true"/>
        <species id="S" compartment="V" hasOnlySubstanceUnits="true"/>
      </listOfSpecies>
      <listOfReactions>
        <reaction id="R">
          <listOfReactants><speciesReference species="input"/></listOfReactants>
          <listOfProducts><speciesReference species="S"/></listOfProducts>
          <kineticLaw>
            <math xmlns="http://www.w3.org/1998/Math/MathML">
              <apply><times/><ci> k </ci><ci>input</ci></apply>
            </math>
            <listOfLocalParameters><localParameter id="k"/></listOfLocalParameters>
          </kineticLaw>
        </reaction>
      </listOfReactions>
      <listOfEvents>
        <event>
          <trigger><math xmlns="http://www.w3.org/1998/Math/MathML">
            <apply><gt/><ci>S</ci><cn>3</cn></apply>
          </math></trigger>
          <listOfEventAssignments>
            <eventAssignment variable="k">
              <math xmlns="http://www.w3.org/1998/Math/MathML"><ci> dose </ci></math>
            </eventAssignment>
          </listOfEventAssignments>
        </event>
      </listOfEvents>
    </model></sbml>
    """
    assert set(dependencies(xml)) == {
        ("input", "R", "kinetic law"),
        ("R", "S", "product"),
        ("S", "k", "event"),
        ("dose", "k", "event"),
    }
