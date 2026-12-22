# Illustrative HCC and liver tissue fractions under lenvatinib

Model `hcc_lenvatinib`, SBML Level 3 Version 2, read from hcc\_lenvatinib.xml, written by sbmlsim-core 0.105.0.

The whole voxel volume Vvoxel is partitioned into extracellular fluid Vext and tissue Vli. Tissue fractions refer to Vli. Whole-voxel fractions include extracellular fluid and refer to Vvoxel. Transfer rates in litres per minute scale with Vli. Local competition for a fixed tissue volume. Free extracellular drug drives the response without local uptake or metabolism. The tumor kinetics use the lenvatinib differentiated thyroid cancer fit TUMOR\_20261212\_054625\_\_c7ce7 (run 0), illustrative for HCC. Positive growth consumes background liver occupancy. Clearance and resistant regression restore background occupancy by volume balance.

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
| $\mathrm{Vvoxel}$ | `Vvoxel` | whole liver voxel volume | $10^{-9}$ | l | ✓ |
| $\mathrm{Vext}$ | `Vext` | extracellular fluid | $2 \times 10^{-10}$ | l | ✓ |
| $\mathrm{Vli}$ | `Vli` | local tissue volume | $8 \times 10^{-10}$ | l | ✓ |

## Species

| Symbol | Id | Name | Compartment | Value | Unit | Properties |
| --- | --- | --- | --- | --- | --- | --- |
| $\mathrm{lvn}_{\mathrm{ext}}$ | `lvn_ext` | free extracellular lenvatinib | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |

## Parameters

| Symbol | Id | Name | Value | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $\varphi_{\mathrm{ext}}$ | `phi_ext` | extracellular fluid share of voxel | $0.2$ | \- | ✓ |
| $f_{\mathrm{tumor\_initial}}$ | `f_tumor_initial` | initial tumor fraction of tissue | $0.2$ | \- | ✓ |
| $f_{\mathrm{res\_tumor}}$ | `f_res_tumor` | resistant fraction of initial tumor | $0.353233244593858$ | \- | ✓ |
| $\mathrm{kg}_{\mathrm{tumor}}$ | `kg_tumor` | tumor growth rate constant | $1.9958180572443 \times 10^{-6}$ | 1/min | ✓ |
| $\mathrm{kd}_{\mathrm{tumor}}$ | `kd_tumor` | maximum sensitive kill rate constant | $0.000286510906473574$ | 1/min | ✓ |
| $k_{\mathrm{clear\_tumor}}$ | `k_clear_tumor` | dead tumor clearance rate constant | $2.26434506495311 \times 10^{-5}$ | 1/min | ✓ |
| $\mathrm{Emax}_{\mathrm{growth\_tumor}}$ | `Emax_growth_tumor` | maximum inhibition of resistant growth | $3.34019542124883$ | \- | ✓ |
| $\mathrm{IC50}_{\mathrm{lvn}}$ | `IC50_lvn` | free lenvatinib concentration at half inhibition | $4 \times 10^{-6}$ | mmol/l | ✓ |
| $f_{\mathrm{sensitive}}$ | `f_sensitive` | sensitive tumor fraction |  | \- |  |
| $f_{\mathrm{resistant}}$ | `f_resistant` | resistant tumor fraction |  | \- |  |
| $f_{\mathrm{dead}}$ | `f_dead` | dead tumor fraction | $0$ | \- |  |
| $f_{\mathrm{viable}}$ | `f_viable` | viable tumor fraction |  | \- |  |
| $f_{\mathrm{tumor}}$ | `f_tumor` | total tumor fraction |  | \- |  |
| $f_{\mathrm{liver}}$ | `f_liver` | background liver fraction |  | \- |  |
| $I_{\mathrm{lvn}}$ | `I_lvn` | kinase inhibition |  | \- |  |
| $\mathrm{net}_{\mathrm{resistant}}$ | `net_resistant` | unrestricted resistant net growth rate constant |  | 1/min |  |
| $\mathrm{growth}_{\mathrm{sensitive}}$ | `growth_sensitive` | sensitive tumor growth |  | 1/min |  |
| $\mathrm{growth}_{\mathrm{resistant}}$ | `growth_resistant` | resistant tumor growth |  | 1/min |  |
| $\mathrm{regression}_{\mathrm{resistant}}$ | `regression_resistant` | resistant tumor regression |  | 1/min |  |
| $\mathrm{kill}_{\mathrm{sensitive}}$ | `kill_sensitive` | sensitive tumor death |  | 1/min |  |
| $\mathrm{clear}_{\mathrm{dead}}$ | `clear_dead` | dead tumor clearance |  | 1/min |  |
| $f_{\mathrm{voxel\_ext}}$ | `f_voxel_ext` | extracellular fluid fraction of voxel |  | \- |  |
| $V_{\mathrm{sensitive}}$ | `V_sensitive` | sensitive tissue volume |  | l |  |
| $f_{\mathrm{voxel\_sensitive}}$ | `f_voxel_sensitive` | sensitive tissue fraction of voxel |  | \- |  |
| $V_{\mathrm{resistant}}$ | `V_resistant` | resistant tissue volume |  | l |  |
| $f_{\mathrm{voxel\_resistant}}$ | `f_voxel_resistant` | resistant tissue fraction of voxel |  | \- |  |
| $V_{\mathrm{dead}}$ | `V_dead` | dead tissue volume |  | l |  |
| $f_{\mathrm{voxel\_dead}}$ | `f_voxel_dead` | dead tissue fraction of voxel |  | \- |  |
| $V_{\mathrm{liver}}$ | `V_liver` | liver tissue volume |  | l |  |
| $f_{\mathrm{voxel\_liver}}$ | `f_voxel_liver` | liver tissue fraction of voxel |  | \- |  |
| $J_{\mathrm{growth\_sensitive}}$ | `J_growth_sensitive` | volume transfer rate for growth sensitive |  | l/min |  |
| $J_{\mathrm{growth\_resistant}}$ | `J_growth_resistant` | volume transfer rate for growth resistant |  | l/min |  |
| $J_{\mathrm{regression\_resistant}}$ | `J_regression_resistant` | volume transfer rate for regression resistant |  | l/min |  |
| $J_{\mathrm{kill\_sensitive}}$ | `J_kill_sensitive` | volume transfer rate for kill sensitive |  | l/min |  |
| $J_{\mathrm{clear\_dead}}$ | `J_clear_dead` | volume transfer rate for clear dead |  | l/min |  |

## Initial values and assignment rules

The model starts with these values at $t = 0$.

$$
\begin{aligned}
\mathrm{Vext} &= \varphi_{\mathrm{ext}} \cdot \mathrm{Vvoxel} \\[1ex]
\mathrm{Vli} &= \mathopen{}\left(1 - \varphi_{\mathrm{ext}}\right) \cdot \mathrm{Vvoxel} \\[1ex]
f_{\mathrm{sensitive}} &= f_{\mathrm{tumor\_initial}} \cdot \mathopen{}\left(1 - f_{\mathrm{res\_tumor}}\right) \\[1ex]
f_{\mathrm{resistant}} &= f_{\mathrm{tumor\_initial}} \cdot f_{\mathrm{res\_tumor}} \\[1ex]
f_{\mathrm{dead}} &= 0
\end{aligned}
$$

The assignment rules hold at every time $t$:

$$
\begin{aligned}
f_{\mathrm{viable}} &= f_{\mathrm{sensitive}} + f_{\mathrm{resistant}} \\[1ex]
f_{\mathrm{tumor}} &= f_{\mathrm{viable}} + f_{\mathrm{dead}} \\[1ex]
f_{\mathrm{liver}} &= 1 - f_{\mathrm{tumor}} \\[1ex]
I_{\mathrm{lvn}} &= \frac{\mathrm{lvn}_{\mathrm{ext}}}{\mathrm{lvn}_{\mathrm{ext}} + \mathrm{IC50}_{\mathrm{lvn}}} \\[1ex]
\mathrm{net}_{\mathrm{resistant}} &= \mathrm{kg}_{\mathrm{tumor}} \cdot \mathopen{}\left(1 - \mathrm{Emax}_{\mathrm{growth\_tumor}} \cdot I_{\mathrm{lvn}}\right) \\[1ex]
\mathrm{growth}_{\mathrm{sensitive}} &= \mathrm{kg}_{\mathrm{tumor}} \cdot f_{\mathrm{sensitive}} \cdot f_{\mathrm{liver}} \\[1ex]
\mathrm{growth}_{\mathrm{resistant}} &= \frac{\mathopen{}\left(\mathopen{}\left| \mathrm{net}_{\mathrm{resistant}} \right| + \mathrm{net}_{\mathrm{resistant}}\right) \cdot f_{\mathrm{resistant}} \cdot f_{\mathrm{liver}}}{2} \\[1ex]
\mathrm{regression}_{\mathrm{resistant}} &= \frac{\mathopen{}\left(\mathopen{}\left| \mathrm{net}_{\mathrm{resistant}} \right| - \mathrm{net}_{\mathrm{resistant}}\right) \cdot f_{\mathrm{resistant}}}{2} \\[1ex]
\mathrm{kill}_{\mathrm{sensitive}} &= \mathrm{kd}_{\mathrm{tumor}} \cdot I_{\mathrm{lvn}} \cdot f_{\mathrm{sensitive}} \\[1ex]
\mathrm{clear}_{\mathrm{dead}} &= k_{\mathrm{clear\_tumor}} \cdot f_{\mathrm{dead}} \\[1ex]
f_{\mathrm{voxel\_ext}} &= \frac{\mathrm{Vext}}{\mathrm{Vvoxel}} \\[1ex]
V_{\mathrm{sensitive}} &= \mathrm{Vli} \cdot f_{\mathrm{sensitive}} \\[1ex]
f_{\mathrm{voxel\_sensitive}} &= \frac{V_{\mathrm{sensitive}}}{\mathrm{Vvoxel}} \\[1ex]
V_{\mathrm{resistant}} &= \mathrm{Vli} \cdot f_{\mathrm{resistant}} \\[1ex]
f_{\mathrm{voxel\_resistant}} &= \frac{V_{\mathrm{resistant}}}{\mathrm{Vvoxel}} \\[1ex]
V_{\mathrm{dead}} &= \mathrm{Vli} \cdot f_{\mathrm{dead}} \\[1ex]
f_{\mathrm{voxel\_dead}} &= \frac{V_{\mathrm{dead}}}{\mathrm{Vvoxel}} \\[1ex]
V_{\mathrm{liver}} &= \mathrm{Vli} \cdot f_{\mathrm{liver}} \\[1ex]
f_{\mathrm{voxel\_liver}} &= \frac{V_{\mathrm{liver}}}{\mathrm{Vvoxel}} \\[1ex]
J_{\mathrm{growth\_sensitive}} &= \mathrm{Vli} \cdot \mathrm{growth}_{\mathrm{sensitive}} \\[1ex]
J_{\mathrm{growth\_resistant}} &= \mathrm{Vli} \cdot \mathrm{growth}_{\mathrm{resistant}} \\[1ex]
J_{\mathrm{regression\_resistant}} &= \mathrm{Vli} \cdot \mathrm{regression}_{\mathrm{resistant}} \\[1ex]
J_{\mathrm{kill\_sensitive}} &= \mathrm{Vli} \cdot \mathrm{kill}_{\mathrm{sensitive}} \\[1ex]
J_{\mathrm{clear\_dead}} &= \mathrm{Vli} \cdot \mathrm{clear}_{\mathrm{dead}}
\end{aligned}
$$

## ODE system

The states change in time with the rate rules:

$$
\begin{aligned}
\frac{\mathrm{d} f_{\mathrm{sensitive}}}{\mathrm{d} t} &= \mathrm{growth}_{\mathrm{sensitive}} - \mathrm{kill}_{\mathrm{sensitive}} \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} f_{\mathrm{resistant}}}{\mathrm{d} t} &= \mathrm{growth}_{\mathrm{resistant}} - \mathrm{regression}_{\mathrm{resistant}} \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} f_{\mathrm{dead}}}{\mathrm{d} t} &= \mathrm{kill}_{\mathrm{sensitive}} - \mathrm{clear}_{\mathrm{dead}} \qquad \text{(rate rule)}
\end{aligned}
$$
