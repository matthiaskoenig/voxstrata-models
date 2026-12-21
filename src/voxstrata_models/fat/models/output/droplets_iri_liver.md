# Model for hepatic ischemia reperfusion injury (IRI)

Model `droplets_iri_liver`, SBML Level 3 Version 2, read from droplets\_iri\_liver.xml, written by sbmlsim-core 0.92.1.

Phenomenological model for hepatic metabolism of relevant for IRI in SBML format.

The model consists of of a single liver compartment with simplified glycolysis and oxidative phosphorylation.

version: 6

Changelog

version 6

necrosis is smooth and irreversible: a state with a rate, the dead fraction of the cells in \[0, 1\], which a trigger on the ATP threshold drives (a transient trigger leaves a stable value between 0 and 1)

the activation of the glycolysis by falling ATP is bounded at ATP 0

the production of ROS has a continuous ramp at its oxygen threshold

version 5

replaced switches and piecewise functions with hill type sigmoidal kinetics for improved numerical stability

ROS detoxification added

version 4

fixed dimensions of membrane compartments

added tsim for following models

version 3

annotation of model

updated Ahrenius equation (\~0.2 \* rates at 4C° compared to 37°C)

scaling factor to speedup/slowdown rates

transport of ALT &amp; AST via perfusion

version 2

inhibition of LDH by NADH (negative feeback of energy status on the amount of pyruvate going to lactate.

version 1

initial model

The content of this model has been carefully created in a manual research effort.

Terms of use

Copyright © 2026 Matthias König.

This work is licensed under a Creative Commons Attribution-ShareAlike 4.0 International License.

Redistribution and use of any part of this model, with or without modification, are permitted provided that the following conditions are met:

Redistributions of this SBML file must retain the above copyright notice, this list of conditions and the following disclaimer.

Redistributions in a different form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.

This model is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

## Units

| Time | Substance | Extent | Volume | Area | Length |
| --- | --- | --- | --- | --- | --- |
| min | mmol | mmol | l | m<sup>2</sup> | m |

## Compartments

| Symbol | Id | Name | Size | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $\mathrm{Vext}$ | `Vext` | plasma | $0.1$ | l | ✓ |
| $\mathrm{Vli}$ | `Vli` | liver |  | l |  |
| $\mathrm{Vli}_{\mathrm{nofat}}$ | `Vli_nofat` | liver volume no fat | $1.5$ | l | ✓ |
| $\mathrm{Vli}_{\mathrm{fat}}$ | `Vli_fat` | liver fat volume |  | l |  |
| $\mathrm{Vmem}$ | `Vmem` | plasma membrane | $1$ | m<sup>2</sup> | ✓ |
| $\mathrm{Vvoxel}$ | `Vvoxel` | reference liver voxel volume | $1.6$ | l | ✓ |

## Species

| Symbol | Id | Name | Compartment | Value | Unit | Properties |
| --- | --- | --- | --- | --- | --- | --- |
| $\mathrm{ins}_{\mathrm{ext}}$ | `ins_ext` | insulin | $\mathrm{Vext}$ | $5 \times 10^{-7}$ | mmol/l | concentration |
| $\mathrm{ffa}_{\mathrm{ext}}$ | `ffa_ext` | FFA (plasma) | $\mathrm{Vext}$ | $1$ | mmol/l | concentration |
| $\mathrm{ffa}$ | `ffa` | FFA | $\mathrm{Vli}_{\mathrm{nofat}}$ | $1$ | mmol/l | concentration |
| $\mathrm{acoa}$ | `acoa` | acetyl-CoA | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0.1$ | mmol/l | concentration, boundary |
| $\mathrm{vldl}_{\mathrm{ext}}$ | `vldl_ext` | VLDL (plasma) | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $\mathrm{dg}$ | `dg` | DG | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0.8$ | mmol/l | concentration |
| $\mathrm{tg}$ | `tg` | TG | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0.8$ | mmol/l | concentration |
| $\mathrm{protein}_{\mathrm{dgat2}}$ | `protein_dgat2` | protein DGAT2 | $\mathrm{Vli}_{\mathrm{nofat}}$ | $1$ | \- | amount |
| $\mathrm{protein}_{\mathrm{ldsyn}}$ | `protein_ldsyn` | protein LD synthesis | $\mathrm{Vli}_{\mathrm{nofat}}$ | $1$ | \- | amount |
| $\mathrm{tg}_{1}$ | `tg1` | TG in droplet class 1 | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0$ | mmol/l | concentration |
| $\mathrm{tg}_{2}$ | `tg2` | TG in droplet class 2 | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0$ | mmol/l | concentration |
| $\mathrm{tg}_{3}$ | `tg3` | TG in droplet class 3 | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0$ | mmol/l | concentration |
| $\mathrm{tg}_{4}$ | `tg4` | TG in droplet class 4 | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0$ | mmol/l | concentration |
| $\mathrm{tgd}$ | `tgd` | TG in all droplet classes | $\mathrm{Vli}_{\mathrm{nofat}}$ |  | mmol/l | concentration |
| $\mathrm{glc}_{\mathrm{ext}}$ | `glc_ext` | D-glucose (plasma) | $\mathrm{Vext}$ | $5$ | mmol/l | concentration |
| $\mathrm{glc}$ | `glc` | D-glucose (liver) | $\mathrm{Vli}_{\mathrm{nofat}}$ | $5$ | mmol/l | concentration |
| $\mathrm{o2}_{\mathrm{ext}}$ | `o2_ext` | dioxygen (plasma) | $\mathrm{Vext}$ | $1.2$ | mmol/l | concentration |
| $o_{2}$ | `o2` | dioxygen (liver) | $\mathrm{Vli}_{\mathrm{nofat}}$ | $1.2$ | mmol/l | concentration |
| $\mathrm{lac}_{\mathrm{ext}}$ | `lac_ext` | D-lactate (plasma) | $\mathrm{Vext}$ | $1$ | mmol/l | concentration |
| $\mathrm{lac}$ | `lac` | D-lactate (liver) | $\mathrm{Vli}_{\mathrm{nofat}}$ | $1$ | mmol/l | concentration |
| $\mathrm{alt}_{\mathrm{ext}}$ | `alt_ext` | ALT | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $\mathrm{ast}_{\mathrm{ext}}$ | `ast_ext` | AST | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $\mathrm{pyr}$ | `pyr` | D-pyruvate (liver) | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0.8$ | mmol/l | concentration |
| $\mathrm{atp}$ | `atp` | ATP (liver) | $\mathrm{Vli}_{\mathrm{nofat}}$ | $3$ | mmol/l | concentration |
| $\mathrm{adp}$ | `adp` | ADP | $\mathrm{Vli}_{\mathrm{nofat}}$ | $1$ | mmol/l | concentration |
| $\mathrm{nadh}$ | `nadh` | NADH | $\mathrm{Vli}_{\mathrm{nofat}}$ | $3.9$ | mmol/l | concentration |
| $\mathrm{nad}$ | `nad` | NAD | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0.1$ | mmol/l | concentration |
| $\mathrm{ros}$ | `ros` | reactive oxygen species (ROS) | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0$ | mmol/l | concentration |
| $\mathrm{alt}$ | `alt` | ALT (liver) | $\mathrm{Vli}_{\mathrm{nofat}}$ | $1$ | mmol/l | concentration |
| $\mathrm{ast}$ | `ast` | AST (liver) | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0.7$ | mmol/l | concentration |

## Parameters

| Symbol | Id | Name | Value | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $\mathrm{ltx}$ | `ltx` | lipotoxicity | $0$ | \- |  |
| $\mathrm{ltx}_{\mathrm{threshold}}$ | `ltx_threshold` | lipotoxicity threshold of the necrosis | $1$ | \- | ✓ |
| $\mathrm{LTX}_{\mathrm{k}}$ | `LTX_k` | rate of the lipotoxicity by DG and by FFA | $0.0004$ | 1/min | ✓ |
| $\mathrm{LTX}_{\mathrm{Km}}$ | `LTX_Km` | Km of DG and FFA of the lipotoxicity | $10$ | mmol/l | ✓ |
| $\mathrm{LTX}_{\mathrm{kr}}$ | `LTX_kr` | rate of the repair of the lipotoxicity | $5 \times 10^{-5}$ | 1/min | ✓ |
| $\mathrm{cf}_{\mathrm{dimensionless}}$ | `cf_dimensionless` | conversion factor for dimensionless species | $1$ | 1/mmol | ✓ |
| $\mathrm{tsim}$ | `tsim` | simulation time | $0$ | min |  |
| $\mathrm{TGSYN}_{\mathrm{Ka\_ins}}$ | `TGSYN_Ka_ins` | TGSYN\_Ka\_ins | $6.5 \times 10^{-7}$ | mmol/l | ✓ |
| $n_{\mathrm{ins}}$ | `n_ins` | n\_ins | $1$ | \- | ✓ |
| $f_{\mathrm{insulin}}$ | `f_insulin` | f\_insulin |  | \- |  |
| $\mathrm{DNL}_{\mathrm{Ka\_ins}}$ | `DNL_Ka_ins` | DNL\_Ka\_ins | $1.35 \times 10^{-6}$ | mmol/l | ✓ |
| $\mathrm{DNL}_{\mathrm{n\_ins}}$ | `DNL_n_ins` | DNL\_n\_ins | $3$ | \- | ✓ |
| $f_{\mathrm{dnl\_insulin}}$ | `f_dnl_insulin` | f\_dnl\_insulin |  | \- |  |
| $f_{\mathrm{tg\_store}}$ | `f_tg_store` | fraction of the TG pool which secretion and degradation access | $1$ | \- | ✓ |
| $f_{\mathrm{ir}}$ | `f_ir` | insulin resistance \[0 (sensitive), 1 (resistant)\] | $0$ | \- | ✓ |
| $f_{\mathrm{ins\_inhibition}}$ | `f_ins_inhibition` | f\_ins\_inhibition |  | \- |  |
| $\mathrm{tg}_{\mathrm{vbar}}$ | `tg_vbar` | molar volume of TG | $0.000973$ | l/mmol | ✓ |
| $\mathrm{temperature}$ | `temperature` | temperature \[K\] | $310.15$ | K | ✓ |
| $\mathrm{temperature}_{\mathrm{ref}}$ | `temperature_ref` | reference temperature (37°C) \[K\] | $310.15$ | K | ✓ |
| $R$ | `R` | gas constant \[J/mol/K\] | $8.314$ | kg·m<sup>2</sup>/s<sup>2</sup>/mol/K | ✓ |
| $f_{\mathrm{Ea}}$ | `f_Ea` | factor activation energy Ea | $12$ | \- | ✓ |
| $f_{\mathrm{scale}}$ | `f_scale` | factor for speedup/slowdown of system | $2$ | \- | ✓ |
| $\mathrm{necrosis}_{\mathrm{k}}$ | `necrosis_k` | rate of the necrosis | $1$ | 1/min | ✓ |
| $\mathrm{necrosis}_{\mathrm{w}}$ | `necrosis_w` | relative width of the ramp of the necrosis trigger | $0.05$ | \- | ✓ |
| $\mathrm{necrosis}$ | `necrosis` | necrosis, dead fraction of the cells \[0, 1\] | $0$ | \- |  |
| $\mathrm{TGDSYN}_{\mathrm{Vmax}}$ | `TGDSYN_Vmax` | rate of the TG transfer into droplets | $0.00075$ | 1/min | ✓ |
| $\mathrm{TGDDEG}_{\mathrm{Vmax}}$ | `TGDDEG_Vmax` | Vmax of the TG release from droplets | $0.0103$ | mmol/min/l | ✓ |
| $\mathrm{TGDDEG}_{\mathrm{Km}}$ | `TGDDEG_Km` | Km of the TG release from droplets | $95$ | mmol/l | ✓ |
| $\mathrm{TGLIP}_{\mathrm{Vmax}}$ | `TGLIP_Vmax` | rate of the lipolysis of the smallest droplets | $1.3 \times 10^{-5}$ | 1/min | ✓ |
| $\mathrm{LIPOPH}_{\mathrm{k}}$ | `LIPOPH_k` | rate of the lipophagy of the large droplets | $2.1 \times 10^{-5}$ | 1/min | ✓ |
| $\mathrm{tg}_{\mathrm{max}}$ | `tg_max` | capacity of TG in all droplets | $500$ | mmol/l | ✓ |
| $\mathrm{cf}_{\mathrm{um3\_per\_l}}$ | `cf_um3_per_l` | conversion factor of a volume in l to µm^3 | $1000000000000000$ | μm<sup>3</sup>/l | ✓ |
| $r_{1}$ | `r1` | radius of droplet class 1 | $0.5$ | μm | ✓ |
| $r_{2}$ | `r2` | radius of droplet class 2 | $2$ | μm | ✓ |
| $r_{3}$ | `r3` | radius of droplet class 3 | $5$ | μm | ✓ |
| $r_{4}$ | `r4` | radius of droplet class 4 | $12.5$ | μm | ✓ |
| $f_{1}$ | `f1` | factor of the TG transfer into droplet class 1 | $1$ | \- | ✓ |
| $f_{12}$ | `f12` | factor of the droplet fusion 1 to 2 | $0.05$ | \- | ✓ |
| $f_{2}$ | `f2` | factor of the TG transfer into droplet class 2 | $1$ | \- | ✓ |
| $f_{23}$ | `f23` | factor of the droplet fusion 2 to 3 | $0.2$ | \- | ✓ |
| $f_{3}$ | `f3` | factor of the TG transfer into droplet class 3 | $1$ | \- | ✓ |
| $f_{34}$ | `f34` | factor of the droplet fusion 3 to 4 | $0.5$ | \- | ✓ |
| $f_{4}$ | `f4` | factor of the TG transfer into droplet class 4 | $1$ | \- | ✓ |
| $\mathrm{necrosis}_{\mathrm{atp\_threshold}}$ | `necrosis_atp_threshold` | E50 ATP threshold for necrosis to occur \[mM\] | $0.1$ | mmol/l | ✓ |
| $\mathrm{PROTEINR}_{\mathrm{k}}$ | `PROTEINR_k` | Vmax protein release | $0.2$ | 1/min | ✓ |
| $\mathrm{BOX}_{\mathrm{Km\_o2}}$ | `BOX_Km_o2` | Km oxygen of BOX | $0.05$ | mmol/l | ✓ |
| $f_{\mathrm{o2}}$ | `f_o2` | oxygen factor of the beta-oxidation |  | \- |  |
| $\mathrm{BOX}_{\mathrm{Km\_adp}}$ | `BOX_Km_adp` | Km ADP of BOX | $0.05$ | mmol/l | ✓ |
| $f_{\mathrm{adp}}$ | `f_adp` | ADP factor of the beta-oxidation |  | \- |  |
| $\mathrm{BOXATP}_{\mathrm{f}}$ | `BOXATP_f` | factor of the ATP of the beta-oxidation | $0.001$ | \- | ✓ |
| $f_{\mathrm{temperature}}$ | `f_temperature` | temperature dependence of reaction rates |  | \- |  |
| $f_{\mathrm{fat}}$ | `f_fat` | fat fraction of volume |  | \- |  |
| $\mathrm{necrosis}_{\mathrm{cause\_fat}}$ | `necrosis_cause_fat` | condition for necrosis by lipotoxicity |  | \- |  |
| $\mathrm{tg1}_{\mathrm{max}}$ | `tg1_max` | free capacity of droplet class 1 |  | mmol/l |  |
| $\mathrm{tg2}_{\mathrm{max}}$ | `tg2_max` | free capacity of droplet class 2 |  | mmol/l |  |
| $\mathrm{tg3}_{\mathrm{max}}$ | `tg3_max` | free capacity of droplet class 3 |  | mmol/l |  |
| $\mathrm{tg4}_{\mathrm{max}}$ | `tg4_max` | free capacity of droplet class 4 |  | mmol/l |  |
| $\mathrm{tg1}_{\mathrm{f}}$ | `tg1_f` | TG fraction in droplet class 1 |  | \- |  |
| $\mathrm{tg2}_{\mathrm{f}}$ | `tg2_f` | TG fraction in droplet class 2 |  | \- |  |
| $\mathrm{tg3}_{\mathrm{f}}$ | `tg3_f` | TG fraction in droplet class 3 |  | \- |  |
| $\mathrm{tg4}_{\mathrm{f}}$ | `tg4_f` | TG fraction in droplet class 4 |  | \- |  |
| $\mathrm{tgd}_{\mathrm{f}}$ | `tgd_f` | TG fraction in all droplet classes |  | \- |  |
| $n_{1}$ | `n1` | number of droplets of class 1 |  | \- |  |
| $n_{2}$ | `n2` | number of droplets of class 2 |  | \- |  |
| $n_{3}$ | `n3` | number of droplets of class 3 |  | \- |  |
| $n_{4}$ | `n4` | number of droplets of class 4 |  | \- |  |
| $\mathrm{necrosis}_{\mathrm{trigger}}$ | `necrosis_trigger` | trigger of the necrosis of the cell |  | \- |  |
| $\mathrm{necrosis}_{\mathrm{cause\_iri}}$ | `necrosis_cause_iri` | condition for necrosis depending on ATP |  | \- |  |
| $\mathrm{INSCL}_{\mathrm{k}}$ | `INSCL_k` | rate insulin clearance | $0.0059$ | 1/min | ✓ |
| $\mathrm{FFAIM}_{\mathrm{Vmax}}$ | `FFAIM_Vmax` | Vmax FFA import | $0.46$ | mmol/min/l | ✓ |
| $\mathrm{FFAIM}_{\mathrm{Km\_ffa}}$ | `FFAIM_Km_ffa` | Km FFA import | $0.3$ | mmol/l | ✓ |
| $\mathrm{DNL}_{\mathrm{Vmax}}$ | `DNL_Vmax` | Vmax DNL | $0.074$ | mmol/min/l | ✓ |
| $\mathrm{BOX}_{\mathrm{Vmax}}$ | `BOX_Vmax` | Vmax BOX | $0.05$ | mmol/min/l | ✓ |
| $\mathrm{BOX}_{\mathrm{Km}}$ | `BOX_Km` | Km FFA of BOX | $0.3$ | mmol/l | ✓ |
| $\mathrm{BOX}_{\mathrm{ki}}$ | `BOX_ki` | maximal inhibition of BOX via insulin | $0.4$ | \- | ✓ |
| $\mathrm{DGSYN}_{\mathrm{Vmax}}$ | `DGSYN_Vmax` | Vmax DG synthesis | $0.03$ | 1/min | ✓ |
| $\mathrm{TGSYN}_{\mathrm{Vmax}}$ | `TGSYN_Vmax` | Vmax TG synthesis | $0.15$ | l/mmol/min | ✓ |
| $\mathrm{TGSYN}_{\mathrm{tg\_max}}$ | `TGSYN_tg_max` | TG capacity of TG synthesis | $500$ | mmol/l | ✓ |
| $\mathrm{VLDLS}_{\mathrm{Vmax}}$ | `VLDLS_Vmax` | Vmax VLDL secretion | $0.0165$ | mmol/min/l | ✓ |
| $\mathrm{VLDLS}_{\mathrm{Km}}$ | `VLDLS_Km` | Km TG of the VLDL secretion | $6$ | mmol/l | ✓ |
| $\mathrm{VLDLS}_{\mathrm{ki}}$ | `VLDLS_ki` | maximal inhibition of the VLDL secretion via insulin | $0.3$ | \- | ✓ |
| $\mathrm{VLDLCL}_{\mathrm{k}}$ | `VLDLCL_k` | rate of the VLDL clearance | $0.0058$ | 1/min | ✓ |
| $\mathrm{TGDEG}_{\mathrm{Vmax}}$ | `TGDEG_Vmax` | rate of the TG degradation | $8 \times 10^{-5}$ | 1/min | ✓ |
| $\mathrm{GLCIM}_{\mathrm{Vmax}}$ | `GLCIM_Vmax` | Vmax S import | $100$ | mmol/min/l | ✓ |
| $\mathrm{GLCIM}_{\mathrm{Km\_glc}}$ | `GLCIM_Km_glc` | Km S import | $0.1$ | mmol/l | ✓ |
| $\mathrm{O2IM}_{\mathrm{Vmax}}$ | `O2IM_Vmax` | Vmax O2 import | $100$ | mmol/min/l | ✓ |
| $\mathrm{O2IM}_{\mathrm{Km\_o2}}$ | `O2IM_Km_o2` | Km o2 import | $0.1$ | mmol/l | ✓ |
| $\mathrm{LACEX}_{\mathrm{Vmax}}$ | `LACEX_Vmax` | Vmax lactate export | $100$ | mmol/min/l | ✓ |
| $\mathrm{LACEX}_{\mathrm{Km\_lac}}$ | `LACEX_Km_lac` | Km lac import | $0.5$ | mmol/l | ✓ |
| $\mathrm{GLC2PYR}_{\mathrm{Vmax}}$ | `GLC2PYR_Vmax` | Vmax glycolysis | $0.2$ | mmol/min/l | ✓ |
| $\mathrm{GLC2PYR}_{\mathrm{Km\_glc}}$ | `GLC2PYR_Km_glc` | Km glc glycolysis | $0.5$ | mmol/l | ✓ |
| $\mathrm{GLC2PYR}_{\mathrm{Km\_adp}}$ | `GLC2PYR_Km_adp` | Km adp glycolysis | $0.01$ | mmol/l | ✓ |
| $\mathrm{GLC2PYR}_{\mathrm{Ki\_atp}}$ | `GLC2PYR_Ki_atp` | Ki atp glycolysis | $1.5$ | mmol/l | ✓ |
| $\mathrm{GLC2PYR}_{\mathrm{n\_atp}}$ | `GLC2PYR_n_atp` | n atp glycolysis | $4$ | \- | ✓ |
| $\mathrm{GLC2PYR}_{\mathrm{atp\_min}}$ | `GLC2PYR_atp_min` | ATP of the bounded activation of the glycolysis | $0.1$ | mmol/l | ✓ |
| $\mathrm{LDH}_{\mathrm{Vmax}}$ | `LDH_Vmax` | Vmax lactate dehydrogenase | $1$ | mmol/min/l | ✓ |
| $\mathrm{LDH}_{\mathrm{Km\_pyr}}$ | `LDH_Km_pyr` | Km pyr lactate dehydrogenase | $1$ | mmol/l | ✓ |
| $\mathrm{LDH}_{\mathrm{Km\_lac}}$ | `LDH_Km_lac` | Km lac lactate dehydrogenase | $1$ | mmol/l | ✓ |
| $\mathrm{LDH}_{\mathrm{Ka\_nadh}}$ | `LDH_Ka_nadh` | Ka nadh lactate dehydrogenase | $0.1$ | mmol/l | ✓ |
| $\mathrm{LDH}_{\mathrm{Keq}}$ | `LDH_Keq` | Keq lactate dehydrogenase | $1.5$ | \- | ✓ |
| $\mathrm{ATPU}_{\mathrm{Vmax}}$ | `ATPU_Vmax` | Vmax ATP usage | $0.1$ | mmol/min/l | ✓ |
| $\mathrm{ATPU}_{\mathrm{Km\_atp}}$ | `ATPU_Km_atp` | Km atp atp usage | $0.01$ | mmol/l | ✓ |
| $\mathrm{TCA}_{\mathrm{Vmax}}$ | `TCA_Vmax` | Vmax TCA cycle | $0.01$ | mmol/min/l | ✓ |
| $\mathrm{TCA}_{\mathrm{Km\_pyr}}$ | `TCA_Km_pyr` | Km pyr TCA cycle | $0.1$ | mmol/l | ✓ |
| $\mathrm{TCA}_{\mathrm{Km\_nad}}$ | `TCA_Km_nad` | Km nad oxidative phosphorylation | $0.01$ | mmol/l | ✓ |
| $\mathrm{OXPHOS}_{\mathrm{Vmax}}$ | `OXPHOS_Vmax` | Vmax oxidative phosphorylation | $0.03$ | mmol/min/l | ✓ |
| $\mathrm{OXPHOS}_{\mathrm{Km\_nadh}}$ | `OXPHOS_Km_nadh` | Km nadh oxidative phosphorylation | $0.05$ | mmol/l | ✓ |
| $\mathrm{OXPHOS}_{\mathrm{Km\_o2}}$ | `OXPHOS_Km_o2` | Km o2 oxidative phosphorylation | $0.05$ | mmol/l | ✓ |
| $\mathrm{OXPHOS}_{\mathrm{Km\_adp}}$ | `OXPHOS_Km_adp` | Km adp oxidative phosphorylation | $0.05$ | mmol/l | ✓ |
| $\mathrm{ROSP}_{\mathrm{Vmax}}$ | `ROSP_Vmax` | Vmax factor oxidative phosphorylation | $0.005$ | mmol/min/l | ✓ |
| $\mathrm{ros}_{\mathrm{o2\_threshold}}$ | `ros_o2_threshold` | O2 threshold for ROS production \[mM\] | $0.1$ | mmol/l | ✓ |
| $\mathrm{ros}_{\mathrm{o2\_w}}$ | `ros_o2_w` | relative width of the ramp of the O2 threshold for ROS | $0.001$ | \- | ✓ |
| $f_{\mathrm{voxel\_ext}}$ | `f_voxel_ext` | Vext relative to reference voxel volume |  | \- |  |
| $f_{\mathrm{voxel\_tissue}}$ | `f_voxel_tissue` | Vli relative to reference voxel volume |  | \- |  |

## Initial values and assignment rules

The model starts with these values at $t = 0$.

$$
\begin{aligned}
\mathrm{Vext} &= 0.1 \cdot \frac{\mathrm{Vvoxel}}{1.6} \\[1ex]
\mathrm{Vli}_{\mathrm{nofat}} &= 1.5 \cdot \frac{\mathrm{Vvoxel}}{1.6} \\[1ex]
\mathrm{ins}_{\mathrm{ext}} &= 5 \times 10^{-7} \\[1ex]
\mathrm{ffa}_{\mathrm{ext}} &= 1 \\[1ex]
\mathrm{ffa} &= 1 \\[1ex]
\mathrm{vldl}_{\mathrm{ext}} &= 0 \\[1ex]
\mathrm{dg} &= 0.8 \\[1ex]
\mathrm{tg} &= 0.8 \\[1ex]
\mathrm{tg}_{1} &= 0 \\[1ex]
\mathrm{tg}_{2} &= 0 \\[1ex]
\mathrm{tg}_{3} &= 0 \\[1ex]
\mathrm{tg}_{4} &= 0 \\[1ex]
\mathrm{glc}_{\mathrm{ext}} &= 5 \\[1ex]
\mathrm{glc} &= 5 \\[1ex]
\mathrm{o2}_{\mathrm{ext}} &= 1.2 \\[1ex]
o_{2} &= 1.2 \\[1ex]
\mathrm{lac}_{\mathrm{ext}} &= 1 \\[1ex]
\mathrm{lac} &= 1 \\[1ex]
\mathrm{alt}_{\mathrm{ext}} &= 0 \\[1ex]
\mathrm{ast}_{\mathrm{ext}} &= 0 \\[1ex]
\mathrm{pyr} &= 0.8 \\[1ex]
\mathrm{atp} &= 3 \\[1ex]
\mathrm{adp} &= 1 \\[1ex]
\mathrm{nadh} &= 3.9 \\[1ex]
\mathrm{nad} &= 0.1 \\[1ex]
\mathrm{ros} &= 0 \\[1ex]
\mathrm{alt} &= 1 \\[1ex]
\mathrm{ast} &= 0.7 \\[1ex]
\mathrm{ltx} &= 0 \\[1ex]
\mathrm{tsim} &= 0 \\[1ex]
\mathrm{necrosis} &= 0
\end{aligned}
$$

The assignment rules hold at every time $t$:

$$
\begin{aligned}
f_{\mathrm{insulin}} &= \frac{\mathrm{ins}_{\mathrm{ext}}^{n_{\mathrm{ins}}}}{\mathrm{ins}_{\mathrm{ext}}^{n_{\mathrm{ins}}} + \mathrm{TGSYN}_{\mathrm{Ka\_ins}}^{n_{\mathrm{ins}}}} \\[1ex]
f_{\mathrm{dnl\_insulin}} &= \frac{\mathrm{ins}_{\mathrm{ext}}^{\mathrm{DNL}_{\mathrm{n\_ins}}}}{\mathrm{ins}_{\mathrm{ext}}^{\mathrm{DNL}_{\mathrm{n\_ins}}} + \mathrm{DNL}_{\mathrm{Ka\_ins}}^{\mathrm{DNL}_{\mathrm{n\_ins}}}} \\[1ex]
f_{\mathrm{ins\_inhibition}} &= 1 - \mathopen{}\left(1 - f_{\mathrm{ir}}\right) \cdot f_{\mathrm{insulin}} \\[1ex]
f_{\mathrm{o2}} &= \frac{o_{2}}{o_{2} + \mathrm{BOX}_{\mathrm{Km\_o2}}} \\[1ex]
f_{\mathrm{adp}} &= \frac{\mathrm{adp}}{\mathrm{adp} + \mathrm{BOX}_{\mathrm{Km\_adp}}} \\[1ex]
f_{\mathrm{temperature}} &= \frac{f_{\mathrm{scale}} \cdot \exp\mathopen{}\left(\frac{-f_{\mathrm{Ea}} \cdot R \cdot \mathrm{temperature}_{\mathrm{ref}}}{R \cdot \mathrm{temperature}}\right)}{\exp\mathopen{}\left(\frac{-f_{\mathrm{Ea}} \cdot R \cdot \mathrm{temperature}_{\mathrm{ref}}}{R \cdot \mathrm{temperature}_{\mathrm{ref}}}\right)} \\[1ex]
\mathrm{necrosis}_{\mathrm{cause\_fat}} &= \begin{cases} 0 & \text{if } \mathrm{ltx} \leq \mathrm{ltx}_{\mathrm{threshold}} \\ 1 & \text{if } \mathrm{ltx} \geq \mathrm{ltx}_{\mathrm{threshold}} \cdot \mathopen{}\left(1 + \mathrm{necrosis}_{\mathrm{w}}\right) \\ \mathopen{}\left(\frac{\mathrm{ltx} - \mathrm{ltx}_{\mathrm{threshold}}}{\mathrm{necrosis}_{\mathrm{w}} \cdot \mathrm{ltx}_{\mathrm{threshold}}}\right)^{2} \cdot \mathopen{}\left(3 - 2 \cdot \frac{\mathrm{ltx} - \mathrm{ltx}_{\mathrm{threshold}}}{\mathrm{necrosis}_{\mathrm{w}} \cdot \mathrm{ltx}_{\mathrm{threshold}}}\right) & \text{otherwise} \end{cases} \\[1ex]
\mathrm{tg1}_{\mathrm{max}} &= \mathrm{tg}_{\mathrm{max}} - \mathrm{tg}_{2} - \mathrm{tg}_{3} - \mathrm{tg}_{4} \\[1ex]
\mathrm{tg2}_{\mathrm{max}} &= \mathrm{tg}_{\mathrm{max}} - \mathrm{tg}_{1} - \mathrm{tg}_{3} - \mathrm{tg}_{4} \\[1ex]
\mathrm{tg3}_{\mathrm{max}} &= \mathrm{tg}_{\mathrm{max}} - \mathrm{tg}_{1} - \mathrm{tg}_{2} - \mathrm{tg}_{4} \\[1ex]
\mathrm{tg4}_{\mathrm{max}} &= \mathrm{tg}_{\mathrm{max}} - \mathrm{tg}_{1} - \mathrm{tg}_{2} - \mathrm{tg}_{3} \\[1ex]
\mathrm{tgd} &= \mathrm{tg}_{1} + \mathrm{tg}_{2} + \mathrm{tg}_{3} + \mathrm{tg}_{4} \\[1ex]
\mathrm{Vli}_{\mathrm{fat}} &= \mathrm{tg}_{\mathrm{vbar}} \cdot \mathopen{}\left(\mathrm{tg} + \mathrm{tgd}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \\[1ex]
\mathrm{Vli} &= \mathrm{Vli}_{\mathrm{nofat}} + \mathrm{Vli}_{\mathrm{fat}} \\[1ex]
f_{\mathrm{fat}} &= \frac{\mathrm{Vli}_{\mathrm{fat}}}{\mathrm{Vli}_{\mathrm{fat}} + \mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\mathrm{tg1}_{\mathrm{f}} &= \frac{\mathrm{tg}_{1}}{\mathrm{tg}_{\mathrm{max}}} \\[1ex]
\mathrm{tg2}_{\mathrm{f}} &= \frac{\mathrm{tg}_{2}}{\mathrm{tg}_{\mathrm{max}}} \\[1ex]
\mathrm{tg3}_{\mathrm{f}} &= \frac{\mathrm{tg}_{3}}{\mathrm{tg}_{\mathrm{max}}} \\[1ex]
\mathrm{tg4}_{\mathrm{f}} &= \frac{\mathrm{tg}_{4}}{\mathrm{tg}_{\mathrm{max}}} \\[1ex]
\mathrm{tgd}_{\mathrm{f}} &= \frac{\mathrm{tgd}}{\mathrm{tg}_{\mathrm{max}}} \\[1ex]
n_{1} &= \frac{3 \cdot \mathrm{tg}_{\mathrm{vbar}} \cdot \mathrm{tg}_{1} \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{cf}_{\mathrm{um3\_per\_l}}}{4 \cdot \pi \cdot r_{1}^{3}} \\[1ex]
n_{2} &= \frac{3 \cdot \mathrm{tg}_{\mathrm{vbar}} \cdot \mathrm{tg}_{2} \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{cf}_{\mathrm{um3\_per\_l}}}{4 \cdot \pi \cdot r_{2}^{3}} \\[1ex]
n_{3} &= \frac{3 \cdot \mathrm{tg}_{\mathrm{vbar}} \cdot \mathrm{tg}_{3} \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{cf}_{\mathrm{um3\_per\_l}}}{4 \cdot \pi \cdot r_{3}^{3}} \\[1ex]
n_{4} &= \frac{3 \cdot \mathrm{tg}_{\mathrm{vbar}} \cdot \mathrm{tg}_{4} \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{cf}_{\mathrm{um3\_per\_l}}}{4 \cdot \pi \cdot r_{4}^{3}} \\[1ex]
\mathrm{necrosis}_{\mathrm{cause\_iri}} &= \begin{cases} 0 & \text{if } \mathrm{atp} \geq \mathrm{necrosis}_{\mathrm{atp\_threshold}} \\ 1 & \text{if } \mathrm{atp} \leq \mathrm{necrosis}_{\mathrm{atp\_threshold}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}_{\mathrm{w}}\right) \\ \mathopen{}\left(\frac{\mathrm{necrosis}_{\mathrm{atp\_threshold}} - \mathrm{atp}}{\mathrm{necrosis}_{\mathrm{w}} \cdot \mathrm{necrosis}_{\mathrm{atp\_threshold}}}\right)^{2} \cdot \mathopen{}\left(3 - 2 \cdot \frac{\mathrm{necrosis}_{\mathrm{atp\_threshold}} - \mathrm{atp}}{\mathrm{necrosis}_{\mathrm{w}} \cdot \mathrm{necrosis}_{\mathrm{atp\_threshold}}}\right) & \text{otherwise} \end{cases} \\[1ex]
\mathrm{necrosis}_{\mathrm{trigger}} &= 1 - \mathopen{}\left(1 - \mathrm{necrosis}_{\mathrm{cause\_fat}}\right) \cdot \mathopen{}\left(1 - \mathrm{necrosis}_{\mathrm{cause\_iri}}\right) \\[1ex]
f_{\mathrm{voxel\_ext}} &= \frac{\mathrm{Vext}}{\mathrm{Vvoxel}} \\[1ex]
f_{\mathrm{voxel\_tissue}} &= \frac{\mathrm{Vli}}{\mathrm{Vvoxel}}
\end{aligned}
$$

## Reactions

| Rate | Id | Name | Equation | Modifiers |
| --- | --- | --- | --- | --- |
| $v_{\mathrm{INSCL}}$ | `INSCL` | INSCL | $\mathrm{ins}_{\mathrm{ext}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{FFAIM}}$ | `FFAIM` | FFA import (FFAIM) | $\mathrm{ffa}_{\mathrm{ext}} \rightleftharpoons \mathrm{ffa}$ |  |
| $v_{\mathrm{DNL}}$ | `DNL` | De novo liponeogenesis (DNL) | $8 \, \mathrm{acoa} \longrightarrow \mathrm{ffa}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{BOX}}$ | `BOX` | Beta oxidation FFA (BOX) | $\mathrm{ffa} \longrightarrow 8 \, \mathrm{acoa}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{DGSYN}}$ | `DGSYN` | DG synthesis (DGSYN) | $2 \, \mathrm{ffa} \longrightarrow \mathrm{dg}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{TGSYN}}$ | `TGSYN` | TG synthesis (TGSYN) | $\mathrm{dg} + \mathrm{ffa} \longrightarrow \mathrm{tg}$ | $\mathrm{ins}_{\mathrm{ext}}, \mathrm{protein}_{\mathrm{dgat2}}$ |
| $v_{\mathrm{VLDLS}}$ | `VLDLS` | VLDL secretion (VLDLS) | $\mathrm{tg} \longrightarrow \mathrm{vldl}_{\mathrm{ext}}$ |  |
| $v_{\mathrm{VLDLCL}}$ | `VLDLCL` | VLDL clearance (VLDLCL) | $\mathrm{vldl}_{\mathrm{ext}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{TGDEG}}$ | `TGDEG` | TG degradation (TGDEG) | $\mathrm{tg} \longrightarrow 3 \, \mathrm{ffa}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{TGDSYN\_v1}}$ | `TGDSYN_v1` | TG v1 | $\mathrm{tg} \longrightarrow \mathrm{tg}_{1}$ | $\mathrm{ins}_{\mathrm{ext}}, \mathrm{protein}_{\mathrm{ldsyn}}$ |
| $v_{\mathrm{TGDDEG1}}$ | `TGDDEG1` | TG degradation 1 (TGDEG1) | $\mathrm{tg}_{1} \longrightarrow \mathrm{tg}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{TGDSYN\_v12}}$ | `TGDSYN_v12` | TG v12 | $\mathrm{tg}_{1} \longrightarrow \mathrm{tg}_{2}$ | $\mathrm{ins}_{\mathrm{ext}}, \mathrm{protein}_{\mathrm{ldsyn}}$ |
| $v_{\mathrm{TGDDEG21}}$ | `TGDDEG21` | TG v21 | $\mathrm{tg}_{2} \longrightarrow \mathrm{tg}_{1}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{TGLIP1}}$ | `TGLIP1` | Lipolysis of droplet class 1 (TGLIP1) | $\mathrm{tg}_{1} \longrightarrow 3 \, \mathrm{ffa}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{TGDSYN\_v23}}$ | `TGDSYN_v23` | TG v23 | $\mathrm{tg}_{2} \longrightarrow \mathrm{tg}_{3}$ | $\mathrm{ins}_{\mathrm{ext}}, \mathrm{protein}_{\mathrm{ldsyn}}$ |
| $v_{\mathrm{TGDDEG32}}$ | `TGDDEG32` | TG v32 | $\mathrm{tg}_{3} \longrightarrow \mathrm{tg}_{2}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{TGLIP2}}$ | `TGLIP2` | Lipolysis of droplet class 2 (TGLIP2) | $\mathrm{tg}_{2} \longrightarrow 3 \, \mathrm{ffa}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{TGDSYN\_v34}}$ | `TGDSYN_v34` | TG v34 | $\mathrm{tg}_{3} \longrightarrow \mathrm{tg}_{4}$ | $\mathrm{ins}_{\mathrm{ext}}, \mathrm{protein}_{\mathrm{ldsyn}}$ |
| $v_{\mathrm{TGDDEG43}}$ | `TGDDEG43` | TG v43 | $\mathrm{tg}_{4} \longrightarrow \mathrm{tg}_{3}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{TGLIP3}}$ | `TGLIP3` | Lipolysis of droplet class 3 (TGLIP3) | $\mathrm{tg}_{3} \longrightarrow 3 \, \mathrm{ffa}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{LIPOPH3}}$ | `LIPOPH3` | Lipophagy of droplet class 3 (LIPOPH3) | $\mathrm{tg}_{3} \longrightarrow 3 \, \mathrm{ffa}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{TGLIP4}}$ | `TGLIP4` | Lipolysis of droplet class 4 (TGLIP4) | $\mathrm{tg}_{4} \longrightarrow 3 \, \mathrm{ffa}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{LIPOPH4}}$ | `LIPOPH4` | Lipophagy of droplet class 4 (LIPOPH4) | $\mathrm{tg}_{4} \longrightarrow 3 \, \mathrm{ffa}$ | $\mathrm{ins}_{\mathrm{ext}}$ |
| $v_{\mathrm{GLCIM}}$ | `GLCIM` | glucose import (GLCIM) | $\mathrm{glc}_{\mathrm{ext}} \rightleftharpoons \mathrm{glc}$ |  |
| $v_{\mathrm{O2IM}}$ | `O2IM` | oxygen import (O2IM) | $\mathrm{o2}_{\mathrm{ext}} \rightleftharpoons o_{2}$ |  |
| $v_{\mathrm{LACEX}}$ | `LACEX` | lactate export (LACEX) | $\mathrm{lac} \rightleftharpoons \mathrm{lac}_{\mathrm{ext}}$ |  |
| $v_{\mathrm{GLC2PYR}}$ | `GLC2PYR` | glycolysis | $\mathrm{glc} + 2 \, \mathrm{adp} \longrightarrow \mathrm{pyr} + 2 \, \mathrm{atp}$ | $\mathrm{atp}$ |
| $v_{\mathrm{LDH}}$ | `LDH` | lactate dehydrogenase (LDH) | $\mathrm{pyr} \longrightarrow \mathrm{lac}$ | $\mathrm{nadh}$ |
| $v_{\mathrm{ATPU}}$ | `ATPU` | ATP usage (ATPU) | $\mathrm{atp} \longrightarrow \mathrm{adp}$ |  |
| $v_{\mathrm{TCA}}$ | `TCA` | tca cycle (TCA) | $\mathrm{pyr} + 6 \, \mathrm{nad} \longrightarrow 6 \, \mathrm{nadh}$ |  |
| $v_{\mathrm{OXPHOS}}$ | `OXPHOS` | oxidative phosphorylation (OXPHOS) | $\mathrm{nadh} + 0.5 \, o_{2} + 3 \, \mathrm{adp} \longrightarrow \mathrm{nad} + 3 \, \mathrm{atp}$ |  |
| $v_{\mathrm{ROSP}}$ | `ROSP` | reactive oxygen production (ROSP) | $\varnothing \longrightarrow \mathrm{ros}$ | $\mathrm{nadh}, o_{2}$ |
| $v_{\mathrm{ROSD}}$ | `ROSD` | reactive oxygen detoxification (ROSD) | $\mathrm{ros} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{ALTR}}$ | `ALTR` | ALT release (ALTR) | $\mathrm{alt} \longrightarrow \mathrm{alt}_{\mathrm{ext}}$ |  |
| $v_{\mathrm{ASTR}}$ | `ASTR` | AST release (ASTR) | $\mathrm{ast} \longrightarrow \mathrm{ast}_{\mathrm{ext}}$ |  |
| $v_{\mathrm{BOXATP}}$ | `BOXATP` | ATP of the beta-oxidation (BOXATP) | $23 \, o_{2} + 106 \, \mathrm{adp} \longrightarrow 106 \, \mathrm{atp}$ | $\mathrm{ffa}, \mathrm{ins}_{\mathrm{ext}}$ |

The rates of the reactions are:

$$
\begin{aligned}
v_{\mathrm{INSCL}} &= f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{INSCL}_{\mathrm{k}} \cdot \mathrm{ins}_{\mathrm{ext}} \\[1ex]
v_{\mathrm{FFAIM}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{FFAIM}_{\mathrm{Vmax}}}{\mathrm{FFAIM}_{\mathrm{Km\_ffa}}} \cdot \mathopen{}\left(\mathrm{ffa}_{\mathrm{ext}} - \mathrm{ffa}\right)}{1 + \frac{\mathrm{ffa}_{\mathrm{ext}}}{\mathrm{FFAIM}_{\mathrm{Km\_ffa}}} + \frac{\mathrm{ffa}}{\mathrm{FFAIM}_{\mathrm{Km\_ffa}}}} \\[1ex]
v_{\mathrm{DNL}} &= f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot f_{\mathrm{dnl\_insulin}} \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{DNL}_{\mathrm{Vmax}} \\[1ex]
v_{\mathrm{BOX}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{BOX}_{\mathrm{Vmax}} \cdot \mathrm{ffa}}{\mathrm{ffa} + \mathrm{BOX}_{\mathrm{Km}}} \cdot \mathopen{}\left(1 - \mathrm{BOX}_{\mathrm{ki}} \cdot \mathopen{}\left(1 - f_{\mathrm{ins\_inhibition}}\right)\right) \cdot f_{\mathrm{o2}} \cdot f_{\mathrm{adp}} \\[1ex]
v_{\mathrm{DGSYN}} &= f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{DGSYN}_{\mathrm{Vmax}} \cdot \mathrm{ffa} \cdot f_{\mathrm{insulin}} \\[1ex]
v_{\mathrm{TGSYN}} &= f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{protein}_{\mathrm{dgat2}} \cdot \mathrm{TGSYN}_{\mathrm{Vmax}} \cdot \mathrm{ffa} \cdot \mathrm{dg} \cdot \mathopen{}\left(1 - \frac{\mathrm{tg}}{\mathrm{TGSYN}_{\mathrm{tg\_max}}}\right) \\[1ex]
v_{\mathrm{VLDLS}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{VLDLS}_{\mathrm{Vmax}} \cdot f_{\mathrm{tg\_store}} \cdot \mathrm{tg}}{f_{\mathrm{tg\_store}} \cdot \mathrm{tg} + \mathrm{VLDLS}_{\mathrm{Km}}} \cdot \mathopen{}\left(1 - \mathrm{VLDLS}_{\mathrm{ki}} \cdot \mathopen{}\left(1 - f_{\mathrm{ins\_inhibition}}\right)\right) \\[1ex]
v_{\mathrm{VLDLCL}} &= f_{\mathrm{temperature}} \cdot \mathrm{Vext} \cdot \mathrm{VLDLCL}_{\mathrm{k}} \cdot \mathrm{vldl}_{\mathrm{ext}} \\[1ex]
v_{\mathrm{TGDEG}} &= f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{TGDEG}_{\mathrm{Vmax}} \cdot f_{\mathrm{ins\_inhibition}} \cdot f_{\mathrm{tg\_store}} \cdot \mathrm{tg} \\[1ex]
v_{\mathrm{TGDSYN\_v1}} &= f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot f_{\mathrm{insulin}} \cdot \mathrm{protein}_{\mathrm{ldsyn}} \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot f_{1} \cdot \mathrm{TGDSYN}_{\mathrm{Vmax}} \cdot \mathrm{tg} \cdot \mathopen{}\left(1 - \frac{\mathrm{tg}_{1}}{\mathrm{tg1}_{\mathrm{max}}}\right) \\[1ex]
v_{\mathrm{TGDDEG1}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{TGDDEG}_{\mathrm{Vmax}} \cdot f_{\mathrm{ins\_inhibition}} \cdot \mathrm{tg}_{1}}{\mathrm{tg}_{1} + \mathrm{TGDDEG}_{\mathrm{Km}}} \\[1ex]
v_{\mathrm{TGDSYN\_v12}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot f_{\mathrm{insulin}} \cdot \mathrm{protein}_{\mathrm{ldsyn}} \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot f_{12} \cdot \mathrm{TGDSYN}_{\mathrm{Vmax}} \cdot \mathrm{tg}_{1} \cdot r_{1}}{r_{1}} \\[1ex]
v_{\mathrm{TGDDEG21}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{TGDDEG}_{\mathrm{Vmax}} \cdot f_{\mathrm{ins\_inhibition}} \cdot \mathrm{tg}_{2}}{\mathrm{tg}_{2} + \mathrm{TGDDEG}_{\mathrm{Km}}} \cdot r_{1}}{r_{2}} \\[1ex]
v_{\mathrm{TGLIP1}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{TGLIP}_{\mathrm{Vmax}} \cdot f_{\mathrm{ins\_inhibition}} \cdot \mathrm{tg}_{1} \cdot r_{1}}{r_{1}} \\[1ex]
v_{\mathrm{TGDSYN\_v23}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot f_{\mathrm{insulin}} \cdot \mathrm{protein}_{\mathrm{ldsyn}} \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot f_{23} \cdot \mathrm{TGDSYN}_{\mathrm{Vmax}} \cdot \mathrm{tg}_{2} \cdot r_{1}}{r_{2}} \\[1ex]
v_{\mathrm{TGDDEG32}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{TGDDEG}_{\mathrm{Vmax}} \cdot f_{\mathrm{ins\_inhibition}} \cdot \mathrm{tg}_{3}}{\mathrm{tg}_{3} + \mathrm{TGDDEG}_{\mathrm{Km}}} \cdot r_{1}}{r_{3}} \\[1ex]
v_{\mathrm{TGLIP2}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{TGLIP}_{\mathrm{Vmax}} \cdot f_{\mathrm{ins\_inhibition}} \cdot \mathrm{tg}_{2} \cdot r_{1}}{r_{2}} \\[1ex]
v_{\mathrm{TGDSYN\_v34}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot f_{\mathrm{insulin}} \cdot \mathrm{protein}_{\mathrm{ldsyn}} \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot f_{34} \cdot \mathrm{TGDSYN}_{\mathrm{Vmax}} \cdot \mathrm{tg}_{3} \cdot r_{1}}{r_{3}} \\[1ex]
v_{\mathrm{TGDDEG43}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{TGDDEG}_{\mathrm{Vmax}} \cdot f_{\mathrm{ins\_inhibition}} \cdot \mathrm{tg}_{4}}{\mathrm{tg}_{4} + \mathrm{TGDDEG}_{\mathrm{Km}}} \cdot r_{1}}{r_{4}} \\[1ex]
v_{\mathrm{TGLIP3}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{TGLIP}_{\mathrm{Vmax}} \cdot f_{\mathrm{ins\_inhibition}} \cdot \mathrm{tg}_{3} \cdot r_{1}}{r_{3}} \\[1ex]
v_{\mathrm{LIPOPH3}} &= f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{LIPOPH}_{\mathrm{k}} \cdot f_{\mathrm{ins\_inhibition}} \cdot \mathrm{tg}_{3} \\[1ex]
v_{\mathrm{TGLIP4}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{TGLIP}_{\mathrm{Vmax}} \cdot f_{\mathrm{ins\_inhibition}} \cdot \mathrm{tg}_{4} \cdot r_{1}}{r_{4}} \\[1ex]
v_{\mathrm{LIPOPH4}} &= f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{LIPOPH}_{\mathrm{k}} \cdot f_{\mathrm{ins\_inhibition}} \cdot \mathrm{tg}_{4} \\[1ex]
v_{\mathrm{GLCIM}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{GLCIM}_{\mathrm{Vmax}}}{\mathrm{GLCIM}_{\mathrm{Km\_glc}}} \cdot \mathopen{}\left(\mathrm{glc}_{\mathrm{ext}} - \mathrm{glc}\right)}{1 + \frac{\mathrm{glc}_{\mathrm{ext}}}{\mathrm{GLCIM}_{\mathrm{Km\_glc}}} + \frac{\mathrm{glc}}{\mathrm{GLCIM}_{\mathrm{Km\_glc}}}} \\[1ex]
v_{\mathrm{O2IM}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{O2IM}_{\mathrm{Vmax}}}{\mathrm{O2IM}_{\mathrm{Km\_o2}}} \cdot \mathopen{}\left(\mathrm{o2}_{\mathrm{ext}} - o_{2}\right)}{1 + \frac{\mathrm{o2}_{\mathrm{ext}}}{\mathrm{O2IM}_{\mathrm{Km\_o2}}} + \frac{o_{2}}{\mathrm{O2IM}_{\mathrm{Km\_o2}}}} \\[1ex]
v_{\mathrm{LACEX}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{LACEX}_{\mathrm{Vmax}}}{\mathrm{LACEX}_{\mathrm{Km\_lac}}} \cdot \mathopen{}\left(\mathrm{lac} - \mathrm{lac}_{\mathrm{ext}}\right)}{1 + \frac{\mathrm{lac}_{\mathrm{ext}}}{\mathrm{LACEX}_{\mathrm{Km\_lac}}} + \frac{\mathrm{lac}}{\mathrm{LACEX}_{\mathrm{Km\_lac}}}} \\[1ex]
v_{\mathrm{GLC2PYR}} &= \frac{\frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{GLC2PYR}_{\mathrm{Ki\_atp}}^{\mathrm{GLC2PYR}_{\mathrm{n\_atp}}}}{\mathrm{atp}^{\mathrm{GLC2PYR}_{\mathrm{n\_atp}}} + \mathrm{GLC2PYR}_{\mathrm{atp\_min}}^{\mathrm{GLC2PYR}_{\mathrm{n\_atp}}}} \cdot \mathrm{GLC2PYR}_{\mathrm{Vmax}} \cdot \mathrm{glc}}{\mathrm{glc} + \mathrm{GLC2PYR}_{\mathrm{Km\_glc}}} \cdot \mathrm{adp}}{\mathrm{adp} + \mathrm{GLC2PYR}_{\mathrm{Km\_adp}}} \\[1ex]
v_{\mathrm{LDH}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{LDH}_{\mathrm{Vmax}}}{\mathrm{LDH}_{\mathrm{Km\_pyr}}} \cdot \mathopen{}\left(1 + \frac{\mathrm{nadh}}{\mathrm{LDH}_{\mathrm{Ka\_nadh}}}\right) \cdot \mathopen{}\left(\mathrm{pyr} - \frac{\mathrm{lac}}{\mathrm{LDH}_{\mathrm{Keq}}}\right)}{1 + \frac{\mathrm{pyr}}{\mathrm{LDH}_{\mathrm{Km\_pyr}}} + \frac{\mathrm{lac}}{\mathrm{LDH}_{\mathrm{Km\_lac}}}} \\[1ex]
v_{\mathrm{ATPU}} &= \frac{f_{\mathrm{temperature}} \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{ATPU}_{\mathrm{Vmax}} \cdot \mathrm{atp}}{\mathrm{ATPU}_{\mathrm{Km\_atp}} + \mathrm{atp}} \\[1ex]
v_{\mathrm{TCA}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{TCA}_{\mathrm{Vmax}} \cdot \mathrm{pyr}}{\mathrm{pyr} + \mathrm{TCA}_{\mathrm{Km\_pyr}}} \cdot \mathrm{nad}}{\mathrm{nad} + \mathrm{TCA}_{\mathrm{Km\_nad}}} \\[1ex]
v_{\mathrm{OXPHOS}} &= \frac{\frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{OXPHOS}_{\mathrm{Vmax}} \cdot \mathrm{nadh}}{\mathrm{nadh} + \mathrm{OXPHOS}_{\mathrm{Km\_nadh}}} \cdot o_{2}}{o_{2} + \mathrm{OXPHOS}_{\mathrm{Km\_o2}}} \cdot \mathrm{adp}}{\mathrm{adp} + \mathrm{OXPHOS}_{\mathrm{Km\_adp}}} \\[1ex]
v_{\mathrm{ROSP}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{ROSP}_{\mathrm{Vmax}} \cdot \mathrm{nadh}}{\mathrm{nadh} + \mathrm{OXPHOS}_{\mathrm{Km\_nadh}}} \cdot \mathopen{}\left(\begin{cases} 0 & \text{if } o_{2} \geq \mathrm{ros}_{\mathrm{o2\_threshold}} \\ 1 & \text{if } o_{2} \leq \mathrm{ros}_{\mathrm{o2\_threshold}} \cdot \mathopen{}\left(1 - \mathrm{ros}_{\mathrm{o2\_w}}\right) \\ \mathopen{}\left(\frac{\mathrm{ros}_{\mathrm{o2\_threshold}} - o_{2}}{\mathrm{ros}_{\mathrm{o2\_w}} \cdot \mathrm{ros}_{\mathrm{o2\_threshold}}}\right)^{2} \cdot \mathopen{}\left(3 - 2 \cdot \frac{\mathrm{ros}_{\mathrm{o2\_threshold}} - o_{2}}{\mathrm{ros}_{\mathrm{o2\_w}} \cdot \mathrm{ros}_{\mathrm{o2\_threshold}}}\right) & \text{otherwise} \end{cases}\right) \\[1ex]
v_{\mathrm{ROSD}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{ROSP}_{\mathrm{Vmax}} \cdot \mathrm{ros}}{\mathrm{ros}_{\mathrm{o2\_threshold}}} \\[1ex]
v_{\mathrm{ALTR}} &= f_{\mathrm{temperature}} \cdot \mathrm{necrosis} \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{PROTEINR}_{\mathrm{k}} \cdot \mathrm{alt} \\[1ex]
v_{\mathrm{ASTR}} &= f_{\mathrm{temperature}} \cdot \mathrm{necrosis} \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{PROTEINR}_{\mathrm{k}} \cdot \mathrm{ast} \\[1ex]
v_{\mathrm{BOXATP}} &= \mathrm{BOXATP}_{\mathrm{f}} \cdot v_{\mathrm{BOX}}
\end{aligned}
$$

## ODE system

The states change in time with the rates of the reactions and the rate rules:

$$
\begin{aligned}
\frac{\mathrm{d} \,\mathrm{ins}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{INSCL}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ffa}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{FFAIM}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ffa}}{\mathrm{d} t} &= \frac{1}{\mathrm{Vli}_{\mathrm{nofat}}} \Bigl( v_{\mathrm{FFAIM}} + v_{\mathrm{DNL}} - v_{\mathrm{BOX}} - 2 \cdot v_{\mathrm{DGSYN}} \\
&\quad {} - v_{\mathrm{TGSYN}} + 3 \cdot v_{\mathrm{TGDEG}} + 3 \cdot v_{\mathrm{TGLIP1}} + 3 \cdot v_{\mathrm{TGLIP2}} \\
&\quad {} + 3 \cdot v_{\mathrm{TGLIP3}} + 3 \cdot v_{\mathrm{LIPOPH3}} + 3 \cdot v_{\mathrm{TGLIP4}} + 3 \cdot v_{\mathrm{LIPOPH4}} \Bigr) \\[1ex]
\frac{\mathrm{d} \,\mathrm{vldl}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{v_{\mathrm{VLDLS}} - v_{\mathrm{VLDLCL}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{dg}}{\mathrm{d} t} &= \frac{v_{\mathrm{DGSYN}} - v_{\mathrm{TGSYN}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{tg}}{\mathrm{d} t} &= \frac{1}{\mathrm{Vli}_{\mathrm{nofat}}} \Bigl( v_{\mathrm{TGSYN}} - v_{\mathrm{VLDLS}} - v_{\mathrm{TGDEG}} - v_{\mathrm{TGDSYN\_v1}} \\
&\quad {} + v_{\mathrm{TGDDEG1}} \Bigr) \\[1ex]
\frac{\mathrm{d} \,\mathrm{tg}_{1}}{\mathrm{d} t} &= \frac{1}{\mathrm{Vli}_{\mathrm{nofat}}} \Bigl( v_{\mathrm{TGDSYN\_v1}} - v_{\mathrm{TGDDEG1}} - v_{\mathrm{TGDSYN\_v12}} + v_{\mathrm{TGDDEG21}} \\
&\quad {} - v_{\mathrm{TGLIP1}} \Bigr) \\[1ex]
\frac{\mathrm{d} \,\mathrm{tg}_{2}}{\mathrm{d} t} &= \frac{1}{\mathrm{Vli}_{\mathrm{nofat}}} \Bigl( v_{\mathrm{TGDSYN\_v12}} - v_{\mathrm{TGDDEG21}} - v_{\mathrm{TGDSYN\_v23}} + v_{\mathrm{TGDDEG32}} \\
&\quad {} - v_{\mathrm{TGLIP2}} \Bigr) \\[1ex]
\frac{\mathrm{d} \,\mathrm{tg}_{3}}{\mathrm{d} t} &= \frac{1}{\mathrm{Vli}_{\mathrm{nofat}}} \Bigl( v_{\mathrm{TGDSYN\_v23}} - v_{\mathrm{TGDDEG32}} - v_{\mathrm{TGDSYN\_v34}} + v_{\mathrm{TGDDEG43}} \\
&\quad {} - v_{\mathrm{TGLIP3}} - v_{\mathrm{LIPOPH3}} \Bigr) \\[1ex]
\frac{\mathrm{d} \,\mathrm{tg}_{4}}{\mathrm{d} t} &= \frac{v_{\mathrm{TGDSYN\_v34}} - v_{\mathrm{TGDDEG43}} - v_{\mathrm{TGLIP4}} - v_{\mathrm{LIPOPH4}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{glc}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{GLCIM}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{glc}}{\mathrm{d} t} &= \frac{v_{\mathrm{GLCIM}} - v_{\mathrm{GLC2PYR}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{o2}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{O2IM}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} o_{2}}{\mathrm{d} t} &= \frac{v_{\mathrm{O2IM}} - 0.5 \cdot v_{\mathrm{OXPHOS}} - 23 \cdot v_{\mathrm{BOXATP}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{lac}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{v_{\mathrm{LACEX}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{lac}}{\mathrm{d} t} &= \frac{-v_{\mathrm{LACEX}} + v_{\mathrm{LDH}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{alt}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{v_{\mathrm{ALTR}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ast}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{v_{\mathrm{ASTR}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{pyr}}{\mathrm{d} t} &= \frac{v_{\mathrm{GLC2PYR}} - v_{\mathrm{LDH}} - v_{\mathrm{TCA}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{atp}}{\mathrm{d} t} &= \frac{2 \cdot v_{\mathrm{GLC2PYR}} - v_{\mathrm{ATPU}} + 3 \cdot v_{\mathrm{OXPHOS}} + 106 \cdot v_{\mathrm{BOXATP}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{adp}}{\mathrm{d} t} &= \frac{-2 \cdot v_{\mathrm{GLC2PYR}} + v_{\mathrm{ATPU}} - 3 \cdot v_{\mathrm{OXPHOS}} - 106 \cdot v_{\mathrm{BOXATP}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{nadh}}{\mathrm{d} t} &= \frac{6 \cdot v_{\mathrm{TCA}} - v_{\mathrm{OXPHOS}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{nad}}{\mathrm{d} t} &= \frac{-6 \cdot v_{\mathrm{TCA}} + v_{\mathrm{OXPHOS}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ros}}{\mathrm{d} t} &= \frac{v_{\mathrm{ROSP}} - v_{\mathrm{ROSD}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{alt}}{\mathrm{d} t} &= \frac{-v_{\mathrm{ALTR}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ast}}{\mathrm{d} t} &= \frac{-v_{\mathrm{ASTR}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ltx}}{\mathrm{d} t} &= f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathopen{}\left(\frac{\mathrm{LTX}_{\mathrm{k}} \cdot \mathrm{dg}}{\mathrm{dg} + \mathrm{LTX}_{\mathrm{Km}}} + \frac{\mathrm{LTX}_{\mathrm{k}} \cdot \mathrm{ffa}}{\mathrm{ffa} + \mathrm{LTX}_{\mathrm{Km}}} - \mathrm{LTX}_{\mathrm{kr}} \cdot \mathrm{ltx}\right) \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{tsim}}{\mathrm{d} t} &= 1 \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{necrosis}}{\mathrm{d} t} &= \mathrm{necrosis}_{\mathrm{k}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{necrosis}_{\mathrm{trigger}} \qquad \text{(rate rule)}
\end{aligned}
$$
