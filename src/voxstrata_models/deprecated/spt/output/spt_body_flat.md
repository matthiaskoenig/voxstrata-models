# Porous media SPT body model

Model `spt_body`, SBML Level 3 Version 2, read from spt\_body\_flat.xml, written by sbmlsim-core 0.71.0.

Porous media SPT body model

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
| $\mathrm{Vre}$ | `Vre` | rest of body |  | l |  |
| $\mathrm{Vgu}$ | `Vgu` | gut |  | l |  |
| $\mathrm{Vki}$ | `Vki` | kidney |  | l |  |
| $\mathrm{Vli}$ | `Vli` | liver |  | l |  |
| $\mathrm{Vlu}$ | `Vlu` | lung |  | l |  |
| $\mathrm{Vve}$ | `Vve` | venous blood |  | l |  |
| $\mathrm{Var}$ | `Var` | arterial blood |  | l |  |
| $\mathrm{Vurine}$ | `Vurine` | urine | $1$ | l | ✓ |
| $\mathrm{Vfeces}$ | `Vfeces` | feces | $1$ | l | ✓ |
| $\mathrm{Vstomach}$ | `Vstomach` | stomach | $1$ | l | ✓ |
| $\mathrm{Vpo}$ | `Vpo` | portal plasma |  | l |  |
| $\mathrm{Vmix}$ | `Vmix` | mixed arterial/portal plasma |  | l |  |
| $\mathrm{Vhv}$ | `Vhv` | hepatic venous plasma |  | l |  |
| $\mathrm{Vki}_{\mathrm{tissue}}$ | `Vki_tissue` | ki tissue |  | l |  |
| $\mathrm{Vki}_{\mathrm{plasma}}$ | `Vki_plasma` | ki plasma |  | l |  |
| $\mathrm{Vli}_{\mathrm{tissue}}$ | `Vli_tissue` | li tissue |  | l |  |
| $\mathrm{Vli}_{\mathrm{plasma}}$ | `Vli_plasma` | li plasma |  | l |  |
| $\mathrm{Vlu}_{\mathrm{tissue}}$ | `Vlu_tissue` | lu tissue |  | l |  |
| $\mathrm{Vlu}_{\mathrm{plasma}}$ | `Vlu_plasma` | lu plasma |  | l |  |
| $\mathrm{Vgu}_{\mathrm{tissue}}$ | `Vgu_tissue` | gu tissue |  | l |  |
| $\mathrm{Vgu}_{\mathrm{plasma}}$ | `Vgu_plasma` | gu plasma |  | l |  |
| $\mathrm{Vre}_{\mathrm{tissue}}$ | `Vre_tissue` | re tissue |  | l |  |
| $\mathrm{Vre}_{\mathrm{plasma}}$ | `Vre_plasma` | re plasma |  | l |  |
| $\mathrm{GU}_{\mathrm{\_Vlumen}}$ | `GU__Vlumen` | intestinal lumen (inner part of intestine) | $1.15425$ | l |  |
| $\mathrm{GU}_{\mathrm{\_Ventero}}$ | `GU__Ventero` | intestinal lining (enterocytes) | $1$ | l |  |
| $\mathrm{GU}_{\mathrm{\_Vapical}}$ | `GU__Vapical` | apical membrane (intestinal membrane enterocytes) | $\mathrm{NaN}$ | m<sup>2</sup> | ✓ |
| $\mathrm{GU}_{\mathrm{\_Vbaso}}$ | `GU__Vbaso` | basolateral membrane (intestinal membrane enterocytes) | $\mathrm{NaN}$ | m<sup>2</sup> | ✓ |
| $\mathrm{GU}_{\mathrm{\_Vstomach}}$ | `GU__Vstomach` | stomach | $1$ | l | ✓ |

## Species

| Symbol | Id | Name | Compartment | Value | Unit | Properties |
| --- | --- | --- | --- | --- | --- | --- |
| $\mathrm{Cki}_{\mathrm{plasma\_S}}$ | `Cki_plasma_S` | S (kidney plasma) | $\mathrm{Vki}_{\mathrm{plasma}}$ | $0$ | mmol/l | concentration |
| $\mathrm{Cli}_{\mathrm{plasma\_S}}$ | `Cli_plasma_S` | S (liver plasma) | $\mathrm{Vli}_{\mathrm{plasma}}$ | $0$ | mmol/l | concentration |
| $\mathrm{Clu}_{\mathrm{plasma\_S}}$ | `Clu_plasma_S` | S (lung plasma) | $\mathrm{Vlu}_{\mathrm{plasma}}$ | $0$ | mmol/l | concentration |
| $\mathrm{Cgu}_{\mathrm{plasma\_S}}$ | `Cgu_plasma_S` | S (gut plasma) | $\mathrm{Vgu}_{\mathrm{plasma}}$ | $0$ | mmol/l | concentration |
| $\mathrm{Cre}_{\mathrm{plasma\_S}}$ | `Cre_plasma_S` | S (rest plasma) | $\mathrm{Vre}_{\mathrm{plasma}}$ | $0$ | mmol/l | concentration |
| $\mathrm{Car}_{\mathrm{S}}$ | `Car_S` | S (arterial blood plasma) | $\mathrm{Var}$ | $0$ | mmol/l | concentration |
| $\mathrm{Cve}_{\mathrm{S}}$ | `Cve_S` | S (venous blood plasma) | $\mathrm{Vve}$ | $0$ | mmol/l | concentration |
| $\mathrm{Cpo}_{\mathrm{S}}$ | `Cpo_S` | S (portal vein plasma) | $\mathrm{Vpo}$ | $0$ | mmol/l | concentration |
| $\mathrm{Cmix}_{\mathrm{S}}$ | `Cmix_S` | S (mixed arterial/portal plasma) | $\mathrm{Vmix}$ | $0$ | mmol/l | concentration |
| $\mathrm{Chv}_{\mathrm{S}}$ | `Chv_S` | S (hepatic vein plasma) | $\mathrm{Vhv}$ | $0$ | mmol/l | concentration |
| $\mathrm{Afeces}_{\mathrm{S}}$ | `Afeces_S` | S (feces) | $\mathrm{Vfeces}$ |  | mmol | amount |
| $\mathrm{Cgu}_{\mathrm{S}}$ | `Cgu_S` | S (gut) | $\mathrm{Vgu}$ | $0$ | mmol/l | concentration |
| $\mathrm{Cki}_{\mathrm{plasma\_P}}$ | `Cki_plasma_P` | P (kidney plasma) | $\mathrm{Vki}_{\mathrm{plasma}}$ | $0$ | mmol/l | concentration |
| $\mathrm{Cli}_{\mathrm{plasma\_P}}$ | `Cli_plasma_P` | P (liver plasma) | $\mathrm{Vli}_{\mathrm{plasma}}$ | $0$ | mmol/l | concentration |
| $\mathrm{Clu}_{\mathrm{plasma\_P}}$ | `Clu_plasma_P` | P (lung plasma) | $\mathrm{Vlu}_{\mathrm{plasma}}$ | $0$ | mmol/l | concentration |
| $\mathrm{Cgu}_{\mathrm{plasma\_P}}$ | `Cgu_plasma_P` | P (gut plasma) | $\mathrm{Vgu}_{\mathrm{plasma}}$ | $0$ | mmol/l | concentration |
| $\mathrm{Cre}_{\mathrm{plasma\_P}}$ | `Cre_plasma_P` | P (rest plasma) | $\mathrm{Vre}_{\mathrm{plasma}}$ | $0$ | mmol/l | concentration |
| $\mathrm{Car}_{\mathrm{P}}$ | `Car_P` | P (arterial blood plasma) | $\mathrm{Var}$ | $0$ | mmol/l | concentration |
| $\mathrm{Cve}_{\mathrm{P}}$ | `Cve_P` | P (venous blood plasma) | $\mathrm{Vve}$ | $0$ | mmol/l | concentration |
| $\mathrm{Cpo}_{\mathrm{P}}$ | `Cpo_P` | P (portal vein plasma) | $\mathrm{Vpo}$ | $0$ | mmol/l | concentration |
| $\mathrm{Cmix}_{\mathrm{P}}$ | `Cmix_P` | P (mixed arterial/portal plasma) | $\mathrm{Vmix}$ | $0$ | mmol/l | concentration |
| $\mathrm{Chv}_{\mathrm{P}}$ | `Chv_P` | P (hepatic vein plasma) | $\mathrm{Vhv}$ | $0$ | mmol/l | concentration |
| $\mathrm{Aurine}_{\mathrm{P}}$ | `Aurine_P` | P (urine) | $\mathrm{Vurine}$ |  | mmol | amount |
| $\mathrm{LI}_{\mathrm{\_S}}$ | `LI__S` | substrate S | $\mathrm{Vli}_{\mathrm{tissue}}$ | $0$ | mmol/l | concentration |
| $\mathrm{LI}_{\mathrm{\_P}}$ | `LI__P` | product P | $\mathrm{Vli}_{\mathrm{tissue}}$ | $0$ | mmol/l | concentration |
| $\mathrm{LI}_{\mathrm{\_T}}$ | `LI__T` | toxic product T | $\mathrm{Vli}_{\mathrm{tissue}}$ | $0$ | mmol/l | concentration |
| $\mathrm{LI}_{\mathrm{\_protein}}$ | `LI__protein` | protein (enzyme) | $\mathrm{Vli}_{\mathrm{tissue}}$ |  | \- | amount |
| $\mathrm{GU}_{\mathrm{\_S\_stomach}}$ | `GU__S_stomach` | S (stomach) | $\mathrm{GU}_{\mathrm{\_Vstomach}}$ |  | mmol | amount, boundary |

## Parameters

| Symbol | Id | Name | Value | Unit | Constant |
| --- | --- | --- | --- | --- | :---: |
| $\mathrm{BW}$ | `BW` | body weight \[kg\] | $75$ | kg | ✓ |
| $\mathrm{BW}_{\mathrm{ref}}$ | `BW_ref` | reference body weight \[kg\] | $75$ | kg | ✓ |
| $\mathrm{HEIGHT}$ | `HEIGHT` | height \[cm\] | $170$ | cm | ✓ |
| $\mathrm{HR}$ | `HR` | heart rate \[1/min\] | $70$ | 1/min | ✓ |
| $\mathrm{HRrest}$ | `HRrest` | heart rate \[1/min\] | $70$ | 1/min | ✓ |
| $\mathrm{BSA}$ | `BSA` | body surface area \[m^2\] |  | m<sup>2</sup> |  |
| $\mathrm{COBW}$ | `COBW` | cardiac output per bodyweight \[ml/s/kg\] | $1.548$ | ml/s/kg | ✓ |
| $\mathrm{CO}$ | `CO` | cardiac output \[ml/s\] |  | ml/s |  |
| $\mathrm{QC}$ | `QC` | cardiac output \[L/hr\] |  | l/min |  |
| $\mathrm{COHRI}$ | `COHRI` | increase of cardiac output per heartbeat \[ml/min\*min\] | $150$ | ml | ✓ |
| $\mathrm{Fblood}$ | `Fblood` | blood fraction of organ volume | $0.02$ | \- |  |
| $\mathrm{HCT}$ | `HCT` | hematocrit | $0.51$ | \- | ✓ |
| $\mathrm{FVgu}$ | `FVgu` | gut fractional tissue volume | $0.0171$ | l/kg | ✓ |
| $\mathrm{FVki}$ | `FVki` | kidney fractional tissue volume | $0.0044$ | l/kg | ✓ |
| $\mathrm{FVli}$ | `FVli` | liver fractional tissue volume | $0.021$ | l/kg | ✓ |
| $\mathrm{FVlu}$ | `FVlu` | lung fractional tissue volume | $0.0076$ | l/kg | ✓ |
| $\mathrm{FVre}$ | `FVre` | rest of body fractional tissue volume |  | l/kg |  |
| $\mathrm{FVve}$ | `FVve` | venous fractional tissue volume | $0.0514$ | l/kg | ✓ |
| $\mathrm{FVar}$ | `FVar` | arterial fractional tissue volume | $0.0257$ | l/kg | ✓ |
| $\mathrm{FVpo}$ | `FVpo` | portal fractional tissue volume | $0.001$ | l/kg | ✓ |
| $\mathrm{FVmix}$ | `FVmix` | mix fractional tissue volume | $0.001$ | l/kg | ✓ |
| $\mathrm{FVhv}$ | `FVhv` | hepatic venous fractional tissue volume | $0.001$ | l/kg | ✓ |
| $\mathrm{FQgu}$ | `FQgu` | gut fractional tissue blood flow | $0.18$ | \- | ✓ |
| $\mathrm{FQki}$ | `FQki` | kidney fractional tissue blood flow | $0.19$ | \- | ✓ |
| $\mathrm{FQh}$ | `FQh` | hepatic (venous side) fractional tissue blood flow | $0.215$ | \- | ✓ |
| $\mathrm{FQlu}$ | `FQlu` | lung fractional tissue blood flow | $1$ | \- | ✓ |
| $\mathrm{FQre}$ | `FQre` | rest of body fractional tissue blood flow |  | \- |  |
| $\mathrm{conversion}_{\mathrm{min\_per\_day}}$ | `conversion_min_per_day` | Conversion factor min to hours | $1440$ | min/day | ✓ |
| $f_{\mathrm{cirrhosis}}$ | `f_cirrhosis` | severity of cirrhosis \[0, 0.95\] | $0$ | \- | ✓ |
| $f_{\mathrm{shunts}}$ | `f_shunts` | fraction of portal venous blood shunted by the liver |  | \- |  |
| $f_{\mathrm{tissue\_loss}}$ | `f_tissue_loss` | fraction of lost parenchymal liver volume |  | \- |  |
| $\mathrm{PODOSE}_{\mathrm{S}}$ | `PODOSE_S` | oral dose S \[mg\] | $0$ | mg |  |
| $\mathrm{Ka}_{\mathrm{dis\_S}}$ | `Ka_dis_S` | Ka\_dis \[1/hr\] dissolution tal | $2$ | 1/hr | ✓ |
| $\mathrm{Mr}_{\mathrm{S}}$ | `Mr_S` | Molecular weight S \[g/mole\] | $100$ | g/mol | ✓ |
| $\mathrm{IVDOSE}_{\mathrm{S}}$ | `IVDOSE_S` | IV bolus dose S \[mg\] | $0$ | mg |  |
| $\mathrm{ti}_{\mathrm{S}}$ | `ti_S` | injection time S \[s\] | $10$ | s | ✓ |
| $\mathrm{Ki}_{\mathrm{S}}$ | `Ki_S` | Ki \[1/min\] injection S |  | 1/min |  |
| $\mathrm{Ri}_{\mathrm{S}}$ | `Ri_S` | Ri \[mg/min\] rate of infusion S | $0$ | mg/min | ✓ |
| $\mathrm{cum}_{\mathrm{dose\_S}}$ | `cum_dose_S` | Cumulative dose due to infusion S | $0$ | mg |  |
| $\mathrm{Mr}_{\mathrm{P}}$ | `Mr_P` | Molecular weight P \[g/mole\] | $100$ | g/mol | ✓ |
| $f_{\mathrm{tpm}}$ | `f_tpm` | global flag for porous media modifications | $0$ | \- | ✓ |
| $\mathrm{LIVER2BODY}_{\mathrm{S\_flux}}$ | `LIVER2BODY_S_flux` | value for out solute flux from pm simulation | $0$ | mmol/min | ✓ |
| $\mathrm{LIVER2BODY}_{\mathrm{P\_flux}}$ | `LIVER2BODY_P_flux` | value for out solute flux from pm simulation | $0$ | mmol/min | ✓ |
| $\mathrm{Qgu}$ | `Qgu` | gut blood flow |  | l/min |  |
| $\mathrm{Qki}$ | `Qki` | kidney blood flow |  | l/min |  |
| $\mathrm{Qh}$ | `Qh` | hepatic (venous side) blood flow |  | l/min |  |
| $\mathrm{Qha}$ | `Qha` | hepatic artery blood flow |  | l/min |  |
| $\mathrm{Qlu}$ | `Qlu` | lung blood flow |  | l/min |  |
| $\mathrm{Qre}$ | `Qre` | rest of body blood flow |  | l/min |  |
| $\mathrm{Qpo}$ | `Qpo` | portal blood flow |  | l/min |  |
| $\mathrm{Xfeces}_{\mathrm{S}}$ | `Xfeces_S` | S amount (feces) |  | mg |  |
| $\mathrm{Xurine}_{\mathrm{P}}$ | `Xurine_P` | P amount (urine) \[mg\] |  | mg |  |
| $\mathrm{KI}_{\mathrm{\_PEX\_k}}$ | `KI__PEX_k` | rate urinary excretion Pvastatin metabolites | $1$ | 1/min | ✓ |
| $\mathrm{LI}_{\mathrm{\_f\_metabolism}}$ | `LI__f_metabolism` | flag to change rate of metabolism | $1$ | \- | ✓ |
| $\mathrm{LI}_{\mathrm{\_position}}$ | `LI__position` | position within the lobulus in \[0, 1\] (pp, pv) | $0.5$ | \- | ✓ |
| $\mathrm{LI}_{\mathrm{\_pattern}}$ | `LI__pattern` | flag for zonation pattern | $0$ | \- | ✓ |
| $\mathrm{LI}_{\mathrm{\_protein\_random}}$ | `LI__protein_random` | random value set via initial assignment | $0.5$ | \- | ✓ |
| $\mathrm{LI}_{\mathrm{\_protein\_ext}}$ | `LI__protein_ext` | protein set from outside, in \[0, 1\] | $0.5$ | \- | ✓ |
| $\mathrm{LI}_{\mathrm{\_cf\_protein}}$ | `LI__cf_protein` | conversion factor for dimensionless species | $1$ | 1/mmol | ✓ |
| $\mathrm{LI}_{\mathrm{\_T\_threshold}}$ | `LI__T_threshold` | T threshold for necrosis \[mM\] | $5$ | mmol/l | ✓ |
| $\mathrm{LI}_{\mathrm{\_tsim}}$ | `LI__tsim` | simulation time | $0$ | min |  |
| $\mathrm{LI}_{\mathrm{\_necrosis\_k}}$ | `LI__necrosis_k` | rate of the necrosis | $1$ | 1/min | ✓ |
| $\mathrm{LI}_{\mathrm{\_necrosis\_w}}$ | `LI__necrosis_w` | relative width of the ramp of the necrosis trigger | $0.05$ | \- | ✓ |
| $\mathrm{LI}_{\mathrm{\_necrosis}}$ | `LI__necrosis` | necrosis, dead fraction of the cells \[0, 1\] | $0$ | \- |  |
| $\mathrm{LI}_{\mathrm{\_SIM\_Vmax}}$ | `LI__SIM_Vmax` | Vmax for S import |  | mmol/min/l |  |
| $\mathrm{LI}_{\mathrm{\_SIM\_Km\_S}}$ | `LI__SIM_Km_S` | Km for S import | $0.5$ | mmol/l | ✓ |
| $\mathrm{LI}_{\mathrm{\_PEX\_Vmax}}$ | `LI__PEX_Vmax` | Vmax for P export |  | mmol/min/l |  |
| $\mathrm{LI}_{\mathrm{\_PEX\_Km\_P}}$ | `LI__PEX_Km_P` | Km for P export | $0.5$ | mmol/l | ✓ |
| $\mathrm{LI}_{\mathrm{\_S2PT\_Vmax}}$ | `LI__S2PT_Vmax` | Vmax for S to P + T conversion | $0.05$ | mmol/min/l | ✓ |
| $\mathrm{LI}_{\mathrm{\_S2PT\_Km\_S}}$ | `LI__S2PT_Km_S` | Km for S to P + T conversion | $0.5$ | mmol/l | ✓ |
| $\mathrm{LI}_{\mathrm{\_TDETOX\_Vmax}}$ | `LI__TDETOX_Vmax` | Vmax for T detoxification | $0.005$ | mmol/min/l | ✓ |
| $\mathrm{LI}_{\mathrm{\_TDETOX\_Km\_T}}$ | `LI__TDETOX_Km_T` | Km for T detoxification | $0.5$ | mmol/l | ✓ |
| $\mathrm{LI}_{\mathrm{\_BODY2LIVER\_S\_flux}}$ | `LI__BODY2LIVER_S_flux` | BODY2LIVER\_S\_flux | $0$ | mmol/min | ✓ |
| $\mathrm{LI}_{\mathrm{\_LIVER2BODY\_S\_flux}}$ | `LI__LIVER2BODY_S_flux` | LIVER2BODY\_S\_flux | $0$ | mmol/min | ✓ |
| $\mathrm{LI}_{\mathrm{\_BODY2LIVER\_P\_flux}}$ | `LI__BODY2LIVER_P_flux` | BODY2LIVER\_P\_flux | $0$ | mmol/min | ✓ |
| $\mathrm{LI}_{\mathrm{\_LIVER2BODY\_P\_flux}}$ | `LI__LIVER2BODY_P_flux` | LIVER2BODY\_P\_flux | $0$ | mmol/min | ✓ |
| $\mathrm{LI}_{\mathrm{\_necrosis\_trigger}}$ | `LI__necrosis_trigger` | condition for necrosis |  | \- |  |
| $\mathrm{GU}_{\mathrm{\_F\_S\_abs}}$ | `GU__F_S_abs` | fraction absorbed S | $1$ | \- | ✓ |
| $\mathrm{GU}_{\mathrm{\_SABS\_k}}$ | `GU__SABS_k` | rate of S absorption | $1$ | 1/min | ✓ |
| $\mathrm{GU}_{\mathrm{\_POSTOMACH\_S}}$ | `GU__POSTOMACH_S` | oral dose in stomach S \[mg\] | $0$ | mg |  |
| $\mathrm{GU}_{\mathrm{\_Ka\_application\_S}}$ | `GU__Ka_application_S` | Ka \[1/hr\] application S | $1000$ | 1/hr | ✓ |
| $\mathrm{GU}_{\mathrm{\_Mr\_S}}$ | `GU__Mr_S` | Molecular weight S \[g/mole\] | $100$ | g/mol | ✓ |
| $\mathrm{GU}_{\mathrm{\_absorption}}$ | `GU__absorption` | absorption S |  | mmol/min |  |

## Initial values and assignment rules

The model starts with these values at $t = 0$.

$$
\begin{aligned}
\mathrm{Cki}_{\mathrm{plasma\_S}} &= 0 \\[1ex]
\mathrm{Cli}_{\mathrm{plasma\_S}} &= 0 \\[1ex]
\mathrm{Clu}_{\mathrm{plasma\_S}} &= 0 \\[1ex]
\mathrm{Cgu}_{\mathrm{plasma\_S}} &= 0 \\[1ex]
\mathrm{Cre}_{\mathrm{plasma\_S}} &= 0 \\[1ex]
\mathrm{Car}_{\mathrm{S}} &= 0 \\[1ex]
\mathrm{Cve}_{\mathrm{S}} &= 0 \\[1ex]
\mathrm{Cpo}_{\mathrm{S}} &= 0 \\[1ex]
\mathrm{Cmix}_{\mathrm{S}} &= 0 \\[1ex]
\mathrm{Chv}_{\mathrm{S}} &= 0 \\[1ex]
\mathrm{Afeces}_{\mathrm{S}} &= 0 \cdot \mathrm{Vfeces} \\[1ex]
\mathrm{Cgu}_{\mathrm{S}} &= 0 \\[1ex]
\mathrm{Cki}_{\mathrm{plasma\_P}} &= 0 \\[1ex]
\mathrm{Cli}_{\mathrm{plasma\_P}} &= 0 \\[1ex]
\mathrm{Clu}_{\mathrm{plasma\_P}} &= 0 \\[1ex]
\mathrm{Cgu}_{\mathrm{plasma\_P}} &= 0 \\[1ex]
\mathrm{Cre}_{\mathrm{plasma\_P}} &= 0 \\[1ex]
\mathrm{Car}_{\mathrm{P}} &= 0 \\[1ex]
\mathrm{Cve}_{\mathrm{P}} &= 0 \\[1ex]
\mathrm{Cpo}_{\mathrm{P}} &= 0 \\[1ex]
\mathrm{Cmix}_{\mathrm{P}} &= 0 \\[1ex]
\mathrm{Chv}_{\mathrm{P}} &= 0 \\[1ex]
\mathrm{Aurine}_{\mathrm{P}} &= 0 \cdot \mathrm{Vurine} \\[1ex]
\mathrm{LI}_{\mathrm{\_S}} &= 0 \\[1ex]
\mathrm{LI}_{\mathrm{\_P}} &= 0 \\[1ex]
\mathrm{LI}_{\mathrm{\_T}} &= 0 \\[1ex]
\mathrm{GU}_{\mathrm{\_S\_stomach}} &= 0 \cdot \mathrm{GU}_{\mathrm{\_Vstomach}} \\[1ex]
\mathrm{PODOSE}_{\mathrm{S}} &= 0 \\[1ex]
\mathrm{IVDOSE}_{\mathrm{S}} &= 0 \\[1ex]
\mathrm{cum}_{\mathrm{dose\_S}} &= 0 \\[1ex]
\mathrm{LI}_{\mathrm{\_protein\_random}} &= \operatorname{uniform}\mathopen{}\left(0, 1\right) \cdot 1 \\[1ex]
\mathrm{LI}_{\mathrm{\_tsim}} &= 0 \\[1ex]
\mathrm{LI}_{\mathrm{\_necrosis}} &= 0 \\[1ex]
\mathrm{GU}_{\mathrm{\_POSTOMACH\_S}} &= 0
\end{aligned}
$$

The assignment rules hold at every time $t$:

$$
\begin{aligned}
f_{\mathrm{shunts}} &= f_{\mathrm{cirrhosis}} \\[1ex]
f_{\mathrm{tissue\_loss}} &= f_{\mathrm{cirrhosis}} \\[1ex]
\mathrm{FVre} &= 1 - \mathrm{FVgu} - \mathrm{FVki} - \mathrm{FVli} \\
&\quad {} - \mathrm{FVlu} - \mathrm{FVve} - \mathrm{FVar} \\[1ex]
\mathrm{FQre} &= 1 - \mathrm{FQki} - \mathrm{FQh} \\[1ex]
\mathrm{BSA} &= 0.024265 \cdot \mathopen{}\left(\frac{\mathrm{BW}}{1}\right)^{0.5378} \cdot \mathopen{}\left(\frac{\mathrm{HEIGHT}}{1}\right)^{0.3964} \\[1ex]
\mathrm{CO} &= \mathrm{BW} \cdot \mathrm{COBW} + \frac{\mathopen{}\left(\mathrm{HR} - \mathrm{HRrest}\right) \cdot \mathrm{COHRI}}{60} \\[1ex]
\mathrm{QC} &= \frac{\mathrm{CO}}{1000} \cdot 60 \\[1ex]
\mathrm{Vgu} &= \mathrm{BW} \cdot \mathrm{FVgu} \\[1ex]
\mathrm{Vki} &= \mathrm{BW} \cdot \mathrm{FVki} \\[1ex]
\mathrm{Vli} &= \mathrm{BW} \cdot \mathrm{FVli} \\[1ex]
\mathrm{Vlu} &= \mathrm{BW} \cdot \mathrm{FVlu} \\[1ex]
\mathrm{Vre} &= \mathrm{BW} \cdot \mathrm{FVre} \\[1ex]
\mathrm{Vve} &= \mathrm{BW} \cdot \mathrm{FVve} - \frac{\mathrm{FVve}}{\mathrm{FVar} + \mathrm{FVve}} \cdot \mathrm{BW} \cdot \mathrm{Fblood} \cdot \mathopen{}\left(1 - \mathrm{FVve} - \mathrm{FVar}\right) \\[1ex]
\mathrm{Var} &= \mathrm{BW} \cdot \mathrm{FVar} - \frac{\mathrm{FVar}}{\mathrm{FVar} + \mathrm{FVve}} \cdot \mathrm{BW} \cdot \mathrm{Fblood} \cdot \mathopen{}\left(1 - \mathrm{FVve} - \mathrm{FVar}\right) \\[1ex]
\mathrm{Vpo} &= \mathopen{}\left(1 - \mathrm{HCT}\right) \cdot \mathopen{}\left(\mathrm{BW} \cdot \mathrm{FVpo} - \frac{\mathrm{FVpo}}{\mathrm{FVar} + \mathrm{FVve} + \mathrm{FVpo} + \mathrm{FVmix} + \mathrm{FVhv}} \cdot \mathrm{BW} \cdot \mathrm{Fblood} \cdot \mathopen{}\left(1 - \mathrm{FVar} - \mathrm{FVve} - \mathrm{FVpo} - \mathrm{FVmix} - \mathrm{FVhv}\right)\right) \\[1ex]
\mathrm{Vmix} &= \mathopen{}\left(1 - \mathrm{HCT}\right) \cdot \mathopen{}\left(\mathrm{BW} \cdot \mathrm{FVmix} - \frac{\mathrm{FVpo}}{\mathrm{FVar} + \mathrm{FVve} + \mathrm{FVpo} + \mathrm{FVmix} + \mathrm{FVhv}} \cdot \mathrm{BW} \cdot \mathrm{Fblood} \cdot \mathopen{}\left(1 - \mathrm{FVar} - \mathrm{FVve} - \mathrm{FVpo} - \mathrm{FVmix} - \mathrm{FVhv}\right)\right) \\[1ex]
\mathrm{Vhv} &= \mathopen{}\left(1 - \mathrm{HCT}\right) \cdot \mathopen{}\left(\mathrm{BW} \cdot \mathrm{FVhv} - \frac{\mathrm{FVhv}}{\mathrm{FVar} + \mathrm{FVve} + \mathrm{FVpo} + \mathrm{FVmix} + \mathrm{FVhv}} \cdot \mathrm{BW} \cdot \mathrm{Fblood} \cdot \mathopen{}\left(1 - \mathrm{FVar} - \mathrm{FVve} - \mathrm{FVpo} - \mathrm{FVmix} - \mathrm{FVhv}\right)\right) \\[1ex]
\mathrm{Qgu} &= \mathrm{QC} \cdot \mathrm{FQgu} \\[1ex]
\mathrm{Qki} &= \mathrm{QC} \cdot \mathrm{FQki} \\[1ex]
\mathrm{Qh} &= \mathrm{QC} \cdot \mathrm{FQh} \\[1ex]
\mathrm{Qha} &= \mathrm{Qh} - \mathrm{Qgu} \\[1ex]
\mathrm{Qlu} &= \mathrm{QC} \cdot \mathrm{FQlu} \\[1ex]
\mathrm{Qre} &= \mathrm{QC} \cdot \mathrm{FQre} \\[1ex]
\mathrm{Qpo} &= \mathrm{Qgu} \\[1ex]
\mathrm{Vki}_{\mathrm{plasma}} &= \mathrm{Vki} \cdot \mathrm{Fblood} \cdot \mathopen{}\left(1 - \mathrm{HCT}\right) \\[1ex]
\mathrm{Vki}_{\mathrm{tissue}} &= \mathrm{Vki} \cdot \mathopen{}\left(1 - \mathrm{Fblood}\right) \\[1ex]
\mathrm{Vli}_{\mathrm{plasma}} &= \mathrm{Vli} \cdot \mathrm{Fblood} \cdot \mathopen{}\left(1 - \mathrm{HCT}\right) \\[1ex]
\mathrm{Vli}_{\mathrm{tissue}} &= \mathrm{Vli} \cdot \mathopen{}\left(1 - f_{\mathrm{tissue\_loss}}\right) \cdot \mathopen{}\left(1 - \mathrm{Fblood}\right) \\[1ex]
\mathrm{Vlu}_{\mathrm{plasma}} &= \mathrm{Vlu} \cdot \mathrm{Fblood} \cdot \mathopen{}\left(1 - \mathrm{HCT}\right) \\[1ex]
\mathrm{Vlu}_{\mathrm{tissue}} &= \mathrm{Vlu} \cdot \mathopen{}\left(1 - \mathrm{Fblood}\right) \\[1ex]
\mathrm{Vgu}_{\mathrm{plasma}} &= \mathrm{Vgu} \cdot \mathrm{Fblood} \cdot \mathopen{}\left(1 - \mathrm{HCT}\right) \\[1ex]
\mathrm{Vgu}_{\mathrm{tissue}} &= \mathrm{Vgu} \cdot \mathopen{}\left(1 - \mathrm{Fblood}\right) \\[1ex]
\mathrm{Vre}_{\mathrm{plasma}} &= \mathrm{Vre} \cdot \mathrm{Fblood} \cdot \mathopen{}\left(1 - \mathrm{HCT}\right) \\[1ex]
\mathrm{Vre}_{\mathrm{tissue}} &= \mathrm{Vre} \cdot \mathopen{}\left(1 - \mathrm{Fblood}\right) \\[1ex]
\mathrm{Ki}_{\mathrm{S}} &= \frac{0.693}{\mathrm{ti}_{\mathrm{S}}} \cdot 60 \\[1ex]
\mathrm{Xfeces}_{\mathrm{S}} &= \mathrm{Afeces}_{\mathrm{S}} \cdot \mathrm{Mr}_{\mathrm{S}} \\[1ex]
\mathrm{Xurine}_{\mathrm{P}} &= \mathrm{Aurine}_{\mathrm{P}} \cdot \mathrm{Mr}_{\mathrm{P}} \\[1ex]
\mathrm{LI}_{\mathrm{\_SIM\_Vmax}} &= \mathrm{LI}_{\mathrm{\_S2PT\_Vmax}} \cdot 100 \\[1ex]
\mathrm{LI}_{\mathrm{\_PEX\_Vmax}} &= \mathrm{LI}_{\mathrm{\_S2PT\_Vmax}} \cdot 100 \\[1ex]
\mathrm{LI}_{\mathrm{\_necrosis\_trigger}} &= \begin{cases} 0 & \text{if } \mathrm{LI}_{\mathrm{\_T}} \leq \mathrm{LI}_{\mathrm{\_T\_threshold}} \\ 1 & \text{if } \mathrm{LI}_{\mathrm{\_T}} \geq \mathrm{LI}_{\mathrm{\_T\_threshold}} \cdot \mathopen{}\left(1 + \mathrm{LI}_{\mathrm{\_necrosis\_w}}\right) \\ \mathopen{}\left(\frac{\mathrm{LI}_{\mathrm{\_T}} - \mathrm{LI}_{\mathrm{\_T\_threshold}}}{\mathrm{LI}_{\mathrm{\_necrosis\_w}} \cdot \mathrm{LI}_{\mathrm{\_T\_threshold}}}\right)^{2} \cdot \mathopen{}\left(3 - 2 \cdot \frac{\mathrm{LI}_{\mathrm{\_T}} - \mathrm{LI}_{\mathrm{\_T\_threshold}}}{\mathrm{LI}_{\mathrm{\_necrosis\_w}} \cdot \mathrm{LI}_{\mathrm{\_T\_threshold}}}\right) & \text{otherwise} \end{cases} \\[1ex]
\mathrm{LI}_{\mathrm{\_protein}} &= \begin{cases} 0.5 & \text{if } \mathopen{}\left| \mathrm{LI}_{\mathrm{\_pattern}} - 0 \right| < 10^{-6} \\ \mathrm{LI}_{\mathrm{\_position}} & \text{if } \mathopen{}\left| \mathrm{LI}_{\mathrm{\_pattern}} - 1 \right| < 10^{-6} \\ 1 - \frac{\mathopen{}\left(1 - \mathrm{LI}_{\mathrm{\_position}}\right)^{10}}{\mathopen{}\left(1 - \mathrm{LI}_{\mathrm{\_position}}\right)^{10} + 0.25^{10}} & \text{if } \mathopen{}\left| \mathrm{LI}_{\mathrm{\_pattern}} - 2 \right| < 10^{-6} \\ 1 - \mathrm{LI}_{\mathrm{\_position}} & \text{if } \mathopen{}\left| \mathrm{LI}_{\mathrm{\_pattern}} - 3 \right| < 10^{-6} \\ 1 - \frac{\mathrm{LI}_{\mathrm{\_position}}^{10}}{\mathrm{LI}_{\mathrm{\_position}}^{10} + 0.25^{10}} & \text{if } \mathopen{}\left| \mathrm{LI}_{\mathrm{\_pattern}} - 4 \right| < 10^{-6} \\ \mathrm{LI}_{\mathrm{\_protein\_random}} & \text{if } \mathopen{}\left| \mathrm{LI}_{\mathrm{\_pattern}} - 5 \right| < 10^{-6} \\ 1 - \frac{\mathopen{}\left(1 + 0.5847^{1.954}\right) \cdot \mathopen{}\left(1 - \mathrm{LI}_{\mathrm{\_position}}\right)^{1.954}}{\mathopen{}\left(1 - \mathrm{LI}_{\mathrm{\_position}}\right)^{1.954} + 0.5847^{1.954}} & \text{if } \mathopen{}\left| \mathrm{LI}_{\mathrm{\_pattern}} - 6 \right| < 10^{-6} \\ \mathrm{LI}_{\mathrm{\_protein\_ext}} & \text{if } \mathopen{}\left| \mathrm{LI}_{\mathrm{\_pattern}} - 7 \right| < 10^{-6} \\ \mathrm{LI}_{\mathrm{\_protein\_random}} & \text{otherwise} \end{cases} \\[1ex]
\mathrm{GU}_{\mathrm{\_absorption}} &= \mathrm{GU}_{\mathrm{\_SABS\_k}} \cdot \mathrm{Vgu} \cdot \mathrm{Cgu}_{\mathrm{S}}
\end{aligned}
$$

## Reactions

| Rate | Id | Name | Equation | Modifiers |
| --- | --- | --- | --- | --- |
| $v_{\mathrm{iv\_S}}$ | `iv_S` | iv S | $\varnothing \longrightarrow \mathrm{Cve}_{\mathrm{S}}$ |  |
| $v_{\mathrm{Flow\_ar\_ki\_S}}$ | `Flow_ar_ki_S` | inflow kidney S | $\mathrm{Car}_{\mathrm{S}} \longrightarrow \mathrm{Cki}_{\mathrm{plasma\_S}}$ |  |
| $v_{\mathrm{Flow\_ki\_ve\_S}}$ | `Flow_ki_ve_S` | outflow kidney S | $\mathrm{Cki}_{\mathrm{plasma\_S}} \longrightarrow \mathrm{Cve}_{\mathrm{S}}$ |  |
| $v_{\mathrm{Flow\_ar\_li\_S}}$ | `Flow_ar_li_S` | arterial inflow liver S | $\mathrm{Car}_{\mathrm{S}} \longrightarrow \mathrm{Cmix}_{\mathrm{S}}$ |  |
| $v_{\mathrm{Flow\_ar\_hv\_S}}$ | `Flow_ar_hv_S` | flow arterial shunts | $\mathrm{Car}_{\mathrm{S}} \longrightarrow \mathrm{Chv}_{\mathrm{S}}$ |  |
| $v_{\mathrm{Flow\_po\_li\_S}}$ | `Flow_po_li_S` | outflow po S | $\mathrm{Cpo}_{\mathrm{S}} \longrightarrow \mathrm{Cmix}_{\mathrm{S}}$ |  |
| $v_{\mathrm{Flow\_po\_hv\_S}}$ | `Flow_po_hv_S` | flow portal shunts | $\mathrm{Cpo}_{\mathrm{S}} \longrightarrow \mathrm{Chv}_{\mathrm{S}}$ |  |
| $v_{\mathrm{Flow\_mix\_li\_S}}$ | `Flow_mix_li_S` | transport liver S | $\mathrm{Cmix}_{\mathrm{S}} \longrightarrow \mathrm{Cli}_{\mathrm{plasma\_S}}$ |  |
| $v_{\mathrm{Flow\_li\_hv\_S}}$ | `Flow_li_hv_S` | outflow liver S | $\mathrm{Cli}_{\mathrm{plasma\_S}} \longrightarrow \mathrm{Chv}_{\mathrm{S}}$ |  |
| $v_{\mathrm{Flow\_hv\_ve\_S}}$ | `Flow_hv_ve_S` | outflow hepatic vein S | $\mathrm{Chv}_{\mathrm{S}} \longrightarrow \mathrm{Cve}_{\mathrm{S}}$ |  |
| $v_{\mathrm{BODY2LIVER\_S}}$ | `BODY2LIVER_S` | BODY2LIVER\_S | $\mathrm{Cmix}_{\mathrm{S}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{LIVER2BODY\_S}}$ | `LIVER2BODY_S` | LIVER2BODY\_S | $\varnothing \longrightarrow \mathrm{Chv}_{\mathrm{S}}$ |  |
| $v_{\mathrm{Flow\_ve\_lu\_S}}$ | `Flow_ve_lu_S` | inflow lung S | $\mathrm{Cve}_{\mathrm{S}} \longrightarrow \mathrm{Clu}_{\mathrm{plasma\_S}}$ |  |
| $v_{\mathrm{Flow\_lu\_ar\_S}}$ | `Flow_lu_ar_S` | outflow lung S | $\mathrm{Clu}_{\mathrm{plasma\_S}} \longrightarrow \mathrm{Car}_{\mathrm{S}}$ |  |
| $v_{\mathrm{Flow\_ar\_gu\_S}}$ | `Flow_ar_gu_S` | inflow gut S | $\mathrm{Car}_{\mathrm{S}} \longrightarrow \mathrm{Cgu}_{\mathrm{plasma\_S}}$ |  |
| $v_{\mathrm{Flow\_gu\_po\_S}}$ | `Flow_gu_po_S` | outflow gut S | $\mathrm{Cgu}_{\mathrm{plasma\_S}} \longrightarrow \mathrm{Cpo}_{\mathrm{S}}$ |  |
| $v_{\mathrm{Flow\_ar\_re\_S}}$ | `Flow_ar_re_S` | inflow rest S | $\mathrm{Car}_{\mathrm{S}} \longrightarrow \mathrm{Cre}_{\mathrm{plasma\_S}}$ |  |
| $v_{\mathrm{Flow\_re\_ve\_S}}$ | `Flow_re_ve_S` | outflow rest S | $\mathrm{Cre}_{\mathrm{plasma\_S}} \longrightarrow \mathrm{Cve}_{\mathrm{S}}$ |  |
| $v_{\mathrm{Flow\_ar\_ki\_P}}$ | `Flow_ar_ki_P` | inflow kidney P | $\mathrm{Car}_{\mathrm{P}} \longrightarrow \mathrm{Cki}_{\mathrm{plasma\_P}}$ |  |
| $v_{\mathrm{Flow\_ki\_ve\_P}}$ | `Flow_ki_ve_P` | outflow kidney P | $\mathrm{Cki}_{\mathrm{plasma\_P}} \longrightarrow \mathrm{Cve}_{\mathrm{P}}$ |  |
| $v_{\mathrm{Flow\_ar\_li\_P}}$ | `Flow_ar_li_P` | arterial inflow liver P | $\mathrm{Car}_{\mathrm{P}} \longrightarrow \mathrm{Cmix}_{\mathrm{P}}$ |  |
| $v_{\mathrm{Flow\_ar\_hv\_P}}$ | `Flow_ar_hv_P` | flow arterial shunts | $\mathrm{Car}_{\mathrm{P}} \longrightarrow \mathrm{Chv}_{\mathrm{P}}$ |  |
| $v_{\mathrm{Flow\_po\_li\_P}}$ | `Flow_po_li_P` | outflow po P | $\mathrm{Cpo}_{\mathrm{P}} \longrightarrow \mathrm{Cmix}_{\mathrm{P}}$ |  |
| $v_{\mathrm{Flow\_po\_hv\_P}}$ | `Flow_po_hv_P` | flow portal shunts | $\mathrm{Cpo}_{\mathrm{P}} \longrightarrow \mathrm{Chv}_{\mathrm{P}}$ |  |
| $v_{\mathrm{Flow\_mix\_li\_P}}$ | `Flow_mix_li_P` | transport liver P | $\mathrm{Cmix}_{\mathrm{P}} \longrightarrow \mathrm{Cli}_{\mathrm{plasma\_P}}$ |  |
| $v_{\mathrm{Flow\_li\_hv\_P}}$ | `Flow_li_hv_P` | outflow liver P | $\mathrm{Cli}_{\mathrm{plasma\_P}} \longrightarrow \mathrm{Chv}_{\mathrm{P}}$ |  |
| $v_{\mathrm{Flow\_hv\_ve\_P}}$ | `Flow_hv_ve_P` | outflow hepatic vein P | $\mathrm{Chv}_{\mathrm{P}} \longrightarrow \mathrm{Cve}_{\mathrm{P}}$ |  |
| $v_{\mathrm{BODY2LIVER\_P}}$ | `BODY2LIVER_P` | BODY2LIVER\_P | $\mathrm{Cmix}_{\mathrm{P}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{LIVER2BODY\_P}}$ | `LIVER2BODY_P` | LIVER2BODY\_P | $\varnothing \longrightarrow \mathrm{Chv}_{\mathrm{P}}$ |  |
| $v_{\mathrm{Flow\_ve\_lu\_P}}$ | `Flow_ve_lu_P` | inflow lung P | $\mathrm{Cve}_{\mathrm{P}} \longrightarrow \mathrm{Clu}_{\mathrm{plasma\_P}}$ |  |
| $v_{\mathrm{Flow\_lu\_ar\_P}}$ | `Flow_lu_ar_P` | outflow lung P | $\mathrm{Clu}_{\mathrm{plasma\_P}} \longrightarrow \mathrm{Car}_{\mathrm{P}}$ |  |
| $v_{\mathrm{Flow\_ar\_gu\_P}}$ | `Flow_ar_gu_P` | inflow gut P | $\mathrm{Car}_{\mathrm{P}} \longrightarrow \mathrm{Cgu}_{\mathrm{plasma\_P}}$ |  |
| $v_{\mathrm{Flow\_gu\_po\_P}}$ | `Flow_gu_po_P` | outflow gut P | $\mathrm{Cgu}_{\mathrm{plasma\_P}} \longrightarrow \mathrm{Cpo}_{\mathrm{P}}$ |  |
| $v_{\mathrm{Flow\_ar\_re\_P}}$ | `Flow_ar_re_P` | inflow rest P | $\mathrm{Car}_{\mathrm{P}} \longrightarrow \mathrm{Cre}_{\mathrm{plasma\_P}}$ |  |
| $v_{\mathrm{Flow\_re\_ve\_P}}$ | `Flow_re_ve_P` | outflow rest P | $\mathrm{Cre}_{\mathrm{plasma\_P}} \longrightarrow \mathrm{Cve}_{\mathrm{P}}$ |  |
| $v_{\mathrm{KI\_\_PEX}}$ | `KI__PEX` | excretion P | $\mathrm{Cki}_{\mathrm{plasma\_P}} \longrightarrow \mathrm{Aurine}_{\mathrm{P}}$ |  |
| $v_{\mathrm{LI\_\_SIM}}$ | `LI__SIM` | substrate import (SIM) | $\mathrm{Cli}_{\mathrm{plasma\_S}} \rightleftharpoons \mathrm{LI}_{\mathrm{\_S}}$ |  |
| $v_{\mathrm{LI\_\_PEX}}$ | `LI__PEX` | product export (PEX) | $\mathrm{LI}_{\mathrm{\_P}} \rightleftharpoons \mathrm{Cli}_{\mathrm{plasma\_P}}$ |  |
| $v_{\mathrm{LI\_\_S2PT}}$ | `LI__S2PT` | substrate to product conversion (S2PT) | $\mathrm{LI}_{\mathrm{\_S}} \longrightarrow \mathrm{LI}_{\mathrm{\_P}} + \mathrm{LI}_{\mathrm{\_T}}$ | $\mathrm{LI}_{\mathrm{\_protein}}$ |
| $v_{\mathrm{LI\_\_TDETOX}}$ | `LI__TDETOX` | detoxification T (TDETOX) | $\mathrm{LI}_{\mathrm{\_T}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{LI\_\_BODY2LIVER\_S}}$ | `LI__BODY2LIVER_S` | BODY2LIVER\_S | $\varnothing \longrightarrow \mathrm{Cli}_{\mathrm{plasma\_S}}$ |  |
| $v_{\mathrm{LI\_\_LIVER2BODY\_S}}$ | `LI__LIVER2BODY_S` | LIVER2BODY\_S | $\mathrm{Cli}_{\mathrm{plasma\_S}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{LI\_\_BODY2LIVER\_P}}$ | `LI__BODY2LIVER_P` | BODY2LIVER\_P | $\varnothing \longrightarrow \mathrm{Cli}_{\mathrm{plasma\_P}}$ |  |
| $v_{\mathrm{LI\_\_LIVER2BODY\_P}}$ | `LI__LIVER2BODY_P` | LIVER2BODY\_P | $\mathrm{Cli}_{\mathrm{plasma\_P}} \longrightarrow \varnothing$ |  |
| $v_{\mathrm{GU\_\_SABS}}$ | `GU__SABS` | absorption S | $\mathrm{Cgu}_{\mathrm{S}} \longrightarrow \mathrm{Cgu}_{\mathrm{plasma\_S}}$ |  |
| $v_{\mathrm{GU\_\_SEXC}}$ | `GU__SEXC` | excretion S (feces) | $\mathrm{Cgu}_{\mathrm{S}} \longrightarrow \mathrm{Afeces}_{\mathrm{S}}$ |  |
| $v_{\mathrm{GU\_\_application\_S}}$ | `GU__application_S` | PO application S | $\varnothing \longrightarrow \mathrm{GU}_{\mathrm{\_S\_stomach}}$ |  |
| $v_{\mathrm{GU\_\_dissolution\_S}}$ | `GU__dissolution_S` | dissolution S | $\mathrm{GU}_{\mathrm{\_S\_stomach}} \longrightarrow \mathrm{Cgu}_{\mathrm{S}}$ |  |

The rates of the reactions are:

$$
\begin{aligned}
v_{\mathrm{iv\_S}} &= \frac{\mathrm{Ki}_{\mathrm{S}} \cdot \mathrm{IVDOSE}_{\mathrm{S}}}{\mathrm{Mr}_{\mathrm{S}}} \\[1ex]
v_{\mathrm{Flow\_ar\_ki\_S}} &= \mathrm{Qki} \cdot \mathrm{Car}_{\mathrm{S}} \\[1ex]
v_{\mathrm{Flow\_ki\_ve\_S}} &= \mathrm{Qki} \cdot \mathrm{Cki}_{\mathrm{plasma\_S}} \\[1ex]
v_{\mathrm{Flow\_ar\_li\_S}} &= \mathopen{}\left(1 - f_{\mathrm{shunts}}\right) \cdot \mathrm{Qha} \cdot \mathrm{Car}_{\mathrm{S}} \\[1ex]
v_{\mathrm{Flow\_ar\_hv\_S}} &= f_{\mathrm{shunts}} \cdot \mathrm{Qha} \cdot \mathrm{Car}_{\mathrm{S}} \\[1ex]
v_{\mathrm{Flow\_po\_li\_S}} &= \mathopen{}\left(1 - f_{\mathrm{shunts}}\right) \cdot \mathrm{Qpo} \cdot \mathrm{Cpo}_{\mathrm{S}} \\[1ex]
v_{\mathrm{Flow\_po\_hv\_S}} &= f_{\mathrm{shunts}} \cdot \mathrm{Qpo} \cdot \mathrm{Cpo}_{\mathrm{S}} \\[1ex]
v_{\mathrm{Flow\_mix\_li\_S}} &= \mathopen{}\left(1 - f_{\mathrm{tpm}}\right) \cdot \mathopen{}\left(1 - f_{\mathrm{shunts}}\right) \cdot \mathopen{}\left(\mathrm{Qpo} + \mathrm{Qha}\right) \cdot \mathrm{Cmix}_{\mathrm{S}} \\[1ex]
v_{\mathrm{Flow\_li\_hv\_S}} &= \mathopen{}\left(1 - f_{\mathrm{tpm}}\right) \cdot \mathopen{}\left(1 - f_{\mathrm{shunts}}\right) \cdot \mathopen{}\left(\mathrm{Qpo} + \mathrm{Qha}\right) \cdot \mathrm{Cli}_{\mathrm{plasma\_S}} \\[1ex]
v_{\mathrm{Flow\_hv\_ve\_S}} &= \mathrm{Qh} \cdot \mathrm{Chv}_{\mathrm{S}} \\[1ex]
v_{\mathrm{BODY2LIVER\_S}} &= f_{\mathrm{tpm}} \cdot \mathopen{}\left(1 - f_{\mathrm{shunts}}\right) \cdot \mathopen{}\left(\mathrm{Qpo} + \mathrm{Qha}\right) \cdot \mathrm{Cmix}_{\mathrm{S}} \\[1ex]
v_{\mathrm{LIVER2BODY\_S}} &= f_{\mathrm{tpm}} \cdot \mathrm{LIVER2BODY}_{\mathrm{S\_flux}} \\[1ex]
v_{\mathrm{Flow\_ve\_lu\_S}} &= \mathrm{Qlu} \cdot \mathrm{Cve}_{\mathrm{S}} \\[1ex]
v_{\mathrm{Flow\_lu\_ar\_S}} &= \mathrm{Qlu} \cdot \mathrm{Clu}_{\mathrm{plasma\_S}} \\[1ex]
v_{\mathrm{Flow\_ar\_gu\_S}} &= \mathrm{Qgu} \cdot \mathrm{Car}_{\mathrm{S}} \\[1ex]
v_{\mathrm{Flow\_gu\_po\_S}} &= \mathrm{Qgu} \cdot \mathrm{Cgu}_{\mathrm{plasma\_S}} \\[1ex]
v_{\mathrm{Flow\_ar\_re\_S}} &= \mathrm{Qre} \cdot \mathrm{Car}_{\mathrm{S}} \\[1ex]
v_{\mathrm{Flow\_re\_ve\_S}} &= \mathrm{Qre} \cdot \mathrm{Cre}_{\mathrm{plasma\_S}} \\[1ex]
v_{\mathrm{Flow\_ar\_ki\_P}} &= \mathrm{Qki} \cdot \mathrm{Car}_{\mathrm{P}} \\[1ex]
v_{\mathrm{Flow\_ki\_ve\_P}} &= \mathrm{Qki} \cdot \mathrm{Cki}_{\mathrm{plasma\_P}} \\[1ex]
v_{\mathrm{Flow\_ar\_li\_P}} &= \mathopen{}\left(1 - f_{\mathrm{shunts}}\right) \cdot \mathrm{Qha} \cdot \mathrm{Car}_{\mathrm{P}} \\[1ex]
v_{\mathrm{Flow\_ar\_hv\_P}} &= f_{\mathrm{shunts}} \cdot \mathrm{Qha} \cdot \mathrm{Car}_{\mathrm{P}} \\[1ex]
v_{\mathrm{Flow\_po\_li\_P}} &= \mathopen{}\left(1 - f_{\mathrm{shunts}}\right) \cdot \mathrm{Qpo} \cdot \mathrm{Cpo}_{\mathrm{P}} \\[1ex]
v_{\mathrm{Flow\_po\_hv\_P}} &= f_{\mathrm{shunts}} \cdot \mathrm{Qpo} \cdot \mathrm{Cpo}_{\mathrm{P}} \\[1ex]
v_{\mathrm{Flow\_mix\_li\_P}} &= \mathopen{}\left(1 - f_{\mathrm{tpm}}\right) \cdot \mathopen{}\left(1 - f_{\mathrm{shunts}}\right) \cdot \mathopen{}\left(\mathrm{Qpo} + \mathrm{Qha}\right) \cdot \mathrm{Cmix}_{\mathrm{P}} \\[1ex]
v_{\mathrm{Flow\_li\_hv\_P}} &= \mathopen{}\left(1 - f_{\mathrm{tpm}}\right) \cdot \mathopen{}\left(1 - f_{\mathrm{shunts}}\right) \cdot \mathopen{}\left(\mathrm{Qpo} + \mathrm{Qha}\right) \cdot \mathrm{Cli}_{\mathrm{plasma\_P}} \\[1ex]
v_{\mathrm{Flow\_hv\_ve\_P}} &= \mathrm{Qh} \cdot \mathrm{Chv}_{\mathrm{P}} \\[1ex]
v_{\mathrm{BODY2LIVER\_P}} &= f_{\mathrm{tpm}} \cdot \mathopen{}\left(1 - f_{\mathrm{shunts}}\right) \cdot \mathopen{}\left(\mathrm{Qpo} + \mathrm{Qha}\right) \cdot \mathrm{Cmix}_{\mathrm{P}} \\[1ex]
v_{\mathrm{LIVER2BODY\_P}} &= f_{\mathrm{tpm}} \cdot \mathrm{LIVER2BODY}_{\mathrm{P\_flux}} \\[1ex]
v_{\mathrm{Flow\_ve\_lu\_P}} &= \mathrm{Qlu} \cdot \mathrm{Cve}_{\mathrm{P}} \\[1ex]
v_{\mathrm{Flow\_lu\_ar\_P}} &= \mathrm{Qlu} \cdot \mathrm{Clu}_{\mathrm{plasma\_P}} \\[1ex]
v_{\mathrm{Flow\_ar\_gu\_P}} &= \mathrm{Qgu} \cdot \mathrm{Car}_{\mathrm{P}} \\[1ex]
v_{\mathrm{Flow\_gu\_po\_P}} &= \mathrm{Qgu} \cdot \mathrm{Cgu}_{\mathrm{plasma\_P}} \\[1ex]
v_{\mathrm{Flow\_ar\_re\_P}} &= \mathrm{Qre} \cdot \mathrm{Car}_{\mathrm{P}} \\[1ex]
v_{\mathrm{Flow\_re\_ve\_P}} &= \mathrm{Qre} \cdot \mathrm{Cre}_{\mathrm{plasma\_P}} \\[1ex]
v_{\mathrm{KI\_\_PEX}} &= \mathrm{KI}_{\mathrm{\_PEX\_k}} \cdot \mathrm{Vki}_{\mathrm{tissue}} \cdot \mathrm{Cki}_{\mathrm{plasma\_P}} \\[1ex]
v_{\mathrm{LI\_\_SIM}} &= \frac{\frac{\mathrm{LI}_{\mathrm{\_f\_metabolism}} \cdot \mathopen{}\left(1 - \mathrm{LI}_{\mathrm{\_necrosis}}\right) \cdot \mathrm{Vli}_{\mathrm{tissue}} \cdot \mathrm{LI}_{\mathrm{\_SIM\_Vmax}}}{\mathrm{LI}_{\mathrm{\_SIM\_Km\_S}}} \cdot \mathopen{}\left(\mathrm{Cli}_{\mathrm{plasma\_S}} - \mathrm{LI}_{\mathrm{\_S}}\right)}{1 + \frac{\mathrm{Cli}_{\mathrm{plasma\_S}}}{\mathrm{LI}_{\mathrm{\_SIM\_Km\_S}}} + \frac{\mathrm{LI}_{\mathrm{\_S}}}{\mathrm{LI}_{\mathrm{\_SIM\_Km\_S}}}} \\[1ex]
v_{\mathrm{LI\_\_PEX}} &= \frac{\frac{\mathrm{LI}_{\mathrm{\_f\_metabolism}} \cdot \mathopen{}\left(1 - \mathrm{LI}_{\mathrm{\_necrosis}}\right) \cdot \mathrm{Vli}_{\mathrm{tissue}} \cdot \mathrm{LI}_{\mathrm{\_PEX\_Vmax}}}{\mathrm{LI}_{\mathrm{\_PEX\_Km\_P}}} \cdot \mathopen{}\left(\mathrm{LI}_{\mathrm{\_P}} - \mathrm{Cli}_{\mathrm{plasma\_P}}\right)}{1 + \frac{\mathrm{Cli}_{\mathrm{plasma\_P}}}{\mathrm{LI}_{\mathrm{\_PEX\_Km\_P}}} + \frac{\mathrm{LI}_{\mathrm{\_P}}}{\mathrm{LI}_{\mathrm{\_PEX\_Km\_P}}}} \\[1ex]
v_{\mathrm{LI\_\_S2PT}} &= \mathrm{LI}_{\mathrm{\_f\_metabolism}} \cdot \mathopen{}\left(1 - \mathrm{LI}_{\mathrm{\_necrosis}}\right) \cdot \mathrm{Vli}_{\mathrm{tissue}} \cdot \mathrm{LI}_{\mathrm{\_protein}} \cdot \mathrm{LI}_{\mathrm{\_S2PT\_Vmax}} \cdot \frac{\mathrm{LI}_{\mathrm{\_S}}}{\mathrm{LI}_{\mathrm{\_S}} + \mathrm{LI}_{\mathrm{\_S2PT\_Km\_S}}} \\[1ex]
v_{\mathrm{LI\_\_TDETOX}} &= \mathrm{LI}_{\mathrm{\_f\_metabolism}} \cdot \mathopen{}\left(1 - \mathrm{LI}_{\mathrm{\_necrosis}}\right) \cdot \mathrm{Vli}_{\mathrm{tissue}} \cdot \mathrm{LI}_{\mathrm{\_TDETOX\_Vmax}} \cdot \frac{\mathrm{LI}_{\mathrm{\_T}}}{\mathrm{LI}_{\mathrm{\_T}} + \mathrm{LI}_{\mathrm{\_TDETOX\_Km\_T}}} \\[1ex]
v_{\mathrm{LI\_\_BODY2LIVER\_S}} &= f_{\mathrm{tpm}} \cdot \mathrm{LI}_{\mathrm{\_BODY2LIVER\_S\_flux}} \\[1ex]
v_{\mathrm{LI\_\_LIVER2BODY\_S}} &= f_{\mathrm{tpm}} \cdot \mathrm{LI}_{\mathrm{\_LIVER2BODY\_S\_flux}} \\[1ex]
v_{\mathrm{LI\_\_BODY2LIVER\_P}} &= f_{\mathrm{tpm}} \cdot \mathrm{LI}_{\mathrm{\_BODY2LIVER\_P\_flux}} \\[1ex]
v_{\mathrm{LI\_\_LIVER2BODY\_P}} &= f_{\mathrm{tpm}} \cdot \mathrm{LI}_{\mathrm{\_LIVER2BODY\_P\_flux}} \\[1ex]
v_{\mathrm{GU\_\_SABS}} &= \mathrm{GU}_{\mathrm{\_F\_S\_abs}} \cdot \mathrm{GU}_{\mathrm{\_absorption}} \\[1ex]
v_{\mathrm{GU\_\_SEXC}} &= \mathopen{}\left(1 - \mathrm{GU}_{\mathrm{\_F\_S\_abs}}\right) \cdot \mathrm{GU}_{\mathrm{\_absorption}} \\[1ex]
v_{\mathrm{GU\_\_application\_S}} &= \frac{\frac{\mathrm{GU}_{\mathrm{\_Ka\_application\_S}}}{60} \cdot \mathrm{PODOSE}_{\mathrm{S}}}{\mathrm{GU}_{\mathrm{\_Mr\_S}}} \\[1ex]
v_{\mathrm{GU\_\_dissolution\_S}} &= \frac{\frac{\mathrm{Ka}_{\mathrm{dis\_S}}}{60} \cdot \mathrm{GU}_{\mathrm{\_POSTOMACH\_S}}}{\mathrm{GU}_{\mathrm{\_Mr\_S}}}
\end{aligned}
$$

## ODE system

The states change in time with the rates of the reactions and the rate rules:

$$
\begin{aligned}
\frac{\mathrm{d} \,\mathrm{Cki}_{\mathrm{plasma\_S}}}{\mathrm{d} t} &= \frac{v_{\mathrm{Flow\_ar\_ki\_S}} - v_{\mathrm{Flow\_ki\_ve\_S}}}{\mathrm{Vki}_{\mathrm{plasma}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cli}_{\mathrm{plasma\_S}}}{\mathrm{d} t} &= \frac{1}{\mathrm{Vli}_{\mathrm{plasma}}} \Bigl( v_{\mathrm{Flow\_mix\_li\_S}} - v_{\mathrm{Flow\_li\_hv\_S}} - v_{\mathrm{LI\_\_SIM}} + v_{\mathrm{LI\_\_BODY2LIVER\_S}} \\
&\quad {} - v_{\mathrm{LI\_\_LIVER2BODY\_S}} \Bigr) \\[1ex]
\frac{\mathrm{d} \,\mathrm{Clu}_{\mathrm{plasma\_S}}}{\mathrm{d} t} &= \frac{v_{\mathrm{Flow\_ve\_lu\_S}} - v_{\mathrm{Flow\_lu\_ar\_S}}}{\mathrm{Vlu}_{\mathrm{plasma}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cgu}_{\mathrm{plasma\_S}}}{\mathrm{d} t} &= \frac{v_{\mathrm{Flow\_ar\_gu\_S}} - v_{\mathrm{Flow\_gu\_po\_S}} + v_{\mathrm{GU\_\_SABS}}}{\mathrm{Vgu}_{\mathrm{plasma}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cre}_{\mathrm{plasma\_S}}}{\mathrm{d} t} &= \frac{v_{\mathrm{Flow\_ar\_re\_S}} - v_{\mathrm{Flow\_re\_ve\_S}}}{\mathrm{Vre}_{\mathrm{plasma}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Car}_{\mathrm{S}}}{\mathrm{d} t} &= \frac{1}{\mathrm{Var}} \Bigl( -v_{\mathrm{Flow\_ar\_ki\_S}} - v_{\mathrm{Flow\_ar\_li\_S}} - v_{\mathrm{Flow\_ar\_hv\_S}} + v_{\mathrm{Flow\_lu\_ar\_S}} \\
&\quad {} - v_{\mathrm{Flow\_ar\_gu\_S}} - v_{\mathrm{Flow\_ar\_re\_S}} \Bigr) \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cve}_{\mathrm{S}}}{\mathrm{d} t} &= \frac{1}{\mathrm{Vve}} \Bigl( v_{\mathrm{iv\_S}} + v_{\mathrm{Flow\_ki\_ve\_S}} + v_{\mathrm{Flow\_hv\_ve\_S}} - v_{\mathrm{Flow\_ve\_lu\_S}} \\
&\quad {} + v_{\mathrm{Flow\_re\_ve\_S}} \Bigr) \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cpo}_{\mathrm{S}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{Flow\_po\_li\_S}} - v_{\mathrm{Flow\_po\_hv\_S}} + v_{\mathrm{Flow\_gu\_po\_S}}}{\mathrm{Vpo}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cmix}_{\mathrm{S}}}{\mathrm{d} t} &= \frac{v_{\mathrm{Flow\_ar\_li\_S}} + v_{\mathrm{Flow\_po\_li\_S}} - v_{\mathrm{Flow\_mix\_li\_S}} - v_{\mathrm{BODY2LIVER\_S}}}{\mathrm{Vmix}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Chv}_{\mathrm{S}}}{\mathrm{d} t} &= \frac{1}{\mathrm{Vhv}} \Bigl( v_{\mathrm{Flow\_ar\_hv\_S}} + v_{\mathrm{Flow\_po\_hv\_S}} + v_{\mathrm{Flow\_li\_hv\_S}} - v_{\mathrm{Flow\_hv\_ve\_S}} \\
&\quad {} + v_{\mathrm{LIVER2BODY\_S}} \Bigr) \\[1ex]
\frac{\mathrm{d} \,\mathrm{Afeces}_{\mathrm{S}}}{\mathrm{d} t} &= v_{\mathrm{GU\_\_SEXC}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cgu}_{\mathrm{S}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{GU\_\_SABS}} - v_{\mathrm{GU\_\_SEXC}} + v_{\mathrm{GU\_\_dissolution\_S}}}{\mathrm{Vgu}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cki}_{\mathrm{plasma\_P}}}{\mathrm{d} t} &= \frac{v_{\mathrm{Flow\_ar\_ki\_P}} - v_{\mathrm{Flow\_ki\_ve\_P}} - v_{\mathrm{KI\_\_PEX}}}{\mathrm{Vki}_{\mathrm{plasma}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cli}_{\mathrm{plasma\_P}}}{\mathrm{d} t} &= \frac{1}{\mathrm{Vli}_{\mathrm{plasma}}} \Bigl( v_{\mathrm{Flow\_mix\_li\_P}} - v_{\mathrm{Flow\_li\_hv\_P}} + v_{\mathrm{LI\_\_PEX}} + v_{\mathrm{LI\_\_BODY2LIVER\_P}} \\
&\quad {} - v_{\mathrm{LI\_\_LIVER2BODY\_P}} \Bigr) \\[1ex]
\frac{\mathrm{d} \,\mathrm{Clu}_{\mathrm{plasma\_P}}}{\mathrm{d} t} &= \frac{v_{\mathrm{Flow\_ve\_lu\_P}} - v_{\mathrm{Flow\_lu\_ar\_P}}}{\mathrm{Vlu}_{\mathrm{plasma}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cgu}_{\mathrm{plasma\_P}}}{\mathrm{d} t} &= \frac{v_{\mathrm{Flow\_ar\_gu\_P}} - v_{\mathrm{Flow\_gu\_po\_P}}}{\mathrm{Vgu}_{\mathrm{plasma}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cre}_{\mathrm{plasma\_P}}}{\mathrm{d} t} &= \frac{v_{\mathrm{Flow\_ar\_re\_P}} - v_{\mathrm{Flow\_re\_ve\_P}}}{\mathrm{Vre}_{\mathrm{plasma}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Car}_{\mathrm{P}}}{\mathrm{d} t} &= \frac{1}{\mathrm{Var}} \Bigl( -v_{\mathrm{Flow\_ar\_ki\_P}} - v_{\mathrm{Flow\_ar\_li\_P}} - v_{\mathrm{Flow\_ar\_hv\_P}} + v_{\mathrm{Flow\_lu\_ar\_P}} \\
&\quad {} - v_{\mathrm{Flow\_ar\_gu\_P}} - v_{\mathrm{Flow\_ar\_re\_P}} \Bigr) \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cve}_{\mathrm{P}}}{\mathrm{d} t} &= \frac{v_{\mathrm{Flow\_ki\_ve\_P}} + v_{\mathrm{Flow\_hv\_ve\_P}} - v_{\mathrm{Flow\_ve\_lu\_P}} + v_{\mathrm{Flow\_re\_ve\_P}}}{\mathrm{Vve}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cpo}_{\mathrm{P}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{Flow\_po\_li\_P}} - v_{\mathrm{Flow\_po\_hv\_P}} + v_{\mathrm{Flow\_gu\_po\_P}}}{\mathrm{Vpo}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Cmix}_{\mathrm{P}}}{\mathrm{d} t} &= \frac{v_{\mathrm{Flow\_ar\_li\_P}} + v_{\mathrm{Flow\_po\_li\_P}} - v_{\mathrm{Flow\_mix\_li\_P}} - v_{\mathrm{BODY2LIVER\_P}}}{\mathrm{Vmix}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{Chv}_{\mathrm{P}}}{\mathrm{d} t} &= \frac{1}{\mathrm{Vhv}} \Bigl( v_{\mathrm{Flow\_ar\_hv\_P}} + v_{\mathrm{Flow\_po\_hv\_P}} + v_{\mathrm{Flow\_li\_hv\_P}} - v_{\mathrm{Flow\_hv\_ve\_P}} \\
&\quad {} + v_{\mathrm{LIVER2BODY\_P}} \Bigr) \\[1ex]
\frac{\mathrm{d} \,\mathrm{Aurine}_{\mathrm{P}}}{\mathrm{d} t} &= v_{\mathrm{KI\_\_PEX}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{LI}_{\mathrm{\_S}}}{\mathrm{d} t} &= \frac{v_{\mathrm{LI\_\_SIM}} - v_{\mathrm{LI\_\_S2PT}}}{\mathrm{Vli}_{\mathrm{tissue}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{LI}_{\mathrm{\_P}}}{\mathrm{d} t} &= \frac{-v_{\mathrm{LI\_\_PEX}} + v_{\mathrm{LI\_\_S2PT}}}{\mathrm{Vli}_{\mathrm{tissue}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{LI}_{\mathrm{\_T}}}{\mathrm{d} t} &= \frac{v_{\mathrm{LI\_\_S2PT}} - v_{\mathrm{LI\_\_TDETOX}}}{\mathrm{Vli}_{\mathrm{tissue}}} \\[1ex]
\frac{\mathrm{d} \,\mathrm{PODOSE}_{\mathrm{S}}}{\mathrm{d} t} &= -v_{\mathrm{GU\_\_application\_S}} \cdot \mathrm{GU}_{\mathrm{\_Mr\_S}} \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{IVDOSE}_{\mathrm{S}}}{\mathrm{d} t} &= -v_{\mathrm{iv\_S}} \cdot \mathrm{Mr}_{\mathrm{S}} + \mathrm{Ri}_{\mathrm{S}} \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{cum}_{\mathrm{dose\_S}}}{\mathrm{d} t} &= \mathrm{Ri}_{\mathrm{S}} \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{LI}_{\mathrm{\_tsim}}}{\mathrm{d} t} &= 1 \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{LI}_{\mathrm{\_necrosis}}}{\mathrm{d} t} &= \mathrm{LI}_{\mathrm{\_necrosis\_k}} \cdot \mathopen{}\left(1 - \mathrm{LI}_{\mathrm{\_necrosis}}\right) \cdot \mathrm{LI}_{\mathrm{\_necrosis\_trigger}} \qquad \text{(rate rule)} \\[1ex]
\frac{\mathrm{d} \,\mathrm{GU}_{\mathrm{\_POSTOMACH\_S}}}{\mathrm{d} t} &= \mathopen{}\left(v_{\mathrm{GU\_\_application\_S}} - v_{\mathrm{GU\_\_dissolution\_S}}\right) \cdot \mathrm{GU}_{\mathrm{\_Mr\_S}} \qquad \text{(rate rule)}
\end{aligned}
$$

## Unsupported constructs

The model uses constructs which the ODE system does not express:

- distrib function `LI__protein_random`
