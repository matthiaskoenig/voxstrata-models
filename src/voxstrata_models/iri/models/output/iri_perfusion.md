# Model for hepatic ischemia reperfusion injury (IRI)

Model `iri_perfusion`, SBML Level 3 Version 2, read from iri\_perfusion.xml, written by sbmlsim-core 0.92.1.

Phenomenological model for perfusion with hepatic metabolism of relevant for IRI in SBML format.

version: 2

Changelog

version 2

removed ALT and AST from circulation

version 1

initial model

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
| $\mathrm{Vli}$ | `Vli` | liver | $1.5$ | l | ✓ |
| $\mathrm{Vmem}$ | `Vmem` | plasma membrane | $1$ | m<sup>2</sup> | ✓ |
| $\mathrm{Vinflow}$ | `Vinflow` | periportal | $0.1$ | l | ✓ |
| $\mathrm{Vvoxel}$ | `Vvoxel` | reference liver voxel volume | $1.6$ | l | ✓ |

## Species

| Symbol | Id | Name | Compartment | Value | Unit | Properties |
| --- | --- | --- | --- | --- | --- | --- |
| $\mathrm{glc}_{\mathrm{ext}}$ | `glc_ext` | D-glucose (plasma) | $\mathrm{Vext}$ | $5$ | mmol/l | concentration |
| $\mathrm{glc}$ | `glc` | D-glucose (liver) | $\mathrm{Vli}$ | $5$ | mmol/l | concentration |
| $\mathrm{o2}_{\mathrm{ext}}$ | `o2_ext` | dioxygen (plasma) | $\mathrm{Vext}$ | $1.2$ | mmol/l | concentration |
| $o_{2}$ | `o2` | dioxygen (liver) | $\mathrm{Vli}$ | $1.2$ | mmol/l | concentration |
| $\mathrm{lac}_{\mathrm{ext}}$ | `lac_ext` | D-lactate (plasma) | $\mathrm{Vext}$ | $1$ | mmol/l | concentration |
| $\mathrm{lac}$ | `lac` | D-lactate (liver) | $\mathrm{Vli}$ | $1$ | mmol/l | concentration |
| $\mathrm{alt}_{\mathrm{ext}}$ | `alt_ext` | ALT | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $\mathrm{ast}_{\mathrm{ext}}$ | `ast_ext` | AST | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $\mathrm{pyr}$ | `pyr` | D-pyruvate (liver) | $\mathrm{Vli}$ | $0.8$ | mmol/l | concentration |
| $\mathrm{atp}$ | `atp` | ATP (liver) | $\mathrm{Vli}$ | $3$ | mmol/l | concentration |
| $\mathrm{adp}$ | `adp` | ADP | $\mathrm{Vli}$ | $1$ | mmol/l | concentration |
| $\mathrm{nadh}$ | `nadh` | NADH | $\mathrm{Vli}$ | $3.9$ | mmol/l | concentration |
| $\mathrm{nad}$ | `nad` | NAD | $\mathrm{Vli}$ | $0.1$ | mmol/l | concentration |
| $\mathrm{ros}$ | `ros` | reactive oxygen species (ROS) | $\mathrm{Vli}$ | $0$ | mmol/l | concentration |
| $\mathrm{alt}$ | `alt` | ALT (liver) | $\mathrm{Vli}$ | $1$ | mmol/l | concentration |
| $\mathrm{ast}$ | `ast` | AST (liver) | $\mathrm{Vli}$ | $0.7$ | mmol/l | concentration |
| $\mathrm{glc}_{\mathrm{inflow}}$ | `glc_inflow` | glucose (inflow) | $\mathrm{Vinflow}$ | $5$ | mmol/l | concentration, boundary |
| $\mathrm{o2}_{\mathrm{inflow}}$ | `o2_inflow` | oxygen (inflow) | $\mathrm{Vinflow}$ | $1.2$ | mmol/l | concentration, boundary |
| $\mathrm{lac}_{\mathrm{inflow}}$ | `lac_inflow` | lactate (inflow) | $\mathrm{Vinflow}$ | $1$ | mmol/l | concentration, boundary |

## Parameters

| Symbol | Id | Name | Value | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $\mathrm{necrosis}_{\mathrm{atp\_threshold}}$ | `necrosis_atp_threshold` | E50 ATP threshold for necrosis to occur \[mM\] | $0.1$ | mmol/l | ✓ |
| $\mathrm{tsim}$ | `tsim` | simulation time | $0$ | min |  |
| $\mathrm{necrosis}_{\mathrm{k}}$ | `necrosis_k` | rate of the necrosis | $1$ | 1/min | ✓ |
| $\mathrm{necrosis}_{\mathrm{w}}$ | `necrosis_w` | relative width of the ramp of the necrosis trigger | $0.05$ | \- | ✓ |
| $\mathrm{necrosis}$ | `necrosis` | necrosis, dead fraction of the cells \[0, 1\] | $0$ | \- |  |
| $\mathrm{temperature}$ | `temperature` | temperature \[K\] | $310.15$ | K | ✓ |
| $\mathrm{temperature}_{\mathrm{ref}}$ | `temperature_ref` | reference temperature (37°C) \[K\] | $310.15$ | K | ✓ |
| $R$ | `R` | gas constant \[J/mol/K\] | $8.314$ | kg·m<sup>2</sup>/s<sup>2</sup>/mol/K | ✓ |
| $f_{\mathrm{Ea}}$ | `f_Ea` | factor activation energy Ea | $12$ | \- | ✓ |
| $f_{\mathrm{scale}}$ | `f_scale` | factor for speedup/slowdown of system | $2$ | \- | ✓ |
| $\mathrm{PROTEINR}_{\mathrm{k}}$ | `PROTEINR_k` | Vmax protein release | $0.2$ | 1/min | ✓ |
| $\mathrm{necrosis}_{\mathrm{cause\_iri}}$ | `necrosis_cause_iri` | condition for necrosis depending on ATP |  | \- |  |
| $\mathrm{necrosis}_{\mathrm{trigger}}$ | `necrosis_trigger` | trigger of the necrosis of the cell |  | \- |  |
| $f_{\mathrm{temperature}}$ | `f_temperature` | temperature dependence of reaction rates |  | \- |  |
| $\mathrm{perfusion}$ | `perfusion` | perfusion in ml/min per ml tissue | $1$ | 1/min | ✓ |
| $\mathrm{Qli}$ | `Qli` | liver blood flow \[l/min\] |  | l/min |  |
| $\mathrm{GLCIM}_{\mathrm{Vmax}}$ | `GLCIM_Vmax` | Vmax S import | $100$ | mmol/min/l | ✓ |
| $\mathrm{GLCIM}_{\mathrm{Km\_glc}}$ | `GLCIM_Km_glc` | Km S import | $0.1$ | mmol/l | ✓ |
| $\mathrm{O2IM}_{\mathrm{Vmax}}$ | `O2IM_Vmax` | Vmax O2 import | $100$ | mmol/min/l | ✓ |
| $\mathrm{O2IM}_{\mathrm{Km\_o2}}$ | `O2IM_Km_o2` | Km o2 import | $0.1$ | mmol/l | ✓ |
| $\mathrm{LACEX}_{\mathrm{Vmax}}$ | `LACEX_Vmax` | Vmax lactate export | $100$ | mmol/min/l | ✓ |
| $\mathrm{LACEX}_{\mathrm{Km\_lac}}$ | `LACEX_Km_lac` | Km lac import | $0.5$ | mmol/l | ✓ |
| $\mathrm{GLC2PYR}_{\mathrm{Vmax}}$ | `GLC2PYR_Vmax` | Vmax glycolysis | $0.2$ | mmol/min/l | ✓ |
| $\mathrm{GLC2PYR}_{\mathrm{Km\_glc}}$ | `GLC2PYR_Km_glc` | Km glc glycolysis | $0.5$ | mmol/l | ✓ |
| $\mathrm{GLC2PYR}_{\mathrm{Km\_adp}}$ | `GLC2PYR_Km_adp` | Km adp glycolysis | $0.01$ | mmol/l | ✓ |
| $\mathrm{GLC2PYR}_{\mathrm{Ki\_atp}}$ | `GLC2PYR_Ki_atp` | Ki atp glycolysis | $1.5$ | mmol/l | ✓ |
| $\mathrm{GLC2PYR}_{\mathrm{n\_atp}}$ | `GLC2PYR_n_atp` | n atp glycolysis | $4$ | \- | ✓ |
| $\mathrm{GLC2PYR}_{\mathrm{atp\_min}}$ | `GLC2PYR_atp_min` | ATP of the bounded activation of the glycolysis | $0.1$ | mmol/l | ✓ |
| $\mathrm{LDH}_{\mathrm{Vmax}}$ | `LDH_Vmax` | Vmax lactate dehydrogenase | $1$ | mmol/min/l | ✓ |
| $\mathrm{LDH}_{\mathrm{Km\_pyr}}$ | `LDH_Km_pyr` | Km pyr lactate dehydrogenase | $1$ | mmol/l | ✓ |
| $\mathrm{LDH}_{\mathrm{Km\_lac}}$ | `LDH_Km_lac` | Km lac lactate dehydrogenase | $1$ | mmol/l | ✓ |
| $\mathrm{LDH}_{\mathrm{Ka\_nadh}}$ | `LDH_Ka_nadh` | Ka nadh lactate dehydrogenase | $0.1$ | mmol/l | ✓ |
| $\mathrm{LDH}_{\mathrm{Keq}}$ | `LDH_Keq` | Keq lactate dehydrogenase | $1.5$ | \- | ✓ |
| $\mathrm{ATPU}_{\mathrm{Vmax}}$ | `ATPU_Vmax` | Vmax ATP usage | $0.1$ | mmol/min/l | ✓ |
| $\mathrm{ATPU}_{\mathrm{Km\_atp}}$ | `ATPU_Km_atp` | Km atp atp usage | $0.01$ | mmol/l | ✓ |
| $\mathrm{TCA}_{\mathrm{Vmax}}$ | `TCA_Vmax` | Vmax TCA cycle | $0.01$ | mmol/min/l | ✓ |
| $\mathrm{TCA}_{\mathrm{Km\_pyr}}$ | `TCA_Km_pyr` | Km pyr TCA cycle | $0.1$ | mmol/l | ✓ |
| $\mathrm{TCA}_{\mathrm{Km\_nad}}$ | `TCA_Km_nad` | Km nad oxidative phosphorylation | $0.01$ | mmol/l | ✓ |
| $\mathrm{OXPHOS}_{\mathrm{Vmax}}$ | `OXPHOS_Vmax` | Vmax oxidative phosphorylation | $0.03$ | mmol/min/l | ✓ |
| $\mathrm{OXPHOS}_{\mathrm{Km\_nadh}}$ | `OXPHOS_Km_nadh` | Km nadh oxidative phosphorylation | $0.05$ | mmol/l | ✓ |
| $\mathrm{OXPHOS}_{\mathrm{Km\_o2}}$ | `OXPHOS_Km_o2` | Km o2 oxidative phosphorylation | $0.05$ | mmol/l | ✓ |
| $\mathrm{OXPHOS}_{\mathrm{Km\_adp}}$ | `OXPHOS_Km_adp` | Km adp oxidative phosphorylation | $0.05$ | mmol/l | ✓ |
| $\mathrm{ROSP}_{\mathrm{Vmax}}$ | `ROSP_Vmax` | Vmax factor oxidative phosphorylation | $0.005$ | mmol/min/l | ✓ |
| $\mathrm{ros}_{\mathrm{o2\_threshold}}$ | `ros_o2_threshold` | O2 threshold for ROS production \[mM\] | $0.1$ | mmol/l | ✓ |
| $\mathrm{ros}_{\mathrm{o2\_w}}$ | `ros_o2_w` | relative width of the ramp of the O2 threshold for ROS | $0.001$ | \- | ✓ |
| $f_{\mathrm{voxel\_ext}}$ | `f_voxel_ext` | Vext relative to reference voxel volume |  | \- |  |
| $f_{\mathrm{voxel\_tissue}}$ | `f_voxel_tissue` | Vli relative to reference voxel volume |  | \- |  |

## Initial values and assignment rules

The model starts with these values at $t = 0$.

$$
\begin{aligned}
\mathrm{Vext} &= 0.1 \cdot \frac{\mathrm{Vvoxel}}{1.6} \\[1ex]
\mathrm{Vli} &= 1.5 \cdot \frac{\mathrm{Vvoxel}}{1.6} \\[1ex]
\mathrm{Vinflow} &= 0.1 \cdot \frac{\mathrm{Vvoxel}}{1.6} \\[1ex]
\mathrm{glc}_{\mathrm{ext}} &= 5 \\[1ex]
\mathrm{glc} &= 5 \\[1ex]
\mathrm{o2}_{\mathrm{ext}} &= 1.2 \\[1ex]
o_{2} &= 1.2 \\[1ex]
\mathrm{lac}_{\mathrm{ext}} &= 1 \\[1ex]
\mathrm{lac} &= 1 \\[1ex]
\mathrm{alt}_{\mathrm{ext}} &= 0 \\[1ex]
\mathrm{ast}_{\mathrm{ext}} &= 0 \\[1ex]
\mathrm{pyr} &= 0.8 \\[1ex]
\mathrm{atp} &= 3 \\[1ex]
\mathrm{adp} &= 1 \\[1ex]
\mathrm{nadh} &= 3.9 \\[1ex]
\mathrm{nad} &= 0.1 \\[1ex]
\mathrm{ros} &= 0 \\[1ex]
\mathrm{alt} &= 1 \\[1ex]
\mathrm{ast} &= 0.7 \\[1ex]
\mathrm{tsim} &= 0 \\[1ex]
\mathrm{necrosis} &= 0
\end{aligned}
$$

The assignment rules hold at every time $t$:

$$
\begin{aligned}
\mathrm{necrosis}_{\mathrm{cause\_iri}} &= \begin{cases} 0 & \text{if } \mathrm{atp} \geq \mathrm{necrosis}_{\mathrm{atp\_threshold}} \\ 1 & \text{if } \mathrm{atp} \leq \mathrm{necrosis}_{\mathrm{atp\_threshold}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}_{\mathrm{w}}\right) \\ \mathopen{}\left(\frac{\mathrm{necrosis}_{\mathrm{atp\_threshold}} - \mathrm{atp}}{\mathrm{necrosis}_{\mathrm{w}} \cdot \mathrm{necrosis}_{\mathrm{atp\_threshold}}}\right)^{2} \cdot \mathopen{}\left(3 - 2 \cdot \frac{\mathrm{necrosis}_{\mathrm{atp\_threshold}} - \mathrm{atp}}{\mathrm{necrosis}_{\mathrm{w}} \cdot \mathrm{necrosis}_{\mathrm{atp\_threshold}}}\right) & \text{otherwise} \end{cases} \\[1ex]
\mathrm{necrosis}_{\mathrm{trigger}} &= \mathrm{necrosis}_{\mathrm{cause\_iri}} \\[1ex]
f_{\mathrm{temperature}} &= \frac{f_{\mathrm{scale}} \cdot \exp\mathopen{}\left(\frac{-f_{\mathrm{Ea}} \cdot R \cdot \mathrm{temperature}_{\mathrm{ref}}}{R \cdot \mathrm{temperature}}\right)}{\exp\mathopen{}\left(\frac{-f_{\mathrm{Ea}} \cdot R \cdot \mathrm{temperature}_{\mathrm{ref}}}{R \cdot \mathrm{temperature}_{\mathrm{ref}}}\right)} \\[1ex]
\mathrm{Qli} &= \mathrm{Vli} \cdot \mathrm{perfusion} \\[1ex]
f_{\mathrm{voxel\_ext}} &= \frac{\mathrm{Vext}}{\mathrm{Vvoxel}} \\[1ex]
f_{\mathrm{voxel\_tissue}} &= \frac{\mathrm{Vli}}{\mathrm{Vvoxel}}
\end{aligned}
$$

## Reactions

| Rate | Id | Name | Equation | Modifiers |
| --- | --- | --- | --- | --- |
| $v_{\mathrm{GLCIM}}$ | `GLCIM` | glucose import (GLCIM) | $\mathrm{glc}_{\mathrm{ext}} \rightleftharpoons \mathrm{glc}$ |  |
| $v_{\mathrm{O2IM}}$ | `O2IM` | oxygen import (O2IM) | $\mathrm{o2}_{\mathrm{ext}} \rightleftharpoons o_{2}$ |  |
| $v_{\mathrm{LACEX}}$ | `LACEX` | lactate export (LACEX) | $\mathrm{lac} \rightleftharpoons \mathrm{lac}_{\mathrm{ext}}$ |  |
| $v_{\mathrm{GLC2PYR}}$ | `GLC2PYR` | glycolysis | $\mathrm{glc} + 2 \, \mathrm{adp} \longrightarrow \mathrm{pyr} + 2 \, \mathrm{atp}$ | $\mathrm{atp}$ |
| $v_{\mathrm{LDH}}$ | `LDH` | lactate dehydrogenase (LDH) | $\mathrm{pyr} \longrightarrow \mathrm{lac}$ | $\mathrm{nadh}$ |
| $v_{\mathrm{ATPU}}$ | `ATPU` | ATP usage (ATPU) | $\mathrm{atp} \longrightarrow \mathrm{adp}$ |  |
| $v_{\mathrm{TCA}}$ | `TCA` | tca cycle (TCA) | $\mathrm{pyr} + 6 \, \mathrm{nad} \longrightarrow 6 \, \mathrm{nadh}$ |  |
| $v_{\mathrm{OXPHOS}}$ | `OXPHOS` | oxidative phosphorylation (OXPHOS) | $\mathrm{nadh} + 0.5 \, o_{2} + 3 \, \mathrm{adp} \longrightarrow \mathrm{nad} + 3 \, \mathrm{atp}$ |  |
| $v_{\mathrm{ROSP}}$ | `ROSP` | reactive oxygen production (ROSP) | $\varnothing \longrightarrow \mathrm{ros}$ | $\mathrm{nadh}, o_{2}$ |
| $v_{\mathrm{ROSD}}$ | `ROSD` | reactive oxygen detoxification (ROSD) | $\mathrm{ros} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{ALTR}}$ | `ALTR` | ALT release (ALTR) | $\mathrm{alt} \longrightarrow \mathrm{alt}_{\mathrm{ext}}$ |  |
| $v_{\mathrm{ASTR}}$ | `ASTR` | AST release (ASTR) | $\mathrm{ast} \longrightarrow \mathrm{ast}_{\mathrm{ext}}$ |  |
| $v_{\mathrm{Inflow\_glc}}$ | `Inflow_glc` | inflow glucose | $\mathrm{glc}_{\mathrm{inflow}} \longrightarrow \mathrm{glc}_{\mathrm{ext}}$ |  |
| $v_{\mathrm{Outflow\_glc}}$ | `Outflow_glc` | outflow glucose | $\mathrm{glc}_{\mathrm{ext}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{Inflow\_o2}}$ | `Inflow_o2` | inflow oxygen | $\mathrm{o2}_{\mathrm{inflow}} \longrightarrow \mathrm{o2}_{\mathrm{ext}}$ |  |
| $v_{\mathrm{Outflow\_o2}}$ | `Outflow_o2` | outflow oxygen | $\mathrm{o2}_{\mathrm{ext}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{Inflow\_lac}}$ | `Inflow_lac` | inflow lactate | $\mathrm{lac}_{\mathrm{inflow}} \longrightarrow \mathrm{lac}_{\mathrm{ext}}$ |  |
| $v_{\mathrm{Outflow\_lac}}$ | `Outflow_lac` | outflow lactate | $\mathrm{lac}_{\mathrm{ext}} \longrightarrow \varnothing$ |  |

The rates of the reactions are:

$$
\begin{aligned}
v_{\mathrm{GLCIM}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli} \cdot \mathrm{GLCIM}_{\mathrm{Vmax}}}{\mathrm{GLCIM}_{\mathrm{Km\_glc}}} \cdot \mathopen{}\left(\mathrm{glc}_{\mathrm{ext}} - \mathrm{glc}\right)}{1 + \frac{\mathrm{glc}_{\mathrm{ext}}}{\mathrm{GLCIM}_{\mathrm{Km\_glc}}} + \frac{\mathrm{glc}}{\mathrm{GLCIM}_{\mathrm{Km\_glc}}}} \\[1ex]
v_{\mathrm{O2IM}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli} \cdot \mathrm{O2IM}_{\mathrm{Vmax}}}{\mathrm{O2IM}_{\mathrm{Km\_o2}}} \cdot \mathopen{}\left(\mathrm{o2}_{\mathrm{ext}} - o_{2}\right)}{1 + \frac{\mathrm{o2}_{\mathrm{ext}}}{\mathrm{O2IM}_{\mathrm{Km\_o2}}} + \frac{o_{2}}{\mathrm{O2IM}_{\mathrm{Km\_o2}}}} \\[1ex]
v_{\mathrm{LACEX}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli} \cdot \mathrm{LACEX}_{\mathrm{Vmax}}}{\mathrm{LACEX}_{\mathrm{Km\_lac}}} \cdot \mathopen{}\left(\mathrm{lac} - \mathrm{lac}_{\mathrm{ext}}\right)}{1 + \frac{\mathrm{lac}_{\mathrm{ext}}}{\mathrm{LACEX}_{\mathrm{Km\_lac}}} + \frac{\mathrm{lac}}{\mathrm{LACEX}_{\mathrm{Km\_lac}}}} \\[1ex]
v_{\mathrm{GLC2PYR}} &= \frac{\frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli} \cdot \mathrm{GLC2PYR}_{\mathrm{Ki\_atp}}^{\mathrm{GLC2PYR}_{\mathrm{n\_atp}}}}{\mathrm{atp}^{\mathrm{GLC2PYR}_{\mathrm{n\_atp}}} + \mathrm{GLC2PYR}_{\mathrm{atp\_min}}^{\mathrm{GLC2PYR}_{\mathrm{n\_atp}}}} \cdot \mathrm{GLC2PYR}_{\mathrm{Vmax}} \cdot \mathrm{glc}}{\mathrm{glc} + \mathrm{GLC2PYR}_{\mathrm{Km\_glc}}} \cdot \mathrm{adp}}{\mathrm{adp} + \mathrm{GLC2PYR}_{\mathrm{Km\_adp}}} \\[1ex]
v_{\mathrm{LDH}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli} \cdot \mathrm{LDH}_{\mathrm{Vmax}}}{\mathrm{LDH}_{\mathrm{Km\_pyr}}} \cdot \mathopen{}\left(1 + \frac{\mathrm{nadh}}{\mathrm{LDH}_{\mathrm{Ka\_nadh}}}\right) \cdot \mathopen{}\left(\mathrm{pyr} - \frac{\mathrm{lac}}{\mathrm{LDH}_{\mathrm{Keq}}}\right)}{1 + \frac{\mathrm{pyr}}{\mathrm{LDH}_{\mathrm{Km\_pyr}}} + \frac{\mathrm{lac}}{\mathrm{LDH}_{\mathrm{Km\_lac}}}} \\[1ex]
v_{\mathrm{ATPU}} &= \frac{f_{\mathrm{temperature}} \cdot \mathrm{Vli} \cdot \mathrm{ATPU}_{\mathrm{Vmax}} \cdot \mathrm{atp}}{\mathrm{ATPU}_{\mathrm{Km\_atp}} + \mathrm{atp}} \\[1ex]
v_{\mathrm{TCA}} &= \frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli} \cdot \mathrm{TCA}_{\mathrm{Vmax}} \cdot \mathrm{pyr}}{\mathrm{pyr} + \mathrm{TCA}_{\mathrm{Km\_pyr}}} \cdot \mathrm{nad}}{\mathrm{nad} + \mathrm{TCA}_{\mathrm{Km\_nad}}} \\[1ex]
v_{\mathrm{OXPHOS}} &= \frac{\frac{\frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli} \cdot \mathrm{OXPHOS}_{\mathrm{Vmax}} \cdot \mathrm{nadh}}{\mathrm{nadh} + \mathrm{OXPHOS}_{\mathrm{Km\_nadh}}} \cdot o_{2}}{o_{2} + \mathrm{OXPHOS}_{\mathrm{Km\_o2}}} \cdot \mathrm{adp}}{\mathrm{adp} + \mathrm{OXPHOS}_{\mathrm{Km\_adp}}} \\[1ex]
v_{\mathrm{ROSP}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli} \cdot \mathrm{ROSP}_{\mathrm{Vmax}} \cdot \mathrm{nadh}}{\mathrm{nadh} + \mathrm{OXPHOS}_{\mathrm{Km\_nadh}}} \cdot \mathopen{}\left(\begin{cases} 0 & \text{if } o_{2} \geq \mathrm{ros}_{\mathrm{o2\_threshold}} \\ 1 & \text{if } o_{2} \leq \mathrm{ros}_{\mathrm{o2\_threshold}} \cdot \mathopen{}\left(1 - \mathrm{ros}_{\mathrm{o2\_w}}\right) \\ \mathopen{}\left(\frac{\mathrm{ros}_{\mathrm{o2\_threshold}} - o_{2}}{\mathrm{ros}_{\mathrm{o2\_w}} \cdot \mathrm{ros}_{\mathrm{o2\_threshold}}}\right)^{2} \cdot \mathopen{}\left(3 - 2 \cdot \frac{\mathrm{ros}_{\mathrm{o2\_threshold}} - o_{2}}{\mathrm{ros}_{\mathrm{o2\_w}} \cdot \mathrm{ros}_{\mathrm{o2\_threshold}}}\right) & \text{otherwise} \end{cases}\right) \\[1ex]
v_{\mathrm{ROSD}} &= \frac{f_{\mathrm{temperature}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{Vli} \cdot \mathrm{ROSP}_{\mathrm{Vmax}} \cdot \mathrm{ros}}{\mathrm{ros}_{\mathrm{o2\_threshold}}} \\[1ex]
v_{\mathrm{ALTR}} &= f_{\mathrm{temperature}} \cdot \mathrm{necrosis} \cdot \mathrm{Vli} \cdot \mathrm{PROTEINR}_{\mathrm{k}} \cdot \mathrm{alt} \\[1ex]
v_{\mathrm{ASTR}} &= f_{\mathrm{temperature}} \cdot \mathrm{necrosis} \cdot \mathrm{Vli} \cdot \mathrm{PROTEINR}_{\mathrm{k}} \cdot \mathrm{ast} \\[1ex]
v_{\mathrm{Inflow\_glc}} &= \mathrm{Qli} \cdot \mathrm{glc}_{\mathrm{inflow}} \\[1ex]
v_{\mathrm{Outflow\_glc}} &= \mathrm{Qli} \cdot \mathrm{glc}_{\mathrm{ext}} \\[1ex]
v_{\mathrm{Inflow\_o2}} &= \mathrm{Qli} \cdot \mathrm{o2}_{\mathrm{inflow}} \\[1ex]
v_{\mathrm{Outflow\_o2}} &= \mathrm{Qli} \cdot \mathrm{o2}_{\mathrm{ext}} \\[1ex]
v_{\mathrm{Inflow\_lac}} &= \mathrm{Qli} \cdot \mathrm{lac}_{\mathrm{inflow}} \\[1ex]
v_{\mathrm{Outflow\_lac}} &= \mathrm{Qli} \cdot \mathrm{lac}_{\mathrm{ext}}
\end{aligned}
$$

## ODE system

The states change in time with the rates of the reactions and the rate rules:

$$
\begin{aligned}
\frac{\mathrm{d} \,\mathrm{glc}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{GLCIM}} + v_{\mathrm{Inflow\_glc}} - v_{\mathrm{Outflow\_glc}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{glc}}{\mathrm{d} t} &= \frac{v_{\mathrm{GLCIM}} - v_{\mathrm{GLC2PYR}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{o2}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{O2IM}} + v_{\mathrm{Inflow\_o2}} - v_{\mathrm{Outflow\_o2}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} o_{2}}{\mathrm{d} t} &= \frac{v_{\mathrm{O2IM}} - 0.5 \cdot v_{\mathrm{OXPHOS}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{lac}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{v_{\mathrm{LACEX}} + v_{\mathrm{Inflow\_lac}} - v_{\mathrm{Outflow\_lac}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{lac}}{\mathrm{d} t} &= \frac{-v_{\mathrm{LACEX}} + v_{\mathrm{LDH}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{alt}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{v_{\mathrm{ALTR}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ast}_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{v_{\mathrm{ASTR}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{pyr}}{\mathrm{d} t} &= \frac{v_{\mathrm{GLC2PYR}} - v_{\mathrm{LDH}} - v_{\mathrm{TCA}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{atp}}{\mathrm{d} t} &= \frac{2 \cdot v_{\mathrm{GLC2PYR}} - v_{\mathrm{ATPU}} + 3 \cdot v_{\mathrm{OXPHOS}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{adp}}{\mathrm{d} t} &= \frac{-2 \cdot v_{\mathrm{GLC2PYR}} + v_{\mathrm{ATPU}} - 3 \cdot v_{\mathrm{OXPHOS}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{nadh}}{\mathrm{d} t} &= \frac{6 \cdot v_{\mathrm{TCA}} - v_{\mathrm{OXPHOS}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{nad}}{\mathrm{d} t} &= \frac{-6 \cdot v_{\mathrm{TCA}} + v_{\mathrm{OXPHOS}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ros}}{\mathrm{d} t} &= \frac{v_{\mathrm{ROSP}} - v_{\mathrm{ROSD}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{alt}}{\mathrm{d} t} &= \frac{-v_{\mathrm{ALTR}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{ast}}{\mathrm{d} t} &= \frac{-v_{\mathrm{ASTR}}}{\mathrm{Vli}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{tsim}}{\mathrm{d} t} &= 1 \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{necrosis}}{\mathrm{d} t} &= \mathrm{necrosis}_{\mathrm{k}} \cdot \mathopen{}\left(1 - \mathrm{necrosis}\right) \cdot \mathrm{necrosis}_{\mathrm{trigger}} \qquad \text{(rate rule)}
\end{aligned}
$$
