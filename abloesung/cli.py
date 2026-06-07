from __future__ import annotations

import re
import sys
from typing import Any, Optional

import click

from abloesung.config import AblösungConfig, ColorScheme, PostConfig
from abloesung.presets import get_preset, list_presets
from abloesung.renderer import render_schedule
from abloesung.scheduler import generate_schedule
from abloesung.summary import print_summary

_HEX6_RE = re.compile(r"^[0-9A-Fa-f]{6}$")
_POSTS_RE = re.compile(r"^[A-Za-zÄÖÜäöü0-9_\- ]+:\d+$")


def _validate_hex_color(
    ctx: click.Context, param: click.Parameter, value: Optional[str]
) -> Optional[str]:
    if value is None:
        return None
    if not _HEX6_RE.match(value):
        raise click.BadParameter(
            f"'{value}' ist keine gültige Hex-Farbe (6 Zeichen, 0-9A-F)."
        )
    return value.upper()


def _validate_posts(
    ctx: click.Context, param: click.Parameter, value: str
) -> list[PostConfig]:
    posts: list[PostConfig] = []
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        if not _POSTS_RE.match(part):
            raise click.BadParameter(
                f"'{part}' ist kein gültiges Post-Format. Erwartet: 'Name:Anzahl'."
            )
        name, count_str = part.rsplit(":", 1)
        count = int(count_str)
        if count <= 0:
            raise click.BadParameter(
                f"Post '{name}' muss mindestens 1 Person haben, hat {count}."
            )
        posts.append(PostConfig(name=name.strip(), persons=count))
    if not posts:
        raise click.BadParameter("Mindestens ein Post muss angegeben werden.")
    return posts


def _validate_positive_int(
    ctx: click.Context, param: click.Parameter, value: int
) -> int:
    if value < 0:
        raise click.BadParameter(f"Wert muss >= 0 sein, ist {value}.")
    return value


def _validate_strictly_positive_int(
    ctx: click.Context, param: click.Parameter, value: int
) -> int:
    if value <= 0:
        raise click.BadParameter(f"Wert muss > 0 sein, ist {value}.")
    return value


def _validate_start_hour(
    ctx: click.Context, param: click.Parameter, value: int
) -> int:
    if not 0 <= value <= 23:
        raise click.BadParameter(f"Startzeit muss zwischen 0-23 sein, ist {value}.")
    return value


def _apply_color_override(cli_color, preset_color, default_color):
    """Return CLI color if set, otherwise preset color if different from default."""
    if cli_color is not None:
        return cli_color
    if preset_color != default_color:
        return preset_color
    return None


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.option(
    "--wachtkdt",
    type=click.INT,
    default=1,
    show_default=True,
    callback=_validate_positive_int,
    is_eager=False,
    help="Anzahl Wachtkommandanten.",
)
@click.option(
    "--stv",
    type=click.INT,
    default=1,
    show_default=True,
    callback=_validate_positive_int,
    help="Anzahl Stellvertreter des Wachtkommandanten.",
)
@click.option(
    "--ada",
    type=click.INT,
    default=12,
    show_default=True,
    callback=_validate_strictly_positive_int,
    help="Anzahl Angehörige der Armee (Soldaten).",
)
@click.option(
    "--posts",
    type=click.STRING,
    default="HZKO:2,Neben:2,Reserve:2,Pause:6",
    show_default=True,
    callback=_validate_posts,
    help="Posten als 'Name:Anzahl,Name:Anzahl,...'.",
)
@click.option(
    "--shift-hours",
    type=click.INT,
    default=12,
    show_default=True,
    callback=_validate_strictly_positive_int,
    help="Arbeitszeit pro Schicht in Stunden.",
)
@click.option(
    "--rest-hours",
    type=click.INT,
    default=12,
    show_default=True,
    callback=_validate_strictly_positive_int,
    help="Ruhezeit pro Zyklus in Stunden.",
)
@click.option(
    "--wachtlokal-switch-morning",
    type=click.INT,
    default=7,
    show_default=True,
    callback=_validate_start_hour,
    help="Stunde für Wechsel Morgens (0-23).",
)
@click.option(
    "--wachtlokal-switch-evening",
    type=click.INT,
    default=20,
    show_default=True,
    callback=_validate_start_hour,
    help="Stunde für Wechsel Abends (0-23).",
)
@click.option(
    "--start-hour",
    type=click.INT,
    default=0,
    show_default=True,
    callback=_validate_start_hour,
    help="Startzeit des Plans (0-23 Uhr).",
)
@click.option(
    "--output",
    type=click.STRING,
    default="abloesung.xlsx",
    show_default=True,
    help="Name der Ausgabedatei.",
)
@click.option(
    "--names",
    type=click.STRING,
    default=None,
    help="Komma-separierte Namensliste für die Personen.",
)
@click.option(
    "--color-work",
    type=click.STRING,
    default=None,
    callback=_validate_hex_color,
    expose_value=True,
    help="Hex-Farbe für Arbeits-/Ruhezeit (6 Zeichen, z.B. 0070C0).",
)
@click.option(
    "--color-reserve",
    type=click.STRING,
    default=None,
    callback=_validate_hex_color,
    help="Hex-Farbe für Reserve (6 Zeichen, z.B. 00B050).",
)
@click.option(
    "--color-wachtlokal",
    type=click.STRING,
    default=None,
    callback=_validate_hex_color,
    help="Hex-Farbe für Wachtlokal (6 Zeichen, z.B. D9D9D9).",
)
@click.option(
    "--color-zuko1",
    type=click.STRING,
    default=None,
    callback=_validate_hex_color,
    help="Hex-Farbe für Zuko 1 (6 Zeichen, z.B. 808080).",
)
@click.option(
    "--color-zuko2",
    type=click.STRING,
    default=None,
    callback=_validate_hex_color,
    help="Hex-Farbe für Zuko 2 (6 Zeichen, z.B. FF8C00).",
)
@click.option(
    "--preset",
    type=click.STRING,
    default=None,
    help=f"Vorgegebene Konfiguration ({', '.join(list_presets())}).",
)
@click.option(
    "--template",
    type=click.STRING,
    default="Form_06.071dfi.xlsx",
    show_default=True,
    help="Pfad zur Template-Excel-Datei.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    show_default=True,
    help="Nur Konsolen-Ausgabe, keine Excel-Datei erzeugen.",
)
@click.option(
    "--config",
    "config_file",
    type=click.Path(exists=True),
    default=None,
    help="Pfad zu einer JSON-Konfigurationsdatei (überschreibt andere Optionen).",
)
@click.option(
    "--generate-config",
    is_flag=True,
    default=False,
    help="Beispiel-Konfigurationsdatei (config.example.json) erzeugen.",
)
@click.pass_context
def main(
    ctx: click.Context,
    preset: Optional[str],
    wachtkdt: int,
    stv: int,
    ada: int,
    posts: list[PostConfig],
    shift_hours: int,
    rest_hours: int,
    wachtlokal_switch_morning: int,
    wachtlokal_switch_evening: int,
    start_hour: int,
    output: str,
    names: Optional[str],
    color_work: Optional[str],
    color_reserve: Optional[str],
    color_wachtlokal: Optional[str],
    color_zuko1: Optional[str],
    color_zuko2: Optional[str],
    template: str,
    dry_run: bool,
    config_file: Optional[str],
    generate_config: bool,
) -> None:
    """Ablösungsplan-Generator für das Schweizer Militär.

    Erstellt einen farbkodierten Ablösungsplan basierend auf
    Wachtkommandanten, Posten und Personenzahl.
    """

    if generate_config:
        from abloesung.config_loader import create_example_config

        create_example_config("config.example.json")
        click.echo("Beispiel-Konfigurationsdatei erstellt: config.example.json")
        return

    def _param(name: str, cli_val: Any, preset_val: Any) -> Any:
        """Return CLI value if explicitly set, otherwise preset value."""
        if ctx.get_parameter_source(name) == click.core.ParameterSource.DEFAULT:
            return preset_val
        return cli_val

    if preset:
        try:
            preset_config = get_preset(preset)
        except ValueError as e:
            click.echo(f"Fehler: {e}", err=True)
            sys.exit(1)
        wachtkdt = int(_param("wachtkdt", wachtkdt, preset_config.wachtkdt))
        stv = int(_param("stv", stv, preset_config.stv))
        ada = int(_param("ada", ada, preset_config.ada))
        posts = list(_param("posts", posts, preset_config.posts))
        shift_hours = int(_param("shift_hours", shift_hours, preset_config.shift_hours))
        rest_hours = int(_param("rest_hours", rest_hours, preset_config.rest_hours))
        start_hour = int(_param("start_hour", start_hour, preset_config.start_hour))
        wachtlokal_switch_morning = int(_param("wachtlokal_switch_morning", wachtlokal_switch_morning, preset_config.wachtlokal_switch_morning))
        wachtlokal_switch_evening = int(_param("wachtlokal_switch_evening", wachtlokal_switch_evening, preset_config.wachtlokal_switch_evening))

        defaults = ColorScheme()
        preset_colors = preset_config.colors
        color_work = _apply_color_override(color_work, preset_colors.work, defaults.work)
        color_reserve = _apply_color_override(color_reserve, preset_colors.reserve, defaults.reserve)
        color_wachtlokal = _apply_color_override(color_wachtlokal, preset_colors.wachtlokal, defaults.wachtlokal)
        color_zuko1 = _apply_color_override(color_zuko1, preset_colors.zuko1, defaults.zuko1)
        color_zuko2 = _apply_color_override(color_zuko2, preset_colors.zuko2, defaults.zuko2)

    if config_file:
        from abloesung.config_loader import config_file_to_abloesung_config, load_config_file

        try:
            file_config = load_config_file(config_file)
        except FileNotFoundError as e:
            click.echo(f"Fehler: {e}", err=True)
            sys.exit(1)
        file_config_obj = config_file_to_abloesung_config(file_config)

        wachtkdt = int(_param("wachtkdt", wachtkdt, file_config_obj.wachtkdt))
        stv = int(_param("stv", stv, file_config_obj.stv))
        ada = int(_param("ada", ada, file_config_obj.ada))
        posts = list(_param("posts", posts, file_config_obj.posts))
        shift_hours = int(_param("shift_hours", shift_hours, file_config_obj.shift_hours))
        rest_hours = int(_param("rest_hours", rest_hours, file_config_obj.rest_hours))
        start_hour = int(_param("start_hour", start_hour, file_config_obj.start_hour))
        wachtlokal_switch_morning = int(_param("wachtlokal_switch_morning", wachtlokal_switch_morning, file_config_obj.wachtlokal_switch_morning))
        wachtlokal_switch_evening = int(_param("wachtlokal_switch_evening", wachtlokal_switch_evening, file_config_obj.wachtlokal_switch_evening))
        output = str(_param("output", output, file_config_obj.output))
        template = str(_param("template", template, file_config_obj.template))
        dry_run = bool(_param("dry_run", dry_run, file_config_obj.dry_run))

        if names is None and file_config_obj.names:
            names = ",".join(file_config_obj.names)

        defaults = ColorScheme()
        file_colors = file_config_obj.colors
        color_work = _apply_color_override(color_work, file_colors.work, defaults.work)
        color_reserve = _apply_color_override(color_reserve, file_colors.reserve, defaults.reserve)
        color_wachtlokal = _apply_color_override(color_wachtlokal, file_colors.wachtlokal, defaults.wachtlokal)
        color_zuko1 = _apply_color_override(color_zuko1, file_colors.zuko1, defaults.zuko1)
        color_zuko2 = _apply_color_override(color_zuko2, file_colors.zuko2, defaults.zuko2)

    name_list: list[str] = []
    if names:
        name_list = [n.strip() for n in names.split(",") if n.strip()]

    defaults = ColorScheme()
    colors = ColorScheme(
        work=color_work or defaults.work,
        reserve=color_reserve or defaults.reserve,
        wachtlokal=color_wachtlokal or defaults.wachtlokal,
        zuko1=color_zuko1 or defaults.zuko1,
        zuko2=color_zuko2 or defaults.zuko2,
    )

    config = AblösungConfig(
        wachtkdt=wachtkdt,
        stv=stv,
        ada=ada,
        posts=posts,
        shift_hours=shift_hours,
        rest_hours=rest_hours,
        wachtlokal_switch_morning=wachtlokal_switch_morning,
        wachtlokal_switch_evening=wachtlokal_switch_evening,
        start_hour=start_hour,
        output=output,
        names=name_list,
        colors=colors,
        template=template,
        dry_run=dry_run,
    )

    click.echo(f"Ablösungsplan-Generator v0.1.0")
    if preset:
        click.echo(f"Preset:           {preset}")
    click.echo(f"{'=' * 40}")
    click.echo(f"Wachtkdt:        {config.wachtkdt}")
    click.echo(f"StV:             {config.stv}")
    click.echo(f"AdA:             {config.ada}")
    click.echo(f"Gesamtpersonen:  {config.total_persons}")
    click.echo(f"Zyklus:          {config.cycle_hours}h ({config.shift_hours}h Arbeit / {config.rest_hours}h Ruhe)")
    click.echo(f"Startzeit:       {config.start_hour:02d}:00")
    click.echo(f"Template:        {config.template}")
    click.echo(f"Ausgabe:         {config.output}")
    click.echo(f"Dry-Run:         {'Ja' if config.dry_run else 'Nein'}")
    click.echo()
    click.echo("Posten:")
    for post in config.posts:
        click.echo(f"  {post.name}: {post.persons} Personen")
    click.echo()
    click.echo(f"Farben:")
    click.echo(f"  Arbeit/Ruhe:   #{config.colors.work}")
    click.echo(f"  Reserve:       #{config.colors.reserve}")
    click.echo(f"  Wachtlokal:    #{config.colors.wachtlokal}")
    click.echo(f"  Zuko 1:        #{config.colors.zuko1}")
    click.echo(f"  Zuko 2:        #{config.colors.zuko2}")
    if name_list:
        click.echo()
        click.echo(f"Namensliste ({len(name_list)} Namen): {', '.join(name_list)}")

    click.echo()
    if config.total_persons > 14:
        click.echo(f"Fehler: Maximum 14 Personen (aktuell: {config.total_persons})", err=True)
        sys.exit(1)
    if config.total_persons == 0:
        click.echo("Fehler: Mindestens eine Person erforderlich.", err=True)
        sys.exit(1)

    click.echo("Generiere Ablösungsplan...")
    try:
        schedule = generate_schedule(config)
    except ValueError as e:
        click.echo(f"Fehler: {e}", err=True)
        sys.exit(1)

    click.echo(f"  {len(schedule.entries)} Zeitblöcke für {len(schedule.persons)} Personen generiert.")

    click.echo()
    print_summary(schedule, config)

    if dry_run:
        click.echo()
        click.echo("[DRY-RUN] Keine Excel-Datei erzeugt.")
        return

    click.echo()
    click.echo(f"Erstelle Excel-Datei: {config.output}")
    try:
        result_path = render_schedule(config.template, config.output, schedule, config)
        click.echo(f"Ablösungsplan gespeichert: {result_path}")
    except FileNotFoundError as e:
        click.echo(f"Fehler: Template nicht gefunden - {e}", err=True)
        sys.exit(1)
    except ValueError as e:
        click.echo(f"Fehler: {e}", err=True)
        sys.exit(1)


def cli() -> None:
    try:
        main()
    except KeyboardInterrupt:
        click.echo("\nAbgebrochen.", err=True)
        sys.exit(130)
    except click.Abort:
        click.echo("\nAbgebrochen.", err=True)
        sys.exit(130)
