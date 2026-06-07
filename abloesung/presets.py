from __future__ import annotations

from typing import Dict, List

from abloesung.config import AblösungConfig, PostConfig

NORMALBESTAND = AblösungConfig(
    wachtkdt=1,
    stv=1,
    ada=12,
    posts=[
        PostConfig("Zuko 1", 2),
        PostConfig("Zuko 2", 2),
        PostConfig("Reserve", 2),
        PostConfig("Pause", 6),
    ],
    shift_hours=12,
    rest_hours=12,
    start_hour=0,
)

EINFACH = AblösungConfig(
    wachtkdt=1,
    stv=1,
    ada=12,
    posts=[
        PostConfig("Zuko 1", 2),
        PostConfig("Zuko 2", 2),
        PostConfig("Reserve", 2),
        PostConfig("Pause", 6),
    ],
    shift_hours=12,
    rest_hours=12,
    start_hour=0,
)

WOCHE = AblösungConfig(
    wachtkdt=1,
    stv=1,
    ada=12,
    posts=[
        PostConfig("Zuko 1", 2),
        PostConfig("Zuko 2", 2),
        PostConfig("Reserve", 2),
        PostConfig("Pause", 6),
    ],
    shift_hours=12,
    rest_hours=12,
    start_hour=0,
)

_PRESETS: Dict[str, AblösungConfig] = {
    "NORMALBESTAND": NORMALBESTAND,
    "EINFACH": EINFACH,
    "WOCHE": WOCHE,
}


def get_preset(name: str) -> AblösungConfig:
    if name not in _PRESETS:
        available = ", ".join(sorted(_PRESETS.keys()))
        raise ValueError(
            f"Unknown preset '{name}'. Available presets: {available}"
        )
    return _copy_config(_PRESETS[name])


def list_presets() -> List[str]:
    return sorted(_PRESETS.keys())


def _copy_config(cfg: AblösungConfig) -> AblösungConfig:
    return AblösungConfig(
        wachtkdt=cfg.wachtkdt,
        stv=cfg.stv,
        ada=cfg.ada,
        posts=[PostConfig(p.name, p.persons) for p in cfg.posts],
        shift_hours=cfg.shift_hours,
        rest_hours=cfg.rest_hours,
        wachtlokal_switch_morning=cfg.wachtlokal_switch_morning,
        wachtlokal_switch_evening=cfg.wachtlokal_switch_evening,
        start_hour=cfg.start_hour,
        output=cfg.output,
        names=list(cfg.names),
        colors=cfg.colors,
        template=cfg.template,
        dry_run=cfg.dry_run,
    )
