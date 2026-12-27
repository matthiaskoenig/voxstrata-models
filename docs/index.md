# Voxstrata models

How much tracer stays in a hepatocyte, how quickly does it reach bile, and
what happens to local metabolism if oxygen delivery falls? These models
simulate the changes over time at a single point in liver tissue. The
library provides standalone models in the Systems Biology Markup Language
(SBML).

- **Choose a model** in the [model guide](models/index.md). Start with
  [SPT](models/spt.md) for a two-compartment transport example or
  the [imported liver models](reference/pkdb-import.md) for specific tracers.
- **Inspect a run** in the [standard reports](reports/index.md). Use the
  SBML download to explore the same model in a compatible simulator.
- **Run a model locally** with the [installation guide](installation.md).
  The package works independently of the spatial simulator.
- **Build a voxel model** with the [composition editor](reference/model-composition.md#editor).
  Join model components, map compartments to tissue phases and define field inputs.

## From a point to a tissue

At one point, an ordinary differential equation (ODE) model updates local
amounts through reactions and exchanges between compartments. In a spatial
study [Voxstrata](https://github.com/matthiaskoenig/voxstrata) can supply
field values and move solutes between voxels. Coupling requires compatible
volume conventions, transport variables and SBML features for each model.

The [voxel model concept](voxel-model-concept.md) describes the current
solver and proposes extensions for tissue composition and remodeling.
The [HCC design and interactive example](hcc-remodeling.md) show how growth,
clearance and lipid storage can move material between voxels.
The [development guide](development.md) covers the Python package, tests
and provenance of the models available here.

The [literature research](research/index.md) compares existing tissue mixture
concepts and simulators and records evidence for material and transport
properties. Use the [phase and property keys](reference/phase-keys.md) to name
materials consistently while keeping their measurement conditions explicit.
