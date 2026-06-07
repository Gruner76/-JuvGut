from __future__ import annotations

"""Config file loader for Ablösungsplan-Generator.

Supports JSON config files for easier configuration.
"""

import json
from pathlib import Path
from typing import Any, Dict

from abloesung.config import AblösungConfig, ColorScheme, PostConfig


def load_config_file(config_path: str) -> Dict[str, Any]:
    """Load configuration from a JSON file."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def config_file_to_abloesung_config(file_config: Dict[str, Any]) -> AblösungConfig:
    """Convert JSON config dict to AblösungConfig dataclass."""

    colors_config = file_config.get("colors", {})
    colors = ColorScheme(
        work=colors_config.get("work", "FF0070C0"),
        reserve=colors_config.get("reserve", "FF00B050"),
        wachtlokal=colors_config.get("wachtlokal", "FF006400"),
        zuko1=colors_config.get("zuko1", "FF808080"),
        zuko2=colors_config.get("zuko2", "FFFF8C00"),
    )

    posts_config = file_config.get("posts", [])
    posts = [PostConfig(name=p["name"], persons=p["persons"]) for p in posts_config]

    return AblösungConfig(
        wachtkdt=file_config.get("wachtkdt", 1),
        stv=file_config.get("stv", 1),
        ada=file_config.get("ada", 12),
        posts=posts if posts else [],
        shift_hours=file_config.get("shift_hours", 12),
        rest_hours=file_config.get("rest_hours", 12),
        wachtlokal_switch_morning=file_config.get("wachtlokal_switch_morning", 7),
        wachtlokal_switch_evening=file_config.get("wachtlokal_switch_evening", 20),
        start_hour=file_config.get("start_hour", 0),
        output=file_config.get("output", "abloesung.xlsx"),
        names=file_config.get("names", []),
        colors=colors,
        template=file_config.get("template", "Form_06.071dfi.xlsx"),
        dry_run=file_config.get("dry_run", False),
    )


def create_example_config(output_path: str = "config.example.json") -> None:
    """Create an example config file."""
    example = {
        "wachtkdt": 1,
        "stv": 1,
        "ada": 12,
        "posts": [
            {"name": "HZKO", "persons": 2},
            {"name": "Neben", "persons": 2},
            {"name": "Reserve", "persons": 2},
            {"name": "Pause", "persons": 6},
        ],
        "shift_hours": 12,
        "rest_hours": 12,
        "wachtlokal_switch_morning": 7,
        "wachtlokal_switch_evening": 20,
        "start_hour": 0,
        "output": "abloesung.xlsx",
        "names": [],
        "colors": {
            "work": "FF0070C0",
            "reserve": "FF00B050",
            "wachtlokal": "FF006400",
            "zuko1": "FF808080",
            "zuko2": "FFFF8C00",
        },
        "template": "Form_06.071dfi.xlsx",
        "dry_run": False,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(example, f, indent=2, ensure_ascii=False)
