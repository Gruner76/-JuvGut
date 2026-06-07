"""Tests for CLI options."""
import pytest
from click.testing import CliRunner

from abloesung.cli import main


class TestColorZuko1:
    def test_color_zuko1_in_help(self):
        """--color-zuko1 should appear in help text."""
        runner = CliRunner()
        result = runner.invoke(main, ["--help"])
        assert "--color-zuko1" in result.output

    def test_color_zuko1_default(self):
        """Default zuko1 color should be FF808080."""
        runner = CliRunner()
        result = runner.invoke(main, ["--dry-run"])
        assert "Zuko 1:        #FF808080" in result.output

    def test_color_zuko1_override(self):
        """--color-zuko1 should override default."""
        runner = CliRunner()
        result = runner.invoke(main, ["--dry-run", "--color-zuko1", "FF0000"])
        assert "Zuko 1:        #FF0000" in result.output
