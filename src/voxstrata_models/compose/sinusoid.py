"""One row of cubic voxels from the portal inlet to the central outlet."""

from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class Sinusoid:
    """Linear SPT protein profile with endpoints at the two pressure faces."""

    length_um: ClassVar[int] = 800
    voxels: int = 8
    portal: float = 0.1
    central: float = 1.0

    def __post_init__(self) -> None:
        """Validate resolution and fractional protein levels."""
        if type(self.voxels) is not int or not 2 <= self.voxels <= 128:
            raise ValueError("Choose 2 to 128 voxels for the sinusoid.")
        for value in (self.portal, self.central):
            if type(value) not in (int, float) or not 0 <= value <= 1:
                raise ValueError("Portal and central protein levels must be in [0, 1].")

    @property
    def voxel_um(self) -> float:
        """Keep the physical path length fixed when changing the resolution."""
        return self.length_um / self.voxels

    @classmethod
    def from_json(cls, value: object) -> Sinusoid:
        """Read a partial profile with defaults for omitted values."""
        if not isinstance(value, dict) or value.keys() - {
            "voxels",
            "portal",
            "central",
        }:
            raise ValueError("Expected sinusoid settings voxels, portal and central.")
        return cls(**value)
