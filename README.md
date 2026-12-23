# Voxstrata models

Tissue and perfusion models for [Voxstrata](https://github.com/matthiaskoenig/voxstrata).
The Python package `voxstrata_models` contains the models, their SBML factories,
simulation scripts, tests and supporting data. It runs independently of
`pkdb_models`.

Read the [Zensical documentation and individual model reports](https://matthiaskoenig.github.io/voxstrata-models/).

| Package under `voxstrata_models.liver` | Models |
| --- | --- |
| `fat` | Liver fat and lipid droplets |
| `iri` | Ischemia-reperfusion injury and perfusion |
| `spt` | Substrate perfusion and transport, including the liver cell variant |

`common` holds shared units, annotations, model construction and simulation code.
Model imports use the organ namespace, for example `from voxstrata_models.liver import spt`.
Use composition IDs such as `spt.spt_liver` for native models. The library
also includes liver models imported from
[`pkdb_models`](https://github.com/matthiaskoenig/pkdb_models), including
`pkdb.acetaminophen_liver`, `pkdb.icg_liver` and `pkdb.gdeobdtpa_liver`.

## Development

Install Python 3.14 or newer and [uv](https://docs.astral.sh/uv/), then run:

```bash
uv sync --locked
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
and assign domains and field inputs on one board. Save the result in a `*.composition.json` file. To export a single model for a voxel,
use its library ID. The same command accepts native and imported models.

```bash
uv run python -m voxstrata_models.compose voxel iri.iri_liver -o build/voxels
uv run python -m voxstrata_models.compose voxel pkdb.icg_liver -o build/voxels
```

Validate a composition and open a working copy of the test fixtures in the editor.

```bash
uv run python -m voxstrata_models.compose validate tests/data/compose/fat/models/droplets_spt_liver.composition.json
cd editor && npm ci && npm run build && cd ..
mkdir -p build/compositions
cp -R tests/data/compose/fat build/compositions/
uv run python -m voxstrata_models.compose serve --root build/compositions
```

See the [model composition reference](docs/reference/model-composition.md).

Imported liver models live in `src/voxstrata_models/liver/pbpkpd/` and use
`pkdb.*` IDs in the composition library. Run `uv run python -m voxstrata_models.pkdb sync`
to synchronize them with a checkout of pkdb_models. See the
[import reference](docs/reference/pkdb-import.md).

## Tissue simulations

Build the editor as above. Start the server with the Voxstrata executable.
The channel needs no vessel files. The [tree example](docs/reference/voxel-transport.md)
also needs the Rectangle_quad_10 fixture. Supply `--studio` for desktop launch.

```bash
uv run python -m voxstrata_models.compose serve --root build/compositions \
  --simulator "$(command -v voxstrata)" --results build/runs \
  --vessels ../voxstrata/testdata/studies/vessels/Rectangle_quad_10 \
  --studio "$(command -v voxstrata-studio)"
```

Open **Run** and choose an SPT example or the current tissue board.
**Saved runs** reopens native results. Pick a field, time and slice, then
**Open in Studio**. The editor keeps system-level views hidden. Existing
[PBPK configurations and command-line exports](docs/reference/pbpk.md) remain available.

## Voxel model concept

The [voxel model design proposal](docs/voxel-model-concept.md) describes extensible
phases, SBML processes, field coupling, material properties, visualization and
evaluation for liver tissue, with a path to kidney models. It distinguishes the
current simulator capabilities from the proposed remodeling contract.

The [literature review](docs/research/index.md) provides the modeling precedents,
simulator comparisons and tissue-property evidence. The
[standard phase and property keys](docs/reference/phase-keys.md) are available
as a versioned JSON catalog and through `voxstrata_models.phases`.

## License

The Python code is licensed under [MIT](LICENSE). Model and documentation licenses
are stated in their files and the license texts included by each factory in its
COMBINE archive. The SPT documentation uses CC BY 4.0; the other native models use
CC BY-SA 4.0. Existing scientific authorship and citations are preserved.
