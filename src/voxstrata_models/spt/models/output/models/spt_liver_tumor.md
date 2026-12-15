# Simple tumor growth model

Model `spt_liver_tumor`, SBML Level 3 Version 2, read from spt\_liver\_tumor.xml, written by sbmlsim-core 0.91.1.

Model for simple tumor growth.

version: 0.6.0

version 0.1

initial model version

The content of this model has been carefully created in a manual research effort.

Terms of use

Copyright © 2026 Matthias König.

This work is licensed under the MIT License, its documentation under the Creative Commons Attribution 4.0 International License.

This model is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

## Units

| Time | Substance | Extent | Volume | Area | Length |
| --- | --- | --- | --- | --- | --- |
| min | mmol | mmol | l | m<sup>2</sup> | m |

## Compartments

| Symbol | Id | Name | Size | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $\mathrm{Vext}$ | `Vext` | plasma | $1.5$ | l | ✓ |
| $\mathrm{Vli}$ | `Vli` | liver | $1.5$ | l | ✓ |
| $\mathrm{Vvoxel}$ | `Vvoxel` | reference liver voxel volume | $3$ | l | ✓ |

## Species

| Symbol | Id | Name | Compartment | Value | Unit | Properties |
| --- | --- | --- | --- | --- | --- | --- |
| $\mathrm{sor}_{\mathrm{ext}}$ | `sor_ext` | sorafenib (plasma) | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $\mathrm{tfg}_{\mathrm{ext}}$ | `tfg_ext` | tumor factor growth (plasma) | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |

## Parameters

| Symbol | Id | Name | Value | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $\mathrm{tumor}_{\mathrm{init}}$ | `tumor_init` | initial tumor state | $0$ | \- | ✓ |
| $\mathrm{tumor}$ | `tumor` | tumor state |  | \- |  |
| $\mathrm{tumor}_{\mathrm{threshold}}$ | `tumor_threshold` | TFG threshold for tumor \[mM\] | $0.5$ | mmol/l | ✓ |
| $\mathrm{tsim}$ | `tsim` | simulation time | $0$ | min |  |
| $f_{\mathrm{voxel\_ext}}$ | `f_voxel_ext` | Vext relative to reference voxel volume |  | \- |  |
| $f_{\mathrm{voxel\_tissue}}$ | `f_voxel_tissue` | Vli relative to reference voxel volume |  | \- |  |
| $\mathrm{Ki}_{\mathrm{sor}}$ | `Ki_sor` | sorafenib inhibition of tumor growth \[mM\] | $0.001$ | mmol/l | ✓ |
| $\mathrm{TFGSEC}_{\mathrm{k}}$ | `TFGSEC_k` | rate for TFG secretion | $1$ | mmol/min/l | ✓ |

## Initial values and assignment rules

The model starts with these values at $t = 0$.

$$
\begin{aligned}
\mathrm{Vext} &= 1.5 \cdot \frac{\mathrm{Vvoxel}}{3} \\[1ex]
\mathrm{Vli} &= 1.5 \cdot \frac{\mathrm{Vvoxel}}{3} \\[1ex]
\mathrm{tfg}_{\mathrm{ext}} &= 0 \\[1ex]
\mathrm{tsim} &= 0
\end{aligned}
$$

The assignment rules hold at every time $t$:

$$
\begin{aligned}
\mathrm{tumor} &= \begin{cases} 1 & \text{if } \mathrm{tumor}_{\mathrm{init}} > 0.5 \\ 1 & \text{if } \mathrm{tfg}_{\mathrm{ext}} > \mathrm{tumor}_{\mathrm{threshold}} \\ 0 & \text{otherwise} \end{cases} \\[1ex]
f_{\mathrm{voxel\_ext}} &= \frac{\mathrm{Vext}}{\mathrm{Vvoxel}} \\[1ex]
f_{\mathrm{voxel\_tissue}} &= \frac{\mathrm{Vli}}{\mathrm{Vvoxel}}
\end{aligned}
$$

## Reactions

| Rate | Id | Name | Equation | Modifiers |
| --- | --- | --- | --- | --- |
| $v_{\mathrm{TFGSEC}}$ | `TFGSEC` | TFG secretion | $\varnothing \longrightarrow \mathrm{tfg}_{\mathrm{ext}}$ | $\mathrm{sor}_{\mathrm{ext}}$ |

The rates of the reactions are:

$$
\begin{aligned}
v_{\mathrm{TFGSEC}} &= \begin{cases} \frac{\mathrm{TFGSEC}_{\mathrm{k}} \cdot \mathrm{Vli}}{1 + \frac{\mathrm{sor}_{\mathrm{ext}}}{\mathrm{Ki}_{\mathrm{sor}}}} & \text{if } \mathrm{tumor} > 0.5 \\ 0 & \text{otherwise} \end{cases}
\end{aligned}
$$

## ODE system

The states change in time with the rates of the reactions and the rate rules:

$$
\begin{aligned}
\frac{\mathrm{d} \,\mathrm{tfg}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{v_{\mathrm{TFGSEC}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{tsim}}{\mathrm{d} t} &= 1 \qquad \text{(rate rule)}
\end{aligned}
$$
