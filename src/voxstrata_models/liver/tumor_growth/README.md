# Tumor growth model

SBML model of the growth of a tumor in the liver for porous media simulations: the concentration `cft` of the fluid volume, the primary variable of the tissue model, grows logistically up to `cft_max`.

## model
The model is available as SBML (Systems Biology Markup Language) with resources related to the model in [`./models`](./models).

- Model SBML: [`./models/output/tumor_growth_liver.xml`](./models/output/tumor_growth_liver.xml)
- ODEs for model: [`./models/output/tumor_growth_liver.md`](./models/output/tumor_growth_liver.md)

## simulation
Example simulations are in the model in [`./simulations](./simulations).

### Tumor growth
![timecourse tumor growth](./results/tumor_growth_equation.svg)

## synchronization
```bash
rsync -rptP -m --delete --exclude rsync_exclude.txt src/voxstrata_models/liver/tumor_growth/ /data/qualiperf/P3-MetFun/models/tpm_tumor_growth/
```
