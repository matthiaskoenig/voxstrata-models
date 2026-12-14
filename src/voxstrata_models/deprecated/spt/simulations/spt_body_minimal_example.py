"""Minimal simulation of the SPT whole-body model.

S: substrate (circulating in body)
P: product (circulating in body)
T: toxic substance (localized in liver)

liver: S -> P + T

Readouts of the whole-body model:
- time: time in [min]
- [Cli_plasma_S]: concentration S in liver plasma (inflow) [mmole/l]
- [Cli_plasma_P]: concentration P in liver plasma (inflow) [mmole/l]
- [Chv_S]: concentration S in hepatic vein (outflow) [mmole/l]
- [Chv_P]: concentration P in hepatic vein (inflow) [mmole/l]
- [Cve_P]: concentration P in venous plasma [mmole/l]
- [Cve_S]: concentration S in venous plasma [mmole/l]
- Qpo: blood flow portal vein [l/min]
- Qha: blood flow portal vein [l/min]
- Qh: blood flow through liver

Typical simulation:
A
- give 100 mg (1 mole) of S (substrate) as tablet (orally); all body concentrations
  and porous media concentrations are 0.0 at time 0.0.
- measure recovery in urine of P (product); S -> P => 1 mole P after long time in
  urine;
B
- set all concentrations in whole-body and PM to 1.0 mM;

-------------------------------------
COUPLING WHOLE_BODY <-> POROUS MEDIA
-------------------------------------
[1] Initialize PM model from body model
- single model instance for whole-body model
- set selections; [time, [Cli_plasma_S], [Cli_plasma_P], Qh, [Chv_S], [Chv_P],
  [Cve_P], BODY2LIVER_S, BODY2LIVER_P, LIVER2BODY_S, LIVER2BODY_P]
- set flow boundary condition based on Qh, i.e., read out Qh parameter from body
  model and scale down to PM, inflow condition is Vli_tissue/Vlobulus * Qh
  scaling factor ~1.000.000 = Vli_tissue/Vlobulus ~ 2*pi*radius^2 * height
  ~ 2*pi*(500µm)^2 * 1000µm ~ 1.5mm³ ~ 1.5E-3 cm^3 = 1.5E-3 ml
  liver: 1.57 * E3 ml
  This can be done at the beginning of the simulation to get boundary condition.
  Qh is constant in simulation.

[2] Boundary conditions for pm simulation
- read solute flux boundary condition:
  read [BODY2LIVER_S] & [BODY2LIVER_P] in [mmole/min]
  this is dynamic, has to be done at every time step
- solute_flux input must be scaled with actual liver volume i.e., Vpm/Vli_tissue

[2] Run porous media for 1 step
- set the inflow boundary conditions
- run simulation
- get Delta t (time step) and solute_flux_output

[3] update whole-model & run simulation
- set `LIVER2BODY_S_flux` and `LIVER2BODY_P_flux` parameters in the whole-body
  model. These have to be back scaled to account for the complete liver
- simulate whole-body model with Delta t
- this results in updated inflow solute fluxes

[4] go to [2]

-------------------------------------
COUPLING POROUS MEDIA <-> CELL MODEL
-------------------------------------
[1] Initialize cell models
- single model instance for every point
- set selections
- set volumes in cell model;
    "Vext": vol_point * f_fluid,  # [liter] fluid phase volume
    "Vli": vol_point * f_solid,  # [liter] solid phase volume

    # protein amount based on position
    # (varied with position of grid point between 0.0 periportal and 1.0
    # pericentral)
    "position": 1.0,  # [dimensionless] pericentral point
    # concentrations of S and P in fluid phase (local concentration of your fluid
    # phase)
    "[P_ext]": init_concentration_P,  # [mM] P concentration in fluid phase
    "[S_ext]": init_concentration_S,  # [mM] S concentration in fluid phase
    "[P]": init_concentration_P,  # [mM] P concentration in fluid phase
    "[S]": init_concentration_S,  # [mM] S concentration in fluid phase
    => important to set internal and fluid concentrations to same values to avoid
    very large source and sink terms

[2] Simulate FEBio model

- simulate porous media model for time step;
- update cell models with porous media concentration in fluid
    "Vext": vol_point * f_fluid,  # [liter] fluid phase volume
    "Vli": vol_point * f_solid,  # [liter] solid phase volume
    "[P_ext]": init_concentration_P,  # [mM] P concentration in fluid phase
    "[S_ext]": init_concentration_S,  # [mM] S concentration in fluid phase

- update source/sink terms in porous media from cell simulations
"""

import pandas as pd
from sbmlutils.console import console

from voxstrata_models.common import simulation
from voxstrata_models.deprecated.spt import MODEL_SPT_PATH


def simulate_body() -> pd.DataFrame:
    """Simulate the whole-body model for 10 min.

    Returns:
        The timecourse of all concentrations, rates and parameters.
    """
    r = simulation.load_model(MODEL_SPT_PATH)
    console.print(r.selections)
    return r.simulate(start=0, end=10, steps=10)


if __name__ == "__main__":
    df = simulate_body()
    console.print(df.to_string())
