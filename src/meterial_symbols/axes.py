"""Variable font axis definitions and master location parsing."""

import math
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Axis:
    """A variable font axis."""

    tag: str
    """OpenType axis tag"""
    name: str
    """Human readable axis name"""
    minimum: float
    """Minimum user value"""
    default: float
    """Default user value"""
    maximum: float
    """Maximum user value"""
    named_values: tuple[tuple[float, str], ...] = ()
    """Optional named values exposed as fvar instances"""

    def normalize(self, value: float) -> float:
        """Normalize a user value to the -1..1 variation space."""
        if not self.minimum <= value <= self.maximum:
            raise ValueError(
                f"Axis {self.tag}: value {value} is outside "
                f"{self.minimum}..{self.maximum}"
            )
        if value == self.default:
            return 0.0
        if value < self.default:
            return (value - self.default) / (self.default - self.minimum)
        return (value - self.default) / (self.maximum - self.default)


AXES = {
    "FILL": Axis("FILL", "Fill", 0, 0, 1),
    "GRAD": Axis("GRAD", "Grade", -50, 0, 200),
    "opsz": Axis("opsz", "Optical Size", 20, 24, 48),
    "wght": Axis(
        "wght",
        "Weight",
        100,
        400,
        700,
        (
            (100, "Thin"),
            (200, "ExtraLight"),
            (300, "Light"),
            (400, "Regular"),
            (500, "Medium"),
            (600, "SemiBold"),
            (700, "Bold"),
        ),
    ),
    "PGRS": Axis("PGRS", "Progress", 0, 0, 100),
}
"""All axes exposed by the font, in fvar order."""

AXIS_ORDER = tuple(AXES)
MATERIAL_AXES = frozenset({"FILL", "GRAD", "opsz", "wght"})
"""Axes inherited from Material Symbols (all except the custom PGRS axis)."""


def parse_master_filename(svg_path: Path) -> dict[str, float]:
    """Parse axis overrides from a master SVG filename.

    ``_.svg`` is the default master. Other masters list axis overrides in
    comma-separated ``TAG=VALUE`` form, e.g. ``PGRS=100,FILL=1.svg``.
    Missing axes are at their default value.
    """
    stem = svg_path.stem
    if stem == "_":
        return {}

    if "=" not in stem:
        try:
            legacy = float(stem)
        except ValueError:
            pass
        else:
            raise ValueError(
                f"{svg_path.name}: legacy numeric master filename; "
                f"rename to PGRS={legacy * 100:g}.svg"
            )

    overrides: dict[str, float] = {}
    for part in stem.split(","):
        if "=" not in part:
            raise ValueError(f"{svg_path.name}: expected TAG=VALUE in master filename")
        tag, raw_value = part.split("=", 1)
        if tag not in AXES:
            raise ValueError(f"{svg_path.name}: unknown axis {tag!r}")
        if tag in overrides:
            raise ValueError(f"{svg_path.name}: duplicate axis {tag!r}")
        try:
            value = float(raw_value)
        except ValueError as err:
            raise ValueError(
                f"{svg_path.name}: invalid value {raw_value!r} for axis {tag}"
            ) from err
        if not math.isfinite(value):
            raise ValueError(f"{svg_path.name}: non-finite value for axis {tag}")
        axis = AXES[tag]
        if not axis.minimum <= value <= axis.maximum:
            raise ValueError(
                f"{svg_path.name}: value {value} for axis {tag} is outside "
                f"{axis.minimum}..{axis.maximum}"
            )
        overrides[tag] = value

    return overrides


def normalized_location(overrides: dict[str, float]) -> dict[str, float]:
    """Convert user-space axis overrides to a normalized variation location."""
    location: dict[str, float] = {}
    for tag, value in overrides.items():
        normalized = AXES[tag].normalize(value)
        if normalized != 0:
            location[tag] = normalized
    return location


def master_label(overrides: dict[str, float]) -> str:
    """Return a human readable label for a master location."""
    if not overrides:
        return "default"
    return ", ".join(f"{tag}={value:g}" for tag, value in sorted(overrides.items()))


def validate_axis_coverage(master_locations: Iterable[dict[str, float]]) -> None:
    """Require masters to cover both ends of every axis a symbol varies on."""
    values: dict[str, set[float]] = {}
    for overrides in master_locations:
        for tag, value in overrides.items():
            axis = AXES[tag]
            if value == axis.default:
                continue
            values.setdefault(tag, {axis.default}).add(value)

    for tag, axis_values in values.items():
        axis = AXES[tag]
        missing = [
            value for value in (axis.minimum, axis.maximum) if value not in axis_values
        ]
        if missing:
            missing_text = ", ".join(f"{tag}={value:g}" for value in missing)
            raise ValueError(
                f"Axis {tag} needs masters at both ends; missing {missing_text}"
            )
