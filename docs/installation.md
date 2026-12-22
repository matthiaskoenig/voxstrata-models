# Installation

Use Git and [uv](https://docs.astral.sh/uv/) to create a Python 3.14
environment with the dependency versions recorded in `uv.lock`.

```bash
git clone https://github.com/matthiaskoenig/voxstrata-models.git
cd voxstrata-models
uv sync --locked
```

Run the following commands from the repository root. You can use the
tracked SBML files directly without rebuilding them.

## Run a liver cell

```bash
uv run python -m voxstrata_models.liver.spt.simulations.spt_liver_core
```

Inspect the results in `src/voxstrata_models/liver/spt/results/`. The
[SPT guide](models/spt.md) explains how the enzyme level affects conversion
of substrate into products.

## Generate a report

```bash
uv run python -m voxstrata_models.reports --models spt --output-dir build/reports
```

Open `build/reports/spt/index.md` and compare it with the
[published SPT report](reports/spt/index.md). Remove `--models spt` to
run every family. See [Development](development.md) to rebuild the SBML
and render the reports as a website.
