# Ablösungsplan-Generator

Farbkodierter Ablösungsplan für das Schweizer Militär, basierend auf der Standardvorlage `Form_06.071dfi.xlsx`.

Das Programm übernimmt die Kalkulation der Schichtrotation und erzeugt eine Excel-Datei, die visuell mit der handschriftlich erstellten Version übereinstimmt.

---

## Voraussetzungen

- Python 3.10 oder höher
- `pip` (wird für die Installation benötigt)

## Installation

```bash
# Repository klonen
git clone <URL>
cd Ablösungsliste

# Abhängigkeiten installieren
pip install -e .

# Für Entwickler (inkl. pytest)
pip install -e ".[dev]"
```

Nach der Installation steht der Befehl `abloesung` direkt zur Verfügung. Ohne Installation kann das Programm auch direkt via Python ausgeführt werden:

```bash
# Mit installiertem Paket
abloesung --preset NORMALBESTAND

# Ohne Installation (direkt aus dem Repository)
python abloesung.py --preset NORMALBESTAND
```

---

## Schnellstart

```bash
# Minimaler Aufruf (Standardwerte: 14 Personen, 12h-Zyklus)
abloesung

# Vorgabe verwenden
abloesung --preset NORMALBESTAND

# Trockenlauf ohne Excel-Ausgabe
abloesung --dry-run
```

Die Standardkonfiguration erzeugt einen Plan mit 14 Personen (1 Wachtkdt, 1 StV, 12 AdA) und vier Posten: Zuko 1, Zuko 2, Reserve, Pause.

---

## Presets

Vorgefertigte Konfigurationen, die per `--preset` geladen werden:

| Preset | Wachtkdt | StV | AdA | Zyklus | Beschreibung |
|---|---|---|---|---|---|
| `NORMALBESTAND` | 1 | 1 | 12 | 12h/12h | Normalbestand bewaffnete Wache |
| `EINFACH` | 1 | 1 | 12 | 12h/12h | Identisch mit NORMALBESTAND |
| `WOCHE` | 1 | 1 | 12 | 12h/12h | Identisch mit NORMALBESTAND |

```bash
abloesung --preset NORMALBESTAND
```

Einzelne Parameter aus dem Preset können überschrieben werden:

```bash
abloesung --preset NORMALBESTAND --ada 8 --posts "HZKO:2,Reserve:2,Pause:4"
```

---

## Kommandozeilen-Parameter

### Grundparameter

| Parameter | Typ | Standard | Beschreibung |
|---|---|---|---|
| `--wachtkdt` | int | 1 | Anzahl Wachtkommandanten |
| `--stv` | int | 1 | Anzahl Stellvertreter des Wachtkommandanten |
| `--ada` | int | 12 | Anzahl Angehörige der Armee (Soldaten) |
| `--posts` | str | `HZKO:2,Neben:2,Reserve:2,Pause:6` | Posten als `Name:Anzahl,Name:Anzahl,...` |
| `--start-hour` | int | 0 | Startzeit des Plans (0-23 Uhr) |

### Schichtparameter

| Parameter | Typ | Standard | Beschreibung |
|---|---|---|---|
| `--shift-hours` | int | 12 | Arbeitszeit pro Schicht in Stunden |
| `--rest-hours` | int | 12 | Ruhezeit pro Zyklus in Stunden |
| `--wachtlokal-switch-morning` | int | 7 | Stunde für Wechsel Morgens (0-23) |
| `--wachtlokal-switch-evening` | int | 20 | Stunde für Wechsel Abends (0-23) |

### Ausgabe

| Parameter | Typ | Standard | Beschreibung |
|---|---|---|---|
| `--output` | str | `abloesung.xlsx` | Name der Ausgabedatei |
| `--template` | str | `Form_06.071dfi.xlsx` | Pfad zur Template-Excel-Datei |
| `--dry-run` | flag | false | Nur Konsolen-Ausgabe, keine Excel-Datei |

### Namen und Farben

| Parameter | Typ | Standard | Beschreibung |
|---|---|---|---|
| `--names` | str | None | Komma-separierte Namensliste |
| `--color-work` | str | `FF0070C0` | Hex-Farbe für Arbeits-/Ruhezeit (ARGB) |
| `--color-reserve` | str | `FF00B050` | Hex-Farbe für Reserve (ARGB) |
| `--color-wachtlokal` | str | `FF006400` | Hex-Farbe für Wachtlokal (ARGB) |
| `--color-zuko2` | str | `FFFF8C00` | Hex-Farbe für Zuko 2 (ARGB) |

Farben werden als 8-stellige ARGB-Hexwerte angegeben (z.B. `FF0070C0` = undurchsichtiges Blau). Die ersten zwei Zeichen definieren den Alpha-Kanal.

### Konfiguration

| Parameter | Typ | Standard | Beschreibung |
|---|---|---|---|
| `--preset` | str | None | Vorgegebene Konfiguration |
| `--config` | str | None | Pfad zu einer JSON-Konfigurationsdatei |
| `--generate-config` | flag | false | Beispiel-Konfigurationsdatei erzeugen |

---

## Beispiele

### 1. Standardplan (14 Personen)

```bash
abloesung --preset NORMALBESTAND
```

Erzeugt `abloesung.xlsx` mit 1 Wachtkdt, 1 StV und 12 AdA.

### 2. Minimaler Plan (2 Personen, 1 Posten)

```bash
abloesung --wachtkdt 0 --stv 0 --ada 2 --posts "Posten:2" --shift-hours 12 --rest-hours 12
```

Zwei Personen wechseln sich im 12h-Rhythmus ab.

### 3. Kleiner Verband mit 8 AdA

```bash
abloesung --ada 8 --posts "HZKO:2,Neben:2,Pause:4" --start-hour 6
```

Startet um 06:00 Uhr, drei Posten mit acht Soldaten.

### 4. Eigene Farben und Namen

```bash
abloesung \
  --names "Müller,Schmidt,Fischer,Weber,Wagner,Becker,Hoffmann,Schulz,Koch,Richter,Klein,Wolf" \
  --color-work "FFFF0000" \
  --color-reserve "FF00FF00" \
  --color-wachtlokal "FF808080" \
  --color-zuko2 "FFFFFF00"
```

### 5. JSON-Konfigurationsdatei verwenden

```bash
# Beispiel-Config erzeugen
abloesung --generate-config

# Config anpassen und verwenden
abloesung --config config.example.json
```

### 6. Trockenlauf mit Ausgabe auf der Konsole

```bash
abloesung --dry-run --preset NORMALBESTAND
```

Zeigt die Besetzungspläne und Arbeitsstunden ohne Excel-Datei zu erzeugen.

### 7. Abweichender Wechsel-Zeitpunkt

```bash
abloesung --wachtlokal-switch-morning 6 --wachtlokal-switch-evening 18
```

Wechsel im Wachtlokal findet um 06:00 und 18:00 Uhr statt.

---

## Rotationsmodell

### AdA (Angehörige der Armee)

Die Soldaten rotieren in Paaren (je 2 Personen) durch einen 12-Stunden-Zyklus:

```
6h Ruhe -> 2h Zuko 1 -> 2h Reserve -> 2h Zuko 2
```

Dieser Zyklus wiederholt sich alle 12 Stunden. Sechs Paare rotieren mit je 2 Stunden Versatz:

| Zyklus | 00:00-06:00 | 06:00-08:00 | 08:00-10:00 | 10:00-12:00 |
|---|---|---|---|---|
| Pair 1 | Ruhe | Zuko 1 | Reserve | Zuko 2 |
| Pair 2 | Ruhe | Zuko 1 | Reserve | Zuko 2 |
| Pair 3 | Ruhe | Zuko 1 | Reserve | Zuko 2 |
| Pair 4 | Ruhe | Zuko 1 | Reserve | Zuko 2 |
| Pair 5 | Ruhe | Zuko 1 | Reserve | Zuko 2 |
| Pair 6 | Ruhe | Zuko 1 | Reserve | Zuko 2 |

Jedes Paar durchläuft den gleichen Rhythmus, startet aber zu unterschiedlichen Zeiten. Das zweite Intervall (12:00-00:00) identisch.

### Wachtlokal (Wachtkdt / StV)

Die Kommandanten rotieren komplementär im Wachtlokal. Wenn einer im Dienst ist, ruht der andere:

- **Morgenschicht:** `--wachtlokal-switch-morning` (Standard 07:00)
- **Abendschicht:** `--wachtlokal-switch-evening` (Standard 20:00)

Die Ruhezeiten teilen sich wie folgt auf:
- Person 1: Ruhe bis Morgendienst, Wachtlokal bis Abend, Ruhe danach
- Person 2: Wachtlokal bis Morgendienst, Ruhe tagsüber, Wachtlokal abends

---

## Konfigurationsdatei

Das Programm kann vollständig ueber eine JSON-Datei konfiguriert werden:

```json
{
  "wachtkdt": 1,
  "stv": 1,
  "ada": 12,
  "posts": [
    {"name": "HZKO", "persons": 2},
    {"name": "Neben", "persons": 2},
    {"name": "Reserve", "persons": 2},
    {"name": "Pause", "persons": 6}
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
    "zuko2": "FFFF8C00"
  },
  "template": "Form_06.071dfi.xlsx",
  "dry_run": false
}
```

Parameter, die per `--config` uebergeben werden, koennen per Kommandozeilen-Argument ueberschrieben werden.

---

## Posten-Format

Posten werden als komma-separierte Liste im Format `Name:Anzahl` angegeben:

```bash
--posts "HZKO:2,Neben:2,Reserve:2,Pause:6"
```

**Regel:** Die Summe aller Posten muss exakt der AdA-Zahl entsprechen. Jeder Soldat muss einem Posten zugeordnet sein.

Beispiele:
- 12 AdA: `HZKO:2,Neben:2,Reserve:2,Pause:6`
- 8 AdA: `HZKO:2,Neben:2,Pause:4`
- 6 AdA: `HZKO:2,Reserve:2,Pause:2`

---

## Fehlermeldungen

| Meldung | Ursache | Lösung |
|---|---|---|
| `Total persons exceeds template limit of 14 rows` | Mehr als 14 Personen | AdA, Wachtkdt oder StV reduzieren |
| `AdA count must be even` | Ungerade AdA-Zahl | AdA auf gerade Zahl anpassen |
| `Posts-Summe ≠ AdA` | Posten-Summe stimmt nicht mit AdA überein | Posten anpassen |
| `Wachtlokal persons must be even` | Wachtkdt + StV ist ungerade | Auf gerade Zahl setzen |
| `wachtlokal_switch_morning and wachtlokal_switch_evening must differ` | Gleiche Wechselzeit fuer Morgen und Abend | Verschiedene Stunden wählen |
| `wachtlokal_switch_morning must be < wachtlokal_switch_evening` | Morgen-Wechsel nach Abend-Wechsel | Stundenreihenfolge anpassen |
| `Template not found` | Template-Datei fehlt | Pfad prüfen, `Form_06.071dfi.xlsx` im Arbeitsverzeichnis |
| `Unknown preset` | Ungültiger Preset-Name | Verfügbare Presets: NORMALBESTAND, EINFACH, WOCHE |

---

## Entwicklung

```bash
# Tests ausfuehren
pytest

# Testdateien im Detail ausfuehren
pytest tests/test_scheduler.py -v
```

### Projektstruktur

```
Ablösungsliste/
├── abloesung/
│   ├── __init__.py
│   ├── cli.py              # Kommandozeilen-Schnittstelle
│   ├── config.py            # Datenklassen für Konfiguration
│   ├── config_loader.py     # JSON-Konfiguration laden
│   ├── presets.py           # Vorgefertigte Konfigurationen
│   ├── renderer.py          # Excel-Rendering mit openpyxl
│   ├── scheduler.py         # Rotationslogik
│   ├── summary.py           # Konsolenausgabe
│   └── template.py          # Template-Validierung
├── tests/
├── Form_06.071dfi.xlsx      # Original-Vorlage
├── config.example.json      # Beispiel-Konfiguration
└── pyproject.toml
```

---

## Technische Details

- **Template:** 48 Zeitspalten (30-Minuten-Aufloesung, Spalten C-AX), 14 Personen-Zeilen (Zeilen 14-27)
- **Rendering:** openpyxl fuer Farbzuweisungen, ZIP-Merging um Vorlagen-Elemente (Zeichnungen, Druckereinstellungen) zu erhalten
- **Validierung:** Jede halbe Stunde wird geprueft, ob genuegend Personen im Wachtlokal sind
