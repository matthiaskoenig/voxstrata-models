# TODO deprecated models

Issues found in the whole-body and zonated models; they are not migrated, see `README.md`.

## icg

- [ ] `model_body`: `f_shunts` and `f_tissue_loss` do not depend on `f_cirrhosis`; the intended
  assignment rules were overwritten (FIXME), both are constant.

## spt

- [ ] `sbmlutils.flatten_sbml` spends most of its time in the validation of the converter
  (`performValidation`), about 7.5 of 7.75 s for the zonated model.
- [ ] Kidney: the model name is the one of the liver ("hepatic S -> P + T metabolism"); `PEX_k` is named
  "... Pvastatin metabolites".
- [ ] Body: the `Vmix` rule uses `FVpo` instead of `FVmix` in its correction (both 0.001 today);
  `Fblood` and the intestine `Ventero` are not constant but never change; `QC` is named "[L/hr]" with the
  unit l/min; `Ka_dis` is named "... dissolution tal".
- [ ] Intestine: `Vapical`/`Vbaso` are NaN; the volume of `Ventero` is a FIXME.
- [ ] Zonated liver: the notes render as a code block; `y_dis` and `r_S`/`r_P` are named diameters but
  used as thickness/radius; the simulation comments give D_S in m2/min, the unit is m2/s.
- [ ] `spt_body_tpm_coupling`: the injected columns `[Cli_plasma_S`/`[Cli_plasma_P` lack the `]` (FIXME).
