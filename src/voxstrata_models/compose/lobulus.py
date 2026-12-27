"""Generate Voxstrata lobule scenes. Voxstrata owns rasterization and zonation."""

from dataclasses import asdict, dataclass, fields
from math import ceil, sqrt
from typing import Any


@dataclass(frozen=True)
class Lobulus:
    """A plane, a slab with axial control points, or an ABC stack of closed cells."""

    voxel_um: int = 20
    rings: int = 0
    radius_um: int = 300
    height_um: int = 0
    jitter: float = 0.0
    seed: int = 0
    spacing_um: int = 300
    layers: int = 0

    def __post_init__(self) -> None:
        """Validate native geometry settings independently of preview resolution."""
        for name, lo, hi in (
            ("voxel_um", 10, 25),
            ("rings", 0, 4),
            ("layers", 0, 8),
            ("seed", 0, 4294967295),
            ("spacing_um", 50, 1000),
            ("radius_um", 200, 500),
            ("height_um", 0, 1000),
        ):
            value = getattr(self, name)
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError(f"{name} must be an integer from {lo} to {hi}.")
        if type(self.jitter) not in (float, int) or not 0 <= self.jitter <= 0.25:
            raise ValueError("Jitter must be between 0 and 0.25 of the lobule radius.")
        if not self.layers and (1 - 2 * self.jitter) * self.radius_um / 2 <= 55:
            raise ValueError(
                "Reduce jitter or increase the radius to keep vein walls apart."
            )
        if self.height_um and (self.height_um < 100 or self.height_um % self.voxel_um):
            raise ValueError(
                "Use a planar height of 0 or a multiple of voxel_um of at least 100 µm."
            )
        if self.layers and self.height_um:
            raise ValueError(
                "Packed layers derive height from the radius. Set height_um to 0."
            )

    @property
    def stack_height_um(self) -> float:
        """Pitch is sqrt(2) R with another quarter pitch beyond each end."""
        return (self.layers + 0.5) * (sqrt(2) * self.radius_um)

    def stack_grid(self) -> tuple[int, int, int]:
        """Bounding grid of FCC layers, including the horizontal offsets B and C."""
        r = self.radius_um
        pad = 3 * (self.jitter * r)
        x = (2 * self.rings + 1) * (sqrt(3) * r / 2) + pad
        y = (3 * self.rings + 2) * r / 2 + pad
        h = self.voxel_um
        return (
            ceil((x + (sqrt(3) * r / 2 if self.layers >= 3 else 0) + x) / h),
            ceil((y + (r if self.layers >= 2 else 0) + y) / h),
            ceil((self.stack_height_um + pad + pad) / h),
        )

    @classmethod
    def from_json(cls, value: object) -> Lobulus:
        """Parse an explicit set of geometry controls with defaults for omitted values."""
        if not isinstance(value, dict) or value.keys() - {f.name for f in fields(cls)}:
            raise ValueError(
                "Expected lobulus settings: voxel_um, rings, radius_um, height_um, jitter, seed, spacing_um, layers."
            )
        return cls(**value)

    def to_json(self) -> dict[str, float]:
        """Keep the geometry reproducible when saving an edited composition."""
        return asdict(self)

    def scene(self) -> dict[str, Any]:
        """Return the common scene for the voxel study and optional FEM comparison."""
        mesh: dict[str, Any] = {
            "format": "lobules",
            "lobule_radius_um": self.radius_um,
            "rings": self.rings,
            "jitter": self.jitter,
            "seed": self.seed,
            "centre": {"radius_um": 30, "tag": "central_wall"},
            "corner": {"radius_um": 25, "tag": "portal_wall"},
            "outer_tag": "field_cut",
            "area_tag": "tissue",
            "size": {"wall_um": 5, "interior_um": 20},
            "zonation": {"map": "zonation"},
        }
        if self.layers:
            mesh["axial"] = {"height_um": self.stack_height_um, "layers": self.layers}
        elif self.height_um:
            mesh.update(
                axial={"height_um": self.height_um, "spacing_um": self.spacing_um},
                size={"wall_um": 20, "interior_um": 50},
            )
        return {
            "version": "scene/1",
            "dimension": 3 if self.height_um or self.layers else 2,
            "units": {"length": "um"},
            "mesh": mesh,
        }


def perfusion() -> dict[str, Any]:
    """The isotropic counterpart of the Voxstrata SPT lobule study."""
    return {
        "viscosity": 0.0024,
        "k_across": 0.0175,
        "boundaries": [
            {"tag": "portal_wall", "pressure": 390},
            {"tag": "central_wall", "pressure": 0},
        ],
    }
