# Model for S absorption in the small intestine

Model `spt_intestine`, SBML Level 3 Version 2, read from spt\_intestine.xml, written by sbmlsim-core 0.71.0.

Model for S absorption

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
| $\mathrm{Vext}$ | `Vext` | plasma | $1$ | l | ✓ |
| $\mathrm{Vgu}$ | `Vgu` | intestine | $1.2825$ | l | ✓ |
| $\mathrm{Vlumen}$ | `Vlumen` | intestinal lumen (inner part of intestine) | $1.15425$ | l |  |
| $\mathrm{Vfeces}$ | `Vfeces` | feces | $1$ | l | ✓ |
| $\mathrm{Ventero}$ | `Ventero` | intestinal lining (enterocytes) | $1$ | l |  |
| $\mathrm{Vapical}$ | `Vapical` | apical membrane (intestinal membrane enterocytes) | $\mathrm{NaN}$ | m<sup>2</sup> | ✓ |
| $\mathrm{Vbaso}$ | `Vbaso` | basolateral membrane (intestinal membrane enterocytes) | $\mathrm{NaN}$ | m<sup>2</sup> | ✓ |
| $\mathrm{Vstomach}$ | `Vstomach` | stomach | $1$ | l | ✓ |

## Species

| Symbol | Id | Name | Compartment | Value | Unit | Properties |
| --- | --- | --- | --- | --- | --- | --- |
| $S_{\mathrm{stomach}}$ | `S_stomach` | S (stomach) | $\mathrm{Vstomach}$ |  | mmol | amount, boundary |
| $S_{\mathrm{lumen}}$ | `S_lumen` | S (intestinal volume) | $\mathrm{Vlumen}$ | $0$ | mmol/l | concentration |
| $S_{\mathrm{ext}}$ | `S_ext` | S (plasma) | $\mathrm{Vext}$ | $0$ | mmol/l | concentration |
| $S_{\mathrm{feces}}$ | `S_feces` | S (feces) | $\mathrm{Vfeces}$ |  | mmol | amount |

## Parameters

| Symbol | Id | Name | Value | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $F_{\mathrm{S\_abs}}$ | `F_S_abs` | fraction absorbed S | $1$ | \- | ✓ |
| $\mathrm{SABS}_{\mathrm{k}}$ | `SABS_k` | rate of S absorption | $1$ | 1/min | ✓ |
| $\mathrm{PODOSE}_{\mathrm{S}}$ | `PODOSE_S` | oral dose S \[mg\] | $0$ | mg |  |
| $\mathrm{POSTOMACH}_{\mathrm{S}}$ | `POSTOMACH_S` | oral dose in stomach S \[mg\] | $0$ | mg |  |
| $\mathrm{Ka}_{\mathrm{application\_S}}$ | `Ka_application_S` | Ka \[1/hr\] application S | $1000$ | 1/hr | ✓ |
| $\mathrm{Ka}_{\mathrm{dis\_S}}$ | `Ka_dis_S` | Ka\_dis \[1/hr\] dissolution S | $2$ | 1/hr | ✓ |
| $\mathrm{Mr}_{\mathrm{S}}$ | `Mr_S` | Molecular weight S \[g/mole\] | $100$ | g/mol | ✓ |
| $\mathrm{absorption}$ | `absorption` | absorption S |  | mmol/min |  |

## Initial values and assignment rules

The model starts with these values at $t = 0$.

$$
\begin{aligned}
S_{\mathrm{stomach}} &= 0 \cdot \mathrm{Vstomach} \\[1ex]
S_{\mathrm{lumen}} &= 0 \\[1ex]
S_{\mathrm{ext}} &= 0 \\[1ex]
S_{\mathrm{feces}} &= 0 \cdot \mathrm{Vfeces} \\[1ex]
\mathrm{PODOSE}_{\mathrm{S}} &= 0 \\[1ex]
\mathrm{POSTOMACH}_{\mathrm{S}} &= 0
\end{aligned}
$$

The assignment rules hold at every time $t$:

$$
\begin{aligned}
\mathrm{absorption} &= \mathrm{SABS}_{\mathrm{k}} \cdot \mathrm{Vgu} \cdot S_{\mathrm{lumen}}
\end{aligned}
$$

## Reactions

| Rate | Id | Name | Equation |
| --- | --- | --- | --- |
| $v_{\mathrm{SABS}}$ | `SABS` | absorption S | $S_{\mathrm{lumen}} \longrightarrow S_{\mathrm{ext}}$ |
| $v_{\mathrm{SEXC}}$ | `SEXC` | excretion S (feces) | $S_{\mathrm{lumen}} \longrightarrow S_{\mathrm{feces}}$ |
| $v_{\mathrm{application\_S}}$ | `application_S` | PO application S | $\varnothing \longrightarrow S_{\mathrm{stomach}}$ |
| $v_{\mathrm{dissolution\_S}}$ | `dissolution_S` | dissolution S | $S_{\mathrm{stomach}} \longrightarrow S_{\mathrm{lumen}}$ |

The rates of the reactions are:

$$
\begin{aligned}
v_{\mathrm{SABS}} &= F_{\mathrm{S\_abs}} \cdot \mathrm{absorption} \\[1ex]
v_{\mathrm{SEXC}} &= \mathopen{}\left(1 - F_{\mathrm{S\_abs}}\right) \cdot \mathrm{absorption} \\[1ex]
v_{\mathrm{application\_S}} &= \frac{\frac{\mathrm{Ka}_{\mathrm{application\_S}}}{60} \cdot \mathrm{PODOSE}_{\mathrm{S}}}{\mathrm{Mr}_{\mathrm{S}}} \\[1ex]
v_{\mathrm{dissolution\_S}} &= \frac{\frac{\mathrm{Ka}_{\mathrm{dis\_S}}}{60} \cdot \mathrm{POSTOMACH}_{\mathrm{S}}}{\mathrm{Mr}_{\mathrm{S}}}
\end{aligned}
$$

## ODE system

The states change in time with the rates of the reactions and the rate rules:

$$
\begin{aligned}
\frac{\mathrm{d} S_{\mathrm{lumen}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{SABS}} - v_{\mathrm{SEXC}} + v_{\mathrm{dissolution\_S}}}{\mathrm{Vlumen}} \\[1ex]
\frac{\mathrm{d} S_{\mathrm{ext}}}{\mathrm{d} t} &= \frac{v_{\mathrm{SABS}}}{\mathrm{Vext}} \\[1ex]
\frac{\mathrm{d} S_{\mathrm{feces}}}{\mathrm{d} t} &= v_{\mathrm{SEXC}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{PODOSE}_{\mathrm{S}}}{\mathrm{d} t} &= -v_{\mathrm{application\_S}} \cdot \mathrm{Mr}_{\mathrm{S}} \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{POSTOMACH}_{\mathrm{S}}}{\mathrm{d} t} &= \mathopen{}\left(v_{\mathrm{application\_S}} - v_{\mathrm{dissolution\_S}}\right) \cdot \mathrm{Mr}_{\mathrm{S}} \qquad \text{(rate rule)}
\end{aligned}
$$
