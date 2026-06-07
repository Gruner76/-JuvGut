"""Tests for GUI validation logic."""
from __future__ import annotations

import pytest

from abloesung.gui_constraints import (
    get_max_stv,
    get_max_sdt,
    get_max_wachtkdt,
    get_sdt_options,
    validate_all,
    validate_commander_pair,
    validate_posts_sum,
    validate_switch_times,
)


class TestGetMaxWachtkdt:
    def test_basic(self):
        assert get_max_wachtkdt(1, 12) == 1

    def test_limit(self):
        assert get_max_wachtkdt(4, 12) == -2


class TestGetMaxStv:
    def test_basic(self):
        assert get_max_stv(1, 12) == 1

    def test_limit(self):
        assert get_max_stv(4, 12) == -2


class TestGetMaxSdt:
    def test_basic(self):
        assert get_max_sdt(1, 1) == 12

    def test_limit(self):
        assert get_max_sdt(4, 4) == 6


class TestGetSdtOptions:
    def test_even_only(self):
        options = get_sdt_options(1, 1)
        assert all(o % 2 == 0 for o in options)

    def test_range(self):
        options = get_sdt_options(1, 1)
        assert 2 in options
        assert 12 in options


class TestValidateCommanderPair:
    def test_valid(self):
        assert validate_commander_pair(1, 1) is None
        assert validate_commander_pair(2, 2) is None

    def test_invalid(self):
        assert validate_commander_pair(1, 2) is not None
        assert validate_commander_pair(2, 1) is not None


class TestValidatePostsSum:
    def test_valid(self):
        assert validate_posts_sum(12, 12) is None

    def test_invalid(self):
        assert validate_posts_sum(10, 12) is not None
        assert validate_posts_sum(14, 12) is not None


class TestValidateSwitchTimes:
    def test_valid(self):
        assert validate_switch_times(7, 20) is None

    def test_invalid(self):
        assert validate_switch_times(20, 7) is not None
        assert validate_switch_times(10, 10) is not None


class TestValidateAll:
    def test_valid_config(self):
        errors = validate_all(
            wachtkdt=1,
            stv=1,
            sdt=12,
            posts_sum=12,
            switch_morning=7,
            switch_evening=20,
        )
        assert errors == []

    def test_invalid_commander_pair(self):
        errors = validate_all(
            wachtkdt=1,
            stv=2,
            sdt=12,
            posts_sum=12,
            switch_morning=7,
            switch_evening=20,
        )
        assert len(errors) == 2
        assert "gerade" in errors[0]

    def test_invalid_posts_sum(self):
        errors = validate_all(
            wachtkdt=1,
            stv=1,
            sdt=12,
            posts_sum=10,
            switch_morning=7,
            switch_evening=20,
        )
        assert len(errors) == 1
        assert "Posten-Summe" in errors[0]

    def test_multiple_errors(self):
        errors = validate_all(
            wachtkdt=1,
            stv=2,
            sdt=8,
            posts_sum=6,
            switch_morning=20,
            switch_evening=7,
        )
        assert len(errors) == 3

    def test_total_exceeds_14(self):
        errors = validate_all(
            wachtkdt=4,
            stv=4,
            sdt=12,
            posts_sum=12,
            switch_morning=7,
            switch_evening=20,
        )
        assert any("14" in e for e in errors)
