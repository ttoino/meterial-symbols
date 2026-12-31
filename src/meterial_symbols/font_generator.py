"""Generates the font."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from fontTools.designspaceLib import AxisDescriptor
from fontTools.fontBuilder import FontBuilder
from fontTools.misc.transform import Identity
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import SVGPath
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.ttLib.tables.TupleVariation import TupleVariation

from meterial_symbols import __version__
from meterial_symbols.axes import (
    AXES,
    master_label,
    normalized_location,
    parse_master_filename,
    validate_axis_coverage,
)
from meterial_symbols.variations import tuple_variations, validate_compatible

DATA_DIR = Path(__file__).parent / "data"
"""Directory containing bundled symbol data."""

NAME = "Meterial Symbols"
"""The font name"""
SAFE_NAME = re.sub(r"\W", "", NAME)
STYLE = "Regular"
"""The font style"""
VERSION = __version__
"""The font version"""
AUTHOR = "Toino"
"""The font author"""

FONT_SIZE = 960
"""The size of a character in font units, equivalent to `unitsPerEm`"""
ASCENT = 1056
"""The size of a character ascent"""
DESCENT = -96
"""The size of a character descent"""
OVERHANG = 96
"""Allowed coordinate overshoot outside the em box"""

CODEPOINT_PATTERN = re.compile(r"^0[xX][0-9A-Fa-f]+$")
"""Expected format of codepoints in symbols.json"""


@dataclass(frozen=True)
class Symbol:
    """Represents a symbol available in the font."""

    name: str
    """Internal symbol name, not shown to the user"""
    codepoints: set[int] = field(default_factory=set)
    """
    The unicode codepoints that map to this symbol
    """
    ligatures: set[str] = field(default_factory=set)
    """
    The ligature strings that map to this symbol
    """


def parse_symbol(data: object) -> Symbol:
    """Parse and validate a symbol entry from symbols.json."""
    if not isinstance(data, dict):
        raise ValueError("Symbol entry must be a JSON object")

    name = data.get("name")
    if not isinstance(name, str) or not name:
        raise ValueError("Symbol name must be a non-empty string")

    raw_codepoints = data.get("codepoints")
    if not isinstance(raw_codepoints, list) or not raw_codepoints:
        raise ValueError(f"Symbol {name}: codepoints must be a non-empty list")

    codepoints: set[int] = set()
    for raw in raw_codepoints:
        if not isinstance(raw, str) or not CODEPOINT_PATTERN.fullmatch(raw):
            raise ValueError(f"Symbol {name}: invalid codepoint {raw!r}")
        codepoint = int(raw, 16)
        if codepoint == 0 or codepoint > 0x10FFFF:
            raise ValueError(f"Symbol {name}: codepoint {raw!r} is out of range")
        if 0xD800 <= codepoint <= 0xDFFF:
            raise ValueError(f"Symbol {name}: codepoint {raw!r} is a surrogate")
        if codepoint in codepoints:
            raise ValueError(f"Symbol {name}: duplicate codepoint {raw!r}")
        codepoints.add(codepoint)

    raw_ligatures = data.get("ligatures", [])
    if not isinstance(raw_ligatures, list):
        raise ValueError(f"Symbol {name}: ligatures must be a list")

    ligatures: set[str] = set()
    for raw in raw_ligatures:
        if not isinstance(raw, str) or not raw:
            raise ValueError(f"Symbol {name}: ligature must be a non-empty string")
        if raw in ligatures:
            raise ValueError(f"Symbol {name}: duplicate ligature {raw!r}")
        ligatures.add(raw)

    return Symbol(name=name, codepoints=codepoints, ligatures=ligatures)


def glyph_from_svg(svg_path: Path) -> Glyph:
    """Generate a glyph from an SVG path."""
    svg = SVGPath(
        svg_path,
        # SVG coordinates are mirrored on the Y-axis
        Identity.scale(1, -1),
    )

    ttpen = TTGlyphPen()
    svg.draw(ttpen)

    return ttpen.glyph()


def validate_glyph_bounds(glyph: Glyph, label: str) -> None:
    """Reject coordinates that are far outside the em box."""
    for x, y in glyph.coordinates:
        if not (
            -OVERHANG <= x <= FONT_SIZE + OVERHANG
            and -OVERHANG <= y <= FONT_SIZE + OVERHANG
        ):
            raise ValueError(
                f"{label}: point ({x}, {y}) is outside the supported glyph area"
            )


def load_masters(
    symbol_dir: Path,
) -> tuple[Glyph, list[tuple[dict[str, float], Glyph]]]:
    """Load the default glyph and all axis variants for a symbol."""
    if not symbol_dir.is_dir():
        raise ValueError(f"Missing symbol directory: {symbol_dir}")

    default_path = symbol_dir / "_.svg"
    if not default_path.is_file():
        raise ValueError(f"{symbol_dir.name}: missing default master _.svg")

    default_glyph = glyph_from_svg(default_path)
    validate_glyph_bounds(default_glyph, f"{symbol_dir.name}/_.svg")

    variants: list[tuple[dict[str, float], Glyph]] = []
    seen: set[tuple[tuple[str, float], ...]] = {()}
    all_locations: list[dict[str, float]] = [{}]

    for svg_path in sorted(symbol_dir.glob("*.svg")):
        if svg_path == default_path:
            continue
        overrides = parse_master_filename(svg_path)
        key = tuple(sorted(normalized_location(overrides).items()))
        if key in seen:
            raise ValueError(
                f"{symbol_dir.name}/{svg_path.name}: duplicates master location "
                f"{master_label(overrides)}"
            )
        seen.add(key)

        glyph = glyph_from_svg(svg_path)
        validate_glyph_bounds(glyph, f"{symbol_dir.name}/{svg_path.name}")
        validate_compatible(default_glyph, glyph, f"{symbol_dir.name}/{svg_path.name}")
        variants.append((overrides, glyph))
        all_locations.append(overrides)

    validate_axis_coverage(all_locations)

    return default_glyph, variants


def _instances() -> list[dict[str, object]]:
    instances: list[dict[str, object]] = []
    for axis in AXES.values():
        for value, style_name in axis.named_values:
            instances.append(
                {
                    "location": {
                        **{tag: other.default for tag, other in AXES.items()},
                        axis.tag: value,
                    },
                    "stylename": style_name,
                }
            )
    return instances


def main(
    data_dir: Path = DATA_DIR,
    output_dir: Path = Path("dist"),
) -> None:
    """Generate the font."""
    symbols_file = data_dir / "symbols.json"
    symbols_dir = data_dir / "symbols"

    with symbols_file.open(encoding="utf-8") as f:
        raw_symbols = json.load(f)

    if not isinstance(raw_symbols, list):
        raise ValueError("symbols.json must contain a list of symbols")

    symbols = [parse_symbol(raw) for raw in raw_symbols]

    glyph_order = [".notdef"]
    char_map: dict[int, str] = {}
    glyphs = {".notdef": Glyph()}
    g_var: dict[str, list[TupleVariation]] = {}
    h_metrics = {".notdef": (FONT_SIZE, 0)}

    seen_names: set[str] = set()
    seen_codepoints: dict[int, str] = {}

    for symbol in symbols:
        if symbol.name in seen_names:
            raise ValueError(f"Duplicate symbol name: {symbol.name}")
        if symbol.name == ".notdef":
            raise ValueError("Symbol name '.notdef' is reserved")
        seen_names.add(symbol.name)

        for codepoint in symbol.codepoints:
            if codepoint in seen_codepoints:
                raise ValueError(
                    f"Codepoint 0x{codepoint:X} is shared by "
                    f"{seen_codepoints[codepoint]} and {symbol.name}"
                )
            seen_codepoints[codepoint] = symbol.name

        base_glyph, variants = load_masters(symbols_dir / symbol.name)
        base_glyph.recalcBounds(None)

        glyph_order.append(symbol.name)
        glyphs[symbol.name] = base_glyph
        char_map |= {codepoint: symbol.name for codepoint in symbol.codepoints}

        symbol_variations = tuple_variations(base_glyph, variants)
        if symbol_variations:
            g_var[symbol.name] = symbol_variations

        h_metrics[symbol.name] = (FONT_SIZE, base_glyph.xMin)

    font = FontBuilder(FONT_SIZE)
    font.setupGlyphOrder(glyph_order)
    font.setupCharacterMap(char_map)
    font.setupNameTable(
        {
            "familyName": NAME,
            "styleName": STYLE,
            "uniqueFontIdentifier": f"{VERSION};{AUTHOR};{NAME};{STYLE}",
            "fullName": f"{NAME} {STYLE}",
            "psName": f"{NAME}-{STYLE}",
            "version": f"Version {VERSION}",
        }
    )
    font.setupFvar(
        [
            AxisDescriptor(
                tag=axis.tag,
                name=axis.name,
                minimum=axis.minimum,
                maximum=axis.maximum,
                default=axis.default,
            )
            for axis in AXES.values()
        ],
        _instances(),
    )
    font.setupGlyf(glyphs)
    font.setupGvar(g_var)
    font.setupHorizontalMetrics(h_metrics)
    font.setupHorizontalHeader(
        ascent=ASCENT,
        descent=DESCENT,
    )
    font.setupOS2(
        sTypoAscent=ASCENT,
        sTypoDescent=DESCENT,
        usWinAscent=ASCENT,
        usWinDescent=abs(DESCENT),
    )
    font.setupPost()

    output_dir.mkdir(exist_ok=True)

    font.save(output_dir / f"{SAFE_NAME}.ttf")

    font.font.flavor = "woff2"
    font.save(output_dir / f"{SAFE_NAME}.woff2")
