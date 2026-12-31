"""Tests for Material axis masters and multi-axis font output."""

import math
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

from meterial_symbols.axes import AXES, MATERIAL_AXES, parse_master_filename
from meterial_symbols.font_generator import (
    DATA_DIR,
    glyph_from_svg,
    load_masters,
    main,
)


def test_all_bundled_symbols_load_with_valid_masters() -> None:
    for symbol_dir in sorted((DATA_DIR / "symbols").iterdir()):
        if not symbol_dir.is_dir():
            continue
        base, variants = load_masters(symbol_dir)
        assert base.numberOfContours > 0
        assert variants, f"{symbol_dir.name} has no axis masters"


def test_axis_masters_cover_material_axes() -> None:
    any_material_master = False
    for symbol_dir in sorted((DATA_DIR / "symbols").iterdir()):
        if not symbol_dir.is_dir():
            continue
        paths = sorted(symbol_dir.glob("*.svg"))
        names = {svg.stem for svg in paths}
        assert "PGRS=100" in names, f"{symbol_dir.name} is missing PGRS=100"
        material_master = False
        for svg in paths:
            overrides = parse_master_filename(svg)
            if not MATERIAL_AXES & set(overrides):
                continue
            material_master = True
            base_tokens = [
                f"{tag}={value:g}"
                for tag, value in overrides.items()
                if tag not in MATERIAL_AXES
            ]
            base_stem = ",".join(base_tokens) if base_tokens else "_"
            base_path = symbol_dir / f"{base_stem}.svg"
            assert base_path.exists()
            glyph = glyph_from_svg(svg)
            base = glyph_from_svg(base_path)
            assert list(glyph.coordinates) != list(base.coordinates), (
                f"{symbol_dir.name}/{svg.name} has no effect"
            )
        any_material_master = any_material_master or material_master
    assert any_material_master


def test_generated_font_has_material_axes(tmp_path: Path) -> None:
    main(DATA_DIR, tmp_path)
    font_path = tmp_path / "MeterialSymbols.ttf"
    font = TTFont(str(font_path))
    assert [axis.axisTag for axis in font["fvar"].axes] == list(AXES)

    default = instantiateVariableFont(TTFont(str(font_path)), {})
    bold = instantiateVariableFont(TTFont(str(font_path)), {"wght": 700})
    graded = instantiateVariableFont(TTFont(str(font_path)), {"GRAD": 200})
    default_coords = list(default["glyf"]["battery"].coordinates)
    assert list(bold["glyf"]["battery"].coordinates) != default_coords
    assert list(graded["glyf"]["battery"].coordinates) != default_coords


def test_battery_android_uses_upstream_geometry(tmp_path: Path) -> None:
    main(DATA_DIR, tmp_path)
    font_path = tmp_path / "MeterialSymbols.ttf"
    bold = instantiateVariableFont(TTFont(str(font_path)), {"wght": 700})
    glyph = bold["glyf"]["battery_android"]
    xs = [x for x, _ in glyph.coordinates]
    ys = [y for _, y in glyph.coordinates]
    assert (min(xs), min(ys), max(xs), max(ys)) == (0, 206, 960, 754)


def test_brightness_fill_has_no_spikes() -> None:
    base = glyph_from_svg(DATA_DIR / "symbols" / "brightness" / "_.svg")
    filled = glyph_from_svg(DATA_DIR / "symbols" / "brightness" / "FILL=1.svg")
    assert list(filled.coordinates) != list(base.coordinates)
    assert list(filled.endPtsOfContours) == list(base.endPtsOfContours)

    coords = list(filled.coordinates)
    ends = list(filled.endPtsOfContours)
    max_edge = 0.0
    start = 0
    for end in ends:
        contour = coords[start : end + 1]
        for a, b in zip(contour, contour[1:] + contour[:1], strict=True):
            max_edge = max(max_edge, math.dist(a, b))
        start = end + 1
    assert max_edge < 400
