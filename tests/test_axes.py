"""Tests for axis definitions and master filename parsing."""

from pathlib import Path

import pytest

from meterial_symbols.axes import (
    AXES,
    normalized_location,
    parse_master_filename,
    validate_axis_coverage,
)
from meterial_symbols.font_generator import load_masters


def test_axis_order_and_ranges() -> None:
    assert list(AXES) == ["FILL", "GRAD", "opsz", "wght", "PGRS"]
    assert (AXES["FILL"].minimum, AXES["FILL"].default, AXES["FILL"].maximum) == (
        0,
        0,
        1,
    )
    assert (
        AXES["GRAD"].minimum,
        AXES["GRAD"].default,
        AXES["GRAD"].maximum,
    ) == (-50, 0, 200)
    assert (
        AXES["opsz"].minimum,
        AXES["opsz"].default,
        AXES["opsz"].maximum,
    ) == (20, 24, 48)
    assert (
        AXES["wght"].minimum,
        AXES["wght"].default,
        AXES["wght"].maximum,
    ) == (100, 400, 700)
    assert (
        AXES["PGRS"].minimum,
        AXES["PGRS"].default,
        AXES["PGRS"].maximum,
    ) == (0, 0, 100)


def test_default_master() -> None:
    assert parse_master_filename(Path("_.svg")) == {}


def test_parse_single_and_multiple_axes() -> None:
    assert parse_master_filename(Path("PGRS=100.svg")) == {"PGRS": 100}
    assert parse_master_filename(Path("GRAD=-50,wght=700.svg")) == {
        "GRAD": -50,
        "wght": 700,
    }


@pytest.mark.parametrize(
    ("filename", "message"),
    [
        ("foo.svg", "expected TAG=VALUE"),
        ("NOPE=1.svg", "unknown axis"),
        ("PGRS.svg", "expected TAG=VALUE"),
        ("PGRS=x.svg", "invalid value"),
        ("PGRS=101.svg", "outside"),
        ("GRAD=-51.svg", "outside"),
        ("PGRS=50,PGRS=100.svg", "duplicate axis"),
    ],
)
def test_invalid_master_filenames(filename: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_master_filename(Path(filename))


def test_legacy_numeric_master_filename_error() -> None:
    with pytest.raises(ValueError, match="legacy numeric.*PGRS=100"):
        parse_master_filename(Path("1.svg"))
    with pytest.raises(ValueError, match="legacy numeric.*PGRS=33.3333"):
        parse_master_filename(Path("0.333333.svg"))


def test_axis_coverage_ignores_default_values() -> None:
    validate_axis_coverage([{"PGRS": 100, "wght": 400}])
    with pytest.raises(ValueError, match="missing wght=100, wght=700"):
        validate_axis_coverage([{"PGRS": 100, "wght": 300}])


def test_normalized_location() -> None:
    assert normalized_location({}) == {}
    assert normalized_location({"PGRS": 50}) == {"PGRS": 0.5}
    assert normalized_location({"GRAD": -50}) == {"GRAD": -1}
    assert normalized_location({"GRAD": 200}) == {"GRAD": 1}
    assert normalized_location({"wght": 100}) == {"wght": -1}
    assert normalized_location({"wght": 400}) == {}
    assert normalized_location({"opsz": 48}) == {"opsz": 1}


def test_duplicate_normalized_master_location(tmp_path: Path) -> None:
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -960 960 960">
        <path d="M100,-100 L200,-100 L200,-200 Z" />
    </svg>"""
    (tmp_path / "_.svg").write_text(svg)
    (tmp_path / "PGRS=0.svg").write_text(svg)
    with pytest.raises(ValueError, match="PGRS=0.svg: duplicates master location"):
        load_masters(tmp_path)
