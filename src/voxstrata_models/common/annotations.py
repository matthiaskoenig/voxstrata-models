"""Annotations of the tpm cell models: the compartments and the species.

The compartments are the ones shared by the models of the repository. A species has
the same entry in every model.
"""

from pkpdsim.annotations import compartments
from sbmlutils.metadata import BQB

__all__ = ["compartments", "parts", "species"]

#: the parts of the liver volume `Vli`, which the phases are matched by
parts: dict[str, list[tuple[BQB, str]]] = {
    "hepatocyte": [
        (BQB.IS, "cl/CL:0000182"),  # hepatocyte
        (BQB.IS, "bto/BTO:0000575"),  # hepatocyte
        (BQB.IS_PART_OF, "uberon/UBERON:0002107"),  # liver
    ],
    "lipid": [
        (BQB.IS, "go/GO:0005811"),  # lipid droplet
        (BQB.IS_PART_OF, "cl/CL:0000182"),  # hepatocyte
    ],
}

species: dict[str, list[tuple[BQB, str]]] = {
    # generic species of the substrate models
    "S": [
        (BQB.IS, "sbo/SBO:0000015"),  # substrate
        (BQB.IS, "ncit/C120264"),  # Substrate
        (BQB.IS, "bao/0003063"),  # substrate
    ],
    "P": [
        (BQB.IS, "sbo/SBO:0000011"),  # product
        (BQB.IS, "ncit/C51980"),  # Product
        (BQB.IS, "bao/0003067"),  # product
    ],
    "T": [
        (BQB.IS, "ncit/C28004"),  # Toxic
    ],
    "protein": [
        (BQB.IS, "ncit/C17021"),  # Protein
        (BQB.IS, "fma/FMA:67257"),  # Protein
    ],
    # lipids and hormones of the fat models
    "ins": [
        (BQB.IS_VERSION_OF, "chebi/CHEBI:5931"),  # insulin (human)
    ],
    "ffa": [
        (BQB.IS, "chebi/CHEBI:35366"),  # fatty acid
    ],
    "tg": [
        (BQB.IS, "chebi/CHEBI:17855"),  # triglyceride
    ],
    "dg": [
        (BQB.IS, "chebi/CHEBI:18035"),  # diglyceride
    ],
    "acoa": [
        (BQB.IS, "chebi/CHEBI:15351"),  # acetyl-CoA
    ],
    "vldl": [
        (BQB.IS, "chebi/CHEBI:39027"),  # very-low-density lipoprotein
    ],
    # central metabolism of the ischemia-reperfusion model
    "glc": [
        (BQB.IS_VERSION_OF, "chebi/CHEBI:17634"),
        (BQB.IS, "chebi/CHEBI:4167"),
        (BQB.IS, "pubchem.compound/5793"),
        (BQB.IS, "inchikey/WQZGKKKJIJFFOK-GASJEMHNSA-N"),
    ],
    "o2": [
        (BQB.IS, "chebi/CHEBI:15379"),
        (BQB.IS, "pubchem.compound/977"),
        (BQB.IS, "inchikey/MYMOFIZGZYHOMD-UHFFFAOYSA-N"),
    ],
    "lac": [
        (BQB.IS, "chebi/CHEBI:16004"),
        (BQB.IS, "pubchem.compound/61503"),
        (BQB.IS, "inchikey/JVTAAEKCZFNVCJ-UWTATZPHSA-N"),
    ],
    "atp": [
        (BQB.IS, "chebi/CHEBI:15422"),
        (BQB.IS, "pubchem.compound/5957"),
        (BQB.IS, "inchikey/ZKHQWZAMYRWXGA-KQYNXXCUSA-N"),
    ],
    "adp": [
        (BQB.IS, "chebi/CHEBI:16761"),
        (BQB.IS, "pubchem.compound/6022"),
        (BQB.IS, "inchikey/XTWYTFMLZFPYCI-KQYNXXCUSA-N"),
    ],
    "nad": [
        (BQB.IS, "chebi/CHEBI:44215"),
        (BQB.IS, "pubchem.compound/5892"),
        (BQB.IS, "inchikey/BAWFJGJZGIEFAR-NNYOXOHSSA-N"),
    ],
    "nadh": [
        (BQB.IS, "chebi/CHEBI:16908"),
        (BQB.IS, "pubchem.compound/439153"),
        (BQB.IS, "inchikey/BOPGDPNILDQYTO-NNYOXOHSSA-N"),
    ],
    "pyr": [
        (BQB.IS, "chebi/CHEBI:15361"),
        (BQB.IS, "pubchem.compound/107735"),
        (BQB.IS, "inchikey/LCTONWCANYUPML-UHFFFAOYSA-M"),
    ],
    "ros": [
        (BQB.IS, "chebi/CHEBI:26523"),
        (BQB.IS, "omit/0017748"),
    ],
    "alt": [
        (BQB.IS, "ncit/C25293"),
    ],
    "ast": [
        (BQB.IS, "ncit/C25202"),
    ],
    # drugs
    "sor": [
        (BQB.IS, "chebi/CHEBI:50924"),  # sorafenib
    ],
    "apap": [
        (BQB.IS, "chebi/CHEBI:46195"),
        (BQB.IS, "ncit/C198"),
        (BQB.IS, "inchikey/RZVAJINKPMORJF-UHFFFAOYSA-N"),
    ],
    "napqi": [
        (BQB.IS, "chebi/CHEBI:29132"),
        (BQB.IS, "inchikey/URNSECGXFRDEDC-UHFFFAOYSA-N"),
    ],
    "bil": [
        (BQB.IS, "inchikey/BPYKTIZUTYGOLE-IFADSCNNSA-N"),
        (BQB.IS, "chebi/CHEBI:16990"),
        (BQB.IS, "ncit/C305"),
    ],
    "cft": [
        (BQB.IS_VERSION_OF, "ncit/C3262"),  # Neoplasm
    ],
    "icg": [
        (BQB.IS, "inchikey/MOFVSTNWEDAEEK-UHFFFAOYSA-M"),
        (BQB.IS, "chebi/CHEBI:31696"),
        (BQB.IS, "ncit/C65913"),
    ],
}
