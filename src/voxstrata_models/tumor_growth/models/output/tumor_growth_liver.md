# Model for hepatic tumor growth.

Model `tumor_growth_liver`, SBML Level 3 Version 2, read from tumor\_growth\_liver.xml, written by sbmlsim-core 0.104.0.

Phenomenological model for TPM primary variable in SBML format.

version: 1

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
| $\mathrm{Vext}$ | `Vext` | fluid volume | $0.1$ | l | ✓ |
| $\mathrm{Vli}$ | `Vli` | liver | $1.5$ | l | ✓ |
| $\mathrm{Vmem}$ | `Vmem` | plasma membrane | $1$ | m<sup>2</sup> | ✓ |
| $\mathrm{Vvoxel}$ | `Vvoxel` | reference liver voxel volume | $1.6$ | l | ✓ |

## Species

| Symbol | Id | Name | Compartment | Value | Unit | Properties |
| --- | --- | --- | --- | --- | --- | --- |
| $\mathrm{cft}$ | `cft` | concentration fluid tumor | $\mathrm{Vext}$ | $10^{-8}$ | mmol/l | concentration |

## Parameters

| Symbol | Id | Name | Value | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $\mathrm{cft}_{\mathrm{max}}$ | `cft_max` | CFT maximum value | $9.8 \times 10^{-7}$ | mmol/l | ✓ |
| $\mathrm{cft}_{\mathrm{Vmax}}$ | `cft_Vmax` | growth rate of CFT | $60$ | 1/min | ✓ |
| $f_{\mathrm{voxel\_ext}}$ | `f_voxel_ext` | Vext relative to reference voxel volume |  | \- |  |
| $f_{\mathrm{voxel\_tissue}}$ | `f_voxel_tissue` | Vli relative to reference voxel volume |  | \- |  |

## Initial values and assignment rules

The model starts with these values at $t = 0$.

$$
\begin{aligned}
\mathrm{Vext} &= 0.1 \cdot \frac{\mathrm{Vvoxel}}{1.6} \\[1ex]
\mathrm{Vli} &= 1.5 \cdot \frac{\mathrm{Vvoxel}}{1.6} \\[1ex]
\mathrm{cft} &= 10^{-8}
\end{aligned}
$$

The assignment rules hold at every time $t$:

$$
\begin{aligned}
f_{\mathrm{voxel\_ext}} &= \frac{\mathrm{Vext}}{\mathrm{Vvoxel}} \\[1ex]
f_{\mathrm{voxel\_tissue}} &= \frac{\mathrm{Vli}}{\mathrm{Vvoxel}}
\end{aligned}
$$

## Reactions

| Rate | Id | Name | Equation |
| --- | --- | --- | --- |
| $v_{\mathrm{CFT\_PRODUCTION}}$ | `CFT_PRODUCTION` | CFT change (tumor growth) | $\varnothing \longrightarrow \mathrm{cft}$ |

The rates of the reactions are:

$$
\begin{aligned}
v_{\mathrm{CFT\_PRODUCTION}} &= \mathrm{Vext} \cdot \mathrm{cft}_{\mathrm{Vmax}} \cdot \mathrm{cft} \cdot \mathopen{}\left(1 - \frac{\mathrm{cft}}{\mathrm{cft}_{\mathrm{max}}}\right)
\end{aligned}
$$

## ODE system

The states change in time with the rates of the reactions:

$$
\begin{aligned}
\frac{\mathrm{d} \,\mathrm{cft}}{\mathrm{d} t} &= \frac{v_{\mathrm{CFT\_PRODUCTION}}}{\mathrm{Vext}}
\end{aligned}
$$
