"""IRI: model of the hepatic ischemia-reperfusion injury (IRI).

The paths of the models and of the results of the simulations. The liver model
(`iri_liver`) describes the energy metabolism of the hepatocytes, the perfusion
model (`iri_perfusion`) adds the inflow and outflow of the perfusion to it.
"""

from pathlib import Path

BASE_PATH = Path(__file__).parent

MODEL_BASE_PATH = BASE_PATH / "models" / "output"
MODEL_LIVER_PATH = MODEL_BASE_PATH / "iri_liver.xml"
MODEL_PERFUSION_PATH = MODEL_BASE_PATH / "iri_perfusion.xml"

RESULTS_PATH = BASE_PATH / "results"
