# Model for hepatic fat accumulation

Model `fat_liver`, SBML Level 3 Version 2, read from fat\_liver.xml, written by sbmlsim-core 0.92.1.

Phenomenological model for hepatic fat accumulation SBML format.

version: 1

Coupling

At the volumes of a point of a tissue simulation (about 1e-12 l) the default tolerances of an integrator give wrong concentrations without an error. A coupling has to integrate with an absolute tolerance of 1e-22 and a relative tolerance of 1e-10.

Changelog

version 1

initial model version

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
| $f_{\mathrm{tg\_store}}$ | `f_tg_store` | fraction of the TG pool which secretion and degradation access | $0.1$ | \- | ✓ |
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
| $f_{\mathrm{temperature}}$ | `f_temperature` | temperature dependence of reaction rates |  | \- |  |
| $f_{\mathrm{fat}}$ | `f_fat` | fat fraction of volume |  | \- |  |
| $\mathrm{necrosis}_{\mathrm{cause\_fat}}$ | `necrosis_cause_fat` | condition for necrosis by lipotoxicity |  | \- |  |
| $\mathrm{necrosis}_{\mathrm{trigger}}$ | `necrosis_trigger` | trigger of the necrosis of the cell |  | \- |  |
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
f_{\mathrm{temperature}} &= \frac{f_{\mathrm{scale}} \cdot \exp\mathopen{}\left(\frac{-f_{\mathrm{Ea}} \cdot R \cdot \mathrm{temperature}_{\mathrm{ref}}}{R \cdot \mathrm{temperature}}\right)}{\exp\mathopen{}\left(\frac{-f_{\mathrm{Ea}} \cdot R \cdot \mathrm{temperature}_{\mathrm{ref}}}{R \cdot \mathrm{temperature}_{\mathrm{ref}}}\right)} \\[1ex]
\mathrm{Vli}_{\mathrm{fat}} &= \mathrm{tg}_{\mathrm{vbar}} \cdot \mathrm{tg} \cdot \mathrm{Vli}_{\mathrm{nofat}} \\[1ex]
\mathrm{Vli} &= \mathrm{Vli}_{\mathrm{nofat}} + \mathrm{Vli}_{\mathrm{fat}} \\[1ex]
f_{\mathrm{fat}} &= \frac{\mathrm{Vli}_{\mathrm{fat}}}{\mathrm{Vli}_{\mathrm{fat}} + \mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\mathrm{necrosis}_{\mathrm{cause\_fat}} &= \begin{cases} 0 & \text{if } \mathrm{ltx} \leq \mathrm{ltx}_{\mathrm{threshold}} \\ 1 & \text{if } \mathrm{ltx} \geq \mathrm{ltx}_{\mathrm{threshold}} \cdot \mathopen{}\left(1 + \mathrm{necrosis}_{\mathrm{w}}\right) \\ \mathopen{}\left(\frac{\mathrm{ltx} - \mathrm{ltx}_{\mathrm{threshold}}}{\mathrm{necrosis}_{\mathrm{w}} \cdot \mathrm{ltx}_{\mathrm{threshold}}}\right)^{2} \cdot \mathopen{}\left(3 - 2 \cdot \frac{\mathrm{ltx} - \mathrm{ltx}_{\mathrm{threshold}}}{\mathrm{necrosis}_{\mathrm{w}} \cdot \mathrm{ltx}_{\mathrm{threshold}}}\right) & \text{otherwise} \end{cases} \\[1ex]
\mathrm{necrosis}_{\mathrm{trigger}} &= \mathrm{necrosis}_{\mathrm{cause\_fat}} \\[1ex]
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
v_{\mathrm{TGDEG}} &= f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli}_{\mathrm{nofat}} \cdot \mathrm{TGDEG}_{\mathrm{Vmax}} \cdot f_{\mathrm{ins\_inhibition}} \cdot f_{\mathrm{tg\_store}} \cdot \mathrm{tg}
\end{aligned}
$$

## ODE system

The states change in time with the rates of the reactions and the rate rules:

$$
\begin{aligned}
\frac{\mathrm{d} \,\mathrm{ins}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{INSCL}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ffa}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{FFAIM}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ffa}}{\mathrm{d} t} &= \frac{1}{\mathrm{Vli}_{\mathrm{nofat}}} \Bigl( v_{\mathrm{FFAIM}} + v_{\mathrm{DNL}} - v_{\mathrm{BOX}} - 2 \cdot v_{\mathrm{DGSYN}} \\
&\quad {} - v_{\mathrm{TGSYN}} + 3 \cdot v_{\mathrm{TGDEG}} \Bigr) \\[1ex]
\frac{\mathrm{d} \,\mathrm{vldl}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{v_{\mathrm{VLDLS}} - v_{\mathrm{VLDLCL}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{dg}}{\mathrm{d} t} &= \frac{v_{\mathrm{DGSYN}} - v_{\mathrm{TGSYN}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{tg}}{\mathrm{d} t} &= \frac{v_{\mathrm{TGSYN}} - v_{\mathrm{VLDLS}} - v_{\mathrm{TGDEG}}}{\mathrm{Vli}_{\mathrm{nofat}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ltx}}{\mathrm{d} t} &= f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathopen{}\left(\frac{\mathrm{LTX}_{\mathrm{k}} \cdot \mathrm{dg}}{\mathrm{dg} + \mathrm{LTX}_{\mathrm{Km}}} + \frac{\mathrm{LTX}_{\mathrm{k}} \cdot \mathrm{ffa}}{\mathrm{ffa} + \mathrm{LTX}_{\mathrm{Km}}} - \mathrm{LTX}_{\mathrm{kr}} \cdot \mathrm{ltx}\right) \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{tsim}}{\mathrm{d} t} &= 1 \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{necrosis}}{\mathrm{d} t} &= \mathrm{necrosis}_{\mathrm{k}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{necrosis}_{\mathrm{trigger}} \qquad \text{(rate rule)}
\end{aligned}
$$
