# droplets_liver
Cell model with triglyceride (TG) pool and 4 droplet classes of different sizes the liver. The droplet classes correspond to microsteatosis, macrosteatosis and two additional intermediate droplet size classes.

## model
The model is available as SBML (Systems Biology Markup Language) with resources related to the model in [./models](./models).

- Model SBML: [`./models/output/droplets_liver.xml`](./models/output/droplets_liver.xml)
- ODEs for model: [`./models/output/droplets_liver.md`](./models/output/droplets_liver.md)
- model overview cytoscape [`./models/output/droplets_liver.png`](./models/output/droplets_liver.png)


![fat model](./models/output/droplets_liver.png)


## simulation
Example simulations are in the model in [./simulations/droplets_liver.py](./simulations/droplets_liver.py).

![single_simulation](./results/droplets_liver/single_simulation.svg)

### Insulin dependency
![timecourse insulin](./results/droplets_liver/scan_insulin.svg)

### FFA dependency
![timecourse FFA](./results/droplets_liver/scan_FFA.svg)

### Protein dependency
![timecourse protein](./results/droplets_liver/scan_protein_ldsyn.svg)

## calibration
The fluxes are calibrated against the targets of the [README](./README.md#calibration) by steady-state scans of `droplets_liver_fixed`. At 0.5 mM plasma FFA and the default 500 pM insulin the fat fraction `f_fat` is 3.2% and reaches half of its steady state in about 11 days. In the steatosis scenario (hyperinsulinemia of 1000 pM, 1 mM plasma FFA, selective insulin resistance `f_ir` 0.8) it is 14.6%, FFA import and DNL are in the ratio 2.21 and the DNL makes 31% of the sources. Insulin grades the fat gradually (1.7% at 375 pM to 8.1% at 750 pM); the limits of the calibration are in the README and in [TODO.md](./TODO.md).
