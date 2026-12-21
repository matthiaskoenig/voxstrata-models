# Development

## Rebuild and test

After [installation](installation.md), run a model factory from the
repository root. This rewrites the model outputs and creates a COMBINE
archive with the model and license texts. Review the changes to tracked
files when changing a model.

```bash
uv run python -m voxstrata_models.spt.models.factory
uv run pytest -q -x
uv run ruff check .
uv run ruff format --check .
uv run ty check --output-format concise
```

Install `uv sync --locked --extra spatial` for the spatial-study reader. To include
the native spatial end-to-end test, set `VOXSTRATA_BIN` to a Voxstrata executable
with avascular support and run `uv run --extra spatial pytest -q -x`.

The default test selection skips long simulations. Run
`uv run pytest -q -x -m slow` to select those separately.

## Composition editor

The [composition editor](reference/model-composition.md#editor) in `editor/`
needs Node.js 24. Check and build it with:

```bash
cd editor
npm ci
npm run lint
npm run typecheck
npm test
npm run build
```

`npm run dev` serves it with hot reload and proxies `/rpc` to
`uv run python -m voxstrata_models.compose serve`.

## Preview the documentation

Generate the reports before building with Zensical. Rerun the report
command after changing a model or its experiment. The generated
`docs/reports/` and `site/` directories stay out of version control.

```bash
uv sync --locked --group docs --extra spatial
uv run --no-sync python -m voxstrata_models.reports --output-dir docs/reports
uv run --no-sync zensical build --clean --strict
uv run --no-sync zensical serve
```

The [documentation workflow](https://github.com/matthiaskoenig/voxstrata-models/blob/main/.github/workflows/docs.yml)
builds the reports and site on pull requests to `main`. Runs on `main`
also publish the site to GitHub Pages.

## Provenance and reuse

The original six families came from the
[TPM collection](https://github.com/matthiaskoenig/pkdb_models/tree/750fbe733f/pkdb_models/tpm)
at revision `750fbe733f`. Imports now use `voxstrata_models`.
The [legacy models](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/deprecated)
preserve whole-body and zonated examples outside the active test suite.

Python code uses the [MIT license](https://github.com/matthiaskoenig/voxstrata-models/blob/main/LICENSE).
For scientific reuse, check each model's metadata, citations and the
license texts in its COMBINE archive. Preserve the credited authors and
cite the model version used in your study.
