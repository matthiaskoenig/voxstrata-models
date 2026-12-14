# Model for hepatic S -&gt; P + T metabolism in the liver

Model `spt_kidney`, SBML Level 3 Version 2, read from spt\_kidney.xml, written by sbmlsim-core 0.71.0.

Model for renal metabolism of product (P) encoded in SBML format.

The model consists of of a single kidney compartment which can excrete the product P.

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
| $\mathrm{Vext}$ | `Vext` | plasma | $4$ | l | ✓ |
| $\mathrm{Vki}$ | `Vki` | kidney | $1.5$ | l | ✓ |
| $\mathrm{Vurine}$ | `Vurine` | urine | $1$ | l | ✓ |

## Species

| Symbol | Id | Name | Compartment | Value | Unit | Properties |
| --- | --- | --- | --- | --- | --- | --- |
| $P_{\mathrm{ext}}$ | `P_ext` | product P (plasma) | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $P_{\mathrm{urine}}$ | `P_urine` | product P (urine) | $\mathrm{Vurine}$ |  | mmol | amount |

## Parameters

| Symbol | Id | Name | Value | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $\mathrm{PEX}_{\mathrm{k}}$ | `PEX_k` | rate urinary excretion Pvastatin metabolites | $1$ | 1/min | ✓ |

## Initial values and assignment rules

The model starts with these values at $t = 0$.

$$
\begin{aligned}
P_{\mathrm{ext}} &= 0 \\[1ex]
P_{\mathrm{urine}} &= 0 \cdot \mathrm{Vurine}
\end{aligned}
$$

## Reactions

| Rate | Id | Name | Equation |
| --- | --- | --- | --- |
| $v_{\mathrm{PEX}}$ | `PEX` | excretion P | $P_{\mathrm{ext}} \longrightarrow P_{\mathrm{urine}}$ |

The rates of the reactions are:

$$
\begin{aligned}
v_{\mathrm{PEX}} &= \mathrm{PEX}_{\mathrm{k}} \cdot \mathrm{Vki} \cdot P_{\mathrm{ext}}
\end{aligned}
$$

## ODE system

The states change in time with the rates of the reactions:

$$
\begin{aligned}
\frac{\mathrm{d} P_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{PEX}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} P_{\mathrm{urine}}}{\mathrm{d} t} &= v_{\mathrm{PEX}}
\end{aligned}
$$
