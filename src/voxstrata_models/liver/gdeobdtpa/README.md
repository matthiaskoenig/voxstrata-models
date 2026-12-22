# Gd-EOB-DTPA in a liver voxel

Gadoxetate (Gd-EOB-DTPA) enters hepatocytes from plasma through OATP1B1
and OATP1B3. MRP3 returns intact gadoxetate to plasma. MRP2 secretes it
into bile, where it accumulates in a closed voxel.

| Phase | Volume | Species | Link to host |
| --- | --- | --- | --- |
| Plasma | `Vext` | `ged_ext` | Blood field |
| Hepatocytes | `Vli` | `ged` | Local state |
| Bile | `Vbi` | `ged_bi` | Separate bile field |

## Run a closed point

From the repository root, build the SBML, ODEs and COMBINE archive and
simulate a single 0.1 mM plasma pulse for 30 minutes.

```bash
uv run python -m voxstrata_models.liver.gdeobdtpa.models.factory
uv run python -m voxstrata_models.liver.gdeobdtpa.simulations.pulse
```

The table gives time in minutes, concentrations in mM (bracketed columns)
and amounts in mmol. The three amounts sum to the initial amount at every
time. To disable biliary secretion, run the same pulse in Python with
`run_pulse({"f_MRP2": 0.0})`. The common `f_metabolism` switch scales all
four transport rates. Gadoxetate undergoes no metabolic conversion.

## Couple to a voxel

Supply all three positive phase volumes in the same units. The standalone
defaults use 1.5 L each for plasma and liver and the ICG model's reference
bile volume of `1.5 * 0.00071 / 0.021` L. These are example sizes.
For normalized voxels supply each phase's share of the voxel volume.
All rates scale with `Vli`. Uniform volume scaling preserves concentrations.

As in Voxstrata's `scripts/models/bile_variant.py`, this model omits the
intestinal pass-through `GEDBIEX` and the gut compartment of the source.
The host supplies plasma perfusion and bile flow once through distinct
fields. A host that leaves bile unlinked retains the secreted amount locally.

## Source and calibration

Derived from `pkdb_models/models/gdeobdtpa/models/ged_model_liver.py` and
`definition.py` at revision `750fbe733f`. The adopted fit
`PK_20261211_210247__82fd1` supplies OATP1B1, MRP3 and MRP2 capacities per
litre of reference liver. Multiplying by `2.33 / (73 * 0.021 * 0.98)`
preserves the reference organ capacity on the standalone tissue basis.
OATP1B3 capacity scales with OATP1B1 by `0.57 * 7.43 / 6.32`.
Uptake uses the unbound plasma fraction (0.9, vanBeers2012) and the
Michaelis constants of Nassif2012. Export uses those of Jia2014.
The older Voxstrata bile fixture used a different OATP1B1 capacity.
Its concentrations therefore differ even at equal volumes.
