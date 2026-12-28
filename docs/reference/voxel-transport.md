# Voxel transport tests

Run a tissue composition on a Cartesian grid of cubes with the native Voxstrata
voxel engine on CPU or CUDA. Start with a hexagonal lobulus, a 1D sinusoid or a
tissue block with one-dimensional vessel trees.

## Run locally

Use a Voxstrata executable with support for zonation on perfused 1D voxel channels,
`cells.volumes.voxel` and `voxel-summary/3`. Older builds that accept only constant cell parameters on avascular grids cannot run zonated sinusoids. From the repository root, with the simulator repository
next to this one, run

```bash
export VOXSTRATA_BIN="$(command -v voxstrata)"
export VOXSTRATA_VESSELS="../voxstrata/testdata/vessels/Cube_quad_10"

uv run python -m voxstrata_models.compose study lobulus \
  --simulator "$VOXSTRATA_BIN" -o build/lobulus
uv run python -m voxstrata_models.compose study channel \
  --simulator "$VOXSTRATA_BIN" -o build/channel
uv run python -m voxstrata_models.compose study trees \
  --simulator "$VOXSTRATA_BIN" --vessels "$VOXSTRATA_VESSELS" -o build/trees
```

Set `VOXSTRATA_BIN` to an absolute executable path if it is outside your PATH.
The lobulus and sinusoid need no vessel files. Only the tree example reads the external
[Cube_quad_10 graphs](https://github.com/matthiaskoenig/voxstrata/tree/main/testdata/vessels/Cube_quad_10).

Each directory contains the domain map, an editable tissue composition, the
deterministic cell SBML, a scene and a study. The simulator writes
`run/summary.json` and `run/result.zarr`. Use a fresh output directory for
each run. Omit `--simulator` to export inputs only. The equivalent native
command for an exported sinusoid is

```bash
"$VOXSTRATA_BIN" run build/channel/study.json --engine voxel --device cpu \
  --threads 2 --out build/channel/run
```

## Voxel lobulus generator

In the editor choose **Run**, select the SPT lobulus example and click
**Edit on board**. Open **Domain library**, adjust **Voxel lobulus** and
click **Apply**. Save the board to keep these settings. The equivalent
command for seven lobules with five axial layers is

```bash
uv run python -m voxstrata_models.compose study lobulus \
  --rings 1 --radius-um 300 --height-um 100 --voxel-um 20 -o build/seven
"$VOXSTRATA_BIN" run build/seven/study.json --out build/seven/run
```

Rings 0 through 4 give 1, 7, 19, 37 or 61 lobules. Choose a circumradius of
200 to 500 µm and a voxel edge of 10 to 25 µm. For a plane, set height to 0.
For a slab, choose a height of 100 to 1000 µm divisible by the edge.
Only the builder preview is limited to 300,000 voxels per field per frame.
Larger simulations keep the requested resolution. Each voxel has
`Vvoxel = voxel_um³ / 10¹⁵` litres.

Choose **2D · Plane** or **3D · Slab** in the geometry controls. **Random
shift** moves each central vein by up to 25% of the circumradius. The
surrounding portal positions follow the displaced veins. Set a seed to
repeat a geometry or click **Shuffle positions** for a new one. In a slab,
axial spacing sets the target distance between displaced control points.
The native engine can reject sharply bent veins. In that case increase
spacing or reduce the shift. For example, add `--jitter 0.15 --seed 42
--spacing-um 300` to the lobulus command.

Portal inlets at the corners (radius 25 µm) supply 5 mM S and 0 mM P.
Central veins (radius 30 µm) drain the tissue. The native engine computes
the tissue mask and zonation. The SPT model reads the local zonation value
as `position` and maps it linearly to `protein_ext` from 0.1 to 1.

For planes and slabs, **Study ZIP** includes the voxel input and a FEM comparison
using the same scene, perfusion and cell model. To run the comparison use

```bash
"$VOXSTRATA_BIN" run build/seven/comparison.study.json --engine fem --out build/seven/fem
```

Compare concentrations on the tissue mask. For planar amounts, divide
voxel totals by the layer thickness in µm to compare with FEM per µm of depth.

### Space-filling 3D stack

In **Domain library**, choose **Voxel lobulus** and **3D · Stack**.
Select 1 to 8 layers and the number of rings per layer. The default has
three staggered layers of seven lobules each. Click **A**, **B** or **C**
to cut through a layer center. Drag **XY cut** to inspect intermediate
sections. Choose **3D** to rotate the stack. Click **Apply** to commit
the geometry and **Run** to start a voxel simulation.

```bash
uv run python -m voxstrata_models.compose study lobulus \
  --layers 3 --rings 1 --radius-um 200 --voxel-um 25 \
  --simulator "$VOXSTRATA_BIN" -o build/stack
```

At zero shift the cells are rhombic dodecahedra, the Voronoi cells of a face-centered
cubic lattice. A cut through a layer center gives regular hexagons of
circumradius R. An interior cell shares six faces within its layer, three
above and three below. Tissue remains continuous across these faces.
The layer spacing is √2 R. The total height is (layers + 0.5) √2 R,
including the tapered ends. The grid rounds up to whole voxels and the
solver samples partially occupied boundary voxels.

The example uses idealized short vertical vessels with rounded ends.
Central outlets sit at the sites and neighboring lobules share portal
inlets along the hexagon corners. The pressure and SPT zonation settings
match the other lobulus examples. The stack runs on the voxel engine and
its study ZIP omits the FEM comparison.

**Random shift** displaces the 3D sites by up to 25% of R. The generator
recomputes Voronoi faces and shared portal positions from the displaced
sites. The bounding grid adds a margin of three times the maximum shift
on each side. Set **Random seed** to reproduce a stack. For example,
`--layers 3 --rings 1 --radius-um 240 --voxel-um 20 --jitter 0.12 --seed 42`
gives 82 × 81 × 69 voxels (458,298).

### High-resolution 3D studies

In the builder select **Run**, then **3D flow** on a saved volume. The
[saved runs](http://localhost:8770/studio/runs/) page lists the full
collection on mk-op1. **Run info** shows the grid, schedule, host,
precision and runtime. **Run page** adds the boundary flows, balance
diagnostics and links to the study and solver summary. Inside Studio,
open **Data > About this run** for the native provenance and model inputs.

The three reference simulations use the SPT liver model, a radius of
240 µm, one ring of neighbors, 10 µm voxels, and double precision.
The shifted stack and slab use a 12% random shift with seed 42. The
regular stack uses zero shift. Each stack contains 21 lobules in three
layers. The slab is 500 µm high with 300 µm axial spacing.

| Reference volume | Native grid | Grid voxels |
| --- | --- | ---: |
| Randomized stack | 163 × 162 × 137 | 3,617,622 |
| Regular stack | 146 × 144 × 119 | 2,501,856 |
| Shifted slab | 132 × 129 × 50 | 851,400 |

To reproduce the randomized stack, choose **Schedule > High quality**
on a 10 µm 3D board or run the following command.

```bash
uv run python -m voxstrata_models.compose study lobulus \
  --layers 3 --rings 1 --radius-um 240 --jitter 0.12 --seed 42 \
  --high-quality -o build/stack-hq
```

Set `--jitter 0 --seed 0` for the regular stack. Replace `--layers 3`
with `--height-um 500 --spacing-um 300` for the shifted slab.
The CLI selects 10 µm with `--high-quality`. Solver settings are
0.03125 s transport steps and 0.0625 s cell steps over 180 s. The
181 stored frames include time zero and every subsequent second.
**Study ZIP** uses the schedule selected in **Run**. Expect several
GB per volume.

The builder samples long studies in space and time, including the first
and last frames. Studio accesses all stored frames and voxel levels.
The 3D shortcut opens the substrate field at 8 s, during wash-in. In
**Volume** mode, **Arrows** show all three components of fluid velocity.
**Flow lines** trace the steady field in both directions. Rotate to
inspect depth. The flow overlay stays fixed as concentrations change.
The arrows in **Cutaway** mode show the components tangent to each face.
These idealized demonstrations have no clinical calibration.

### Export the Voxstrata lobule studies

To generate standalone voxel editions of the 21 idealized planar and 3D
studies in the Voxstrata checkout, choose a fresh output directory.

```bash
uv run python -m voxstrata_models.compose voxel-lobules ../voxstrata/testdata \
  -o build/voxel-lobules
"$VOXSTRATA_BIN" run build/voxel-lobules/lobules/spt/study.json --out build/spt-run
```

`index.json` pairs each voxel study with its FEM comparison. The default
edge is 10 µm. Override it with `--voxel-um`. Both editions use isotropic
permeability (`k_across`) and preserve the original duration and output
times. The exporter reduces the transport step where necessary so each
half of a cell coupling interval contains whole transport steps. Voxel
studies use the batched cell solver and omit FEM-only cell output requests.
This conversion supports the fixed-step `lobules` and `lobules3d` suites.
It requires parametric lobule scenes and cannot import arbitrary meshes.

## 1D sinusoid and zonation

Select **1D sinusoid** in the domain library. Set the voxel count (2 to
128), choose a rising, falling or uniform protein profile, and adjust both
endpoints between 0 and 1. Click **Apply** to update the volume and the
profile together. To run the same study from the command line use

```bash
uv run python -m voxstrata_models.compose study channel --voxels 24 \
  --portal 0.1 --central 1 --simulator "$VOXSTRATA_BIN" -o build/sinusoid
```

The `channel` identifier is retained for compatibility. A single row of
N cubes spans 800 µm. Each edge is 800/N µm, so changing resolution also
changes cross-sectional area. Compare concentrations or normalize flow
and amounts by area. The exporter shortens the transport step on fine grids.

At zero-based index i, the position is (i + 0.5)/N. The solver interpolates
`protein_ext` between the two boundary levels at this position. SPT pattern
7 uses the interpolated protein directly. The native Zarr store includes
`properties/zonation/0`. These settings describe an idealized test case.

## Edit and inspect

Build the editor once, then serve the examples. The executable and graph
directory are configured on the local server.

```bash
STUDIO=../voxstrata-studio
(cd editor && npm ci)
sh "$STUDIO/builder/link-models.sh" "$PWD"
npm --prefix "$STUDIO/builder" run build
sh "$STUDIO/builder/serve.sh" --root build \
  --simulator "$VOXSTRATA_BIN" --vessels "$VOXSTRATA_VESSELS" \
  --results build/runs --studio "$(command -v voxstrata-studio)"
```

Open the [editor](http://127.0.0.1:8765/). Select **Run**, choose a lobulus,
sinusoid or tree example, then **Run 20 s**. Examples work on an empty board.
**Edit on board** creates an editable copy. **Current board** uses the
current composition, including unsaved edits. Save board edits before
loading a different example.

### Compute host and Studio

**Run** defaults to **Local** and two CPU threads. Choose **hu-gpu** for
direct SSH execution or **hu-hpc** for Slurm. Both support CPU and CUDA
on lobulus and vessel studies. The avascular 1D sinusoid requires CPU.
Choose 1 to 32 host threads. Slurm requests one task, 8 GiB and four hours
in the standard partition for CPU or one card in the gpu partition for CUDA.

Configure the server on loopback. Each remote directory must be private,
writable, and contain a compatible executable or launcher named `voxstrata`.
The portable binary is built in the Voxstrata repository with
`cargo build --release -p voxel --features cli --bin voxstrata-voxel`.
Install it with the CUDA driver, NVRTC and the required glibc available on
the compute node. The server needs noninteractive SSH and rsync on both ends.

```bash
sh "$STUDIO/builder/serve.sh" --host 127.0.0.1 --port 8770 \
  --root build/compositions --results build/runs --simulator "$VOXSTRATA_BIN" \
  --vessels "$VOXSTRATA_VESSELS" --studio-web "$STUDIO_WEB" \
  --remote "hu-gpu=$GPU_INSTALL" --remote "hu-hpc=$HPC_INSTALL"
```

The server transfers the generated study and any required vessel graphs,
then retrieves the native outputs. One job runs at a time. Closing the
browser leaves the job running while the server is alive. Reopen **Run**
to reconnect. A failed transfer reports the retained remote result path.

For the deployment on mk-op1, run `ssh -N -L 8770:127.0.0.1:8770 mkoenig@mk-op1`.
Open [the builder](http://localhost:8770/) or [Studio](http://localhost:8770/studio/)
in a WebGPU-enabled browser. **Saved runs** and **Open in Studio** create
a link to a specific store on the same origin. No additional tunnel is needed.

### Simulation readiness

After each edit the footer checks three stages. Click the status to see what
needs attention. **Run** opens on the current board when one is loaded.
Changing the study grid shows the checks for that grid.

1. **SBML valid** means the hierarchy and the flat model passed the builder's
   SBML checks. A compartment can still need a phase assignment.
2. **Tissue mapped** means the compartment, phase, cell state and field
   bindings resolve. At least one compartment must map to a phase. When
   domains are specified, each enabled domain needs a phase and every mapped
   phase must reach a tissue domain. If both geometry and domains are omitted,
   the selected test grid supplies its labels.
3. **Voxel lobulus ready**, **1D sinusoid ready** or **Trees ready** means the server could assemble
   the deterministic study in memory and find its executable and any
   required vessel graphs. This check creates no result files. **Run 20 s**
   starts the solver.

A valid tissue can be incompatible with the available studies. You can still
save it, inspect the reason, select a built-in example or open a saved run.

### Results

Each completed study gets its own directory under `--results` (default
`build/runs`). It contains the composition, domain map, deterministic SBML,
scene, study, run metadata, summary and native `run/result.zarr`. Failed
simulations leave no history entry. Keep the results directory when restarting
the server. **Saved runs** reads the stored grids even without `--simulator`.

Choose a field, time and slice. Hover a voxel or move the slider to read
concentrations in mM or cell fractions as percentages. The color scale stays
fixed across frames and slices. **Open in Studio** opens the same field,
time and physical depth in the full native grid. With `--studio-web` pointing
to the built Studio web directory, the link opens a new browser tab. With
only `--studio`, the server launches its desktop viewer. Without either
option, open the displayed Zarr folder manually.
**Tissue domains > Export or simulate > Study ZIP** downloads inputs. For
a tree ZIP, put the `Cube_quad_10` directory next to `scene.json`.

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
The interactive studies currently run SPT.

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

The executable studies use fixed geometry labels. The lobulus and sinusoid require
parenchyma. The trees require parenchyma and A, P, V and B. Each required
domain must use its default phase set. None of these geometries has a tumor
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
This is a portable assignment record. Only the lobulus, sinusoid and Cube 10
currently translate to executable studies. A named region alone supplies no
geometry, flow or boundary conditions.

## Test conditions and checks

| Setting | Default lobulus | Default sinusoid | Cube 10 |
| --- | --- | --- | --- |
| Grid | 29 × 33 × 1 | 8 × 1 × 1 | 58 × 58 × 58 |
| Edge and [Vvoxel](voxel-volume.md) | 20 µm, 8 pL | 100 µm, 1 nL | 2000 µm, 8 µL |
| Tissue fractions | 15% plasma, 85% hepatocytes | 20% plasma, 80% hepatocytes | 20% plasma, 79.6% hepatocytes, 0.4% bile |
| Driving force | 390 Pa portal, 0 Pa central | 8 Pa across 800 µm, other faces sealed | A and P inflow, V outflow, separate B drainage |
| Diffusivity | 700 µm²/s | 1 µm²/s | 300 µm²/s |
| Transport / cell step | 0.0625 / 0.125 s | 0.25 / 1 s | 0.25 / 1 s |

These are synthetic test budgets. The native SPT adapter accepts a single
SPT liver model with `Vplasma` mapped to plasma and `Vcell` to hepatocytes.
The optional tumor block shares its necrosis variables.
The fractions must sum to one. The exporter rejects incompatible phases
and volumes so no material is silently discarded. It uses the existing
deterministic cell variant with `protein_random = 0.5` and body exchange
disabled. The sinusoid and trees receive 1 mM S and 0 mM P. The solver converts the
model's minutes to seconds.

With the environment variables above, run the integration checks with

```bash
uv run pytest -xq tests/compose/test_studies.py tests/compose/test_lobulus.py tests/compose/test_sinusoid.py
```

The tests check lobulus zonation, the sinusoid gradient, decreasing substrate profile, intracellular P,
downstream S and P, transport balance and bile tracer conservation across
tissue, lumen and cumulative outflow. Without the executable the native tests
skip. The lobulus and sinusoid run without the graph fixture.
