# Fat accumulation models

**Luis Mandl & Matthias König**

SBML cell models for fat accumulation. Different submodels for TG and droplets have been developed,
see [fat_liver.md](./fat_liver.md) and [droplets_liver.md](./droplets_liver.md).

## models
All models are created into [./models/output](./models/output) by
```bash
python src/voxstrata_models/fat/models/factory.py
```

## coupling
A coupling simulates the droplet model at the volumes of a point of a tissue simulation
(`Vli_nofat` about 1e-12 l). The amounts there are far below the default absolute tolerance
of the integrator: with the default tolerances the concentrations are wrong without an error
(negative concentrations, plasma FFA far from its true value) or the integration fails. A coupling
has to integrate with an absolute tolerance of 1e-22 and a relative tolerance of 1e-10,
`POINT_ABSOLUTE_TOLERANCE` and `POINT_RELATIVE_TOLERANCE` of `voxstrata_models.common.simulation`.

## calibration
The fluxes of `droplets_liver_fixed` are set by steady-state scans against published targets; no optimizer is part of the repository. The absolute scale of the fluxes is not fixed by a target, it is chosen so that the fat of the liver reaches its steady state over days to weeks. Plasma FFA and insulin are boundary species in the `_fixed` models only.

| Target | Value | Model | Source |
|---|---|---|---|
| Liver fat, healthy (0.5 mM FFA, 500 pM insulin) | 1 to 5%, below the upper limit of normal 5.56% (55.6 mg/g, by weight) | `f_fat` 3.2% | Szczepaniak 2005, PMID 15339742 |
| Liver fat, steatosis (hyperinsulinemia 1000 pM, 1 mM FFA, `f_ir` 0.8) | 5.56 to 40% | `f_fat` 14.6% | Szczepaniak 2005, PMID 15339742 |
| Response to insulin 375-750 pM at 0.5 mM FFA | graded, a factor of at most 5, monotonic | 1.7, 3.2, 5.4, 8.1%, a factor of 4.8 | design |
| Response to plasma FFA 0.3-0.7 mM | graded | 1.7, 2.4, 3.2, 4.2, 5.4% at 0.3, 0.4, 0.5, 0.6, 0.7 mM | Karpe 2011, PMID 21948998 |
| Share of the DNL of the sources of the fatty acids (`DNL/(DNL + FFAIM)`) | 10% healthy and rising with the liver fat (Lambert 2014: 10.1% to 23.2% of the VLDL-TG palmitate) | 9.3% healthy, 31.1% steatosis | Lambert 2014, PMID 24316260; Donnelly 2005, PMID 15864352 |
| TG source, plasma FFA : DNL in steatosis | 59.0% : 26.1%, ratio 2.26 | 2.21 | Donnelly 2005, PMID 15864352 |
| Fate of the fatty acids of the liver, oxidized of BOX + 3 VLDLS | about 70% after an 18 h fast (ketones : VLDL-TG : CO2 about 4:2:1) | 62% healthy, 50% steatosis | Hodson 2019, PMID 30457067 |
| VLDL secretion | 11.4 +/- 1.1 µmol/min normal and 24.3 +/- 3.1 µmol/min in NAFLD (22.7% fat); plateau above about 10% liver fat | 14.8 µmol/min healthy, 34.3 µmol/min steatosis, saturates above 10% | Fabbrini 2008, PMID 18242210 |
| Plasma FFA, fasting | 0.3 to 0.6 mM, median 0.47 mM | 0.5 mM (input) | Karpe 2011, PMID 21948998 |
| Plasma insulin | the default of the SBML, 500 pM, is the calibrated state (`TGSYN_Ka_ins` 650 pM); measured fasting plasma insulin is 52.9 (36-65) pM | 500 pM (input) | Couture 2014, PMID 24142110 |
| Insulin half-life | 3.9 +/- 0.3 min | 3.9 min | Matthews 1985, PMID 2863015 |
| VLDL-TG half-life | fractional turnover 0.61 +/- 0.08 pools/h, 1.1 h | 1 h | Bellou 2013, PMID 23533676 |
| ATP of `droplets_iri_liver` over `iri_liver` | within 10% | 1.038 at 60 pM, 1.032 at 500 pM insulin | - |
| Liver fat, `fat_liver` | the same targets, one TG pool (`f_tg_store` 0.1) | 3.2%, 17.7% | - |

The fat reaches half of its steady state in 11 days (healthy and steatosis) and 90% in 54 and 44 days.

The steatosis is the hyperinsulinemic, FFA-loaded state. `f_ir` is the selective hepatic insulin resistance of the design: lipolysis, VLDL secretion and oxidation lose their suppression by insulin, whereas the DNL keeps its response. Alone, `f_ir` lowers the liver fat: at 1 mM FFA and 1000 pM insulin 31% without and 14.6% with `f_ir` 0.8, at 0.5 mM FFA and 500 pM 3.2% and 1.5%. Mice with the insulin receptor knocked out in the liver do not develop hepatic steatosis (hepatic triglyceride unchanged, Biddinger 2008, PMID 18249172; Haas 2009, PMID 19421055); the lowering itself is a result of the model. The steatosis of the model comes from the hyperinsulinemia and the plasma FFA.

The calibrated range is plasma FFA of 0.3 to 1 mM and insulin of 375 to 1000 pM, where the net FFA import is positive, which a test checks. Within it the share of the DNL reaches 67% at 0.3 mM FFA and 1000 pM.

In `droplets_iri_liver` the beta-oxidation yields only `BOXATP_f`, 0.1%, of its 106 ATP and 23 O2, while it oxidizes the fatty acids at the full rate of `BOX`. Unscaled, the ATP of BOX at 0.5 mM FFA and 500 pM insulin is 28 times the ATP of OXPHOS (85 times the flux of OXPHOS, which makes 3 ATP). The factor is a constant which fits the phenomenological ATP scale of the ischemia-reperfusion model. The test of 10% passes for any value up to 0.0026 (at 0.003 the ratio is 1.116 at 60 pM), so it does not determine the value.

## Coupling other cell models

A cell model (metabolism or signalling) is coupled with the droplet model by a composition (`voxstrata_models.compose`), as `droplets_iri_liver.composition.json` (`voxstrata_models.iri`) and `droplets_spt_liver.composition.json` (`voxstrata_models.spt`) do. The droplets calculate `Vli := Vli_nofat + Vli_fat`, so the composition joins the settable `Vli` of the other model onto the volume of the cell `Vli_nofat`, which moves its species there: their concentrations do not depend on the liver fat (a test checks it for `S`, `P` and `T` of SPT). Elements which both models define equally (compartments, `necrosis`, `tsim`, `f_temperature`) are joined once, the glue `compose.necrosis_combine` combines the causes of the necrosis, the cell dies from any of them. Factors of the other model, such as `f_metabolism` of SPT, stay separate. A flux between the two models is a glue model, as `BOXATP` of `glue_beta_oxidation.py` in `droplets_iri_liver`. `Vext` is a point input which a coupling sets, the composition keeps the default of the droplets: `droplets_spt_liver` has `Vext` 0.1 l (droplets) where `spt_liver` has 1.5 l, so its plasma kinetics differ 15-fold by default; set `Vext` to 1.5 l to compare with `spt_liver` (a test checks that `S_ext` then agrees). The ODEs of `droplets_spt_liver` list the random initial protein value of SPT (`uniform`) as unsupported.

Limits of the calibration, the open items are in [TODO.md](./TODO.md):

- The calibrated insulin is the default of 500 pM; at the fasting plasma insulin of 60 pM measured in humans the model sees almost no insulin and the liver fat is 0.07%.
- The saturation of the VLDL secretion is softer than the plateau of Fabbrini 2008: the secretion rises 1.3 fold above 10% fat (10.2 to 21.9%) and 1.8 fold below. A lower `VLDLS_Km` steepens the response to insulin, without a second steady state: with `VLDLS_Vmax` recalibrated to 3.2% at 500 pM the fat at 750 pM is 4.8 times the fat at 375 pM with 6 mM, 10.5 times with 1 mM and 23 times with 0.3 mM, the same from a low and from a high start of the fat. `TGDDEG_Km` acts alike on the response to plasma FFA (0.7 over 0.3 mM, `TGDDEG_Vmax` recalibrated): 3.2 fold with 95 mM, 8.6 fold with 5 mM, 15 fold with 2 mM.
- The VLDL secretion is calibrated to Fabbrini 2008. Lambert 2014 (PMID 24316260, Table 2) measured less and no significant rise: a total production of VLDL-TG of 8.6 +/- 3.0 µmol/min with 3.1% and 11.0 +/- 4.5 µmol/min with 18.4% liver fat (P = 0.16). The 14.8 µmol/min healthy and 34.3 µmol/min steatosis of the model are 1.7 and 3.1 times these.
- The DNL in absolute flux is 11 and 64 µmol/min (1.5 l liver) against the 0.78 and 2.57 µmol/min of VLDL-TG made from the DNL in Lambert 2014 (Table 2), which is not the total DNL of the liver; the share in the steatosis is 31% and not the 23.2% of the VLDL-TG palmitate of Lambert 2014, the share of the two sources of the model (no dietary fatty acids) is that of the Donnelly 2005 ratio (59 : 26.1, 30.6%).
- The literature does not support all parts of the selective resistance of `f_ir` in humans: insulin suppressed the VLDL-TG production in lean and in obese subjects alike (66% and 67%), only the suppression of VLDL apoB was lost (53% and 8%, Lewis 1993, PMID 8495807). Whole-body lipid oxidation was higher and suppressed less by insulin in NAFLD (Bugianesi 2005, PMID 15747110); hepatic oxidation in NAFLD is disputed (beta-hydroxybutyrate highest in NASH, Sanyal 2001, PMID 11266382).
- Plasma insulin above about 750 pM at 0.5 mM FFA raises the fat beyond 8%, to 14.9% at 1000 pM and 27% at 1500 pM.
- Above the calibrated range the DNL exceeds the demand of the cell, the net FFA import reverses and FFA leaves the cell: at 0.3 mM FFA from 1269 pM insulin, at 0.5 mM from 1649 pM, at 0.7 mM from 2216 pM (with `f_ir` 0.8: 1435 pM, 2044 pM, above 2500 pM). The share of the DNL is then above 100% (153% at 0.3 mM and 2000 pM, FFAIM -59 µmol/min).
- A plasma FFA above about 1.8 mM kills the droplet model at any insulin (1.79 mM at 60 pM, 1.81 mM at 500 pM, 1.5 mM at 1000 pM, `ltx` 0.87 at 1.5 mM and 60 pM), and 1 mM FFA kills it at 2000 pM insulin.
- `fat_liver` holds its targets only near the two scenarios for which `f_tg_store` is tuned and dies where the droplet model survives, see [fat_liver.md](./fat_liver.md).

## synchronization
```bash
rsync -rptP -m --delete --exclude rsync_exclude.txt src/voxstrata_models/fat/ /data/qualiperf/P3-MetFun/models/tpm_fat/
```
