# Voxel transport tests

Run a tissue composition on a Cartesian voxel grid with Voxstrata. Both examples
use the native CPU voxel engine. The grid consists of cubes. The tree fixture
adds one-dimensional vessel graphs.

## Run locally

Use a Voxstrata executable with support for pressure-driven voxel channels,
`cells.volumes.voxel` and `voxel-summary/3`. These examples were tested with
Voxstrata 0.3.0-rc.1. From the repository root, with the simulator repository
next to this one, run

```bash
export VOXSTRATA_BIN="$(command -v voxstrata)"
export VOXSTRATA_VESSELS="../voxstrata/testdata/studies/vessels/Rectangle_quad_10"

uv run python -m voxstrata_models.compose study channel \
  --simulator "$VOXSTRATA_BIN" -o build/channel
uv run python -m voxstrata_models.compose study trees \
  --simulator "$VOXSTRATA_BIN" --vessels "$VOXSTRATA_VESSELS" -o build/trees
```

Set `VOXSTRATA_BIN` to an absolute executable path if it is outside your PATH.
The channel needs no vessel files. Only the tree example reads the external
[Rectangle_quad_10 graphs](https://github.com/matthiaskoenig/voxstrata/tree/main/testdata/studies/vessels/Rectangle_quad_10).

Each directory contains the domain map, an editable tissue composition, the
deterministic cell SBML, a scene and a study. The simulator writes
`run/summary.json` and `run/result.zarr`. Use a fresh output directory for
each run. Omit `--simulator` to export inputs only. The equivalent native
command for an exported channel is

```bash
"$VOXSTRATA_BIN" run build/channel/study.json --engine voxel --device cpu \
  --threads 2 --out build/channel/run
```

## Edit and inspect

Build the editor once, then serve the examples. The executable and graph
directory are configured on the local server.

```bash
(cd editor && npm ci && npm run build)
uv run python -m voxstrata_models.compose serve --root build \
  --simulator "$VOXSTRATA_BIN" --vessels "$VOXSTRATA_VESSELS" \
  --results build/runs --studio "$(command -v voxstrata-studio)"
```

Open the [editor](http://127.0.0.1:8765/). Select **Run**, choose a channel
or tree example, then **Run 20 s**. Examples work on an empty board.
**Edit on board** creates an editable copy. **Current board** uses the
current composition, including unsaved edits. Save board edits before
loading a different example.

Each completed study gets its own directory under `--results` (default
`build/runs`). It contains the composition, domain map, deterministic SBML,
scene, study, run metadata, summary and native `run/result.zarr`. Failed
simulations leave no history entry. Keep the results directory when restarting
the server. **Saved runs** reads the stored grids even without `--simulator`.

Choose a field, time and slice. Hover a voxel or move the slider to read
concentrations in mM or cell fractions as percentages. The color scale stays
fixed across frames and slices. **Open in Studio** opens the same field,
time and depth on the server's desktop. This requires a loopback server and
`--studio`. Omit that option to open the displayed Zarr folder manually.
**Tissue domains > Export or simulate > Study ZIP** downloads inputs. For
a tree ZIP, put the `Rectangle_quad_10` directory next to `scene.json`.

## Shared cell states

The injury examples bind the hepatocyte states `necrotic` and `tumor` to
the flat rate variables `necrosis` and `tumor`. Their native fields are
`cells.necrosis` and `cells.tumor`. Each fraction refers to the same
hepatocyte phase. Healthy fraction is the remainder. These examples have
no spatial tumor region.

The study follows the actual flat IDs after prefix changes or explicit joins.
For example, the prefix `zone` on the cell model gives `cells.zone__necrosis`
when necrosis remains private. Saved results retain these bindings so the
viewer can identify cell states after the original board changes.

The `blocks.tumor_state` instance joins the cell model's `necrosis_k` and
`necrosis_trigger`. With their product as the death rate per minute, viable
tumor and healthy cells lose the same proportion per minute. For zero initial
necrosis, `tumor = initial * (1 - necrosis)`. There is no proliferation.
The initial tumor fraction is an instance argument in [0, 1]. It defaults
to 0.25. SPT, IRI and both fat models support this block on the board.
The two native studies currently run SPT.

The standard SPT threshold is 5 mM. The injury examples use an illustrative
0.001 mM threshold so the short study shows a response. These values are
for testing. The native studies accept uniform field defaults for
`T_threshold` (mM) and `necrosis_k` (per_min). The saved study records the
actual overrides under `cells.parameters`.

## Domain assignments

The [board](model-composition.md#domain-selection) stores the selected domains
and their local phase bindings. **Export or simulate > Board domains > Domain map**
exports `voxstrata.domains/2`. Its `phase_mapping` records local phase IDs and
keys for each selected label. The `voxel_types` section describes shared
storage. A vessel can have its own blood storage even when the local model
has no erythrocyte compartment.

The two executable studies use fixed geometry labels. The channel requires
parenchyma. The trees require parenchyma and A, P, V and B. Each required
domain must use its default phase set. Neither test geometry has a tumor
region. The editor reports incompatible assignments before offering a study.
The tissue composition defines the compartment mapping, fractions and state variables.
The same model can be assigned to many tissue voxels with separate local
states.

| Geometry label | Voxel type | Material and transport |
| --- | --- | --- |
| `tissue` | Tissue | All phases of the selected composition. Only tissue integrates local SPT reactions. |
| `A`, `P`, `V` | Vascular lumen | Plasma and erythrocytes. S and P use one blood concentration each. |
| `B` | Biliary lumen | Bile only. A separate passive tracer drains to the B root. |

The engine resolves lumina separately and subtracts their volume from the
available tissue. The vascular type describes both blood constituents. The
current engine does not solve independent erythrocyte velocities or solute
partitioning. The bile tracer tests drainage alone. SPT produces no biliary
solute.

**Custom labels** assigns arbitrary region names to these voxel types.
The custom-label and native geometry options export `voxstrata.domains/1` for their own label sets.
This is a portable assignment record. Only the two supplied geometries
currently translate to executable studies. A named region alone supplies no
geometry, flow or boundary conditions.

## Test conditions and checks

| Setting | Channel | Trees |
| --- | --- | --- |
| Grid | 8 × 1 × 1 | 50 × 50 × 10 |
| Edge and [Vvoxel](voxel-volume.md) | 100 µm, 1 nL | 2000 µm, 8 µL |
| Tissue fractions | 20% plasma, 80% hepatocytes | 20% plasma, 79.6% hepatocytes, 0.4% bile |
| Driving force | 8 Pa across 800 µm, other faces sealed | A and P inflow, V outflow, separate B drainage |
| Diffusivity | 1 µm²/s | 300 µm²/s |

These are synthetic test budgets. The native SPT adapter accepts a single
SPT liver model with `Vext` mapped to plasma and `Vli` to hepatocytes.
The optional tumor block shares its necrosis variables.
The fractions must sum to one. The exporter rejects incompatible phases
and volumes so no material is silently discarded. It uses the existing
deterministic cell variant with `protein_random = 0.5` and body exchange
disabled. Concentration inputs are 1 mM S and 0 mM P. Each 20 s run uses
0.25 s transport steps and 1 s cell splitting. The solver converts the
model's minutes to seconds.

With the environment variables above, run the integration checks with

```bash
uv run pytest -xq tests/compose/test_studies.py
```

The tests check the decreasing channel substrate profile, intracellular P,
downstream S and P, transport balance and bile tracer conservation across
tissue, lumen and cumulative outflow. Without the executable the native tests
skip. Without the graph fixture only the channel can run.
