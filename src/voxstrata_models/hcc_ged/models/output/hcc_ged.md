# Exclusive HCC patch imaged with gadoxetate under vascular lenvatinib

Model `hcc_ged`, SBML Level 3 Version 2, read from hcc\_ged.xml, written by sbmlsim-core 0.91.1.

The host supplies free lenvatinib and gadoxetate in porous blood (mM). Biliary gadoxetate collects in each voxel's own bile compartment, which stays closed unless the host drains it through a bile field; the exclusive coupling takes no bile field, so it does not. State codes 0 to 4 indicate liver, sensitive tumor, resistant tumor, retained debris and vacancy; only the first three transport gadoxetate. Viable tumor scales its sinusoidal uptake by ged\_tumor\_uptake and its canalicular excretion by ged\_tumor\_excretion, both relative to healthy liver. The transferred thyroid cancer fit TUMOR\_20261212\_054625\_\_c7ce7 (run 0) remains illustrative for HCC, and the gadoxetate capacities are the adopted pkdb\_models liver fit; neither is an HCC calibration. is illustrative for HCC. The content of this model has been carefully created in a manual research effort. ## Terms of use Copyright © 2026 Matthias König.

This work is licensed under a Creative Commons Attribution-ShareAlike 4.0 International License. Redistribution and use of any part of this model, with or without modification, are permitted provided that the following conditions are met: - Redistributions of this SBML file must retain the above copyright notice, this list of conditions and the following disclaimer. - Redistributions in a different form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution. This model is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

## Units

| Time | Substance | Extent | Volume | Area | Length |
| --- | --- | --- | --- | --- | --- |
| min | mmol | mmol | l | m<sup>2</sup> | m |

## Compartments

| Symbol | Id | Name | Size | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $\mathrm{Vvoxel}$ | `Vvoxel` | whole liver voxel volume | $10^{-9}$ | l | ✓ |
| $\mathrm{Vblood}$ | `Vblood` | fixed porous blood volume | $2 \times 10^{-10}$ | l | ✓ |
| $\mathrm{Vli}$ | `Vli` | replaceable patch volume | $8 \times 10^{-10}$ | l | ✓ |
| $\mathrm{Vbi}$ | `Vbi` | bile | $0.0507142857142857$ | l | ✓ |

## Species

| Symbol | Id | Name | Compartment | Value | Unit | Properties |
| --- | --- | --- | --- | --- | --- | --- |
| $\mathrm{lvn}_{\mathrm{ext}}$ | `lvn_ext` | free lenvatinib in porous blood | $\mathrm{Vblood}$ | $0$ | mmol/l | concentration |
| $\mathrm{ged}_{\mathrm{ext}}$ | `ged_ext` | free Gd-EOB-DTPA in porous blood | $\mathrm{Vblood}$ | $0$ | mmol/l | concentration |
| $\mathrm{ged}$ | `ged` | Gd-EOB-DTPA (hepatocyte) | $\mathrm{Vli}$ | $0$ | mmol/l | concentration |
| $\mathrm{ged}_{\mathrm{bi}}$ | `ged_bi` | Gd-EOB-DTPA (bile) | $\mathrm{Vbi}$ | $0$ | mmol/l | concentration |

## Parameters

| Symbol | Id | Name | Value | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $\varphi_{\mathrm{ext}}$ | `phi_ext` | blood porosity outside resolved vessel lumen | $0.2$ | \- | ✓ |
| $\mathrm{kg}_{\mathrm{tumor}}$ | `kg_tumor` | tumor growth rate constant | $1.9958180572443 \times 10^{-6}$ | 1/min | ✓ |
| $\mathrm{kd}_{\mathrm{tumor}}$ | `kd_tumor` | maximum sensitive kill rate constant | $0.000286510906473574$ | 1/min | ✓ |
| $k_{\mathrm{clear\_tumor}}$ | `k_clear_tumor` | dead tumor clearance rate constant | $2.26434506495311 \times 10^{-5}$ | 1/min | ✓ |
| $\mathrm{Emax}_{\mathrm{growth\_tumor}}$ | `Emax_growth_tumor` | maximum inhibition of resistant growth | $3.34019542124883$ | \- | ✓ |
| $\mathrm{IC50}_{\mathrm{lvn}}$ | `IC50_lvn` | free lenvatinib concentration at half inhibition | $4 \times 10^{-6}$ | mmol/l | ✓ |
| $\mathrm{state}_{\mathrm{code}}$ | `state_code` | patch identity supplied by the host | $0$ | \- | ✓ |
| $k_{\mathrm{resistance\_tumor}}$ | `k_resistance_tumor` | sensitive to resistant switch rate | $0$ | 1/min | ✓ |
| $\mathrm{integral}_{\mathrm{hazard\_sensitive\_divide}}$ | `integral_hazard_sensitive_divide` | integrated hazard sensitive divide | $0$ | \- |  |
| $\mathrm{integral}_{\mathrm{hazard\_sensitive\_death}}$ | `integral_hazard_sensitive_death` | integrated hazard sensitive death | $0$ | \- |  |
| $\mathrm{integral}_{\mathrm{hazard\_sensitive\_resistance}}$ | `integral_hazard_sensitive_resistance` | integrated hazard sensitive resistance | $0$ | \- |  |
| $\mathrm{integral}_{\mathrm{hazard\_resistant\_divide}}$ | `integral_hazard_resistant_divide` | integrated hazard resistant divide | $0$ | \- |  |
| $\mathrm{integral}_{\mathrm{hazard\_resistant\_death}}$ | `integral_hazard_resistant_death` | integrated hazard resistant death | $0$ | \- |  |
| $\mathrm{integral}_{\mathrm{hazard\_clear\_dead}}$ | `integral_hazard_clear_dead` | integrated hazard clear dead | $0$ | \- |  |
| $\mathrm{tissue}_{\mathrm{fraction}}$ | `tissue_fraction` | initial fraction outside resolved vessel lumen | $1$ | \- | ✓ |
| $f_{\mathrm{metabolism}}$ | `f_metabolism` | relative hepatic transport activity | $1$ | \- | ✓ |
| $\mathrm{fu}_{\mathrm{ged}}$ | `fu_ged` | fraction of plasma gadoxetate unbound (vanBeers2012) | $0.9$ | \- | ✓ |
| $f_{\mathrm{OATP1B3\_OATP1B1}}$ | `f_OATP1B3_OATP1B1` | OATP1B3 to OATP1B1 Vmax ratio | $0.670110759493671$ | \- | ✓ |
| $\mathrm{GEDIM}_{\mathrm{OATP1B1\_Vmax}}$ | `GEDIM_OATP1B1_Vmax` | Vmax for gadoxetate transport via OATP1B1 | $0.601991717446819$ | mmol/min/l | ✓ |
| $\mathrm{GEDIM}_{\mathrm{OATP1B1\_Km\_ged}}$ | `GEDIM_OATP1B1_Km_ged` | Km for gadoxetate transport via OATP1B1 | $1.17$ | mmol/l | ✓ |
| $\mathrm{GEDIM}_{\mathrm{OATP1B3\_Vmax}}$ | `GEDIM_OATP1B3_Vmax` | Vmax for gadoxetate transport via OATP1B3 |  | mmol/min/l |  |
| $\mathrm{GEDIM}_{\mathrm{OATP1B3\_Km\_ged}}$ | `GEDIM_OATP1B3_Km_ged` | Km for gadoxetate transport via OATP1B3 | $0.532$ | mmol/l | ✓ |
| $\mathrm{GEDEX2PL}_{\mathrm{k}}$ | `GEDEX2PL_k` | Vmax for gadoxetate transport via MRP3 | $0.219859764067861$ | mmol/min/l | ✓ |
| $\mathrm{GEDEX2PL}_{\mathrm{Km\_ged}}$ | `GEDEX2PL_Km_ged` | Km for gadoxetate transport via MRP3 | $1.8$ | mmol/l | ✓ |
| $\mathrm{GEDEX}_{\mathrm{k}}$ | `GEDEX_k` | Vmax for gadoxetate transport via MRP2 | $0.0174707387272233$ | mmol/min/l | ✓ |
| $\mathrm{GEDEX}_{\mathrm{Km\_ged}}$ | `GEDEX_Km_ged` | Km for gadoxetate transport via MRP2 | $1$ | mmol/l | ✓ |
| $\mathrm{ged}_{\mathrm{tumor\_uptake}}$ | `ged_tumor_uptake` | gadoxetate uptake of viable tumor relative to liver | $3$ | \- | ✓ |
| $\mathrm{ged}_{\mathrm{tumor\_excretion}}$ | `ged_tumor_excretion` | biliary gadoxetate excretion of viable tumor relative to liver | $1$ | \- | ✓ |
| $f_{\mathrm{bile\_tissue}}$ | `f_bile_tissue` | canalicular share of the patch's tissue | $0.0338095238095238$ | \- | ✓ |
| $I_{\mathrm{lvn}}$ | `I_lvn` | kinase inhibition |  | \- |  |
| $\mathrm{net}_{\mathrm{resistant}}$ | `net_resistant` | unrestricted resistant net growth rate constant |  | 1/min |  |
| $f_{\mathrm{voxel\_tissue}}$ | `f_voxel_tissue` | replaceable fraction of voxel |  | \- |  |
| $\mathrm{is}_{\mathrm{liver}}$ | `is_liver` | indicator for liver |  | \- |  |
| $f_{\mathrm{voxel\_liver}}$ | `f_voxel_liver` | whole voxel fraction for liver |  | \- |  |
| $\mathrm{is}_{\mathrm{sensitive}}$ | `is_sensitive` | indicator for sensitive |  | \- |  |
| $f_{\mathrm{voxel\_sensitive}}$ | `f_voxel_sensitive` | whole voxel fraction for sensitive |  | \- |  |
| $\mathrm{is}_{\mathrm{resistant}}$ | `is_resistant` | indicator for resistant |  | \- |  |
| $f_{\mathrm{voxel\_resistant}}$ | `f_voxel_resistant` | whole voxel fraction for resistant |  | \- |  |
| $\mathrm{is}_{\mathrm{dead}}$ | `is_dead` | indicator for dead |  | \- |  |
| $f_{\mathrm{voxel\_dead}}$ | `f_voxel_dead` | whole voxel fraction for dead |  | \- |  |
| $\mathrm{is}_{\mathrm{vacant}}$ | `is_vacant` | indicator for vacant |  | \- |  |
| $f_{\mathrm{voxel\_vacant}}$ | `f_voxel_vacant` | whole voxel fraction for vacant |  | \- |  |
| $\mathrm{hazard}_{\mathrm{sensitive\_divide}}$ | `hazard_sensitive_divide` | hazard sensitive divide |  | 1/min |  |
| $\mathrm{hazard}_{\mathrm{sensitive\_death}}$ | `hazard_sensitive_death` | hazard sensitive death |  | 1/min |  |
| $\mathrm{hazard}_{\mathrm{sensitive\_resistance}}$ | `hazard_sensitive_resistance` | hazard sensitive resistance |  | 1/min |  |
| $\mathrm{hazard}_{\mathrm{resistant\_divide}}$ | `hazard_resistant_divide` | hazard resistant divide |  | 1/min |  |
| $\mathrm{hazard}_{\mathrm{resistant\_death}}$ | `hazard_resistant_death` | hazard resistant death |  | 1/min |  |
| $\mathrm{hazard}_{\mathrm{clear\_dead}}$ | `hazard_clear_dead` | hazard clear dead |  | 1/min |  |
| $f_{\mathrm{voxel\_blood}}$ | `f_voxel_blood` | porous blood fraction |  | \- |  |
| $f_{\mathrm{voxel\_lumen}}$ | `f_voxel_lumen` | resolved vessel lumen fraction |  | \- |  |
| $\mathrm{Vinterstitial}$ | `Vinterstitial` | fluid volume replacing cleared debris |  | l |  |
| $f_{\mathrm{voxel\_bile}}$ | `f_voxel_bile` | canalicular share of the voxel |  | \- |  |
| $f_{\mathrm{viable}}$ | `f_viable` | transport-competent share of the patch identity |  | \- |  |
| $f_{\mathrm{tumor\_identity}}$ | `f_tumor_identity` | viable tumor share of the patch identity |  | \- |  |
| $f_{\mathrm{OATP1B1}}$ | `f_OATP1B1` | identity-dependent relative activity of OATP1B1 |  | \- |  |
| $f_{\mathrm{OATP1B3}}$ | `f_OATP1B3` | identity-dependent relative activity of OATP1B3 |  | \- |  |
| $f_{\mathrm{MRP3}}$ | `f_MRP3` | identity-dependent relative activity of MRP3 |  | \- |  |
| $f_{\mathrm{MRP2}}$ | `f_MRP2` | identity-dependent relative activity of MRP2 |  | \- |  |

## Initial values and assignment rules

The model starts with these values at $t = 0$.

$$
\begin{aligned}
\mathrm{Vblood} &= \varphi_{\mathrm{ext}} \cdot \mathrm{tissue}_{\mathrm{fraction}} \cdot \mathrm{Vvoxel} \\[1ex]
\mathrm{Vli} &= \mathopen{}\left(1 - \varphi_{\mathrm{ext}}\right) \cdot \mathrm{tissue}_{\mathrm{fraction}} \cdot \mathrm{Vvoxel} \\[1ex]
\mathrm{Vbi} &= f_{\mathrm{bile\_tissue}} \cdot \mathopen{}\left(1 - \varphi_{\mathrm{ext}}\right) \cdot \mathrm{tissue}_{\mathrm{fraction}} \cdot \mathrm{Vvoxel} \\[1ex]
\mathrm{ged}_{\mathrm{ext}} &= 0 \\[1ex]
\mathrm{ged} &= 0 \\[1ex]
\mathrm{ged}_{\mathrm{bi}} &= 0 \\[1ex]
\mathrm{integral}_{\mathrm{hazard\_sensitive\_divide}} &= 0 \\[1ex]
\mathrm{integral}_{\mathrm{hazard\_sensitive\_death}} &= 0 \\[1ex]
\mathrm{integral}_{\mathrm{hazard\_sensitive\_resistance}} &= 0 \\[1ex]
\mathrm{integral}_{\mathrm{hazard\_resistant\_divide}} &= 0 \\[1ex]
\mathrm{integral}_{\mathrm{hazard\_resistant\_death}} &= 0 \\[1ex]
\mathrm{integral}_{\mathrm{hazard\_clear\_dead}} &= 0
\end{aligned}
$$

The assignment rules hold at every time $t$:

$$
\begin{aligned}
I_{\mathrm{lvn}} &= \frac{\mathrm{lvn}_{\mathrm{ext}}}{\mathrm{lvn}_{\mathrm{ext}} + \mathrm{IC50}_{\mathrm{lvn}}} \\[1ex]
\mathrm{net}_{\mathrm{resistant}} &= \mathrm{kg}_{\mathrm{tumor}} \cdot \mathopen{}\left(1 - \mathrm{Emax}_{\mathrm{growth\_tumor}} \cdot I_{\mathrm{lvn}}\right) \\[1ex]
f_{\mathrm{voxel\_tissue}} &= \frac{\mathrm{Vli}}{\mathrm{Vvoxel}} \\[1ex]
\mathrm{is}_{\mathrm{liver}} &= \begin{cases} 1 & \text{if } \mathrm{state}_{\mathrm{code}} = 0 \\ 0 & \text{otherwise} \end{cases} \\[1ex]
f_{\mathrm{voxel\_liver}} &= f_{\mathrm{voxel\_tissue}} \cdot \mathrm{is}_{\mathrm{liver}} \\[1ex]
\mathrm{is}_{\mathrm{sensitive}} &= \begin{cases} 1 & \text{if } \mathrm{state}_{\mathrm{code}} = 1 \\ 0 & \text{otherwise} \end{cases} \\[1ex]
f_{\mathrm{voxel\_sensitive}} &= f_{\mathrm{voxel\_tissue}} \cdot \mathrm{is}_{\mathrm{sensitive}} \\[1ex]
\mathrm{is}_{\mathrm{resistant}} &= \begin{cases} 1 & \text{if } \mathrm{state}_{\mathrm{code}} = 2 \\ 0 & \text{otherwise} \end{cases} \\[1ex]
f_{\mathrm{voxel\_resistant}} &= f_{\mathrm{voxel\_tissue}} \cdot \mathrm{is}_{\mathrm{resistant}} \\[1ex]
\mathrm{is}_{\mathrm{dead}} &= \begin{cases} 1 & \text{if } \mathrm{state}_{\mathrm{code}} = 3 \\ 0 & \text{otherwise} \end{cases} \\[1ex]
f_{\mathrm{voxel\_dead}} &= f_{\mathrm{voxel\_tissue}} \cdot \mathrm{is}_{\mathrm{dead}} \\[1ex]
\mathrm{is}_{\mathrm{vacant}} &= \begin{cases} 1 & \text{if } \mathrm{state}_{\mathrm{code}} = 4 \\ 0 & \text{otherwise} \end{cases} \\[1ex]
f_{\mathrm{voxel\_vacant}} &= f_{\mathrm{voxel\_tissue}} \cdot \mathrm{is}_{\mathrm{vacant}} \\[1ex]
\mathrm{hazard}_{\mathrm{sensitive\_divide}} &= \mathrm{kg}_{\mathrm{tumor}} \\[1ex]
\mathrm{hazard}_{\mathrm{sensitive\_death}} &= \mathrm{kd}_{\mathrm{tumor}} \cdot I_{\mathrm{lvn}} \\[1ex]
\mathrm{hazard}_{\mathrm{sensitive\_resistance}} &= k_{\mathrm{resistance\_tumor}} \\[1ex]
\mathrm{hazard}_{\mathrm{resistant\_divide}} &= \frac{\mathopen{}\left| \mathrm{net}_{\mathrm{resistant}} \right| + \mathrm{net}_{\mathrm{resistant}}}{2} \\[1ex]
\mathrm{hazard}_{\mathrm{resistant\_death}} &= \frac{\mathopen{}\left| \mathrm{net}_{\mathrm{resistant}} \right| - \mathrm{net}_{\mathrm{resistant}}}{2} \\[1ex]
\mathrm{hazard}_{\mathrm{clear\_dead}} &= k_{\mathrm{clear\_tumor}} \\[1ex]
f_{\mathrm{voxel\_blood}} &= \frac{\mathrm{Vblood}}{\mathrm{Vvoxel}} \\[1ex]
f_{\mathrm{voxel\_lumen}} &= 1 - \frac{\mathrm{Vblood} + \mathrm{Vli}}{\mathrm{Vvoxel}} \\[1ex]
\mathrm{Vinterstitial} &= \mathrm{Vli} \cdot \mathrm{is}_{\mathrm{vacant}} \\[1ex]
\mathrm{GEDIM}_{\mathrm{OATP1B3\_Vmax}} &= f_{\mathrm{OATP1B3\_OATP1B1}} \cdot \mathrm{GEDIM}_{\mathrm{OATP1B1\_Vmax}} \\[1ex]
f_{\mathrm{voxel\_bile}} &= \frac{\mathrm{Vbi}}{\mathrm{Vvoxel}} \\[1ex]
f_{\mathrm{viable}} &= \mathrm{is}_{\mathrm{liver}} + \mathrm{is}_{\mathrm{sensitive}} + \mathrm{is}_{\mathrm{resistant}} \\[1ex]
f_{\mathrm{tumor\_identity}} &= \mathrm{is}_{\mathrm{sensitive}} + \mathrm{is}_{\mathrm{resistant}} \\[1ex]
f_{\mathrm{OATP1B1}} &= f_{\mathrm{viable}} \cdot \mathopen{}\left(1 + \mathopen{}\left(\mathrm{ged}_{\mathrm{tumor\_uptake}} - 1\right) \cdot f_{\mathrm{tumor\_identity}}\right) \\[1ex]
f_{\mathrm{OATP1B3}} &= f_{\mathrm{viable}} \cdot \mathopen{}\left(1 + \mathopen{}\left(\mathrm{ged}_{\mathrm{tumor\_uptake}} - 1\right) \cdot f_{\mathrm{tumor\_identity}}\right) \\[1ex]
f_{\mathrm{MRP3}} &= f_{\mathrm{viable}} \cdot \mathopen{}\left(1 + \mathopen{}\left(1 - 1\right) \cdot f_{\mathrm{tumor\_identity}}\right) \\[1ex]
f_{\mathrm{MRP2}} &= f_{\mathrm{viable}} \cdot \mathopen{}\left(1 + \mathopen{}\left(\mathrm{ged}_{\mathrm{tumor\_excretion}} - 1\right) \cdot f_{\mathrm{tumor\_identity}}\right)
\end{aligned}
$$

## Reactions

| Rate | Id | Name | Equation |
| --- | --- | --- | --- |
| $v_{\mathrm{GEDIM\_OATP1B1}}$ | `GEDIM_OATP1B1` | OATP1B1 | $\mathrm{ged}_{\mathrm{ext}} \longrightarrow \mathrm{ged}$ |
| $v_{\mathrm{GEDIM\_OATP1B3}}$ | `GEDIM_OATP1B3` | OATP1B3 | $\mathrm{ged}_{\mathrm{ext}} \longrightarrow \mathrm{ged}$ |
| $v_{\mathrm{GEDEX2PL}}$ | `GEDEX2PL` | MRP3 | $\mathrm{ged} \longrightarrow \mathrm{ged}_{\mathrm{ext}}$ |
| $v_{\mathrm{GEDEX}}$ | `GEDEX` | MRP2 | $\mathrm{ged} \longrightarrow \mathrm{ged}_{\mathrm{bi}}$ |

The rates of the reactions are:

$$
\begin{aligned}
v_{\mathrm{GEDIM\_OATP1B1}} &= \frac{f_{\mathrm{metabolism}} \cdot f_{\mathrm{OATP1B1}} \cdot \mathrm{GEDIM}_{\mathrm{OATP1B1\_Vmax}} \cdot \mathrm{Vli} \cdot \mathopen{}\left(\mathrm{fu}_{\mathrm{ged}} \cdot \mathrm{ged}_{\mathrm{ext}}\right)}{\mathrm{fu}_{\mathrm{ged}} \cdot \mathrm{ged}_{\mathrm{ext}} + \mathrm{GEDIM}_{\mathrm{OATP1B1\_Km\_ged}}} \\[1ex]
v_{\mathrm{GEDIM\_OATP1B3}} &= \frac{f_{\mathrm{metabolism}} \cdot f_{\mathrm{OATP1B3}} \cdot \mathrm{GEDIM}_{\mathrm{OATP1B3\_Vmax}} \cdot \mathrm{Vli} \cdot \mathopen{}\left(\mathrm{fu}_{\mathrm{ged}} \cdot \mathrm{ged}_{\mathrm{ext}}\right)}{\mathrm{fu}_{\mathrm{ged}} \cdot \mathrm{ged}_{\mathrm{ext}} + \mathrm{GEDIM}_{\mathrm{OATP1B3\_Km\_ged}}} \\[1ex]
v_{\mathrm{GEDEX2PL}} &= \frac{f_{\mathrm{metabolism}} \cdot f_{\mathrm{MRP3}} \cdot \mathrm{GEDEX2PL}_{\mathrm{k}} \cdot \mathrm{Vli} \cdot \mathrm{ged}}{\mathrm{ged} + \mathrm{GEDEX2PL}_{\mathrm{Km\_ged}}} \\[1ex]
v_{\mathrm{GEDEX}} &= \frac{f_{\mathrm{metabolism}} \cdot f_{\mathrm{MRP2}} \cdot \mathrm{GEDEX}_{\mathrm{k}} \cdot \mathrm{Vli} \cdot \mathrm{ged}}{\mathrm{ged} + \mathrm{GEDEX}_{\mathrm{Km\_ged}}}
\end{aligned}
$$

## ODE system

The states change in time with the rates of the reactions and the rate rules:

$$
\begin{aligned}
\frac{\mathrm{d} \,\mathrm{ged}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{GEDIM\_OATP1B1}} - v_{\mathrm{GEDIM\_OATP1B3}} + v_{\mathrm{GEDEX2PL}}}{\mathrm{Vblood}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ged}}{\mathrm{d} t} &= \frac{v_{\mathrm{GEDIM\_OATP1B1}} + v_{\mathrm{GEDIM\_OATP1B3}} - v_{\mathrm{GEDEX2PL}} - v_{\mathrm{GEDEX}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ged}_{\mathrm{bi}}}{\mathrm{d} t} &= \frac{v_{\mathrm{GEDEX}}}{\mathrm{Vbi}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{integral}_{\mathrm{hazard\_sensitive\_divide}}}{\mathrm{d} t} &= \mathrm{hazard}_{\mathrm{sensitive\_divide}} \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{integral}_{\mathrm{hazard\_sensitive\_death}}}{\mathrm{d} t} &= \mathrm{hazard}_{\mathrm{sensitive\_death}} \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{integral}_{\mathrm{hazard\_sensitive\_resistance}}}{\mathrm{d} t} &= \mathrm{hazard}_{\mathrm{sensitive\_resistance}} \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{integral}_{\mathrm{hazard\_resistant\_divide}}}{\mathrm{d} t} &= \mathrm{hazard}_{\mathrm{resistant\_divide}} \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{integral}_{\mathrm{hazard\_resistant\_death}}}{\mathrm{d} t} &= \mathrm{hazard}_{\mathrm{resistant\_death}} \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{integral}_{\mathrm{hazard\_clear\_dead}}}{\mathrm{d} t} &= \mathrm{hazard}_{\mathrm{clear\_dead}} \qquad \text{(rate rule)}
\end{aligned}
$$
