from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ColorScheme:
    # ARGB hex strings with alpha prefix (e.g. "FF0070C0" = fully opaque blue).
    work: str = "FF8FABC4"
    reserve: str = "FF90C695"
    wachtlokal: str = "FF98FB98"
    zuko1: str = "FF808080"
    zuko2: str = "FFFF8C00"


@dataclass(frozen=True)
class PostConfig:
    name: str
    persons: int
    color: str = "FF8FABC4"


@dataclass
class AblösungConfig:
    wachtkdt: int = 1
    stv: int = 1
    ada: int = 12
    posts: list[PostConfig] = field(
        default_factory=lambda: [
            PostConfig("HZKO", 2),
            PostConfig("Neben", 2),
            PostConfig("Reserve", 2),
            PostConfig("Pause", 6),
        ]
    )
    shift_hours: int = 12
    rest_hours: int = 12
    wachtlokal_switch_morning: int = 7
    wachtlokal_switch_evening: int = 20
    start_hour: int = 0
    output: str = "abloesung.xlsx"
    names: list[str] = field(default_factory=list)
    colors: ColorScheme = field(default_factory=ColorScheme)
    template: str = "Form_06.071dfi.xlsx"
    dry_run: bool = False

    @property
    def total_persons(self) -> int:
        return self.wachtkdt + self.stv + self.ada

    @property
    def cycle_hours(self) -> int:
        return self.shift_hours + self.rest_hours
