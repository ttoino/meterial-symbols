"""Unit tests for tuple_variations()."""

import pytest
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import Glyph

from meterial_symbols.variations import tuple_variations


def _square_glyph() -> Glyph:
    """Return a simple square glyph with 4 points."""
    pen = TTGlyphPen()
    pen.moveTo((0, 0))
    pen.lineTo((100, 0))
    pen.lineTo((100, 100))
    pen.lineTo((0, 100))
    pen.closePath()
    return pen.glyph()


def test_empty_variations_returns_empty() -> None:
    base = _square_glyph()
    assert tuple_variations(base, []) == []


def test_unchanged_variant_is_skipped() -> None:
    base = _square_glyph()
    variant = _square_glyph()
    result = tuple_variations(base, [({"PGRS": 50}, variant)])

    assert result == []


def test_changed_point_gets_delta() -> None:
    base = _square_glyph()
    variant = _square_glyph()
    # Move point 1 from (100, 0) to (150, 0)
    variant.coordinates[1] = (150, 0)

    result = tuple_variations(base, [({"PGRS": 50}, variant)])

    assert len(result) == 1
    tv = result[0]
    assert tv.coordinates[1] == (50, 0)
    assert tv.coordinates[0] == (0, 0)
    assert tv.coordinates[2] == (0, 0)
    assert tv.coordinates[3] == (0, 0)


def test_multiple_variations_peak_coords() -> None:
    base = _square_glyph()

    v1 = _square_glyph()
    v1.coordinates[1] = (150, 0)

    v2 = _square_glyph()
    v2.coordinates[1] = (200, 0)

    result = tuple_variations(
        base,
        [({"PGRS": 25}, v1), ({"PGRS": 100}, v2)],
    )

    assert len(result) == 2

    # First variation: start=0, peak=0.25, end=1
    assert result[0].axes == {"PGRS": (0, 0.25, 1)}
    # Second variation: start=0.25, peak=1, end=1
    assert result[1].axes == {"PGRS": (0.25, 1.0, 1)}
    assert result[1].coordinates[1] == (100, 0)


def test_multi_axis_variations() -> None:
    base = _square_glyph()
    wide = _square_glyph()
    wide.coordinates[1] = (150, 0)
    tall = _square_glyph()
    tall.coordinates[2] = (100, 150)

    result = tuple_variations(
        base,
        [
            ({"wght": 700}, wide),
            ({"FILL": 1}, tall),
            ({"GRAD": -50}, wide),
        ],
    )

    supports = {tuple(tv.axes) for tv in result}
    assert ("wght",) in supports
    assert ("FILL",) in supports
    assert ("GRAD",) in supports
    for tv in result:
        assert len(tv.coordinates) == 8


def test_incompatible_variant_raises() -> None:
    base = _square_glyph()
    variant = _square_glyph()
    variant.coordinates[0] = (0, 0)
    # Remove a point by rebuilding a triangle.
    pen = TTGlyphPen()
    pen.moveTo((0, 0))
    pen.lineTo((100, 0))
    pen.lineTo((100, 100))
    pen.closePath()
    triangle = pen.glyph()

    with pytest.raises(ValueError, match="contour endpoints"):
        tuple_variations(base, [({"PGRS": 50}, triangle)])

    # Also reject differences in point flags.
    variant.flags[0] ^= 1
    with pytest.raises(ValueError, match="point flags"):
        tuple_variations(base, [({"PGRS": 50}, variant)])
