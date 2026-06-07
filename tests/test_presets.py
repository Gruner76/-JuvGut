import pytest

from abloesung.config import AblösungConfig
from abloesung.presets import NORMALBESTAND, EINFACH, WOCHE, get_preset, list_presets


class TestNormalbestand:
    def test_wachtkdt(self):
        assert NORMALBESTAND.wachtkdt == 1

    def test_stv(self):
        assert NORMALBESTAND.stv == 1

    def test_ada(self):
        assert NORMALBESTAND.ada == 12

    def test_posts_count(self):
        assert len(NORMALBESTAND.posts) == 4

    def test_posts_names(self):
        names = [p.name for p in NORMALBESTAND.posts]
        assert names == ["Zuko 1", "Zuko 2", "Reserve", "Pause"]

    def test_posts_persons(self):
        persons = [p.persons for p in NORMALBESTAND.posts]
        assert persons == [2, 2, 2, 6]

    def test_shift_rest(self):
        assert NORMALBESTAND.shift_hours == 12
        assert NORMALBESTAND.rest_hours == 12

    def test_start_hour(self):
        assert NORMALBESTAND.start_hour == 0

    def test_total_persons(self):
        assert NORMALBESTAND.total_persons == 14

    def test_cycle_hours(self):
        assert NORMALBESTAND.cycle_hours == 24


class TestEinfach:
    def test_wachtkdt(self):
        assert EINFACH.wachtkdt == 1

    def test_stv(self):
        assert EINFACH.stv == 1

    def test_ada(self):
        assert EINFACH.ada == 12

    def test_posts_count(self):
        assert len(EINFACH.posts) == 4

    def test_posts_names(self):
        names = [p.name for p in EINFACH.posts]
        assert names == ["Zuko 1", "Zuko 2", "Reserve", "Pause"]

    def test_posts_persons(self):
        persons = [p.persons for p in EINFACH.posts]
        assert persons == [2, 2, 2, 6]

    def test_shift_rest(self):
        assert EINFACH.shift_hours == 12
        assert EINFACH.rest_hours == 12

    def test_start_hour(self):
        assert EINFACH.start_hour == 0

    def test_total_persons(self):
        assert EINFACH.total_persons == 14


class TestWoche:
    def test_wachtkdt(self):
        assert WOCHE.wachtkdt == 1

    def test_stv(self):
        assert WOCHE.stv == 1

    def test_ada(self):
        assert WOCHE.ada == 12

    def test_posts_count(self):
        assert len(WOCHE.posts) == 4

    def test_posts_names(self):
        names = [p.name for p in WOCHE.posts]
        assert names == ["Zuko 1", "Zuko 2", "Reserve", "Pause"]

    def test_posts_persons(self):
        persons = [p.persons for p in WOCHE.posts]
        assert persons == [2, 2, 2, 6]

    def test_shift_rest(self):
        assert WOCHE.shift_hours == 12
        assert WOCHE.rest_hours == 12

    def test_start_hour(self):
        assert WOCHE.start_hour == 0

    def test_total_persons(self):
        assert WOCHE.total_persons == 14


class TestGetPreset:
    def test_normalbestand(self):
        cfg = get_preset("NORMALBESTAND")
        assert isinstance(cfg, AblösungConfig)
        assert cfg.wachtkdt == 1
        assert cfg.ada == 12

    def test_einfach(self):
        cfg = get_preset("EINFACH")
        assert cfg.wachtkdt == 1
        assert cfg.ada == 12

    def test_woche(self):
        cfg = get_preset("WOCHE")
        assert cfg.wachtkdt == 1
        assert cfg.ada == 12

    def test_returns_independent_copy(self):
        cfg1 = get_preset("NORMALBESTAND")
        cfg2 = get_preset("NORMALBESTAND")
        assert cfg1 is not cfg2
        assert cfg1.posts is not cfg2.posts

    def test_unknown_preset_raises(self):
        with pytest.raises(ValueError, match="Unknown preset 'UNKNOWN'"):
            get_preset("UNKNOWN")

    def test_unknown_preset_lists_available(self):
        with pytest.raises(ValueError, match="EINFACH"):
            get_preset("UNKNOWN")


class TestListPresets:
    def test_returns_all(self):
        presets = list_presets()
        assert "NORMALBESTAND" in presets
        assert "EINFACH" in presets
        assert "WOCHE" in presets
        assert len(presets) == 3

    def test_sorted(self):
        presets = list_presets()
        assert presets == sorted(presets)
