# Voxstrata models

Tissue and perfusion models for [Voxstrata](https://github.com/matthiaskoenig/voxstrata).
The Python package `voxstrata_models` contains the models, their SBML factories,
simulation scripts, tests and supporting data. It runs independently of
`pkdb_models`.

Read the [Zensical documentation and individual model reports](https://matthiaskoenig.github.io/voxstrata-models/).

| Package | Models |
| --- | --- |
| `acetaminophen` | Acetaminophen metabolism in a hepatocyte |
| `fat` | Liver fat and lipid droplets, including coupled IRI and SPT models |
| `gdeobdtpa` | Gadoxetate transport across plasma, hepatocytes and bile |
| `hcc_exclusive` | [Exclusive HCC patches and event hazards](docs/reference/exclusive-hcc.md) |
| `hcc_vascular` | [Exclusive HCC patches with fixed vessel-tree perfusion](docs/reference/vascular-hcc.md) |
| `hcc` | Sensitive, resistant and dead tumor fractions under lenvatinib |
| `icg` | Indocyanine green transport in the liver |
| `iri` | Ischemia-reperfusion injury and perfusion |
| `spt` | Substrate perfusion and transport, including the liver cell variant |
| `tumor_growth` | Tumor growth in liver tissue |

`common` holds shared units, annotations, model construction and simulation code.
`deprecated` preserves the legacy whole-body and zonated models for reference;
these remain outside the active model test suite.

## Development

Install Python 3.14 or newer and [uv](https://docs.astral.sh/uv/), then run:

```bash
uv sync --locked --extra spatial
uv run pytest -q -x
uv run ruff check .
uv run ruff format --check .
uv run ty check --output-format concise
```

Create a model and its COMBINE archive with its factory, for example:

```bash
uv run python -m voxstrata_models.spt.models.factory
```

Run a simulation with its module, for example:

```bash
uv run python -m voxstrata_models.spt.simulations.spt_liver_core
```

See the [model conventions and coupling interface](src/voxstrata_models/README.md)
and the README of each model for its equations, inputs and simulation workflows.
The tests cover model factories, archive contents, reproducibility of tracked
outputs, SBML quality, consistency between cell models and their simulations.

## Model composition

Combined models are compositions: JSON files which compose library models
through SBML comp (the `CompDocument` of sbmlsim-core), join their elements, map their compartments onto the
phases of a voxel and declare the fields, external values of a voxel which set
their inputs (`*.composition.json`, `voxstrata_models.compose`). Build,
validate or edit them with:

```bash
uv run python -m voxstrata_models.compose validate src/voxstrata_models/fat/models/droplets_spt_liver.composition.json
cd editor && npm ci && npm run build && cd ..
uv run python -m voxstrata_models.compose serve
```

See the [model composition reference](docs/reference/model-composition.md).

The liver submodels of the PBPK models of pkdb_models are metabolism models
of the library. `uv run python -m voxstrata_models.pkdb sync` keeps them in
line with a checkout of pkdb_models, see the
[import reference](docs/reference/pkdb-import.md).

## Voxel model concept

The [voxel model design proposal](docs/voxel-model-concept.md) describes extensible
phases, SBML processes, field coupling, material properties, visualization and
evaluation for liver tissue, with a path to kidney models. It distinguishes the
current simulator capabilities from the proposed remodeling contract.

The [literature review](docs/research/index.md) provides the modeling precedents,
simulator comparisons and tissue-property evidence. The
[standard phase and property keys](docs/reference/phase-keys.md) are available
as a versioned JSON catalog and through `voxstrata_models.phases`.

The [HCC lenvatinib study](docs/studies/hcc-lenvatinib.md) runs a 30 × 30 × 30
avascular liver grid with constant bath concentrations, native diffusive transport
and changing tumor fractions. Its SBML readouts and composition plots use the whole
voxel volume, including fluid. Native results can be imported directly into the
Voxstrata viewer, with fluid velocity and substance-flux visualization.
The [grid-size benchmarks](docs/studies/hcc-benchmarks.md) measure runtime and
memory across resolutions. The transferred thyroid-cancer fit is explicitly
illustrative, with configurable parameters. Install the `spatial` extra to run
the study and read its native Voxstrata results:

```bash
uv sync --locked --extra spatial
uv run python -m voxstrata_models.studies.hcc_lenvatinib --help
```

## Migration

The complete `pkdb_models/tpm` folder and its tests were migrated from
[`pkdb_models`](https://github.com/matthiaskoenig/pkdb_models) at commit
`750fbe733f`. Imports formerly under `pkdb_models.tpm` are now under
`voxstrata_models`, for example `voxstrata_models.common.simulation`.
Model equations are preserved. Generated outputs can be rebuilt with the factories
and the dependency versions recorded in `uv.lock`.

## License

The Python code is licensed under [MIT](LICENSE). Model and documentation licenses
are stated in their files and the license texts included by each factory in its
COMBINE archive. The SPT documentation uses CC BY 4.0; the other active models use
CC BY-SA 4.0. Existing scientific authorship and citations are preserved.
