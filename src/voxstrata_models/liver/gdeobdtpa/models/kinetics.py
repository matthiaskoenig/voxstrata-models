"""Hepatic capacities from pkdb_models/gdeobdtpa, fit PK_20261211_210247__82fd1.

The adopted fit (fisher.tsv) gives mmol/min per litre of reference liver.
As in definition.py and ged_model_liver.py, preserve whole-liver Vmax
when expressing it per litre of hepatocytes in the standalone model.
"""

REFERENCE_LIVER_L = 2.33
REFERENCE_TISSUE_L = 73 * 0.021 * (1 - 0.02)
CAPACITY_CONVERSION = REFERENCE_TISSUE_L / REFERENCE_LIVER_L

OATP1B1_VMAX = 0.3881528913257743 / CAPACITY_CONVERSION
MRP3_VMAX = 0.141761424012751 / CAPACITY_CONVERSION
MRP2_VMAX = 0.011264802411783957 / CAPACITY_CONVERSION

# Liver protein abundance ratio times in vitro Vmax ratio (Nassif2012, Table 1).
OATP1B3_RATIO = 0.57 * 7.43 / 6.32
