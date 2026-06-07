import pytest

from abloesung.config import AblösungConfig, PostConfig
from abloesung.scheduler import generate_schedule
from abloesung.summary import print_summary, _slot_to_time, _get_person_name, _collect_person_stats


class TestSlotToTime:
    def test_slot_0_default_start(self):
        assert _slot_to_time(0, 6) == "06:00"

    def test_slot_1_default_start(self):
        assert _slot_to_time(1, 6) == "06:30"

    def test_slot_24_default_start(self):
        assert _slot_to_time(24, 6) == "18:00"

    def test_slot_47_default_start(self):
        assert _slot_to_time(47, 6) == "05:30"

    def test_custom_start_hour(self):
        assert _slot_to_time(0, 0) == "00:00"

    def test_wrap_around_midnight(self):
        assert _slot_to_time(36, 6) == "00:00"


class TestGetPersonName:
    def test_known_person_with_name(self):
        persons = {0: "Wachtkdt 1", 1: "StV 1"}
        assert _get_person_name(0, persons) == "Wachtkdt 1"

    def test_known_person_without_name(self):
        persons = {}
        assert _get_person_name(0, persons) == "Sdt 1"

    def test_person_id_offset(self):
        persons = {}
        assert _get_person_name(5, persons) == "Sdt 6"


class TestCollectPersonStats:
    def test_default_ada_12h_active(self):
        config = AblösungConfig()
        result = generate_schedule(config)
        stats = _collect_person_stats(result, config)

        for pid in range(2, 14):
            assert stats[pid]["work"] == 12.0
            assert stats[pid]["rest"] == 12.0

    def test_commanders_rotate_per_switch_times(self):
        config = AblösungConfig()
        result = generate_schedule(config)
        stats = _collect_person_stats(result, config)

        assert stats[0]["work"] == 13.0
        assert stats[0]["rest"] == 11.0
        assert stats[1]["work"] == 11.0
        assert stats[1]["rest"] == 13.0


class TestPrintSummary:
    def test_produces_output(self, capsys):
        config = AblösungConfig(
            wachtkdt=1, stv=1, ada=12,
        )
        result = generate_schedule(config)
        print_summary(result, config)

        captured = capsys.readouterr()
        assert captured.out

    def test_contains_title(self, capsys):
        config = AblösungConfig(
            wachtkdt=1, stv=1, ada=12,
        )
        result = generate_schedule(config)
        print_summary(result, config)

        captured = capsys.readouterr()
        assert "ABLÖSUNGSPLAN" in captured.out

    def test_contains_post_names(self, capsys):
        config = AblösungConfig(
            wachtkdt=1, stv=1, ada=12,
        )
        result = generate_schedule(config)
        print_summary(result, config)

        captured = capsys.readouterr()
        assert "HZKO" in captured.out
        assert "Neben" in captured.out

    def test_contains_person_assignments(self, capsys):
        config = AblösungConfig()
        result = generate_schedule(config)
        print_summary(result, config)

        captured = capsys.readouterr()
        assert "AdA" in captured.out

    def test_contains_work_hours(self, capsys):
        config = AblösungConfig()
        result = generate_schedule(config)
        print_summary(result, config)

        captured = capsys.readouterr()
        assert "ARBEITSSTUNDEN" in captured.out
        assert "Arbeit" in captured.out
        assert "Ruhe" in captured.out

    def test_commander_info_shown(self, capsys):
        config = AblösungConfig(
            wachtkdt=1, stv=1, ada=12,
        )
        result = generate_schedule(config)
        print_summary(result, config)

        captured = capsys.readouterr()
        assert "WACHKDT" in captured.out
        assert "STV" in captured.out

    def test_no_commanders_no_commander_section(self, capsys):
        config = AblösungConfig(
            wachtkdt=0, stv=0, ada=12,
        )
        result = generate_schedule(config)
        print_summary(result, config)

        captured = capsys.readouterr()
        assert "WACHKDT" not in captured.out
        assert "STV" not in captured.out
