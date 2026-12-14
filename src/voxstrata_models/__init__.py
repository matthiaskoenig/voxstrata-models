"""Tissue and perfusion models (TPM).

Cell models, mainly of the liver, which are coupled to models of the perfusion and
of the tissue mechanics, e.g., with FEBio: acetaminophen in a single hepatocyte
(`acetaminophen`), indocyanine green (`icg`), the lipid droplets and the fat of the
liver (`fat`), ischemia-reperfusion injury (`iri`), the substrate perfusion and
transport model (`spt`) and the growth of a tumor (`tumor_growth`). What the models
share is in `common`, the whole-body and zonated models in `deprecated`.
"""
