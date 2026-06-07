"""Core scheduling logic for Ablösungsplan-Generator.

Time model: 48 half-hour slots (0-47) = 24 hours.
  Slot 0 = start_hour:00 (default 00:00)
  Slot 47 = (start_hour - 1):30 next day

Duty wheel: 12h cycle per pair (Binom)
  6h Ruhe → 2h Zuko1 → 2h Reserve → 2h Zuko2
  6 rotating pairs, each offset by 2 hours
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List

from abloesung.config import AblösungConfig

TOTAL_HALF_HOURS = 48

# Duty wheel constants (12h cycle = 24 half-hour slots)
CYCLE_HALF_HOURS = 24  # 12 hours in 30-min slots
PAIR_SIZE = 2          # persons per pair

# Fixed rotation pattern (12h cycle) - each tuple is (start_slot, end_slot, state)
_ROTATION_PATTERN = [
    (0, 12, "ruhe"),     # 6h Ruhe (Pause)
    (12, 16, "zuko1"),   # 2h Zuko 1
    (16, 20, "reserve"), # 2h Reserve
    (20, 24, "zuko2"),   # 2h Zuko 2
]


@dataclass(frozen=True)
class ScheduleEntry:
    person_id: int
    post_name: str
    start_half_hour: int  # 0-47 inclusive
    end_half_hour: int    # 0-47 exclusive, wraps around midnight
    state: str            # "work" | "reserve" | "ruhe" | "wachtlokal" | "zuko1" | "zuko2"


@dataclass
class ScheduleResult:
    entries: List[ScheduleEntry]
    persons: Dict[int, str]


def generate_schedule(config: AblösungConfig) -> ScheduleResult:
    entries: List[ScheduleEntry] = []
    persons: Dict[int, str] = {}

    _validate_config(config)
    _assign_commanders(config, entries, persons)
    next_id = config.wachtkdt + config.stv
    _assign_rotating_pairs(config, entries, persons, next_id)
    _validate_coverage(entries, config)

    return ScheduleResult(entries, persons)


def _slots_in(start: int, end: int) -> List[int]:
    if start == end:
        return list(range(TOTAL_HALF_HOURS))
    if end > start:
        return list(range(start, end))
    return list(range(start, TOTAL_HALF_HOURS)) + list(range(0, end))


def _validate_config(config: AblösungConfig) -> None:
    total_persons = config.wachtkdt + config.stv + config.ada
    if total_persons > 14:
        raise ValueError(
            f"Total persons ({total_persons}) exceeds template limit of 14 rows"
        )
    if total_persons == 0:
        raise ValueError("At least one person is required")

    if config.ada % PAIR_SIZE != 0:
        raise ValueError(
            f"AdA count ({config.ada}) must be even (pair model: {PAIR_SIZE} persons per pair)"
        )

    posts_sum = sum(p.persons for p in config.posts)
    if posts_sum != config.ada:
        raise ValueError(
            f"Posts-Summe ({posts_sum}) ≠ AdA ({config.ada}). "
            f"Jede AdA muss einem Posten zugeordnet sein."
        )

    wachtlokal_total = config.wachtkdt + config.stv
    if wachtlokal_total > 0 and wachtlokal_total % 2 != 0:
        raise ValueError(
            f"Wachtlokal persons ({wachtlokal_total}) must be even for complementary pairs"
        )

    if not (0 <= config.wachtlokal_switch_morning <= 23):
        raise ValueError(
            f"wachtlokal_switch_morning must be 0-23, got {config.wachtlokal_switch_morning}"
        )
    if not (0 <= config.wachtlokal_switch_evening <= 23):
        raise ValueError(
            f"wachtlokal_switch_evening must be 0-23, got {config.wachtlokal_switch_evening}"
        )
    if config.wachtlokal_switch_morning == config.wachtlokal_switch_evening:
        raise ValueError(
            "wachtlokal_switch_morning and wachtlokal_switch_evening must differ"
        )
    if config.wachtlokal_switch_morning > config.wachtlokal_switch_evening:
        raise ValueError(
            f"wachtlokal_switch_morning ({config.wachtlokal_switch_morning}) must be < "
            f"wachtlokal_switch_evening ({config.wachtlokal_switch_evening})"
        )


def _assign_commanders(
    config: AblösungConfig,
    entries: List[ScheduleEntry],
    persons: Dict[int, str],
) -> None:
    """Assign Wachtkdt and StV with complementary rotation using switch times."""
    commander_total = config.wachtkdt + config.stv
    if commander_total == 0:
        return

    start_hour = config.start_hour
    morning_slot = ((config.wachtlokal_switch_morning - start_hour) % 24) * 2
    evening_slot = ((config.wachtlokal_switch_evening - start_hour) % 24) * 2

    cmd_ids: list[tuple[int, str]] = []
    for i in range(config.wachtkdt):
        cmd_ids.append((i, f"Wachtkdt {i + 1}"))
    for i in range(config.stv):
        cmd_ids.append((config.wachtkdt + i, f"StV {i + 1}"))

    for pair_idx in range(0, len(cmd_ids), 2):
        pid1, name1 = cmd_ids[pair_idx]
        persons[pid1] = name1
        # Person 1: Ruhe[0,morning), Wachtlokal[morning,evening), Ruhe[evening,48)
        if morning_slot > 0:
            entries.append(ScheduleEntry(pid1, "Ruhe", 0, morning_slot, "ruhe"))
        entries.append(ScheduleEntry(pid1, "Wachtlokal", morning_slot, evening_slot, "wachtlokal"))
        if evening_slot < TOTAL_HALF_HOURS:
            entries.append(ScheduleEntry(pid1, "Ruhe", evening_slot, TOTAL_HALF_HOURS, "ruhe"))

        if pair_idx + 1 < len(cmd_ids):
            pid2, name2 = cmd_ids[pair_idx + 1]
            persons[pid2] = name2
            # Person 2: Wachtlokal[0,morning), Ruhe[morning,evening), Wachtlokal[evening,48)
            if morning_slot > 0:
                entries.append(ScheduleEntry(pid2, "Wachtlokal", 0, morning_slot, "wachtlokal"))
            entries.append(ScheduleEntry(pid2, "Ruhe", morning_slot, evening_slot, "ruhe"))
            if evening_slot < TOTAL_HALF_HOURS:
                entries.append(ScheduleEntry(pid2, "Wachtlokal", evening_slot, TOTAL_HALF_HOURS, "wachtlokal"))


def _assign_rotating_pairs(
    config: AblösungConfig,
    entries: List[ScheduleEntry],
    persons: Dict[int, str],
    next_id: int,
) -> None:
    """Assign rotating pairs through the 12h duty wheel cycle.

    Each pair has a 12h cycle: 6h Ruhe → 2h Zuko1 → 2h Reserve → 2h Zuko2
    Pairs are offset by 2 hours (4 half-hour slots) from each other.
    The cycle repeats twice per 24h day (slots 0-23 and 24-47).
    """
    if config.ada == 0:
        return

    num_pairs = config.ada // PAIR_SIZE
    for pair_idx in range(num_pairs):
        offset = pair_idx * 4  # 2 hours offset per pair (in half-hour slots)

        # Create entries for both 12h cycles (slots 0-23 and 24-47)
        for cycle_idx in range(2):
            cycle_start = cycle_idx * CYCLE_HALF_HOURS

            for phase_start, phase_end, state in _ROTATION_PATTERN:
                # Compute unwrapped positions within the 24-slot cycle
                u_start = (offset + phase_start) % CYCLE_HALF_HOURS
                u_end = (offset + phase_end) % CYCLE_HALF_HOURS

                # Create segments, handling wrap within the cycle
                if u_start < u_end:
                    # No wrap within cycle - single segment
                    segments = [(cycle_start + u_start, cycle_start + u_end)]
                else:
                    # Wraps: [u_start, cycle_end) + [0, u_end)
                    segments = [(cycle_start + u_start, cycle_start + CYCLE_HALF_HOURS)]
                    if u_end > 0:
                        segments.append((cycle_start, cycle_start + u_end))

                # Create entries for both persons in the pair
                for seg_start, seg_end in segments:
                    if seg_start == seg_end:
                        continue  # skip empty segments
                    for p_offset in range(PAIR_SIZE):
                        pid = next_id + pair_idx * PAIR_SIZE + p_offset
                        entries.append(ScheduleEntry(
                            person_id=pid,
                            post_name=_state_to_post_name(state),
                            start_half_hour=seg_start,
                            end_half_hour=seg_end,
                            state=state,
                        ))

        # Set person names
        for p_offset in range(PAIR_SIZE):
            pid = next_id + pair_idx * PAIR_SIZE + p_offset
            persons[pid] = f"AdA {pair_idx * PAIR_SIZE + p_offset + 1}"


def _state_to_post_name(state: str) -> str:
    """Convert internal state to display post name."""
    return {
        "ruhe": "Pause",
        "zuko1": "Zuko 1",
        "zuko2": "Zuko 2",
        "reserve": "Reserve",
        "wachtlokal": "Wachtlokal",
    }.get(state, state)


def _validate_coverage(
    entries: List[ScheduleEntry],
    config: AblösungConfig,
) -> None:
    """Validate wachtlokal coverage at every half-hour slot."""
    coverage: Dict[int, Dict[str, int]] = defaultdict(lambda: defaultdict(int))

    for entry in entries:
        for slot in _slots_in(entry.start_half_hour, entry.end_half_hour):
            coverage[slot][entry.state] += 1

    required_wl = (config.wachtkdt + config.stv) // 2
    if required_wl > 0:
        for slot in range(TOTAL_HALF_HOURS):
            actual = coverage[slot]["wachtlokal"]
            if actual < required_wl:
                raise ValueError(
                    f"State 'wachtlokal' needs {required_wl} persons at "
                    f"slot {slot}, but only {actual} assigned"
                )
