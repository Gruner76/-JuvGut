"""Validierungslogik für die Web-GUI."""
from __future__ import annotations


def get_max_wachtkdt(stv: int, sdt: int) -> int:
    """Maximaler Wachtkdt basierend auf StV und Sdt."""
    return min(4, 14 - stv - sdt)


def get_max_stv(wachtkdt: int, sdt: int) -> int:
    """Maximaler StV basierend auf Wachtkdt und Sdt."""
    return min(4, 14 - wachtkdt - sdt)


def get_max_sdt(wachtkdt: int, stv: int) -> int:
    """Maximale Sdt basierend auf Wachtkdt und StV."""
    return min(12, 14 - wachtkdt - stv)


def get_sdt_options(wachtkdt: int, stv: int) -> list[int]:
    """Verfügbare gerade Sdt-Zahlen."""
    max_sdt = get_max_sdt(wachtkdt, stv)
    return [i for i in range(2, max_sdt + 1) if i % 2 == 0]


def validate_commander_pair(wachtkdt: int, stv: int) -> str | None:
    """Prüft ob Wachtkdt + StV gerade ist."""
    if (wachtkdt + stv) % 2 != 0:
        return f"Wachtkdt ({wachtkdt}) + StV ({stv}) = {wachtkdt + stv} muss gerade sein."
    return None


def validate_posts_sum(posts_sum: int, sdt: int) -> str | None:
    """Prüft ob Posten-Summe = Sdt."""
    if posts_sum != sdt:
        return f"Posten-Summe ({posts_sum}) ≠ Sdt ({sdt})"
    return None


def validate_switch_times(morning: int, evening: int) -> str | None:
    """Prüft ob Switch-Times gültig sind."""
    if morning >= evening:
        return f"Morgen ({morning}) muss vor Abend ({evening}) liegen."
    return None


def validate_all(
    wachtkdt: int,
    stv: int,
    sdt: int,
    posts_sum: int,
    switch_morning: int,
    switch_evening: int,
) -> list[str]:
    """Alle Validierungen ausführen. Gibt Liste von Fehlern zurück."""
    errors = []
    
    cmd_err = validate_commander_pair(wachtkdt, stv)
    if cmd_err:
        errors.append(cmd_err)
    
    posts_err = validate_posts_sum(posts_sum, sdt)
    if posts_err:
        errors.append(posts_err)
    
    switch_err = validate_switch_times(switch_morning, switch_evening)
    if switch_err:
        errors.append(switch_err)
    
    total = wachtkdt + stv + sdt
    if total > 14:
        errors.append(f"Gesamtpersonen ({total}) > 14 (Maximum)")
    
    if total == 0:
        errors.append("Mindestens eine Person erforderlich.")
    
    return errors
