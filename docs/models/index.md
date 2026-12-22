# Model guide

Choose a family by the process you want to study. The guides explain the
compartments and assumptions. Each report includes a reference run and
access to the underlying SBML. A reference run checks reproducibility.
Assessing agreement with an experiment requires independent data.

| Question | Guide | Reference run |
| --- | --- | --- |
| How does lipid storage change liver volume? | [Fat and lipid droplets](fat.md) | [Report](../reports/fat/index.md) |
| What happens to energy metabolism when perfusion stops? | [Ischemia-reperfusion injury](iri.md) | [Report](../reports/iri/index.md) |
| How does enzyme zonation affect substrate conversion? | [SPT](spt.md) | [Report](../reports/spt/index.md) |

## Imported liver models

For acetaminophen, indocyanine green or gadoxetate, select
`pkdb.acetaminophen_liver`, `pkdb.icg_liver` or `pkdb.gdeobdtpa_liver`
in the [composition library](../reference/model-composition.md).
See the [import reference](../reference/pkdb-import.md) for provenance
and compartment conventions.

## Compare two simulations

Check the compartments before comparing concentration curves. For example,
the same amount in a smaller bile compartment gives a higher concentration.
Use the units declared in the SBML. For concentrations in mmol/L and
volumes in litres, sum concentration times volume over compartments to
check the total amount in mmol.

The [common simulation interface](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/README.md)
supports both a continuous trajectory and integration restarted after each
coupling step. First compare them with identical inputs. Then change one
boundary condition or parameter at a time and inspect the response.
