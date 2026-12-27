# Whole-body and organ models

Choose **Whole body** in the [editor](model-composition.md#editor) to
preview a PBPK model. **Attach to composition** and **Save** keep it with
the tissue graph. Studio also supplies external vessel sets. A generated
sinusoid or lobulus initially selects its reduced liver model.

A single composition can carry a tissue model and a PBPK configuration.
The liver and kidney have independent geometries. The kidney represents the
combined renal circulation of the source model.

## Start with an existing model

Set `PKDB_MODELS` to a checkout of pkdb_models or put the checkout next to
voxstrata-models. Use `pbpk.list` to find compatible bodies and
`pbpk.build` to assemble a system. The source files stay in the checkout.

This configuration selects an idealized liver lobule and a well-mixed kidney.

```json
"pbpk": {"model": "icg", "liver": "lobulus", "kidney": "lumped"}
```

Transmembrane reactions use the basolateral area at the interstitial
interface and the apical area at the biliary, urinary or intestinal lumen.
Organ prefixes and segment identifiers distinguish these surfaces. Existing
areas are preserved. Missing areas default to 1 m² for localization only.
Vascular flows, filtration and bile drainage retain their original locations.

## Model boundaries

| Organ | Tree | Direction | Source flow |
| --- | --- | --- | --- |
| Liver | A | Arterial blood to hepatic artery | `Qha` |
| Liver | P | Portal blood to portal vein | `Qpo` |
| Liver | V | Hepatic vein to venous blood | `Qh` |
| Liver | B | Biliary tree to body bile reservoir | Hepatic secretion or external root outflow |
| Kidney | A | Arterial blood to renal artery | `Qki` |
| Kidney | V | Renal vein to venous blood | `Qki` |

The exchange uses the original substance-specific kinetic laws. These can
include hematocrit, partition coefficients, shunt fractions and renal losses.
Hepatic shunts bypass the tissue and stay with the body. Portal and systemic
blood pools, bile and urine remain in the body. Each organ owns its exchange,
metabolism and excretion reactions. A readout of an organ reaction stays
with that reaction. The circulation has no duplicate organ kinetics.

Each module exposes the symbols it reads from the others. When opened alone,
its inputs start at their source values and external species are boundary
species. SBML comp replacements connect them to the owning module in
`system.xml`. Use `flat.xml` to simulate the assembled system with an SBML
core solver. The well-mixed, fasted configuration retains the original rates.

## Biliary tree and meals

Select the green **Biliary tree** connection to inspect secretion, the
body bile pool and the intestinal drain. The liver secretes continuously
and meals stimulate gallbladder emptying. See the [physiology of the
gallbladder](https://www.ncbi.nlm.nih.gov/sites/books/NBK482488/) and
[PK-Sim meal events](https://docs.open-systems-pharmacology.org/working-with-pk-sim/pk-sim-documentation/pk-sim-events).

The model retains the source's one well-mixed reservoir `Vbile` for bile
ducts and gallbladder together. The original hepatic transporter controls
drug secretion. For ICG, `LI__ICGBIL` delivers drug to `Cbile_icg` and
`GU__J_bile_icg` drains it into `GU__Clumen_du_icg`. The source's gut
equations handle onward transit and any reabsorption. Models without a
lumen retain their original fecal sink. A bile compartment alone does
not imply a drug secretion reaction.

The bile configuration sets the food signal. **PBPK
input** follows the source `FED` value, bounded between zero and one.
**Fasted** and **Fed** hold the signal at zero or one. **Scheduled meals**
uses simulation minutes. Enter comma-separated starts and one duration.
The signal is one from each start up to, but excluding, its end. Overlaps
count once. These overrides affect only the biliary response. They leave
other uses of `FED` in the source model unchanged.

```json
{
  "model": "icg",
  "liver": "Liver_10",
  "liver_tissue": "@board",
  "kidney": "lumped",
  "bile": {"mode": "meals", "times": [30, 270], "duration": 60, "factor": 2}
}
```

The body computes an effective reservoir clearance in litres per minute.
The amount rate leaving the reservoir equals the amount rate entering
the intestinal compartment.

```text
Q_bile = k_bile * Vbile * (1 + (bile_fed_factor - 1) * bile_food)
J_bile_s = Q_bile * Cbile_s
```

At zero stimulus, the original drain is unchanged. The editable twofold
response and 60-minute duration are illustrative choices without a fit to
meal data. `Q_bile` represents solute washout from the source reservoir.
It does not estimate fluid production by hepatocytes or changes in
gallbladder volume. When simulating a schedule, resolve each start and
end in the solver time grid.

For an external liver with a biliary transporter, **B** must be enabled.
Map the local bile species to the bile phase on B. Return the amount
leaving the biliary root to the body exactly once, for example through
`flux_LI__ICGBIL` in mmol/min. The root receives secretion from the
tissue. The body reservoir receives the root outflow. Do not also
inject the intracellular secretion rate into the body or use venous
return for this transfer.


## Reduced geometries

| Organ | Selection | Flow discretization |
| --- | --- | --- |
| Both | `lumped` | Original PBPK pools |
| Liver | `sinusoid` | Seven serial transit cells and a terminal tissue pool |
| Liver | `lobulus` | Six parallel paths of three cells and one shared terminal tissue pool |
| Kidney | `capillary` | Seven serial transit cells and a terminal tissue pool |

These are idealized transport models. With *p* paths and *n* transit cells
per path, each path receives 1/*p* of each inlet rate. Each transit cell
occupies 1/(*p* × (*n* + 1)) of the source inflow pool volume. The terminal
pool occupies 1/(*n* + 1). The total volume and initial amount stay the same.
A transfer removes and adds the same amount. The liver combines the arterial
and portal inputs on each path. Tissue exchange, elimination and venous return
use the terminal pool. These choices introduce transit time without fitting
regional kinetics. They do not represent spatially distributed metabolism,
nephron structure or a calibrated anatomical lobule.

## External vessel trees

Choose a [vessel set](model-composition.md#domain-library) for either organ.
The liver uses arterial, portal, venous and, where applicable, biliary roots. The kidney uses only
arterial and venous roots of a cube or rectangle. These are geometry
surrogates. Biliary secretion and urinary excretion are distinct from
venous return.

Optionally select **Current tissue board** or a saved composition for each
tree. The keys `liver_tissue` and `kidney_tissue` accept `@board` or a path
from the editor root. The tissue must enable parenchyma and the required
blood trees. Its vessel set, if selected, must agree. Each blood species
matches its local SBML ID after removal of `LI__` or `KI__`. For example,
the ICG liver maps `LI__Cpl_icg` to `Cpl_icg`. Export includes the tissue
SBML, composition and domain map under `tissues/<organ>/`.

**Tree configurations require an external tissue solver.** The SBML driver
withdraws the original arterial and portal rates. At each coupling step,
send those amount rates to the corresponding roots. Supply venous, biliary
and urinary rates through the `flux_*` inputs in `interface.json`, using the
model's extent and time units. Also update shared organ readouts used by
the body, such as `Cout_li_icg`. The external inputs start at zero for fluxes
and at the source initial values for readouts. Running the driver by itself
leaves the return fluxes at zero. The editor exports this interface and
references the vessel set by ID. It does not run the external solver.

## Batch export

```bash
uv run python -m voxstrata_models.pkdb split --output build/pbpk
uv run python -m voxstrata_models.pkdb split --models icg,caffeine \
  --liver sinusoid --kidney capillary --output build/serial
uv run python -m voxstrata_models.pkdb split --models icg --bile-mode meals \
  --meal-times 30 270 --meal-duration 60 --bile-factor 2 --output build/meals
```

Each model directory contains `body.xml`, `liver.xml`, `kidney.xml`,
`system.xml`, `flat.xml` and `interface.json`. An external organ also has
`<organ>_reference.xml` with its original well-mixed equations.
Use different output directories to retain several variants.
