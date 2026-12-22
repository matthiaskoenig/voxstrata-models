# TODO

**Calibration of the fat model (open limits, numbers in the README)**

- at the fasting plasma insulin of 60 pM measured in humans the liver fat is 0.07%, because the default of 500 pM is the calibrated state
- the VLDL secretion saturates softer than the plateau of Fabbrini 2008 (1.3 fold above 10% fat); a lower `VLDLS_Km` with a recalibrated `VLDLS_Vmax` steepens the response to insulin (23 fold over 375 to 750 pM at 0.3 mM, see the README)
- the VLDL secretion is 1.7 and 3.1 times the total VLDL-TG production of Lambert 2014 (8.6 and 11.0 µmol/min, no significant rise), which contradicts the rise of Fabbrini 2008 the model follows
- the DNL flux is 11 and 64 µmol/min at 1.5 l, 14 to 25 times the VLDL-TG made from the DNL of Lambert 2014 (0.78, 2.57 µmol/min); the share in the steatosis is 31% of the two sources of the model and not the 23.2% of the VLDL-TG palmitate of Lambert 2014 (no dietary source)
- `f_ir` follows the selective resistance of the design, the literature supports it only in part: the VLDL-TG suppression by insulin was the same in lean and obese subjects, only the apoB suppression was lost (Lewis 1993, PMID 8495807), hepatic oxidation in NAFLD is disputed
- `BOX_ki` of 0.4 is a calibration: in a scan with 0.8 the best calibration has a healthy DNL share of 22%
- the ATP of BOX in `droplets_iri_liver` is bounded by the phenomenological ATP scale of iri: BOX yields only `BOXATP_f`, 0.1%, of its 106 ATP and 23 O2 (unscaled the ATP of BOX is 28 times the ATP of OXPHOS, 85 times its flux); the test of 10% passes up to 0.0026 and does not determine the value
- the calibrated range is 0.3 to 1 mM plasma FFA and 375 to 1000 pM insulin: at a higher insulin the DNL exceeds the demand and FFA leaves the cell (FFAIM reverses at 1269 pM at 0.3 mM FFA, 1649 pM at 0.5 mM), the DNL share is above 100%
- a plasma FFA above about 1.8 mM kills the cell at any insulin (2 mM kills at 60 pM, 1.5 mM at 60 pM is `ltx` 0.87)
- `f_tg_store` of `fat_liver` holds only near its two scenarios: it dies where the droplet model survives (1 mM FFA from 853 pM insulin, with `f_ir` 0.8 from 1295 pM, the steatosis scenario has `ltx` 0.74; a start of about 480 mM TG or more dies), see `fat_liver.md`

**Update Fenics roadrunner adapter**
=> up to date Cpp script for stable integration;
