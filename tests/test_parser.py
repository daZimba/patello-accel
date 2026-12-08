import pytest

from patello_accel.parser import parse_line


def test_parses_full_line():
    assert parse_line("X: 0.41  Y: -1.24  Z: -9.59  Magnitude: 9.68") == (0.41, -1.24, -9.59, 9.68)


def test_ignores_header_and_garbage():
    assert parse_line("Aceleracao em m/s^2") is None
    assert parse_line("") is None
    assert parse_line("X: 0.4 Y:") is None


def test_handles_crlf_and_whitespace():
    assert parse_line("  X: 1  Y: 2  Z: -3  Magnitude: 3.74\r") == (1.0, 2.0, -3.0, 3.74)


def test_computes_magnitude_when_missing():
    x, y, z, mag = parse_line("X: 3.0  Y: 4.0  Z: 0.0")
    assert mag == pytest.approx(5.0)
