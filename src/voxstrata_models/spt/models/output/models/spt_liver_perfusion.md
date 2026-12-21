# Model for hepatic perfusion

Model `spt_liver_perfusion`, SBML Level 3 Version 2, read from spt\_liver\_perfusion.xml, written by sbmlsim-core 0.92.1.

Phenomenological model for perfusion with hepatic metabolism SBML format.

version: 1

Changelog

version 1

initial model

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
| $\mathrm{Vinflow}$ | `Vinflow` | periportal | $0.1$ | l | ✓ |
| $\mathrm{Vvoxel}$ | `Vvoxel` | reference liver voxel volume | $3$ | l | ✓ |

## Species

| Symbol | Id | Name | Compartment | Value | Unit | Properties |
| --- | --- | --- | --- | --- | --- | --- |
| $S_{\mathrm{ext}}$ | `S_ext` | substrate S (plasma) | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $P_{\mathrm{ext}}$ | `P_ext` | product P (plasma) | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $S$ | `S` | substrate S | $\mathrm{Vli}$ | $0$ | mmol/l | concentration |
| $P$ | `P` | product P | $\mathrm{Vli}$ | $0$ | mmol/l | concentration |
| $T$ | `T` | toxic product T | $\mathrm{Vli}$ | $0$ | mmol/l | concentration |
| $\mathrm{protein}$ | `protein` | protein (enzyme) | $\mathrm{Vli}$ |  | \- | amount |
| $S_{\mathrm{inflow}}$ | `S_inflow` | substrate (S) (plasma inflow) | $\mathrm{Vinflow}$ | $0$ | mmol/l | concentration, boundary |
| $P_{\mathrm{inflow}}$ | `P_inflow` | product (P) (plasma inflow) | $\mathrm{Vinflow}$ | $0$ | mmol/l | concentration, boundary |

## Parameters

| Symbol | Id | Name | Value | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $f_{\mathrm{metabolism}}$ | `f_metabolism` | flag to change rate of metabolism | $1$ | \- | ✓ |
| $\mathrm{position}$ | `position` | position within the lobulus in \[0, 1\] (pp, pv) | $0.5$ | \- | ✓ |
| $\mathrm{pattern}$ | `pattern` | flag for zonation pattern | $0$ | \- | ✓ |
| $\mathrm{protein}_{\mathrm{random}}$ | `protein_random` | random value set via initial assignment | $0.5$ | \- | ✓ |
| $\mathrm{protein}_{\mathrm{ext}}$ | `protein_ext` | protein set from outside, in \[0, 1\] | $0.5$ | \- | ✓ |
| $\mathrm{cf}_{\mathrm{protein}}$ | `cf_protein` | conversion factor for dimensionless species | $1$ | 1/mmol | ✓ |
| $T_{\mathrm{threshold}}$ | `T_threshold` | T threshold for necrosis \[mM\] | $5$ | mmol/l | ✓ |
| $\mathrm{tsim}$ | `tsim` | simulation time | $0$ | min |  |
| $\mathrm{necrosis}_{\mathrm{k}}$ | `necrosis_k` | rate of the necrosis | $1$ | 1/min | ✓ |
| $\mathrm{necrosis}_{\mathrm{w}}$ | `necrosis_w` | relative width of the ramp of the necrosis trigger | $0.05$ | \- | ✓ |
| $\mathrm{necrosis}$ | `necrosis` | necrosis, dead fraction of the cells \[0, 1\] | $0$ | \- |  |
| $f_{\mathrm{tpm}}$ | `f_tpm` | global flag for porous media modifications | $0$ | \- | ✓ |
| $\mathrm{necrosis}_{\mathrm{cause\_spt}}$ | `necrosis_cause_spt` | condition for necrosis |  | \- |  |
| $\mathrm{necrosis}_{\mathrm{trigger}}$ | `necrosis_trigger` | trigger of the necrosis of the cell |  | \- |  |
| $\mathrm{perfusion}$ | `perfusion` | perfusion in ml/min per ml tissue | $1$ | 1/min | ✓ |
| $k_{\mathrm{inflow\_S}}$ | `k_inflow_S` | inflow S | $0$ | mmol/min | ✓ |
| $\mathrm{Qli}$ | `Qli` | liver blood flow \[l/min\] |  | l/min |  |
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
| $k_{\mathrm{inflow\_S\_ref}}$ | `k_inflow_S_ref` | inflow S at reference voxel size | $0$ | mmol/min | ✓ |
| $\mathrm{BODY2LIVER}_{\mathrm{S\_flux\_ref}}$ | `BODY2LIVER_S_flux_ref` | BODY2LIVER\_S\_flux at reference voxel size | $0$ | mmol/min | ✓ |
| $\mathrm{LIVER2BODY}_{\mathrm{S\_flux\_ref}}$ | `LIVER2BODY_S_flux_ref` | LIVER2BODY\_S\_flux at reference voxel size | $0$ | mmol/min | ✓ |
| $\mathrm{BODY2LIVER}_{\mathrm{P\_flux\_ref}}$ | `BODY2LIVER_P_flux_ref` | BODY2LIVER\_P\_flux at reference voxel size | $0$ | mmol/min | ✓ |
| $\mathrm{LIVER2BODY}_{\mathrm{P\_flux\_ref}}$ | `LIVER2BODY_P_flux_ref` | LIVER2BODY\_P\_flux at reference voxel size | $0$ | mmol/min | ✓ |

## Initial values and assignment rules

The model starts with these values at $t = 0$.

$$
\begin{aligned}
\mathrm{Vext} &= 1.5 \cdot \frac{\mathrm{Vvoxel}}{3} \\[1ex]
\mathrm{Vli} &= 1.5 \cdot \frac{\mathrm{Vvoxel}}{3} \\[1ex]
\mathrm{Vinflow} &= 0.1 \cdot \frac{\mathrm{Vvoxel}}{3} \\[1ex]
S_{\mathrm{ext}} &= 0 \\[1ex]
P_{\mathrm{ext}} &= 0 \\[1ex]
S &= 0 \\[1ex]
P &= 0 \\[1ex]
T &= 0 \\[1ex]
\mathrm{protein}_{\mathrm{random}} &= \operatorname{uniform}\mathopen{}\left(0, 1\right) \cdot 1 \\[1ex]
\mathrm{tsim} &= 0 \\[1ex]
\mathrm{necrosis} &= 0 \\[1ex]
k_{\mathrm{inflow\_S}} &= k_{\mathrm{inflow\_S\_ref}} \cdot \frac{\mathrm{Vvoxel}}{3} \\[1ex]
\mathrm{BODY2LIVER}_{\mathrm{S\_flux}} &= \mathrm{BODY2LIVER}_{\mathrm{S\_flux\_ref}} \cdot \frac{\mathrm{Vvoxel}}{3} \\[1ex]
\mathrm{LIVER2BODY}_{\mathrm{S\_flux}} &= \mathrm{LIVER2BODY}_{\mathrm{S\_flux\_ref}} \cdot \frac{\mathrm{Vvoxel}}{3} \\[1ex]
\mathrm{BODY2LIVER}_{\mathrm{P\_flux}} &= \mathrm{BODY2LIVER}_{\mathrm{P\_flux\_ref}} \cdot \frac{\mathrm{Vvoxel}}{3} \\[1ex]
\mathrm{LIVER2BODY}_{\mathrm{P\_flux}} &= \mathrm{LIVER2BODY}_{\mathrm{P\_flux\_ref}} \cdot \frac{\mathrm{Vvoxel}}{3}
\end{aligned}
$$

The assignment rules hold at every time $t$:

$$
\begin{aligned}
\mathrm{SIM}_{\mathrm{Vmax}} &= \mathrm{S2PT}_{\mathrm{Vmax}} \cdot 100 \\[1ex]
\mathrm{PEX}_{\mathrm{Vmax}} &= \mathrm{S2PT}_{\mathrm{Vmax}} \cdot 100 \\[1ex]
\mathrm{necrosis}_{\mathrm{cause\_spt}} &= \begin{cases} 0 & \text{if } T \leq T_{\mathrm{threshold}} \\ 1 & \text{if } T \geq T_{\mathrm{threshold}} \cdot \mathopen{}\left(1 + \mathrm{necrosis}_{\mathrm{w}}\right) \\ \mathopen{}\left(\frac{T - T_{\mathrm{threshold}}}{\mathrm{necrosis}_{\mathrm{w}} \cdot T_{\mathrm{threshold}}}\right)^{2} \cdot \mathopen{}\left(3 - 2 \cdot \frac{T - T_{\mathrm{threshold}}}{\mathrm{necrosis}_{\mathrm{w}} \cdot T_{\mathrm{threshold}}}\right) & \text{otherwise} \end{cases} \\[1ex]
\mathrm{necrosis}_{\mathrm{trigger}} &= \mathrm{necrosis}_{\mathrm{cause\_spt}} \\[1ex]
\mathrm{protein} &= \begin{cases} 0.5 & \text{if } \mathopen{}\left| \mathrm{pattern} - 0 \right| < 10^{-6} \\ \mathrm{position} & \text{if } \mathopen{}\left| \mathrm{pattern} - 1 \right| < 10^{-6} \\ 1 - \frac{\mathopen{}\left(1 - \mathrm{position}\right)^{10}}{\mathopen{}\left(1 - \mathrm{position}\right)^{10} + 0.25^{10}} & \text{if } \mathopen{}\left| \mathrm{pattern} - 2 \right| < 10^{-6} \\ 1 - \mathrm{position} & \text{if } \mathopen{}\left| \mathrm{pattern} - 3 \right| < 10^{-6} \\ 1 - \frac{\mathrm{position}^{10}}{\mathrm{position}^{10} + 0.25^{10}} & \text{if } \mathopen{}\left| \mathrm{pattern} - 4 \right| < 10^{-6} \\ \mathrm{protein}_{\mathrm{random}} & \text{if } \mathopen{}\left| \mathrm{pattern} - 5 \right| < 10^{-6} \\ 1 - \frac{\mathopen{}\left(1 + 0.5847^{1.954}\right) \cdot \mathopen{}\left(1 - \mathrm{position}\right)^{1.954}}{\mathopen{}\left(1 - \mathrm{position}\right)^{1.954} + 0.5847^{1.954}} & \text{if } \mathopen{}\left| \mathrm{pattern} - 6 \right| < 10^{-6} \\ \mathrm{protein}_{\mathrm{ext}} & \text{if } \mathopen{}\left| \mathrm{pattern} - 7 \right| < 10^{-6} \\ \mathrm{protein}_{\mathrm{random}} & \text{otherwise} \end{cases} \\[1ex]
\mathrm{Qli} &= \mathrm{Vli} \cdot \mathrm{perfusion} \\[1ex]
f_{\mathrm{voxel\_ext}} &= \frac{\mathrm{Vext}}{\mathrm{Vvoxel}} \\[1ex]
f_{\mathrm{voxel\_tissue}} &= \frac{\mathrm{Vli}}{\mathrm{Vvoxel}}
\end{aligned}
$$

## Reactions

| Rate | Id | Name | Equation | Modifiers |
| --- | --- | --- | --- | --- |
| $v_{\mathrm{SIM}}$ | `SIM` | substrate import (SIM) | $S_{\mathrm{ext}} \rightleftharpoons S$ |  |
| $v_{\mathrm{PEX}}$ | `PEX` | product export (PEX) | $P \rightleftharpoons P_{\mathrm{ext}}$ |  |
| $v_{\mathrm{S2PT}}$ | `S2PT` | substrate to product conversion (S2PT) | $S \longrightarrow P + T$ | $\mathrm{protein}$ |
| $v_{\mathrm{TDETOX}}$ | `TDETOX` | detoxification T (TDETOX) | $T \longrightarrow \varnothing$ |  |
| $v_{\mathrm{BODY2LIVER\_S}}$ | `BODY2LIVER_S` | BODY2LIVER\_S | $\varnothing \longrightarrow S_{\mathrm{ext}}$ |  |
| $v_{\mathrm{LIVER2BODY\_S}}$ | `LIVER2BODY_S` | LIVER2BODY\_S | $S_{\mathrm{ext}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{BODY2LIVER\_P}}$ | `BODY2LIVER_P` | BODY2LIVER\_P | $\varnothing \longrightarrow P_{\mathrm{ext}}$ |  |
| $v_{\mathrm{LIVER2BODY\_P}}$ | `LIVER2BODY_P` | LIVER2BODY\_P | $P_{\mathrm{ext}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{Inflow\_S}}$ | `Inflow_S` | inflow substrate (S) | $S_{\mathrm{inflow}} \longrightarrow S_{\mathrm{ext}}$ |  |
| $v_{\mathrm{Outflow\_S}}$ | `Outflow_S` | outflow substrate (S) | $S_{\mathrm{ext}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{Inflow\_P}}$ | `Inflow_P` | inflow product (P) | $P_{\mathrm{inflow}} \longrightarrow P_{\mathrm{ext}}$ |  |
| $v_{\mathrm{Outflow\_P}}$ | `Outflow_P` | outflow product (P) | $P_{\mathrm{ext}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{inflow\_rate\_S}}$ | `inflow_rate_S` | inflow rate substrate (S) | $\varnothing \longrightarrow S_{\mathrm{inflow}}$ |  |

The rates of the reactions are:

$$
\begin{aligned}
v_{\mathrm{SIM}} &= \frac{\frac{f_{\mathrm{metabolism}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli} \cdot \mathrm{SIM}_{\mathrm{Vmax}}}{\mathrm{SIM}_{\mathrm{Km\_S}}} \cdot \mathopen{}\left(S_{\mathrm{ext}} - S\right)}{1 + \frac{S_{\mathrm{ext}}}{\mathrm{SIM}_{\mathrm{Km\_S}}} + \frac{S}{\mathrm{SIM}_{\mathrm{Km\_S}}}} \\[1ex]
v_{\mathrm{PEX}} &= \frac{\frac{f_{\mathrm{metabolism}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli} \cdot \mathrm{PEX}_{\mathrm{Vmax}}}{\mathrm{PEX}_{\mathrm{Km\_P}}} \cdot \mathopen{}\left(P - P_{\mathrm{ext}}\right)}{1 + \frac{P_{\mathrm{ext}}}{\mathrm{PEX}_{\mathrm{Km\_P}}} + \frac{P}{\mathrm{PEX}_{\mathrm{Km\_P}}}} \\[1ex]
v_{\mathrm{S2PT}} &= f_{\mathrm{metabolism}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli} \cdot \mathrm{protein} \cdot \mathrm{S2PT}_{\mathrm{Vmax}} \cdot \frac{S}{S + \mathrm{S2PT}_{\mathrm{Km\_S}}} \\[1ex]
v_{\mathrm{TDETOX}} &= f_{\mathrm{metabolism}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli} \cdot \mathrm{TDETOX}_{\mathrm{Vmax}} \cdot \frac{T}{T + \mathrm{TDETOX}_{\mathrm{Km\_T}}} \\[1ex]
v_{\mathrm{BODY2LIVER\_S}} &= f_{\mathrm{tpm}} \cdot \mathrm{BODY2LIVER}_{\mathrm{S\_flux}} \\[1ex]
v_{\mathrm{LIVER2BODY\_S}} &= f_{\mathrm{tpm}} \cdot \mathrm{LIVER2BODY}_{\mathrm{S\_flux}} \\[1ex]
v_{\mathrm{BODY2LIVER\_P}} &= f_{\mathrm{tpm}} \cdot \mathrm{BODY2LIVER}_{\mathrm{P\_flux}} \\[1ex]
v_{\mathrm{LIVER2BODY\_P}} &= f_{\mathrm{tpm}} \cdot \mathrm{LIVER2BODY}_{\mathrm{P\_flux}} \\[1ex]
v_{\mathrm{Inflow\_S}} &= \mathrm{Qli} \cdot S_{\mathrm{inflow}} \\[1ex]
v_{\mathrm{Outflow\_S}} &= \mathrm{Qli} \cdot S_{\mathrm{ext}} \\[1ex]
v_{\mathrm{Inflow\_P}} &= \mathrm{Qli} \cdot P_{\mathrm{inflow}} \\[1ex]
v_{\mathrm{Outflow\_P}} &= \mathrm{Qli} \cdot P_{\mathrm{ext}} \\[1ex]
v_{\mathrm{inflow\_rate\_S}} &= k_{\mathrm{inflow\_S}}
\end{aligned}
$$

## ODE system

The states change in time with the rates of the reactions and the rate rules:

$$
\begin{aligned}
\frac{\mathrm{d} S_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{1}{\mathrm{Vext}} \Bigl( -v_{\mathrm{SIM}} + v_{\mathrm{BODY2LIVER\_S}} - v_{\mathrm{LIVER2BODY\_S}} + v_{\mathrm{Inflow\_S}} \\
&\quad {} - v_{\mathrm{Outflow\_S}} \Bigr) \\[1ex]
\frac{\mathrm{d} P_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{1}{\mathrm{Vext}} \Bigl( v_{\mathrm{PEX}} + v_{\mathrm{BODY2LIVER\_P}} - v_{\mathrm{LIVER2BODY\_P}} + v_{\mathrm{Inflow\_P}} \\
&\quad {} - v_{\mathrm{Outflow\_P}} \Bigr) \\[1ex]
\frac{\mathrm{d} S}{\mathrm{d} t} &= \frac{v_{\mathrm{SIM}} - v_{\mathrm{S2PT}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} P}{\mathrm{d} t} &= \frac{-v_{\mathrm{PEX}} + v_{\mathrm{S2PT}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} T}{\mathrm{d} t} &= \frac{v_{\mathrm{S2PT}} - v_{\mathrm{TDETOX}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{tsim}}{\mathrm{d} t} &= 1 \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{necrosis}}{\mathrm{d} t} &= \mathrm{necrosis}_{\mathrm{k}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{necrosis}_{\mathrm{trigger}} \qquad \text{(rate rule)}
\end{aligned}
$$

## Unsupported constructs

The model uses constructs which the ODE system does not express:

- distrib function `protein_random`
