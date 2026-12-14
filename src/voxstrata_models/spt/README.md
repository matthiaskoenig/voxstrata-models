# SPT model for porous media

Single hepatocyte model for SPT simulations. The whole-body and the zonated model are in `src/voxstrata_models/deprecated/spt`.

## Model
The models are available as SBML (Systems Biology Markup Language) in
[`./models/output/models`](./models/output/models), created with
`python src/voxstrata_models/spt/models/factory.py`.

- Liver cell model: [`spt_liver.xml`](./models/output/models/spt_liver.xml)
- Perfused liver: [`spt_liver_perfusion.xml`](./models/output/models/spt_liver_perfusion.xml)
- Liver tumor: [`spt_liver_tumor.xml`](./models/output/models/spt_liver_tumor.xml)
- ODEs of the models as markdown: [`spt_liver.md`](./models/output/models/spt_liver.md), [`spt_liver_perfusion.md`](./models/output/models/spt_liver_perfusion.md), [`spt_liver_tumor.md`](./models/output/models/spt_liver_tumor.md); the random initial protein value of the liver model (`uniform`) is listed as unsupported
- model overview cytoscape [`./models/output/figures/spt_liver.png`](./models/output/figures/spt_liver.png)

The simulations in [`./simulations`](./simulations) write their results to `./results`.

The zonation patterns of the protein of the liver cell model, periportal (PP)
to perivenous (PV), are
[`./results/spt_liver_zonation_patterns.svg`](./results/spt_liver_zonation_patterns.svg),
created with `python src/voxstrata_models/spt/simulations/spt_liver_zonation_patterns.py`.

## Cell variant
`spt_liver_cell` is the liver cell model for simulators which support neither the
`comp` nor the `distrib` package (e.g. slidesim, which runs one cell model per mesh
element). It is built by the same code as `spt_liver` (`build_model(cell_variant=True)`
of `models/spt_liver.py`) and has the same elements, but no ports and the constant
`protein_random` = 0.5 instead of its random initial assignment. Pattern 7 of both
models sets the protein from outside, `protein = protein_ext` in [0, 1], e.g. the
CYP2E1 amount measured on a slide per element.

## Data
The experimental data of the model are in [`./data`](./data), see
[`./data/README.md`](./data/README.md): the measured CYP2E1 zonation profile of
the mouse liver with the equation it was fitted with (zonation pattern 6 of the
liver cell model).
