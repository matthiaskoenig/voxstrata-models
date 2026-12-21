# Model for hepatic S -&gt; P + T metabolism in the liver

Model `droplets_spt_liver`, SBML Level 3 Version 2, read from droplets\_spt\_liver.xml, written by sbmlsim-core 0.92.1.

Model for hepatic metabolism of substrate (S) to product (P) and toxic byproduct (T) encoded in SBML format.

The model consists of of a single liver compartment with single metabolic conversion reaction which converts the substrate S to the product P and a toxic byproduct T S -&gt; P + T. The product P can be exported from the liver with the toxic side product T being confined to the liver.

If the hepatic concentration of the toxic substance T reaches a critical threshold necrosis is initiated. The necrosis is smooth and irreversible and stops the rates of the cell.

version: 0.10.1

Changelog

version 0.10.1

the models are licensed under MIT and their documentation under CC BY 4.0 (before CC BY-SA 4.0)

version 0.10.0

pattern 7 is the protein set from outside, protein = protein\_ext, so that a simulator can feed in the protein per cell (e.g. the CYP2E1 amount measured on a slide)

the cell variant spt\_liver\_cell has the elements of the liver model without the comp and distrib packages: no ports, and the constant protein\_random = 0.5 instead of the random initial assignment

version 0.9.0

pattern 6 is the measured CYP2E1 zonation profile of the mouse liver, the mean profile of three control mice, and no longer the piecewise linear interpolation of twelve digitized bins. How the pattern was formed:

measured: the brown of the CYP2E1 immunostaining of three whole sections, read every 1.8 µm against the clear glass and set against its 500 µm surroundings (palest tenth 0, darkest tenth 1); the lobules are the watershed of the blurred brown (604 lobules), the position is p = dp/(dp + dc) of Albadry et al. 2024 with the distances to the nearest portal and central point; one curve per mouse from 0 at its portal end to 1 at its top, the three averaged (data/mouse\_cyp2e1\_profile.csv, the forty positions of the pattern scan)

fitted: the Hill rise of pattern 2 minus its periportal value, so the protein is 0 at the periportal pole, with the measured K = 0.5847 and n = 1.954 (half of the rise at position 0.55, pattern 2 is almost a step at 0.75); the fitted equation is off the measured mean by 0.013 (root mean square) and at most 0.024 on the 0 to 1 scale of the measurement, 0.015 and 0.029 as the pattern is normalized

normalized: the profile is divided by its perivenous value 1/(1 + K^n) = 0.7405, so that the pattern runs from 0 at the periportal to 1 at the perivenous pole, as the other patterns of a profile do

version 0.8.0

the zonation patterns are normalized to a maximum of 1 instead of the protein content of the lobulus geometry: the random pattern draws in \[0, 1\], the linear and sharp patterns are unscaled, the CYP2E1 pattern is divided by the largest of its medians, the constant pattern is 0.5

version 0.7.0

experimental CYP2E1 zonation pattern of the mouse liver (pattern 6)

the scaling factors of the patterns are computed on the geometry of the lobulus, the factors of the patterns 1-4 change by 1.1% to 4.5%

version 0.6.0

inflows and outflows for model coupling added

necrosis is smooth and irreversible, the dead fraction of the cells in \[0, 1\]

version 0.5.4

typo fix: TDETOX\_Km\_napqi -&gt; TDETOX\_Km\_T

version 0.5.3

fixed switching thresholds for C++ export

additional annotations and documentation

removed source reactions

version 0.5

updated gamma thresholds

version 0.1

initial model version based on minimal apap model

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
| $S_{\mathrm{ext}}$ | `S_ext` | substrate S (plasma) | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $P_{\mathrm{ext}}$ | `P_ext` | product P (plasma) | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $S$ | `S` | substrate S | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0$ | mmol/l | concentration |
| $P$ | `P` | product P | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0$ | mmol/l | concentration |
| $T$ | `T` | toxic product T | $\mathrm{Vli}_{\mathrm{nofat}}$ | $0$ | mmol/l | concentration |
| $\mathrm{protein}$ | `protein` | protein (enzyme) | $\mathrm{Vli}_{\mathrm{nofat}}$ |  | \- | amount |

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
| $f_{\mathrm{o2}}$ | `f_o2` | oxygen factor of the beta-oxidation | $1$ | \- | ✓ |
| $f_{\mathrm{adp}}$ | `f_adp` | ADP factor of the beta-oxidation | $1$ | \- | ✓ |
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
| $f_{\mathrm{metabolism}}$ | `f_metabolism` | flag to change rate of metabolism | $1$ | \- | ✓ |
| $\mathrm{position}$ | `position` | position within the lobulus in \[0, 1\] (pp, pv) | $0.5$ | \- | ✓ |
| $\mathrm{pattern}$ | `pattern` | flag for zonation pattern | $0$ | \- | ✓ |
| $\mathrm{protein}_{\mathrm{random}}$ | `protein_random` | random value set via initial assignment | $0.5$ | \- | ✓ |
| $\mathrm{protein}_{\mathrm{ext}}$ | `protein_ext` | protein set from outside, in \[0, 1\] | $0.5$ | \- | ✓ |
| $\mathrm{cf}_{\mathrm{protein}}$ | `cf_protein` | conversion factor for dimensionless species | $1$ | 1/mmol | ✓ |
| $T_{\mathrm{threshold}}$ | `T_threshold` | T threshold for necrosis \[mM\] | $5$ | mmol/l | ✓ |
| $f_{\mathrm{tpm}}$ | `f_tpm` | global flag for porous media modifications | $0$ | \- | ✓ |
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
| $\mathrm{necrosis}_{\mathrm{cause\_spt}}$ | `necrosis_cause_spt` | condition for necrosis |  | \- |  |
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
| $\mathrm{SIM}_{\mathrm{Vmax}}$ | `SIM_Vmax` | Vmax for S import |  | mmol/min/l |  |
| $\mathrm{SIM}_{\mathrm{Km\_S}}$ | `SIM_Km_S` | Km for S import | $0.5$ | mmol/l | ✓ |
| $\mathrm{PEX}_{\mathrm{Vmax}}$ | `PEX_Vmax` | Vmax for P export |  | mmol/min/l |  |
| $\mathrm{PEX}_{\mathrm{Km\_P}}$ | `PEX_Km_P` | Km for P export | $0.5$ | mmol/l | ✓ |
| $\mathrm{S2PT}_{\mathrm{Vmax}}$ | `S2PT_Vmax` | Vmax for S to P + T conversion | $0.05$ | mmol/min/l | ✓ |
| $\mathrm{S2PT}_{\mathrm{Km\_S}}$ | `S2PT_Km_S` | Km for S to P + T conversion | $0.5$ | mmol/l | ✓ |
| $\mathrm{TDETOX}_{\mathrm{Vmax}}$ | `TDETOX_Vmax` | Vmax for T detoxification | $0.005$ | mmol/min/l | ✓ |
| $\mathrm{TDETOX}_{\mathrm{Km\_T}}$ | `TDETOX_Km_T` | Km for T detoxification | $0.5$ | mmol/l | ✓ |
| $\mathrm{BODY2LIVER}_{\mathrm{S\_flux}}$ | `BODY2LIVER_S_flux` | BODY2LIVER\_S\_flux | $0$ | mmol/min | ✓ |
| $\mathrm{LIVER2BODY}_{\mathrm{S\_flux}}$ | `LIVER2BODY_S_flux` | LIVER2BODY\_S\_flux | $0$ | mmol/min | ✓ |
| $\mathrm{BODY2LIVER}_{\mathrm{P\_flux}}$ | `BODY2LIVER_P_flux` | BODY2LIVER\_P\_flux | $0$ | mmol/min | ✓ |
| $\mathrm{LIVER2BODY}_{\mathrm{P\_flux}}$ | `LIVER2BODY_P_flux` | LIVER2BODY\_P\_flux | $0$ | mmol/min | ✓ |
| $f_{\mathrm{voxel\_ext}}$ | `f_voxel_ext` | Vext relative to reference voxel volume |  | \- |  |
| $f_{\mathrm{voxel\_tissue}}$ | `f_voxel_tissue` | Vli relative to reference voxel volume |  | \- |  |
| $\mathrm{BODY2LIVER}_{\mathrm{S\_flux\_ref}}$ | `BODY2LIVER_S_flux_ref` | BODY2LIVER\_S\_flux at reference voxel size | $0$ | mmol/min | ✓ |
| $\mathrm{LIVER2BODY}_{\mathrm{S\_flux\_ref}}$ | `LIVER2BODY_S_flux_ref` | LIVER2BODY\_S\_flux at reference voxel size | $0$ | mmol/min | ✓ |
| $\mathrm{BODY2LIVER}_{\mathrm{P\_flux\_ref}}$ | `BODY2LIVER_P_flux_ref` | BODY2LIVER\_P\_flux at reference voxel size | $0$ | mmol/min | ✓ |
| $\mathrm{LIVER2BODY}_{\mathrm{P\_flux\_ref}}$ | `LIVER2BODY_P_flux_ref` | LIVER2BODY\_P\_flux at reference voxel size | $0$ | mmol/min | ✓ |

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
S_{\mathrm{ext}} &= 0 \\[1ex]
P_{\mathrm{ext}} &= 0 \\[1ex]
S &= 0 \\[1ex]
P &= 0 \\[1ex]
T &= 0 \\[1ex]
\mathrm{ltx} &= 0 \\[1ex]
\mathrm{tsim} &= 0 \\[1ex]
\mathrm{necrosis} &= 0 \\[1ex]
\mathrm{protein}_{\mathrm{random}} &= \operatorname{uniform}\mathopen{}\left(0, 1\right) \cdot 1 \\[1ex]
\mathrm{BODY2LIVER}_{\mathrm{S\_flux}} &= \mathrm{BODY2LIVER}_{\mathrm{S\_flux\_ref}} \cdot \frac{\mathrm{Vvoxel}}{1.6} \\[1ex]
\mathrm{LIVER2BODY}_{\mathrm{S\_flux}} &= \mathrm{LIVER2BODY}_{\mathrm{S\_flux\_ref}} \cdot \frac{\mathrm{Vvoxel}}{1.6} \\[1ex]
\mathrm{BODY2LIVER}_{\mathrm{P\_flux}} &= \mathrm{BODY2LIVER}_{\mathrm{P\_flux\_ref}} \cdot \frac{\mathrm{Vvoxel}}{1.6} \\[1ex]
\mathrm{LIVER2BODY}_{\mathrm{P\_flux}} &= \mathrm{LIVER2BODY}_{\mathrm{P\_flux\_ref}} \cdot \frac{\mathrm{Vvoxel}}{1.6}
\end{aligned}
$$

The assignment rules hold at every time $t$:

$$
\begin{aligned}
f_{\mathrm{insulin}} &= \frac{\mathrm{ins}_{\mathrm{ext}}^{n_{\mathrm{ins}}}}{\mathrm{ins}_{\mathrm{ext}}^{n_{\mathrm{ins}}} + \mathrm{TGSYN}_{\mathrm{Ka\_ins}}^{n_{\mathrm{ins}}}} \\[1ex]
f_{\mathrm{dnl\_insulin}} &= \frac{\mathrm{ins}_{\mathrm{ext}}^{\mathrm{DNL}_{\mathrm{n\_ins}}}}{\mathrm{ins}_{\mathrm{ext}}^{\mathrm{DNL}_{\mathrm{n\_ins}}} + \mathrm{DNL}_{\mathrm{Ka\_ins}}^{\mathrm{DNL}_{\mathrm{n\_ins}}}} \\[1ex]
f_{\mathrm{ins\_inhibition}} &= 1 - \mathopen{}\left(1 - f_{\mathrm{ir}}\right) \cdot f_{\mathrm{insulin}} \\[1ex]
\mathrm{SIM}_{\mathrm{Vmax}} &= \mathrm{S2PT}_{\mathrm{Vmax}} \cdot 100 \\[1ex]
\mathrm{PEX}_{\mathrm{Vmax}} &= \mathrm{S2PT}_{\mathrm{Vmax}} \cdot 100 \\[1ex]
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
\mathrm{necrosis}_{\mathrm{cause\_spt}} &= \begin{cases} 0 & \text{if } T \leq T_{\mathrm{threshold}} \\ 1 & \text{if } T \geq T_{\mathrm{threshold}} \cdot \mathopen{}\left(1 + \mathrm{necrosis}_{\mathrm{w}}\right) \\ \mathopen{}\left(\frac{T - T_{\mathrm{threshold}}}{\mathrm{necrosis}_{\mathrm{w}} \cdot T_{\mathrm{threshold}}}\right)^{2} \cdot \mathopen{}\left(3 - 2 \cdot \frac{T - T_{\mathrm{threshold}}}{\mathrm{necrosis}_{\mathrm{w}} \cdot T_{\mathrm{threshold}}}\right) & \text{otherwise} \end{cases} \\[1ex]
\mathrm{necrosis}_{\mathrm{trigger}} &= 1 - \mathopen{}\left(1 - \mathrm{necrosis}_{\mathrm{cause\_fat}}\right) \cdot \mathopen{}\left(1 - \mathrm{necrosis}_{\mathrm{cause\_spt}}\right) \\[1ex]
\mathrm{protein} &= \begin{cases} 0.5 & \text{if } \mathopen{}\left| \mathrm{pattern} - 0 \right| < 10^{-6} \\ \mathrm{position} & \text{if } \mathopen{}\left| \mathrm{pattern} - 1 \right| < 10^{-6} \\ 1 - \frac{\mathopen{}\left(1 - \mathrm{position}\right)^{10}}{\mathopen{}\left(1 - \mathrm{position}\right)^{10} + 0.25^{10}} & \text{if } \mathopen{}\left| \mathrm{pattern} - 2 \right| < 10^{-6} \\ 1 - \mathrm{position} & \text{if } \mathopen{}\left| \mathrm{pattern} - 3 \right| < 10^{-6} \\ 1 - \frac{\mathrm{position}^{10}}{\mathrm{position}^{10} + 0.25^{10}} & \text{if } \mathopen{}\left| \mathrm{pattern} - 4 \right| < 10^{-6} \\ \mathrm{protein}_{\mathrm{random}} & \text{if } \mathopen{}\left| \mathrm{pattern} - 5 \right| < 10^{-6} \\ 1 - \frac{\mathopen{}\left(1 + 0.5847^{1.954}\right) \cdot \mathopen{}\left(1 - \mathrm{position}\right)^{1.954}}{\mathopen{}\left(1 - \mathrm{position}\right)^{1.954} + 0.5847^{1.954}} & \text{if } \mathopen{}\left| \mathrm{pattern} - 6 \right| < 10^{-6} \\ \mathrm{protein}_{\mathrm{ext}} & \text{if } \mathopen{}\left| \mathrm{pattern} - 7 \right| < 10^{-6} \\ \mathrm{protein}_{\mathrm{random}} & \text{otherwise} \end{cases} \\[1ex]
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
| $v_{\mathrm{SIM}}$ | `SIM` | substrate import (SIM) | $S_{\mathrm{ext}} \rightleftharpoons S$ |  |
| $v_{\mathrm{PEX}}$ | `PEX` | product export (PEX) | $P \rightleftharpoons P_{\mathrm{ext}}$ |  |
| $v_{\mathrm{S2PT}}$ | `S2PT` | substrate to product conversion (S2PT) | $S \longrightarrow P + T$ | $\mathrm{protein}$ |
| $v_{\mathrm{TDETOX}}$ | `TDETOX` | detoxification T (TDETOX) | $T \longrightarrow \varnothing$ |  |
| $v_{\mathrm{BODY2LIVER\_S}}$ | `BODY2LIVER_S` | BODY2LIVER\_S | $\varnothing \longrightarrow S_{\mathrm{ext}}$ |  |
| $v_{\mathrm{LIVER2BODY\_S}}$ | `LIVER2BODY_S` | LIVER2BODY\_S | $S_{\mathrm{ext}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{BODY2LIVER\_P}}$ | `BODY2LIVER_P` | BODY2LIVER\_P | $\varnothing \longrightarrow P_{\mathrm{ext}}$ |  |
| $v_{\mathrm{LIVER2BODY\_P}}$ | `LIVER2BODY_P` | LIVER2BODY\_P | $P_{\mathrm{ext}} \longrightarrow \varnothing$ |  |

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
v_{\mathrm{SIM}} &= \frac{\frac{f_{\mathrm{metabolism}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{SIM}_{\mathrm{Vmax}}}{\mathrm{SIM}_{\mathrm{Km\_S}}} \cdot \mathopen{}\left(S_{\mathrm{ext}} - S\right)}{1 + \frac{S_{\mathrm{ext}}}{\mathrm{SIM}_{\mathrm{Km\_S}}} + \frac{S}{\mathrm{SIM}_{\mathrm{Km\_S}}}} \\[1ex]
v_{\mathrm{PEX}} &= \frac{\frac{f_{\mathrm{metabolism}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{PEX}_{\mathrm{Vmax}}}{\mathrm{PEX}_{\mathrm{Km\_P}}} \cdot \mathopen{}\left(P - P_{\mathrm{ext}}\right)}{1 + \frac{P_{\mathrm{ext}}}{\mathrm{PEX}_{\mathrm{Km\_P}}} + \frac{P}{\mathrm{PEX}_{\mathrm{Km\_P}}}} \\[1ex]
v_{\mathrm{S2PT}} &= f_{\mathrm{metabolism}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{protein} \cdot \mathrm{S2PT}_{\mathrm{Vmax}} \cdot \frac{S}{S + \mathrm{S2PT}_{\mathrm{Km\_S}}} \\[1ex]
v_{\mathrm{TDETOX}} &= f_{\mathrm{metabolism}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{TDETOX}_{\mathrm{Vmax}} \cdot \frac{T}{T + \mathrm{TDETOX}_{\mathrm{Km\_T}}} \\[1ex]
v_{\mathrm{BODY2LIVER\_S}} &= f_{\mathrm{tpm}} \cdot \mathrm{BODY2LIVER}_{\mathrm{S\_flux}} \\[1ex]
v_{\mathrm{LIVER2BODY\_S}} &= f_{\mathrm{tpm}} \cdot \mathrm{LIVER2BODY}_{\mathrm{S\_flux}} \\[1ex]
v_{\mathrm{BODY2LIVER\_P}} &= f_{\mathrm{tpm}} \cdot \mathrm{BODY2LIVER}_{\mathrm{P\_flux}} \\[1ex]
v_{\mathrm{LIVER2BODY\_P}} &= f_{\mathrm{tpm}} \cdot \mathrm{LIVER2BODY}_{\mathrm{P\_flux}}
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
\frac{\mathrm{d} S_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{SIM}} + v_{\mathrm{BODY2LIVER\_S}} - v_{\mathrm{LIVER2BODY\_S}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} P_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{v_{\mathrm{PEX}} + v_{\mathrm{BODY2LIVER\_P}} - v_{\mathrm{LIVER2BODY\_P}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} S}{\mathrm{d} t} &= \frac{v_{\mathrm{SIM}} - v_{\mathrm{S2PT}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} P}{\mathrm{d} t} &= \frac{-v_{\mathrm{PEX}} + v_{\mathrm{S2PT}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} T}{\mathrm{d} t} &= \frac{v_{\mathrm{S2PT}} - v_{\mathrm{TDETOX}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ltx}}{\mathrm{d} t} &= f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathopen{}\left(\frac{\mathrm{LTX}_{\mathrm{k}} \cdot \mathrm{dg}}{\mathrm{dg} + \mathrm{LTX}_{\mathrm{Km}}} + \frac{\mathrm{LTX}_{\mathrm{k}} \cdot \mathrm{ffa}}{\mathrm{ffa} + \mathrm{LTX}_{\mathrm{Km}}} - \mathrm{LTX}_{\mathrm{kr}} \cdot \mathrm{ltx}\right) \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{tsim}}{\mathrm{d} t} &= 1 \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{necrosis}}{\mathrm{d} t} &= \mathrm{necrosis}_{\mathrm{k}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{necrosis}_{\mathrm{trigger}} \qquad \text{(rate rule)}
\end{aligned}
$$

## Unsupported constructs

The model uses constructs which the ODE system does not express:

- distrib function `protein_random`
