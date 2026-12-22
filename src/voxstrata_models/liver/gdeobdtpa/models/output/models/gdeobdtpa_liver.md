# Hepatic transport of Gd-EOB-DTPA with a finite bile phase

Model `gdeobdtpa_liver`, SBML Level 3 Version 2, read from gdeobdtpa\_liver.xml, written by sbmlsim-core 0.105.0.

Gd-EOB-DTPA (gadoxetate) in a liver voxel

Adapted from the pkdb\_models Gd-EOB-DTPA liver model. OATP1B1 and OATP1B3 take up free gadoxetate from plasma. MRP3 returns it to plasma and MRP2 secretes it into bile. The four irreversible transports use the Michaelis constants of Nassif2012 and Jia2014. The chelate remains intact. The voxel retains biliary gadoxetate until the host transports it through a separate bile field. All phase volumes are host inputs.

Capacities come from the adopted pkdb\_models fit PK\_20261211\_210247\_\_82fd1 (revision 750fbe733f). The factor 2.33 / (73 \* 0.021 \* 0.98) converts each capacity per litre of reference liver to the standalone hepatocyte volume basis.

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
| $\mathrm{Vext}$ | `Vext` | plasma | $1.5$ | l | ✓ |
| $\mathrm{Vli}$ | `Vli` | liver | $1.5$ | l | ✓ |
| $\mathrm{Vbi}$ | `Vbi` | bile | $0.0507142857142857$ | l | ✓ |
| $\mathrm{Vvoxel}$ | `Vvoxel` | reference liver voxel volume | $3.05071428571429$ | l | ✓ |

## Species

| Symbol | Id | Name | Compartment | Value | Unit | Properties |
| --- | --- | --- | --- | --- | --- | --- |
| $\mathrm{ged}_{\mathrm{ext}}$ | `ged_ext` | Gd-EOB-DTPA (plasma) | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $\mathrm{ged}$ | `ged` | Gd-EOB-DTPA (hepatocyte) | $\mathrm{Vli}$ | $0$ | mmol/l | concentration |
| $\mathrm{ged}_{\mathrm{bi}}$ | `ged_bi` | Gd-EOB-DTPA (bile) | $\mathrm{Vbi}$ | $0$ | mmol/l | concentration |

## Parameters

| Symbol | Id | Name | Value | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $f_{\mathrm{metabolism}}$ | `f_metabolism` | relative hepatic transport activity | $1$ | \- | ✓ |
| $\mathrm{fu}_{\mathrm{ged}}$ | `fu_ged` | fraction of plasma gadoxetate unbound (vanBeers2012) | $0.9$ | \- | ✓ |
| $f_{\mathrm{OATP1B3\_OATP1B1}}$ | `f_OATP1B3_OATP1B1` | OATP1B3 to OATP1B1 Vmax ratio | $0.670110759493671$ | \- | ✓ |
| $f_{\mathrm{OATP1B1}}$ | `f_OATP1B1` | relative activity of OATP1B1 | $1$ | \- | ✓ |
| $\mathrm{GEDIM}_{\mathrm{OATP1B1\_Vmax}}$ | `GEDIM_OATP1B1_Vmax` | Vmax for gadoxetate transport via OATP1B1 | $0.601991717446819$ | mmol/min/l | ✓ |
| $\mathrm{GEDIM}_{\mathrm{OATP1B1\_Km\_ged}}$ | `GEDIM_OATP1B1_Km_ged` | Km for gadoxetate transport via OATP1B1 | $1.17$ | mmol/l | ✓ |
| $f_{\mathrm{OATP1B3}}$ | `f_OATP1B3` | relative activity of OATP1B3 | $1$ | \- | ✓ |
| $\mathrm{GEDIM}_{\mathrm{OATP1B3\_Vmax}}$ | `GEDIM_OATP1B3_Vmax` | Vmax for gadoxetate transport via OATP1B3 |  | mmol/min/l |  |
| $\mathrm{GEDIM}_{\mathrm{OATP1B3\_Km\_ged}}$ | `GEDIM_OATP1B3_Km_ged` | Km for gadoxetate transport via OATP1B3 | $0.532$ | mmol/l | ✓ |
| $f_{\mathrm{MRP3}}$ | `f_MRP3` | relative activity of MRP3 | $1$ | \- | ✓ |
| $\mathrm{GEDEX2PL}_{\mathrm{k}}$ | `GEDEX2PL_k` | Vmax for gadoxetate transport via MRP3 | $0.219859764067861$ | mmol/min/l | ✓ |
| $\mathrm{GEDEX2PL}_{\mathrm{Km\_ged}}$ | `GEDEX2PL_Km_ged` | Km for gadoxetate transport via MRP3 | $1.8$ | mmol/l | ✓ |
| $f_{\mathrm{MRP2}}$ | `f_MRP2` | relative activity of MRP2 | $1$ | \- | ✓ |
| $\mathrm{GEDEX}_{\mathrm{k}}$ | `GEDEX_k` | Vmax for gadoxetate transport via MRP2 | $0.0174707387272233$ | mmol/min/l | ✓ |
| $\mathrm{GEDEX}_{\mathrm{Km\_ged}}$ | `GEDEX_Km_ged` | Km for gadoxetate transport via MRP2 | $1$ | mmol/l | ✓ |
| $f_{\mathrm{voxel\_ext}}$ | `f_voxel_ext` | Vext relative to reference voxel volume |  | \- |  |
| $f_{\mathrm{voxel\_tissue}}$ | `f_voxel_tissue` | Vli relative to reference voxel volume |  | \- |  |
| $f_{\mathrm{voxel\_bile}}$ | `f_voxel_bile` | Vbi relative to reference voxel volume |  | \- |  |

## Initial values and assignment rules

The model starts with these values at $t = 0$.

$$
\begin{aligned}
\mathrm{Vext} &= 1.5 \cdot \frac{\mathrm{Vvoxel}}{3.05071428571429} \\[1ex]
\mathrm{Vli} &= 1.5 \cdot \frac{\mathrm{Vvoxel}}{3.05071428571429} \\[1ex]
\mathrm{Vbi} &= 0.0507142857142857 \cdot \frac{\mathrm{Vvoxel}}{3.05071428571429} \\[1ex]
\mathrm{ged}_{\mathrm{ext}} &= 0 \\[1ex]
\mathrm{ged} &= 0 \\[1ex]
\mathrm{ged}_{\mathrm{bi}} &= 0
\end{aligned}
$$

The assignment rules hold at every time $t$:

$$
\begin{aligned}
\mathrm{GEDIM}_{\mathrm{OATP1B3\_Vmax}} &= f_{\mathrm{OATP1B3\_OATP1B1}} \cdot \mathrm{GEDIM}_{\mathrm{OATP1B1\_Vmax}} \\[1ex]
f_{\mathrm{voxel\_ext}} &= \frac{\mathrm{Vext}}{\mathrm{Vvoxel}} \\[1ex]
f_{\mathrm{voxel\_tissue}} &= \frac{\mathrm{Vli}}{\mathrm{Vvoxel}} \\[1ex]
f_{\mathrm{voxel\_bile}} &= \frac{\mathrm{Vbi}}{\mathrm{Vvoxel}}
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

The states change in time with the rates of the reactions:

$$
\begin{aligned}
\frac{\mathrm{d} \,\mathrm{ged}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{GEDIM\_OATP1B1}} - v_{\mathrm{GEDIM\_OATP1B3}} + v_{\mathrm{GEDEX2PL}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ged}}{\mathrm{d} t} &= \frac{v_{\mathrm{GEDIM\_OATP1B1}} + v_{\mathrm{GEDIM\_OATP1B3}} - v_{\mathrm{GEDEX2PL}} - v_{\mathrm{GEDEX}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ged}_{\mathrm{bi}}}{\mathrm{d} t} &= \frac{v_{\mathrm{GEDEX}}}{\mathrm{Vbi}}
\end{aligned}
$$
