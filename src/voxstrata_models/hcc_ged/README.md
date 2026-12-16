# HCC imaged with gadoxetate

One tissue patch that carries both the lenvatinib response of
[Fixed vascular HCC](../hcc_vascular/README.md) and the hepatic gadoxetate
transport of [Gd-EOB-DTPA in a liver voxel](../gdeobdtpa/README.md). The
lenvatinib decides the patch identity; the gadoxetate images it.

Transporter activity follows that identity. Only viable patches (healthy liver,
sensitive tumor, resistant tumor) transport gadoxetate; retained dead material
and cleared sites do not. Viable tumor scales its sinusoidal uptake
(OATP1B1, OATP1B3) by `ged_tumor_uptake` and its canalicular excretion (MRP2)
by `ged_tumor_excretion`, both relative to healthy liver.

| `ged_tumor_uptake` | Lesion in the hepatobiliary phase |
| --- | --- |
| above 1 (default 3) | brighter than liver |
| 1 | the same as liver |
| below 1 | darker than liver, as human HCC usually is |

Human HCC usually takes up **less** gadoxetate than the surrounding liver, so
a lesion is hypointense in the hepatobiliary phase. The default above is the
opposite case, chosen to make the lesion obvious in a demonstration; set
`ged_tumor_uptake` below 1 for the usual clinical direction. Neither the
transferred thyroid tumor fit nor the gadoxetate capacities are an HCC
calibration.

Run `python -m voxstrata_models.hcc_ged.models.factory` to rebuild the SBML,
ODE markdown and COMBINE archive, and
`python -m voxstrata_models.studies.hcc_ged OUT --vessels <trees>` to write a
study for the voxel engine.
