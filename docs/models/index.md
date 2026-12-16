# Model guide

Choose a family by the process you want to study. The guides explain the
compartments and assumptions. Each report includes a reference run and
access to the underlying SBML. A reference run checks reproducibility.
Assessing agreement with an experiment requires independent data.

| Question | Guide | Reference run |
| --- | --- | --- |
| How does enzyme abundance affect formation of a reactive metabolite? | [Acetaminophen](acetaminophen.md) | [Report](../reports/acetaminophen/index.md) |
| How does lipid storage change liver volume? | [Fat and lipid droplets](fat.md) | [Report](../reports/fat/index.md) |
| How much tracer accumulates in a finite bile volume? | [Gd-EOB-DTPA](gdeobdtpa.md) | [Report](../reports/gdeobdtpa/index.md) |
| How can a tumor patch change identity and pass it to daughter patches? | [Exclusive HCC states](../reference/exclusive-hcc.md) | [Report](../reports/hcc_exclusive/index.md) |
| How does vessel-tree delivery affect HCC patch hazards? | [Vascular HCC patches](../reference/vascular-hcc.md) | [Report](../reports/hcc_vascular/index.md) |
| How do sensitive, resistant and dead tumor fractions respond to lenvatinib? | [HCC tissue fractions](hcc.md) | [Report](../reports/hcc/index.md) |
| How does bilirubin affect tracer uptake? | [Indocyanine green](icg.md) | [Report](../reports/icg/index.md) |
| What happens to energy metabolism when perfusion stops? | [Ischemia-reperfusion injury](iri.md) | [Report](../reports/iri/index.md) |
| How does enzyme zonation affect substrate conversion? | [SPT](spt.md) | [Report](../reports/spt/index.md) |
| How quickly does a seeded concentration approach its limit? | [Tumor growth](tumor_growth.md) | [Report](../reports/tumor_growth/index.md) |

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
