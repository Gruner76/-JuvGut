"""Console summary printer for Ablösungsplan."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

from abloesung.config import AblösungConfig
from abloesung.scheduler import ScheduleResult, _slots_in


def _slot_to_time(slot: int, start_hour: int) -> str:
    total_minutes = start_hour * 60 + slot * 30
    hour = (total_minutes // 60) % 24
    minute = total_minutes % 60
    return f"{hour:02d}:{minute:02d}"


def _get_person_name(person_id: int, persons: Dict[int, str]) -> str:
    name = persons.get(person_id, "")
    if name:
        return name
    return f"Sdt {person_id + 1}"


def _collect_person_stats(schedule: ScheduleResult, config: AblösungConfig) -> Dict[int, Dict[str, float]]:
    stats: Dict[int, Dict[str, float]] = defaultdict(lambda: {"work": 0.0, "rest": 0.0})
    for entry in schedule.entries:
        slots = len(_slots_in(entry.start_half_hour, entry.end_half_hour))
        hours = slots * 0.5
        if entry.state == "ruhe":
            stats[entry.person_id]["rest"] += hours
        else:
            stats[entry.person_id]["work"] += hours
    return dict(stats)


def print_summary(schedule: ScheduleResult, config: AblösungConfig) -> None:
    print("=" * 60)
    print("ABLÖSUNGSPLAN - Ablösungsplan")
    print("=" * 60)
    print()

    if config.wachtkdt > 0:
        names = []
        for i in range(config.wachtkdt):
            name = _get_person_name(i, schedule.persons)
            names.append(name)
        print(f"WACHKDT: {', '.join(names)} - Immer im Wachtlokal (Zuko 1)")

    if config.stv > 0:
        names = []
        for i in range(config.stv):
            name = _get_person_name(config.wachtkdt + i, schedule.persons)
            names.append(name)
        print(f"STV: {', '.join(names)} - Immer im Wachtlokal (Zuko 1)")

    print()

    print("POSTEN-BESETZUNG:")
    print()

    post_time_map: Dict[str, Dict[str, List[str]]] = defaultdict(lambda: defaultdict(list))

    for entry in schedule.entries:
        if entry.state == "ruhe":
            continue
        person_name = _get_person_name(entry.person_id, schedule.persons)
        time_key = f"{_slot_to_time(entry.start_half_hour, config.start_hour)}-{_slot_to_time(entry.end_half_hour, config.start_hour)}"
        post_time_map[entry.post_name][time_key].append(person_name)

    for post in config.posts:
        if post.name in ("Pause",):
            continue

        print(f"{post.name} ({post.persons}):")
        if post.name in post_time_map:
            for time_range, persons in sorted(post_time_map[post.name].items()):
                print(f"  {time_range}: {', '.join(persons)}")
        print()

    print("ARBEITSSTUNDEN:")
    print()

    stats = _collect_person_stats(schedule, config)
    for person_id in sorted(stats.keys()):
        name = _get_person_name(person_id, schedule.persons)
        work_h = stats[person_id]["work"]
        rest_h = stats[person_id]["rest"]
        print(f"{name}: {work_h:.1f}h Arbeit, {rest_h:.1f}h Ruhe")

    print()
    print("=" * 60)
