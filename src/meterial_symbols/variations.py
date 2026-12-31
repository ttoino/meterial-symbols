"""Build multi-axis tuple variations from compatible glyph masters."""

from collections.abc import Iterable

from fontTools.misc.roundTools import otRound
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import VariationModel

from meterial_symbols.axes import AXIS_ORDER, master_label, normalized_location


def validate_compatible(base: Glyph, variant: Glyph, label: str) -> None:
    """Ensure a variant can be interpolated with the base glyph."""
    if base.isComposite() or variant.isComposite():
        raise ValueError("Composite glyphs are not supported")

    if variant.numberOfContours != base.numberOfContours:
        raise ValueError(
            f"{label}: has {variant.numberOfContours} contours, "
            f"expected {base.numberOfContours}"
        )
    if list(variant.endPtsOfContours) != list(base.endPtsOfContours):
        raise ValueError(
            f"{label}: contour endpoints {list(variant.endPtsOfContours)} "
            f"do not match {list(base.endPtsOfContours)}"
        )
    if len(variant.coordinates) != len(base.coordinates):
        raise ValueError(
            f"{label}: has {len(variant.coordinates)} points, "
            f"expected {len(base.coordinates)}"
        )
    if list(variant.flags) != list(base.flags):
        raise ValueError(f"{label}: point flags do not match default master")


def _compute_deltas(
    model: VariationModel,
    masters: list[list[tuple[float, float]]],
) -> list[list[tuple[float, float]]]:
    """Compute per-master delta vectors relative to the default master."""
    deltas: list[list[tuple[float, float]]] = []
    for index, weights in enumerate(model.deltaWeights):
        source = masters[model.reverseMapping[index]]
        delta: list[tuple[float, float]] = []
        for point_index, (x, y) in enumerate(source):
            dx = float(x)
            dy = float(y)
            for previous_index, weight in weights.items():
                prev_x, prev_y = deltas[previous_index][point_index]
                dx -= prev_x * weight
                dy -= prev_y * weight
            delta.append((float(otRound(dx)), float(otRound(dy))))
        deltas.append(delta)
    return deltas


def tuple_variations(
    base: Glyph,
    variations: Iterable[tuple[dict[str, float], Glyph]],
) -> list[TupleVariation]:
    """Generate tuple variations from a default glyph and axis masters.

    ``variations`` yields ``(axis overrides, glyph)`` pairs in user
    coordinates. Missing axes are at their default value.
    """
    variants = list(variations)
    if not variants:
        return []

    locations = [{}]
    masters: list[list[tuple[float, float]]] = [
        [
            (float(base.coordinates[i][0]), float(base.coordinates[i][1]))
            for i in range(len(base.coordinates))
        ]
    ]

    for overrides, glyph in variants:
        label = master_label(overrides)
        validate_compatible(base, glyph, label)
        locations.append(normalized_location(overrides))
        masters.append(
            [
                (float(glyph.coordinates[i][0]), float(glyph.coordinates[i][1]))
                for i in range(len(glyph.coordinates))
            ]
        )

    try:
        model = VariationModel(locations, axisOrder=AXIS_ORDER)
    except Exception as err:
        raise ValueError(f"Invalid variation masters: {err}") from err

    deltas = _compute_deltas(model, masters)
    result: list[TupleVariation] = []

    for index in range(1, len(model.locations)):
        support = model.supports[index]
        outline: list[tuple[int, int]] = [
            (otRound(dx), otRound(dy)) for dx, dy in deltas[index]
        ]
        if all(delta == (0, 0) for delta in outline):
            continue
        coordinates: list[tuple[int, int] | None] = list(outline)
        # gvar includes four phantom points in the point count. When every
        # outline point has a delta, tuple data uses the "all points" encoding,
        # so the phantom points must be present too.
        coordinates.extend([(0, 0)] * 4)
        result.append(TupleVariation(support, coordinates))

    return result
