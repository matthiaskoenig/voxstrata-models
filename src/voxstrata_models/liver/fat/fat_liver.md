# fat_liver
Simple cell model with a triglyceride (TG) pool in the liver.

## model
The model is available as SBML (Systems Biology Markup Language) with resources related to the model in [`./models](./models).

- Model SBML: [`./models/output/fat_liver.xml`](./models/output/fat_liver.xml)
- ODEs for model: [`./models/output/fat_liver.md`](./models/output/fat_liver.md)
- model overview cytoscape [`./models/output/fat_liver.png`](./models/output/fat_liver.png)


![fat model](./models/output/fat_liver.png)


## simulation
Example simulations are in the model in [./simulations/fat_liver.py](./simulations/fat_liver.py).

### Insulin dependency
![timecourse insulin](./results/fat_liver/insulin_timecourse.svg)
![dose insulin](./results/fat_liver/insulin_dose.svg)

### FFA dependency
![timecourse FFA](./results/fat_liver/FFA_timecourse.svg)
![dose FFA](./results/fat_liver/FFA_dose.svg)

### Protein dependency
![timecourse protein](./results/fat_liver/protein_dgat2_timecourse.svg)
![dose protein](./results/fat_liver/protein_dgat2_dose.svg)

## calibration
The parameters are shared with the droplet model and are calibrated with it. This model has only the TG pool, and the droplets of the other model are its store: the secretion and the degradation access the fraction `f_tg_store` of 0.1 of the pool. At 0.5 mM plasma FFA and the default 500 pM insulin the fat fraction is 3.2%, in the steatosis scenario (hyperinsulinemia 1000 pM, 1 mM plasma FFA, `f_ir` 0.8) 17.7%. See the [README](./README.md#calibration).

`f_tg_store` holds only near these two states. The single TG pool of this model (221 mM in the steatosis scenario) loads the capacity term of the TG synthesis, DG rises (0.22 mM against 0.13 mM in the droplet model) and `ltx` is 0.74 in the steatosis scenario against 0.68. The cell dies where the droplet model survives:

| Plasma FFA | Insulin | `f_ir` | `fat_liver_fixed` | `droplets_liver_fixed` |
|---|---|---|---|---|
| 1 mM | 1000 pM | 0 | necrosis (from 853 pM) | 31%, `ltx` 0.71 |
| 0.7 mM | 1500 pM | 0 | necrosis | 32%, `ltx` 0.61 |
| 1 mM | 1500 pM | 0.8 | necrosis (from 1295 pM) | 24%, `ltx` 0.75 |

At 500 pM insulin a plasma FFA from 1.47 mM kills the cell (the droplet model from 1.81 mM). A start with `[tg]` of about 480 mM or more dies in the steatosis scenario, a start at 450 mM reaches the steady state of 17.7%.
