# HCC grid benchmarks

How much time does it take to simulate one day of the
[avascular HCC study](hcc-lenvatinib.md) as the grid gets finer?
On four CPU threads, the **30³ grid took 4.08 seconds** and the
**100³ grid took 134.17 seconds** per simulated day with two saved frames.

## Measured times

Each row shows the median of three process launches. The range covers the
fastest and slowest runs. Solver throughput counts one voxel updated over
a complete split, including both transport halves and the intervening cell
update. A 100³ run advances 384 million such voxel steps.

| Grid | Edge (µm) | Voxels | Wall (s) | Range (s) | Transport (s) | Cells (s) | Million voxel steps/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10³ | 300 | 1,000 | 1.30 | 1.30 to 1.31 | 0.60 | 0.05 | 0.59 |
| 20³ | 150 | 8,000 | 2.27 | 2.26 to 2.30 | 1.38 | 0.24 | 1.90 |
| 30³ | 100 | 27,000 | 4.08 | 4.02 to 4.14 | 2.68 | 0.72 | 3.04 |
| 60³ | 50 | 216,000 | 21.75 | 21.65 to 26.47 | 15.31 | 5.62 | 3.96 |
| 100³ | 30 | 1,000,000 | 134.17 | 123.18 to 218.98 | 106.88 | 25.63 | 2.90 |

[![Median wall, transport and cell time on a logarithmic scale, alongside combined solver throughput by grid size](hcc-benchmarks/scaling.png)](hcc-benchmarks/scaling.png)

[Open the full-size benchmark plot](hcc-benchmarks/scaling.png).

Moving from 30³ to 100³ increased the voxel count 37.0-fold
and the median wall time 32.8-fold. On the largest grid,
transport took 81% of the combined step time.
The mean number of conjugate gradient iterations per diffusion step was
3.0 at 30³ and 3.9 at 100³.

The 100³ wall times varied most, from 123.18 to 218.98 seconds.
The fastest run used 3.85 CPU seconds per second of wall time, compared
with 2.59 in the slowest run. Both performed the same number of
transport steps and accepted cell updates. The timings reflect conditions
on a shared host.

## Setup, output and memory

| Grid | Setup (s) | Output wait (s) | CPU (s) | Million voxel steps/CPU s | Peak host memory (MiB) | Result store (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10³ | 0.012 | 0.64 | 2.64 | 0.15 | 24.4 | 0.12 |
| 20³ | 0.011 | 0.64 | 6.19 | 0.50 | 28.4 | 0.19 |
| 30³ | 0.017 | 0.65 | 13.29 | 0.78 | 39.0 | 0.36 |
| 60³ | 0.062 | 0.62 | 81.08 | 1.02 | 130.2 | 1.94 |
| 100³ | 0.258 | 1.11 | 499.72 | 0.77 | 505.7 | 8.80 |

**Wall** spans launch through process exit, including loading, setup, solution
and writing. It excludes Python input preparation and report generation.
**Setup** combines engine setup, generation and compilation of the cell model,
cell state initialization and transport planning. **Output wait** measures
the time the solver spends preparing, handing off and finishing the store. The writer also runs concurrently with the solver, so this counter
does not measure all I/O activity. Independently summarized phase times
need not add up to wall time.

**CPU** adds user and system time consumed by the native process across
its threads, including setup and output. CPU throughput divides the number
of voxel steps by this combined CPU time. The one-minute system load
average across the 20 logical CPUs ranged from 5.4 to 11.0 at the
start and end of measured runs. Only one benchmark solver ran at a time
on this shared workstation.

Memory is the maximum native host peak across the three runs. Store size
is the median sum of file lengths in the compressed `result.zarr`, including
metadata and embedded inputs. A MiB is 1,048,576 bytes. Solver throughput
uses only cell steps and transport steps. The
[raw measurements](hcc-benchmarks/measurements.csv) also report setup
components, observation time, native total, accepted cell integration steps
and diffusion iteration counts.

## Cost of the full study

The **168-day, 4 nM** study at 30³ took **58.61 seconds**
from process launch to exit in a separate run. No other benchmark cases
ran alongside it. The engine recorded 58.60 seconds for 836 split
steps and 336 saved frames.
Transport steps took 10.46 seconds and cell steps took 2.75 seconds.
Output wait accounted for 42.09 seconds, or 72% of native run time.
The compressed viewer-ready store occupied 75.91 MiB.
Peak host memory was 42.7 MiB.
This single measurement excludes postprocessing and rendering in the browser.

The [4 nM input](hcc-lenvatinib/inputs/4nM.study.json) and
[scene](hcc-lenvatinib/inputs/scene.json) match the hashes in the
[timing record](hcc-benchmarks/study-timing.json).
The [native summary](hcc-benchmarks/study-summary.json) gives the phase breakdown.

The two output schedules serve different purposes. The 24-hour comparison
keeps the time grid and output count fixed to isolate spatial resolution.
The full study saves the early drug front and daily tumor evolution.
Its intervals increase from 225 seconds to 900 seconds after six hours,
then to six hours after day one. Multiplying the one-day benchmark by 168
would misrepresent both solver work and output cost.

## Reproduce the grid comparison

The host was an Intel Core i7-12700 with 12 physical cores, 20 logical CPUs
and 62.5 GiB RAM running Ubuntu 24.04.5 LTS. The
[release engine](https://github.com/matthiaskoenig/voxstrata/commit/02a9fed7a66951db14d94fb6d25caa827cbe315b)
used four CPU threads and double precision. The
[environment record](hcc-benchmarks/environment.json) includes the complete
engine revision, binary and SBML SHA-256 hashes, study and scene hashes,
software versions and a separate warm-up timing.

```bash
uv run --extra spatial python -m voxstrata_models.studies.benchmark_hcc \
  /datam2/builds/hcc-grid-run \
  --binary /path/to/voxstrata \
  --grids 10 20 30 60 100 --threads 4 --repeats 3 --full-study
```

Choose a new output directory. The runner first warms up with one
10³ simulation. It launches each measured simulation in a fresh process,
going from coarse to fine three times. It retains the generated inputs,
logs, native summaries and stores alongside the CSV, environment record
and chart. To resume an interrupted benchmark, repeat the same command
with `--resume`. Before reuse the runner checks hashes of the executable,
inputs, summary and result metadata, verifies grid and step counts and
checks the byte count of the store. A partial attempt is kept separately
and rerun. Preparatory trials and interrupted attempts are excluded from
the measured rounds.

All grid comparisons use the same 3 mm cube, central 500 µm radius seed, 4 nM bath,
extracellular fraction of 0.2 and diffusivity of 100 µm²/s. The voxel edge
is 3000 µm divided by the number of voxels per edge. Each run uses 384
split steps of 225 seconds and 768 transport steps of 112.5 seconds, saving
only the initial and final states. Both frames include lenvatinib, three
tumor states, five whole-voxel fractions and three flux components. The
runner checks the field set, schedule, grid and thread count. The seed
covers different discrete volumes on each grid, so this timing comparison
does not establish spatial convergence.
