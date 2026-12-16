# Lenvatinib PBPK/PD test input

`lenvatinib_body_flat.xml.gz` is a lossless `gzip -n -9` copy of the
[flattened male SBML](https://github.com/matthiaskoenig/pkdb_models/blob/606c9f1494a5859bdfe7a4d7717e6603edfd0b25/pkdb_models/models/lenvatinib/models/output/models/lenvatinib_body_flat.xml)
from `pkdb_models` checkout `606c9f1494a5859bdfe7a4d7717e6603edfd0b25`
(`0.14.0-108-g606c9f1494`). Its uncompressed SHA-256 is
`fa51b5eb62265e855b4912765d8b4c9ee8d2fb99f185159ded186723f01346cf`.

The test runs the embedded point parameters of the fits
`PK_20261212_052405__8a168`, `PD_20261212_160353__c7ab1` and
`TUMOR_20261212_054625__c7ce7`. The regimen follows the
[Finn2024 simulation](https://github.com/matthiaskoenig/pkdb_models/blob/606c9f1494a5859bdfe7a4d7717e6603edfd0b25/pkdb_models/models/lenvatinib/experiments/studies/finn2024.py)
used in Fig8Hcc. All original annotations, references, copyright notices,
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) terms
and disclaimers remain embedded in the unmodified model.
