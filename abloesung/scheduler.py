"""Core scheduling logic for Ablösungsplan-Generator.

Time model: 48 half-hour slots (0-47) = 24 hours.
  Slot 0 = start_hour:00 (default 00:00)
  Slot 47 = (start_hour - 1):30 next day

Duty wheel: 12h cycle per pair
  2h Einsatz → 2h Reserve → 2h Einsatz → 6h Ruhe
  6 rotating pairs, each offset by 2 hours
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from abloesung.config import AblösungConfig

TOTAL_HALF_HOURS = 48

CYCLE_HALF_HOURS = 24
PAIR_SIZE = 2

_ROTATION_PATTERN = [
    (0, 4, "zuko1"),
    (4, 8, "reserve"),
    (8, 12, "zuko2"),
    (12, 24, "ruhe"),
]


@dataclass(frozen=True)
class ScheduleEntry:
    person_id: int
    post_name: str
    start_half_hour: int
    end_half_hour: int
    state: str


@dataclass
class ScheduleResult:
    entries: list[ScheduleEntry]
    persons: dict[int, str]


def generate_schedule(config: AblösungConfig) -> ScheduleResult:
    entries: list[ScheduleEntry] = []
    persons: dict[int, str] = {}

    _validate_config(config)
    _assign_commanders(config, entries, persons)
    next_id = config.wachtkdt + config.stv
    _assign_rotating_pairs(config, entries, persons, next_id)
    _validate_coverage(entries, config)

    return ScheduleResult(entries, persons)


def _slots_in(start: int, end: int) -> list[int]:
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
    entries: list[ScheduleEntry],
    persons: dict[int, str],
) -> None:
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
        if morning_slot > 0:
            entries.append(ScheduleEntry(pid1, "Ruhe", 0, morning_slot, "ruhe"))
        entries.append(ScheduleEntry(pid1, "Wachtlokal", morning_slot, evening_slot, "wachtlokal"))
        if evening_slot < TOTAL_HALF_HOURS:
            entries.append(ScheduleEntry(pid1, "Ruhe", evening_slot, TOTAL_HALF_HOURS, "ruhe"))

        if pair_idx + 1 < len(cmd_ids):
            pid2, name2 = cmd_ids[pair_idx + 1]
            persons[pid2] = name2
            if morning_slot > 0:
                entries.append(ScheduleEntry(pid2, "Wachtlokal", 0, morning_slot, "wachtlokal"))
            entries.append(ScheduleEntry(pid2, "Ruhe", morning_slot, evening_slot, "ruhe"))
            if evening_slot < TOTAL_HALF_HOURS:
                entries.append(ScheduleEntry(pid2, "Wachtlokal", evening_slot, TOTAL_HALF_HOURS, "wachtlokal"))


def _assign_rotating_pairs(
    config: AblösungConfig,
    entries: list[ScheduleEntry],
    persons: dict[int, str],
    next_id: int,
) -> None:
    if config.ada == 0:
        return

    num_pairs = config.ada // PAIR_SIZE

    post_mapping = _build_post_mapping(config)

    for pair_idx in range(num_pairs):
        offset = pair_idx * 4

        for cycle_idx in range(2):
            cycle_start = cycle_idx * CYCLE_HALF_HOURS

            for phase_start, phase_end, state in _ROTATION_PATTERN:
                u_start = (offset + phase_start) % CYCLE_HALF_HOURS
                u_end = (offset + phase_end) % CYCLE_HALF_HOURS

                if u_start < u_end:
                    segments = [(cycle_start + u_start, cycle_start + u_end)]
                else:
                    segments = [(cycle_start + u_start, cycle_start + CYCLE_HALF_HOURS)]
                    if u_end > 0:
                        segments.append((cycle_start, cycle_start + u_end))

                post_name = post_mapping[state]

                for seg_start, seg_end in segments:
                    if seg_start == seg_end:
                        continue
                    for p_offset in range(PAIR_SIZE):
                        pid = next_id + pair_idx * PAIR_SIZE + p_offset
                        entries.append(ScheduleEntry(
                            person_id=pid,
                            post_name=post_name,
                            start_half_hour=seg_start,
                            end_half_hour=seg_end,
                            state=state,
                        ))

        for p_offset in range(PAIR_SIZE):
            pid = next_id + pair_idx * PAIR_SIZE + p_offset
            persons[pid] = f"Sdt {pair_idx * PAIR_SIZE + p_offset + 1}"


def _build_post_mapping(config: AblösungConfig) -> dict[str, str]:
    mapping: dict[str, str] = {}
    work_posts = [p for p in config.posts if p.name != "Pause"]

    if len(work_posts) >= 3:
        mapping["zuko1"] = work_posts[0].name
        mapping["reserve"] = work_posts[1].name
        mapping["zuko2"] = work_posts[2].name
    elif len(work_posts) == 2:
        mapping["zuko1"] = work_posts[0].name
        mapping["reserve"] = work_posts[0].name
        mapping["zuko2"] = work_posts[1].name
    elif len(work_posts) == 1:
        mapping["zuko1"] = work_posts[0].name
        mapping["reserve"] = work_posts[0].name
        mapping["zuko2"] = work_posts[0].name
    else:
        mapping["zuko1"] = "Zuko 1"
        mapping["reserve"] = "Reserve"
        mapping["zuko2"] = "Zuko 2"

    mapping["ruhe"] = "Pause"
    mapping["wachtlokal"] = "Wachtlokal"

    return mapping


def _validate_coverage(
    entries: list[ScheduleEntry],
    config: AblösungConfig,
) -> None:
    coverage: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    for entry in entries:
        for slot in _slots_in(entry.start_half_hour, entry.end_half_hour):
            coverage[slot][entry.post_name] += 1

    required_wl = (config.wachtkdt + config.stv) // 2
    if required_wl > 0:
        for slot in range(TOTAL_HALF_HOURS):
            actual = coverage[slot]["Wachtlokal"]
            if actual < required_wl:
                raise ValueError(
                    f"Wachtlokal needs {required_wl} persons at "
                    f"slot {slot}, but only {actual} assigned"
                )
