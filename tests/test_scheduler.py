import pytest

from abloesung.config import AblösungConfig, PostConfig
from abloesung.scheduler import (
    ScheduleEntry,
    ScheduleResult,
    generate_schedule,
    _slots_in,
    PAIR_SIZE,
)


class TestSimplestCase:
    def test_default_config_generates_schedule(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        assert len(result.persons) == 14
        assert len(result.entries) > 0

    def test_coverage_zuko1_always_2(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        for slot in range(48):
            count = sum(
                1
                for e in result.entries
                if e.state == "zuko1" and slot in _slots_in(e.start_half_hour, e.end_half_hour)
            )
            assert count == 2, f"zuko1 needs 2 persons at slot {slot}, got {count}"

    def test_coverage_reserve_always_2(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        for slot in range(48):
            count = sum(
                1
                for e in result.entries
                if e.state == "reserve" and slot in _slots_in(e.start_half_hour, e.end_half_hour)
            )
            assert count == 2, f"reserve needs 2 persons at slot {slot}, got {count}"

    def test_coverage_zuko2_always_2(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        for slot in range(48):
            count = sum(
                1
                for e in result.entries
                if e.state == "zuko2" and slot in _slots_in(e.start_half_hour, e.end_half_hour)
            )
            assert count == 2, f"zuko2 needs 2 persons at slot {slot}, got {count}"


class TestWachtkdtRotation:
    def test_wachtkdt_has_wachtlokal_and_ruhe(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        states = {e.state for e in result.entries if e.person_id == 0}
        assert "wachtlokal" in states
        assert "ruhe" in states

    def test_stv_has_wachtlokal_and_ruhe(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        states = {e.state for e in result.entries if e.person_id == 1}
        assert "wachtlokal" in states
        assert "ruhe" in states

    def test_complementary_rotation(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        for slot in range(48):
            p0_state = None
            p1_state = None
            for e in result.entries:
                if slot in _slots_in(e.start_half_hour, e.end_half_hour):
                    if e.person_id == 0:
                        p0_state = e.state
                    elif e.person_id == 1:
                        p1_state = e.state

            assert p0_state is not None and p1_state is not None
            assert p0_state != p1_state, (
                f"Slot {slot}: Wachtkdt={p0_state}, StV={p1_state} — expected complementary"
            )

    def test_wachtkdt_switch_times_default(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        ruhe_slots = sum(
            len(_slots_in(e.start_half_hour, e.end_half_hour))
            for e in result.entries if e.person_id == 0 and e.state == "ruhe"
        )
        arbeit_slots = sum(
            len(_slots_in(e.start_half_hour, e.end_half_hour))
            for e in result.entries if e.person_id == 0 and e.state == "wachtlokal"
        )
        assert ruhe_slots == 22
        assert arbeit_slots == 26

    def test_complementary_coverage_always_1(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        for slot in range(48):
            count = sum(
                1
                for e in result.entries
                if e.state == "wachtlokal" and e.person_id in (0, 1)
                and slot in _slots_in(e.start_half_hour, e.end_half_hour)
            )
            assert count == 1, (
                f"Complementary pair: expected exactly 1 in wachtlokal at slot {slot}, got {count}"
            )

    def test_two_wachtkdt_also_works(self):
        config = AblösungConfig(wachtkdt=2, stv=0, ada=12)
        result = generate_schedule(config)

        for slot in range(48):
            count = sum(
                1
                for e in result.entries
                if e.state == "wachtlokal" and slot in _slots_in(e.start_half_hour, e.end_half_hour)
            )
            assert count >= 1, f"Wachtlokal needs >= 1 persons at slot {slot}, got {count}"


class TestCoverageValidation:
    def test_default_config_covers_all_states(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        required = {
            "wachtlokal": 1,
            "zuko1": 2,
            "reserve": 2,
            "zuko2": 2,
        }

        for slot in range(48):
            coverage: dict = {}
            for entry in result.entries:
                for s in _slots_in(entry.start_half_hour, entry.end_half_hour):
                    if s == slot:
                        coverage[entry.state] = coverage.get(entry.state, 0) + 1

            for state, min_persons in required.items():
                assert coverage.get(state, 0) >= min_persons, (
                    f"State '{state}' needs {min_persons} at slot {slot}, "
                    f"got {coverage.get(state, 0)}"
                )

    def test_total_persons_always_14(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        for slot in range(48):
            count = sum(
                1
                for e in result.entries
                if slot in _slots_in(e.start_half_hour, e.end_half_hour)
            )
            assert count == 14, f"Expected 14 persons at slot {slot}, got {count}"

    def test_ada_must_be_even(self):
        config = AblösungConfig(wachtkdt=0, stv=0, ada=13)
        with pytest.raises(ValueError, match="even"):
            generate_schedule(config)

    def test_posts_must_match_ada(self):
        config = AblösungConfig(wachtkdt=1, stv=1, ada=10)
        with pytest.raises(ValueError, match="Posts-Summe"):
            generate_schedule(config)

    def test_total_exceeds_14(self):
        config = AblösungConfig(wachtkdt=2, stv=2, ada=12)
        with pytest.raises(ValueError, match="exceeds template limit"):
            generate_schedule(config)

    def test_no_persons_raises(self):
        config = AblösungConfig(wachtkdt=0, stv=0, ada=0)
        with pytest.raises(ValueError, match="At least one"):
            generate_schedule(config)

    def test_8_ada_with_matching_posts(self):
        from abloesung.config import PostConfig
        config = AblösungConfig(
            wachtkdt=1, stv=1, ada=8,
            posts=[PostConfig("Zuko", 2), PostConfig("Reserve", 2), PostConfig("Pause", 4)],
        )
        result = generate_schedule(config)
        assert len(result.persons) == 10

    def test_10_ada_with_matching_posts(self):
        from abloesung.config import PostConfig
        config = AblösungConfig(
            wachtkdt=1, stv=1, ada=10,
            posts=[PostConfig("Zuko", 2), PostConfig("Reserve", 2), PostConfig("Pause", 6)],
        )
        result = generate_schedule(config)
        assert len(result.persons) == 12


class TestEqualWorkHours:
    def test_all_ada_active_12h_per_day(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        for pid in range(2, 14):
            active_slots = sum(
                len(_slots_in(e.start_half_hour, e.end_half_hour))
                for e in result.entries
                if e.person_id == pid and e.state != "ruhe"
            )
            assert active_slots == 24, (
                f"AdA person {pid} should be active 24 half-hours (12h), got {active_slots}"
            )

    def test_all_ada_rest_12h_per_day(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        for pid in range(2, 14):
            rest_slots = sum(
                len(_slots_in(e.start_half_hour, e.end_half_hour))
                for e in result.entries
                if e.person_id == pid and e.state == "ruhe"
            )
            assert rest_slots == 24, (
                f"AdA person {pid} should rest 24 half-hours (12h), got {rest_slots}"
            )

    def test_each_person_in_pair_has_identical_schedule(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        num_pairs = config.ada // PAIR_SIZE
        for pair_idx in range(num_pairs):
            pid1 = 2 + pair_idx * PAIR_SIZE
            pid2 = pid1 + 1

            entries1 = sorted(
                [e for e in result.entries if e.person_id == pid1],
                key=lambda e: e.start_half_hour,
            )
            entries2 = sorted(
                [e for e in result.entries if e.person_id == pid2],
                key=lambda e: e.start_half_hour,
            )

            assert len(entries1) == len(entries2), (
                f"Pair {pair_idx} persons {pid1}/{pid2} have different entry counts"
            )
            for e1, e2 in zip(entries1, entries2):
                assert e1.start_half_hour == e2.start_half_hour
                assert e1.end_half_hour == e2.end_half_hour
                assert e1.state == e2.state


class TestWachtlokalSwitchTimes:
    def test_switch_7_20_default(self):
        """Default switch 7/20 with start_hour=6: morning_slot=2, evening_slot=28 → 11h Ruhe, 13h Wachtlokal for Wachtkdt."""
        config = AblösungConfig()
        result = generate_schedule(config)

        ruhe_slots = sum(
            len(_slots_in(e.start_half_hour, e.end_half_hour))
            for e in result.entries if e.person_id == 0 and e.state == "ruhe"
        )
        arbeit_slots = sum(
            len(_slots_in(e.start_half_hour, e.end_half_hour))
            for e in result.entries if e.person_id == 0 and e.state == "wachtlokal"
        )
        assert ruhe_slots == 22
        assert arbeit_slots == 26

    def test_switch_7_20_complementary(self):
        config = AblösungConfig()
        result = generate_schedule(config)

        for slot in range(48):
            p0_state = None
            p1_state = None
            for e in result.entries:
                if slot in _slots_in(e.start_half_hour, e.end_half_hour):
                    if e.person_id == 0:
                        p0_state = e.state
                    elif e.person_id == 1:
                        p1_state = e.state
            assert p0_state is not None and p1_state is not None
            assert p0_state != p1_state

    def test_switch_at_start_hour(self):
        """morning=6 with start_hour=6 → morning_slot=0, so Person 1 starts in Wachtlokal."""
        config = AblösungConfig(wachtlokal_switch_morning=6, wachtlokal_switch_evening=18, start_hour=6)
        result = generate_schedule(config)

        entries_p0 = [e for e in result.entries if e.person_id == 0]
        starts_with_wachtlokal = any(
            e.start_half_hour == 0 and e.state == "wachtlokal"
            for e in entries_p0
        )
        assert starts_with_wachtlokal, "Person 1 should start with Wachtlokal when morning=6, start_hour=6"

    def test_morning_equals_evening_raises(self):
        config = AblösungConfig(wachtlokal_switch_morning=10, wachtlokal_switch_evening=10)
        with pytest.raises(ValueError, match="must differ"):
            generate_schedule(config)

    def test_morning_after_evening_raises(self):
        config = AblösungConfig(wachtlokal_switch_morning=20, wachtlokal_switch_evening=7)
        with pytest.raises(ValueError, match="must be <"):
            generate_schedule(config)

    def test_odd_commander_count_raises(self):
        config = AblösungConfig(wachtkdt=1, stv=0, ada=12)
        with pytest.raises(ValueError, match="even"):
            generate_schedule(config)
