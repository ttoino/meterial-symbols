"""Tests that all SVG variants for each symbol are structurally compatible."""

import pytest

from meterial_symbols.font_generator import DATA_DIR, glyph_from_svg

SYMBOLS_DIR = DATA_DIR / "symbols"


def _get_symbol_names() -> list[str]:
    return sorted(p.name for p in SYMBOLS_DIR.iterdir() if p.is_dir())


@pytest.mark.parametrize("symbol_name", _get_symbol_names())
def test_symbol_variants_have_same_structure(symbol_name: str) -> None:
    """Every SVG for a symbol must have the same contour/point structure."""
    base_path = SYMBOLS_DIR / symbol_name / "_.svg"
    assert base_path.exists(), f"{symbol_name}: missing default master _.svg"

    base_glyph = glyph_from_svg(base_path)

    for svg in sorted((SYMBOLS_DIR / symbol_name).glob("*.svg")):
        if svg == base_path:
            continue

        glyph = glyph_from_svg(svg)
        assert glyph.numberOfContours == base_glyph.numberOfContours, (
            f"{symbol_name}: {svg.name} has {glyph.numberOfContours} contours, "
            f"expected {base_glyph.numberOfContours} (from _.svg)"
        )
        assert list(glyph.endPtsOfContours) == list(base_glyph.endPtsOfContours), (
            f"{symbol_name}: {svg.name} has endPtsOfContours "
            f"{list(glyph.endPtsOfContours)}, expected "
            f"{list(base_glyph.endPtsOfContours)} (from _.svg)"
        )
        assert len(glyph.coordinates) == len(base_glyph.coordinates), (
            f"{symbol_name}: {svg.name} has {len(glyph.coordinates)} points, "
            f"expected {len(base_glyph.coordinates)} (from _.svg)"
        )
        assert list(glyph.flags) == list(base_glyph.flags), (
            f"{symbol_name}: {svg.name} has different point flags from _.svg"
        )
