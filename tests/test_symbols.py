"""Tests for symbols.json metadata and parsing."""

import json

import pytest

from meterial_symbols.font_generator import DATA_DIR, Symbol, parse_symbol


def _load_raw_symbols() -> list[object]:
    return json.loads((DATA_DIR / "symbols.json").read_text(encoding="utf-8"))


def test_all_symbols_parse() -> None:
    raw_symbols = _load_raw_symbols()
    assert isinstance(raw_symbols, list)
    symbols = [parse_symbol(raw) for raw in raw_symbols]
    assert symbols


def test_symbol_names_are_unique() -> None:
    symbols = [parse_symbol(raw) for raw in _load_raw_symbols()]
    names = [symbol.name for symbol in symbols]
    assert len(names) == len(set(names))


def test_codepoints_are_unique_across_symbols() -> None:
    symbols = [parse_symbol(raw) for raw in _load_raw_symbols()]
    seen: dict[int, str] = {}
    for symbol in symbols:
        for codepoint in symbol.codepoints:
            assert codepoint not in seen, (
                f"Codepoint 0x{codepoint:X} is shared by "
                f"{seen[codepoint]} and {symbol.name}"
            )
            seen[codepoint] = symbol.name


def test_custom_codepoints_are_in_private_use_area() -> None:
    symbols = [parse_symbol(raw) for raw in _load_raw_symbols()]
    for symbol in symbols:
        custom = [cp for cp in symbol.codepoints if 0xF0000 <= cp <= 0xFFFFD]
        assert len(custom) == 1, (
            f"{symbol.name} should have exactly one custom codepoint in PUA-A"
        )


def test_symbol_directories_match_metadata() -> None:
    symbols = [parse_symbol(raw) for raw in _load_raw_symbols()]
    metadata_names = {symbol.name for symbol in symbols}
    symbols_dir = DATA_DIR / "symbols"
    directory_names = {path.name for path in symbols_dir.iterdir() if path.is_dir()}
    assert directory_names == metadata_names
    for symbol in symbols:
        assert (symbols_dir / symbol.name / "_.svg").exists(), (
            f"{symbol.name}: missing default master _.svg"
        )


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({}, "Symbol name must be a non-empty string"),
        ({"name": "x"}, "codepoints must be a non-empty list"),
        ({"name": "x", "codepoints": []}, "codepoints must be a non-empty list"),
        ({"name": "x", "codepoints": ["nope"]}, "invalid codepoint"),
        ({"name": "x", "codepoints": ["E000"]}, "invalid codepoint"),
        ({"name": "x", "codepoints": ["0xE_000"]}, "invalid codepoint"),
        ({"name": "x", "codepoints": ["-0x1"]}, "invalid codepoint"),
        ({"name": "x", "codepoints": ["0x0"]}, "out of range"),
        ({"name": "x", "codepoints": ["0x110000"]}, "out of range"),
        ({"name": "x", "codepoints": ["0xD800"]}, "surrogate"),
        (
            {"name": "x", "codepoints": ["0xE000", "0xE000"]},
            "duplicate codepoint",
        ),
        (
            {"name": "x", "codepoints": ["0xE000"], "ligatures": ["a", "a"]},
            "duplicate ligature",
        ),
    ],
)
def test_parse_symbol_rejects_invalid_entries(
    data: dict[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        parse_symbol(data)


def test_parse_symbol_parses_hex_codepoints() -> None:
    symbol = parse_symbol(
        {"name": "test", "codepoints": ["0xE000", "0xFF000"], "ligatures": ["test"]}
    )
    assert symbol == Symbol(
        name="test", codepoints={0xE000, 0xFF000}, ligatures={"test"}
    )
