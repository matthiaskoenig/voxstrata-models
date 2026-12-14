"""Annotations for ICG model."""

from sbmlutils.metadata import BQB

from voxstrata_models.common.annotations import compartments, species

__all__ = ["compartments", "model", "species"]

model = [
    # taxonomy
    (BQB.HAS_TAXON, "taxonomy/9606"),  # human
    (BQB.HAS_TAXON, "snomedct/337915000"),  # human
    # modelling approach
    (BQB.HAS_PROPERTY, "mamo/MAMO_0000046"),  # ordinary differential equation model
    # biological process explained by model (GO/NCIT)
    (BQB.HAS_PROPERTY, "NCIT:C65913"),  # Indocyanine green
    (BQB.HAS_PROPERTY, "CHEBI:31696"),  # Indocyanine green
    # model relevance to a particular area
    (BQB.HAS_PROPERTY, "OMIT:0009194"),  # Liver function test
    # model reference
    (BQB.IS_DESCRIBED_BY, "doi/10.3389/fphys.2021.730418"),
    (BQB.IS_DESCRIBED_BY, "doi/10.3389/fphys.2021.757293"),
    (BQB.IS_DESCRIBED_BY, "doi/10.5281/zenodo.5552397"),
]
