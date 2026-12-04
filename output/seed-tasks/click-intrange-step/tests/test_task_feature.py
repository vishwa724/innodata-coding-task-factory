import pytest

import click
from click.testing import CliRunner


def make_cli(**kwargs):
    @click.command()
    @click.option("--n", type=click.IntRange(**kwargs))
    def cli(n):
        click.echo(f"n={n}")

    return cli


def test_step_accepts_values_counted_from_min():
    result = CliRunner().invoke(make_cli(min=1, max=20, step=5), ["--n", "16"])
    assert result.exit_code == 0, result.output
    assert result.output == "n=16\n"


def test_step_rejects_off_step_value_with_message():
    result = CliRunner().invoke(make_cli(min=1, max=20, step=5), ["--n", "15"])
    assert result.exit_code == 2
    assert "15 is not a multiple of 5 counted from 1." in result.output


def test_step_without_min_counts_from_zero():
    t = click.IntRange(max=100, step=4)
    assert t.convert("-8", None, None) == -8
    with pytest.raises(click.BadParameter, match="counted from 0"):
        t.convert("6", None, None)


def test_range_check_happens_before_step_check():
    result = CliRunner().invoke(make_cli(min=0, max=10, step=5), ["--n", "15"])
    assert result.exit_code == 2
    assert "is not in the range" in result.output
    assert "multiple" not in result.output


def test_open_min_still_uses_min_as_origin():
    t = click.IntRange(min=0, max=30, min_open=True, step=10)
    assert t.convert(10, None, None) == 10
    with pytest.raises(click.BadParameter):
        t.convert(0, None, None)  # excluded by min_open


@pytest.mark.parametrize("bad", [0, -3])
def test_non_positive_step_rejected(bad):
    with pytest.raises(ValueError, match="'step' must be a positive integer"):
        click.IntRange(0, 10, step=bad)


@pytest.mark.parametrize("bad", [2.5, "2", True])
def test_non_integer_step_rejected(bad):
    with pytest.raises(TypeError, match="'step' must be an integer"):
        click.IntRange(0, 10, step=bad)


def test_step_and_clamp_are_mutually_exclusive():
    with pytest.raises(ValueError, match="clamp"):
        click.IntRange(0, 10, clamp=True, step=2)


def test_repr_mentions_step_only_when_set():
    assert repr(click.IntRange(0, 10, step=2)) == "<IntRange 0<=x<=10 step=2>"
    assert repr(click.IntRange(0, 10)) == "<IntRange 0<=x<=10>"


def test_step_attribute_defaults_to_none():
    assert click.IntRange(0, 10).step is None
    assert click.IntRange(0, 10, step=3).step == 3
