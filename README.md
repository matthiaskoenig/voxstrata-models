# Voxstrata models

Tissue and perfusion models for [Voxstrata](https://github.com/matthiaskoenig/voxstrata).
The Python package `voxstrata_models` contains the models, their SBML factories,
simulation scripts, tests and supporting data. It runs independently of
`pkdb_models`.

Read the [Zensical documentation and individual model reports](https://matthiaskoenig.github.io/voxstrata-models/).

| Package under `voxstrata_models.liver` | Models |
| --- | --- |
| `acetaminophen` | Acetaminophen metabolism in a hepatocyte |
| `fat` | Liver fat and lipid droplets |
| `gdeobdtpa` | Gadoxetate transport across plasma, hepatocytes and bile |
| `hcc_exclusive` | [Exclusive HCC patches and event hazards](docs/reference/exclusive-hcc.md) |
| `hcc_vascular` | [Exclusive HCC patches with fixed vessel-tree perfusion](docs/reference/vascular-hcc.md) |
| `hcc` | Sensitive, resistant and dead tumor fractions under lenvatinib |
| `icg` | Indocyanine green transport in the liver |
| `iri` | Ischemia-reperfusion injury and perfusion |
| `spt` | Substrate perfusion and transport, including the liver cell variant |
| `tumor_growth` | Tumor growth in liver tissue |

`common` holds shared units, annotations, model construction and simulation code.
Model imports use the organ namespace, for example `from voxstrata_models.liver import spt`.
Composition IDs such as `spt.spt_liver` stay unchanged.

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
uv run python -m voxstrata_models.liver.spt.models.factory
```

Run a simulation with its module, for example:

```bash
uv run python -m voxstrata_models.liver.spt.simulations.spt_liver_core
```

See the [model conventions and coupling interface](src/voxstrata_models/README.md)
and the README of each model for its equations, inputs and simulation workflows.
The tests cover model factories, archive contents, reproducibility of tracked
outputs, SBML quality, consistency between cell models and their simulations.

## Model composition

The package ships standalone models and reusable adaptors. Use
`voxstrata_models.compose` to join models, map compartments to voxel phases
and declare inputs in a `*.composition.json` file. The examples below use
test fixtures from `tests/data/compose/`.

```bash
uv run python -m voxstrata_models.compose validate tests/data/compose/fat/models/droplets_spt_liver.composition.json
cd editor && npm ci && npm run build && cd ..
mkdir -p build/compositions
cp -R tests/data/compose/fat tests/data/compose/hcc_ged build/compositions/
uv run python -m voxstrata_models.compose serve --root build/compositions
```

See the [model composition reference](docs/reference/model-composition.md).

Imported liver models live in `src/voxstrata_models/liver/pkpd/` and use
`pkdb.*` IDs in the composition library. Run `uv run python -m voxstrata_models.pkdb sync`
to synchronize them with a checkout of pkdb_models. See the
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
