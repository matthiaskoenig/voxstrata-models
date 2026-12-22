# model for icg elimination by the liver

Model `icg_liver`, SBML Level 3 Version 2, read from icg\_liver.xml, written by sbmlsim-core 0.105.0.

Model for icg elimination by the liver

Description

Model for hepatic elimination of indocyanine green encoded in SBML format.

Assumptions:

icg is only metabolized in the liver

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
| $\mathrm{Vli}$ | `Vli` | liver | $1.5$ | l | ✓ |
| $\mathrm{Vbi}$ | `Vbi` | bile | $0.0507142857142857$ | l | ✓ |
| $\mathrm{Vfeces}$ | `Vfeces` | feces | $1$ | l | ✓ |
| $\mathrm{Vbil}$ | `Vbil` | bilirubin compartment | $1$ | l | ✓ |
| $\mathrm{Vvoxel}$ | `Vvoxel` | reference liver voxel volume | $5.55071428571429$ | l | ✓ |

## Species

| Symbol | Id | Name | Compartment | Value | Unit | Properties |
| --- | --- | --- | --- | --- | --- | --- |
| $\mathrm{icg}_{\mathrm{ext}}$ | `icg_ext` | icg (plasma) | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $\mathrm{icg}$ | `icg` | icg (liver) | $\mathrm{Vli}$ | $0$ | mmol/l | concentration |
| $\mathrm{icg}_{\mathrm{bi}}$ | `icg_bi` | icg (bile) | $\mathrm{Vbi}$ | $0$ | mmol/l | concentration |
| $\mathrm{icg}_{\mathrm{feces}}$ | `icg_feces` | icg (feces) | $\mathrm{Vfeces}$ |  | mmol | amount |
| $\mathrm{bil}_{\mathrm{ext}}$ | `bil_ext` | bilirubin (extern) | $\mathrm{Vbil}$ | $0.01$ | mmol/l | concentration, boundary |

## Parameters

| Symbol | Id | Name | Value | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $f_{\mathrm{tpm}}$ | `f_tpm` | global flag for porous media modifications | $0$ | \- | ✓ |
| $\mathrm{LIVER2BILE}_{\mathrm{icg\_flux}}$ | `LIVER2BILE_icg_flux` | value for out solute flux from pm simulation | $0$ | mmol/min | ✓ |
| $\mathrm{ICGIM}_{\mathrm{Vmax}}$ | `ICGIM_Vmax` | Vmax for icg import | $0.0369598840327503$ | mmol/min/l | ✓ |
| $\mathrm{ICGIM}_{\mathrm{Km}}$ | `ICGIM_Km` | Km icg of icg import | $0.021659178617926$ | mmol/l | ✓ |
| $\mathrm{ICGIM}_{\mathrm{ki\_bil}}$ | `ICGIM_ki_bil` | Ki bilirubin of icg import | $0.02$ | mmol/l | ✓ |
| $f_{\mathrm{oatp1b3}}$ | `f_oatp1b3` | scaling factor protein amount | $1$ | \- | ✓ |
| $\mathrm{ICGLI2CA}_{\mathrm{Vmax}}$ | `ICGLI2CA_Vmax` | Vmax bile export icg | $0.000943672769975891$ | mmol/min/l | ✓ |
| $\mathrm{ICGLI2CA}_{\mathrm{Km}}$ | `ICGLI2CA_Km` | Km bile export icg | $0.012388659243625$ | mmol/l | ✓ |
| $\mathrm{ICGLI2BI}_{\mathrm{Vmax}}$ | `ICGLI2BI_Vmax` | Vmax bile transport icg | $0.000114596604507925$ | 1/min | ✓ |
| $\mathrm{BODY2LIVER}_{\mathrm{icg\_flux}}$ | `BODY2LIVER_icg_flux` | BODY2LIVER\_icg\_flux | $0$ | mmol/min | ✓ |
| $\mathrm{LIVER2BODY}_{\mathrm{icg\_flux}}$ | `LIVER2BODY_icg_flux` | LIVER2BODY\_icg\_flux | $0$ | mmol/min | ✓ |
| $f_{\mathrm{voxel\_ext}}$ | `f_voxel_ext` | Vext relative to reference voxel volume |  | \- |  |
| $f_{\mathrm{voxel\_tissue}}$ | `f_voxel_tissue` | Vli relative to reference voxel volume |  | \- |  |
| $f_{\mathrm{voxel\_bile}}$ | `f_voxel_bile` | Vbi relative to reference voxel volume |  | \- |  |
| $\mathrm{LIVER2BILE}_{\mathrm{icg\_flux\_ref}}$ | `LIVER2BILE_icg_flux_ref` | value for out solute flux from pm simulation at reference voxel size | $0$ | mmol/min | ✓ |
| $\mathrm{BODY2LIVER}_{\mathrm{icg\_flux\_ref}}$ | `BODY2LIVER_icg_flux_ref` | BODY2LIVER\_icg\_flux at reference voxel size | $0$ | mmol/min | ✓ |
| $\mathrm{LIVER2BODY}_{\mathrm{icg\_flux\_ref}}$ | `LIVER2BODY_icg_flux_ref` | LIVER2BODY\_icg\_flux at reference voxel size | $0$ | mmol/min | ✓ |

## Initial values and assignment rules

The model starts with these values at $t = 0$.

$$
\begin{aligned}
\mathrm{Vext} &= 4 \cdot \frac{\mathrm{Vvoxel}}{5.55071428571429} \\[1ex]
\mathrm{Vli} &= 1.5 \cdot \frac{\mathrm{Vvoxel}}{5.55071428571429} \\[1ex]
\mathrm{Vbi} &= 0.0507142857142857 \cdot \frac{\mathrm{Vvoxel}}{5.55071428571429} \\[1ex]
\mathrm{Vfeces} &= 1 \cdot \frac{\mathrm{Vvoxel}}{5.55071428571429} \\[1ex]
\mathrm{Vbil} &= 1 \cdot \frac{\mathrm{Vvoxel}}{5.55071428571429} \\[1ex]
\mathrm{icg}_{\mathrm{ext}} &= 0 \\[1ex]
\mathrm{icg} &= 0 \\[1ex]
\mathrm{icg}_{\mathrm{bi}} &= 0 \\[1ex]
\mathrm{icg}_{\mathrm{feces}} &= 0 \cdot \mathrm{Vfeces} \\[1ex]
\mathrm{LIVER2BILE}_{\mathrm{icg\_flux}} &= \mathrm{LIVER2BILE}_{\mathrm{icg\_flux\_ref}} \cdot \frac{\mathrm{Vvoxel}}{5.55071428571429} \\[1ex]
\mathrm{BODY2LIVER}_{\mathrm{icg\_flux}} &= \mathrm{BODY2LIVER}_{\mathrm{icg\_flux\_ref}} \cdot \frac{\mathrm{Vvoxel}}{5.55071428571429} \\[1ex]
\mathrm{LIVER2BODY}_{\mathrm{icg\_flux}} &= \mathrm{LIVER2BODY}_{\mathrm{icg\_flux\_ref}} \cdot \frac{\mathrm{Vvoxel}}{5.55071428571429}
\end{aligned}
$$

The assignment rules hold at every time $t$:

$$
\begin{aligned}
f_{\mathrm{voxel\_ext}} &= \frac{\mathrm{Vext}}{\mathrm{Vvoxel}} \\[1ex]
f_{\mathrm{voxel\_tissue}} &= \frac{\mathrm{Vli}}{\mathrm{Vvoxel}} \\[1ex]
f_{\mathrm{voxel\_bile}} &= \frac{\mathrm{Vbi}}{\mathrm{Vvoxel}}
\end{aligned}
$$

## Reactions

| Rate | Id | Name | Equation | Modifiers |
| --- | --- | --- | --- | --- |
| $v_{\mathrm{ICGIM}}$ | `ICGIM` | ICG import | $\mathrm{icg}_{\mathrm{ext}} \longrightarrow \mathrm{icg}$ | $\mathrm{bil}_{\mathrm{ext}}$ |
| $v_{\mathrm{ICGLI2CA}}$ | `ICGLI2CA` | ICG export (bile) | $\mathrm{icg} \longrightarrow \mathrm{icg}_{\mathrm{bi}}$ |  |
| $v_{\mathrm{ICGLI2BI}}$ | `ICGLI2BI` | ICG bile transport | $\mathrm{icg}_{\mathrm{bi}} \longrightarrow \mathrm{icg}_{\mathrm{feces}}$ |  |
| $v_{\mathrm{BODY2LIVER\_icg}}$ | `BODY2LIVER_icg` | BODY2LIVER\_icg | $\varnothing \longrightarrow \mathrm{icg}_{\mathrm{ext}}$ |  |
| $v_{\mathrm{LIVER2BODY\_icg}}$ | `LIVER2BODY_icg` | LIVER2BODY\_icg | $\mathrm{icg}_{\mathrm{ext}} \longrightarrow \varnothing$ |  |

The rates of the reactions are:

$$
\begin{aligned}
v_{\mathrm{ICGIM}} &= \frac{f_{\mathrm{oatp1b3}} \cdot \mathrm{ICGIM}_{\mathrm{Vmax}} \cdot \mathrm{Vli} \cdot \mathrm{icg}_{\mathrm{ext}}}{\mathrm{ICGIM}_{\mathrm{Km}} \cdot \mathopen{}\left(1 + \frac{\mathrm{bil}_{\mathrm{ext}}}{\mathrm{ICGIM}_{\mathrm{ki\_bil}}}\right) + \mathrm{icg}_{\mathrm{ext}}} \\[1ex]
v_{\mathrm{ICGLI2CA}} &= \frac{\mathrm{ICGLI2CA}_{\mathrm{Vmax}} \cdot \mathrm{Vli} \cdot \mathrm{icg}}{\mathrm{ICGLI2CA}_{\mathrm{Km}} + \mathrm{icg}} \\[1ex]
v_{\mathrm{ICGLI2BI}} &= \mathrm{ICGLI2BI}_{\mathrm{Vmax}} \cdot \mathrm{Vli} \cdot \mathrm{icg}_{\mathrm{bi}} \\[1ex]
v_{\mathrm{BODY2LIVER\_icg}} &= f_{\mathrm{tpm}} \cdot \mathrm{BODY2LIVER}_{\mathrm{icg\_flux}} \\[1ex]
v_{\mathrm{LIVER2BODY\_icg}} &= f_{\mathrm{tpm}} \cdot \mathrm{LIVER2BODY}_{\mathrm{icg\_flux}}
\end{aligned}
$$

## ODE system

The states change in time with the rates of the reactions:

$$
\begin{aligned}
\frac{\mathrm{d} \,\mathrm{icg}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{ICGIM}} + v_{\mathrm{BODY2LIVER\_icg}} - v_{\mathrm{LIVER2BODY\_icg}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{icg}}{\mathrm{d} t} &= \frac{v_{\mathrm{ICGIM}} - v_{\mathrm{ICGLI2CA}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{icg}_{\mathrm{bi}}}{\mathrm{d} t} &= \frac{v_{\mathrm{ICGLI2CA}} - v_{\mathrm{ICGLI2BI}}}{\mathrm{Vbi}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{icg}_{\mathrm{feces}}}{\mathrm{d} t} &= v_{\mathrm{ICGLI2BI}}
\end{aligned}
$$
