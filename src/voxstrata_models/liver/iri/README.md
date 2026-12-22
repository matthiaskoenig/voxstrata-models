# SIMLIVA model for IRI

## Model
The model is available as SBML (Systems Biology Markup Language) with resources related to the model in [`./models](./models).

- Model SBML: [`./models/output/iri_liver.xml`](./models/output/iri_liver.xml)
- ODEs for model: [`./models/output/iri_liver.md`](./models/output/iri_liver.md)
- timecourse of a point of the liver model [`./models/output/iri_liver.svg`](./models/output/iri_liver.svg)

Cellular model for ischemia reperfusion injury (IRI). This model allows to evaluate cellular damage depending on the external conditions

- [x] model for single cell
- [x] temperature dependence of metabolism (Ahrenis equations)
- [x] glucose and oxygen consumption as well as lactate production
- [x] model for perfusion via model coupling (diffusion & flow transport)
- [x] ALT/AST and rules for freeing content on necrosis
- [x] transport of ALT/AST in reperfusion
- [ ] calculation of pH depending on lactate content

The following conditions should be simulated
- [x] various times of ischemia (no perfusion)
- [x] reperfusion (restarting perfusion)
- [x] various input nutrient conditions (glucose, O2)
- [x] temperature dependence of ischemia (i.e. cold vs. warm ischemia)
- [x] ROS production (accumulation)
- [x] necrosis depending on ROS
- [ ] energy dependency (ATP) -> pump dependency, cell swelling; -> destruction of cells depending on swelling
- [ ] fat/steatosis dependency (volume changes & affects on perfusion)
- [ ] acidosis


## Synchronization
```bash
rsync -rptP -m --delete --exclude rsync_exclude.txt src/voxstrata_models/liver/iri/ /data/qualiperf/SimLivA/05_Models/tpm_iri/
```

```bash
rsync -rptP -m --delete --exclude rsync_exclude.txt src/voxstrata_models/liver/iri/ /data/qualiperf/P3-MetFun/models/tpm_iri/
```
