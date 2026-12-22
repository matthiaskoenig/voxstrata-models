# Exclusive HCC patches

The [model guide](../../../../docs/reference/exclusive-hcc.md) describes the
categorical states, the host's event scheduler and the relationship to the
[continuous reference](../hcc/README.md). The same illustrative thyroid
cancer fit supplies the pharmacodynamic factors. The extension to HCC patch
events, including resistant death with retained debris, is a modeling
hypothesis.

Run `python -m voxstrata_models.liver.hcc_exclusive.models.factory` to generate
the SBML, equations and COMBINE archive. The point report integrates
potential hazards at fixed exposure. The spatial host selects applicable
events and updates the site map.
