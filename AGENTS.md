# AGENTS.md

## Projektübersicht

**Ablösungsplan-Generator** ist ein Python-CLI-Tool, das farbkodierte Ablösepläne für das Schweizer Militär erzeugt. Es nimmt die Standardvorlage `Form_06.071dfi.xlsx` als Template, berechnet die Schichtrotation für alle Anwesenden und schreibt die Farbkodierung direkt in die Excel-Datei.

Für eine kurze Einführung siehe `README.md`.

---

## Architektur

Das Projekt folgt einer modularen Architektur mit sauberer Trennung zwischen Konfiguration, Berechnung und Darstellung:

```
Ablösungsliste/
├── abloesung/              # Python-Paket
│   ├── __init__.py
│   ├── cli.py              # Click-basierte Kommandozeile
│   ├── config.py           # Datenklassen (AblösungConfig, PostConfig, ColorScheme)
│   ├── config_loader.py    # JSON-Konfiguration laden und umwandeln
│   ├── presets.py          # Vorgefertigte Konfigurationen
│   ├── scheduler.py        # Rotationslogik (Kern des Systems)
│   ├── renderer.py         # Excel-Rendering mit openpyxl + ZIP-Merging
│   ├── summary.py          # Konsolenausgabe des Plans
│   └── template.py         # Template-Validierung und Konstanten
├── tests/                  # pytest-Testsuite
├── docs/
│   └── template_structure.json
├── Form_06.071dfi.xlsx     # Original-Vorlage (nicht verändern!)
├── config.example.json     # Beispiel-Konfiguration
├── pyproject.toml
└── README.md
```

### Datenfluss

```
CLI (cli.py)
  → Konfiguration laden (config.py + presets.py + config_loader.py)
  → Validierung (scheduler.py: _validate_config)
  → Schichtplan berechnen (scheduler.py: generate_schedule)
  → Konsolenausgabe (summary.py: print_summary)
  → Excel-Rendering (renderer.py: render_schedule)
    → Template laden (template.py)
    → Farben zuweisen (openpyxl PatternFill)
    → Temporäre Datei speichern
    → ZIP-Merging mit Original-Template (Zeichnungen, Druckereinstellungen erhalten)
```

### Kernkomponenten

| Modul | Verantwortlichkeit |
|---|---|
| `cli.py` | Kommandozeilen-Schnittstelle, Argumentvalidierung, Parameter-Merging (Defaults → Preset → Config → CLI) |
| `config.py` | Unveränderliche Datenklassen für die gesamte Konfiguration |
| `config_loader.py` | JSON-Datei lesen und in `AblösungConfig` umwandeln |
| `presets.py` | Drei vorgefertigte Konfigurationen (NORMALBESTAND, EINFACH, WOCHE) |
| `scheduler.py` | Rotationslogik: Kommandanten-Paare, AdA-Paare, Abdeckungsprüfung |
| `renderer.py` | Excel-Farben schreiben, Legende aktualisieren, Template-ZIP mergen |
| `summary.py` | Übersicht auf Konsole: Posten-Besetzung, Arbeitsstunden |
| `template.py` | Template-Konstanten (Zeilen, Spalten), Validierung, Laden |

---

## Rotationsmodell

### Zeitmodell

48 Halbzeitfenster (je 30 Minuten) ergeben 24 Stunden.
Spalte C (Index 3) entspricht `start_hour:00`. Zeile 14 beginnt mit der ersten Person.

### AdA-Rotation (Angehörige der Armee)

Die Soldaten rotieren in **Paaren** (je 2 Personen) durch einen **12-Stunden-Zyklus**:

```
6h Ruhe → 2h Zuko 1 → 2h Reserve → 2h Zuko 2
```

Dieser Zyklus wiederholt sich alle 12 Stunden (Slots 0-23 und 24-47). Sechs Paare rotieren mit je **2 Stunden Versatz** (4 Halbzeitfenster).

Jedes Paar durchläuft den gleichen Rhythmus, startet aber zu unterschiedlichen Zeiten. Die beiden Personen eines Paares haben identische Schichten.

### Wachtlokal-Rotation (Wachtkdt / StV)

Die Kommandanten rotieren **komplementär** im Wachtlokal. Wenn einer im Dienst ist, ruht der andere:

- **Morgenschicht-Wechsel:** `wachtlokal_switch_morning` (Standard: 07:00)
- **Abendschicht-Wechsel:** `wachtlokal_switch_evening` (Standard: 20:00)

Person 1: Ruhe bis Morgendienst, Wachtlokal bis Abend, Ruhe danach.
Person 2: Wachtlokal bis Morgendienst, Ruhe tagsüber, Wachtlokal abends.

**Wichtig:** Die Anzahl Wachtkommandanten + StV muss gerade sein (Paarmodell).

### Abdeckungsprüfung

`_validate_coverage` in `scheduler.py` prüft für jedes der 48 Halbzeitfenster, ob genügend Personen im Wachtlokal sind. Die Mindestbesetzung beträgt `(wachtkdt + stv) / 2`.

---

## Konfiguration

### Parameterpriorität (niedrig → hoch)

1. **Defaults** in `config.py` (AblösungConfig-Datenklasse)
2. **Preset** via `--preset`
3. **JSON-Config** via `--config`
4. **CLI-Argumente** (haben immer Vorrang)

### Verfügbare Konfigurationswege

**Kommandozeile:**
```bash
abloesung --wachtkdt 1 --stv 1 --ada 12 --posts "Zuko 1:2,Zuko 2:2,Reserve:2,Pause:6"
```

**JSON-Datei:**
```json
{
  "wachtkdt": 1,
  "stv": 1,
  "ada": 12,
  "posts": [
    {"name": "Zuko 1", "persons": 2},
    {"name": "Zuko 2", "persons": 2},
    {"name": "Reserve", "persons": 2},
    {"name": "Pause", "persons": 6}
  ],
  "shift_hours": 12,
  "rest_hours": 12,
  "start_hour": 0,
  "wachtlokal_switch_morning": 7,
  "wachtlokal_switch_evening": 20,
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

**Preset mit Überschreibung:**
```bash
abloesung --preset NORMALBESTAND --ada 8 --posts "HZKO:2,Reserve:2,Pause:4"
```

### Farbschema

Farben werden als 8-stellige ARGB-Hexwerte angegeben (z.B. `FF0070C0` = undurchsichtiges Blau). Die ersten zwei Zeichen definieren den Alpha-Kanal.

| Feld | Standardfarbe | Beschreibung |
|---|---|---|
| `work` | `FF0070C0` (Blau) | Arbeits- und Ruhezeit |
| `reserve` | `FF00B050` (Grün) | Reserve-Einsatz |
| `wachtlokal` | `FF006400` (Dunkelgrün) | Wachtlokal-Dienst |
| `zuko1` | `FF808080` (Grau) | Zutrittskontrolle 1 |
| `zuko2` | `FFFF8C00` (Orange) | Zutrittskontrolle 2 |

### Posten-Format

Posten werden als komma-separierte Liste im Format `Name:Anzahl` angegeben:

```bash
--posts "HZKO:2,Neben:2,Reserve:2,Pause:6"
```

**Regel:** Die Summe aller Posten muss exakt der AdA-Zahl entsprechen. Jeder Soldat muss einem Posten zugeordnet sein.

---

## Template

Die Excel-Vorlage `Form_06.071dfi.xlsx` hat folgende Struktur:

| Eigenschaft | Wert |
|---|---|
| Blattname | `Tabelle1` |
| Zeitfenster | 48 Spalten (C-AX), 30-Minuten-Auflösung |
| Personen-Zeilen | Zeilen 14-27 (max. 14 Personen) |
| Mindestgrösse | 50 Spalten, 27 Zeilen |

**Wichtig:** Das Original-Template wird nie direkt verändert. Der Renderer arbeitet mit einer temporären Kopie und merget anschliessend die resultierende ZIP-Datei mit dem Original, um Zeichnungen und Druckereinstellungen zu erhalten.

---

## CLI-Referenz

### Grundaufruf

```bash
abloesung [OPTIONEN]
```

### Alle Parameter

| Parameter | Typ | Standard | Beschreibung |
|---|---|---|---|
| `--wachtkdt` | int | 1 | Anzahl Wachtkommandanten |
| `--stv` | int | 1 | Anzahl Stellvertreter |
| `--ada` | int | 12 | Anzahl Soldaten |
| `--posts` | str | `HZKO:2,Neben:2,Reserve:2,Pause:6` | Posten als `Name:Anzahl,...` |
| `--shift-hours` | int | 12 | Arbeitszeit pro Schicht |
| `--rest-hours` | int | 12 | Ruhezeit pro Zyklus |
| `--wachtlokal-switch-morning` | int | 7 | Wechsel-Stunde Morgens (0-23) |
| `--wachtlokal-switch-evening` | int | 20 | Wechsel-Stunde Abends (0-23) |
| `--start-hour` | int | 0 | Startzeit des Plans (0-23) |
| `--output` | str | `abloesung.xlsx` | Ausgabedatei |
| `--template` | str | `Form_06.071dfi.xlsx` | Template-Pfad |
| `--names` | str | None | Namensliste (komma-separiert) |
| `--preset` | str | None | Vorgefertigte Konfiguration |
| `--config` | str | None | Pfad zur JSON-Config |
| `--color-work` | str | `FF0070C0` | Farbe Arbeits-/Ruhezeit (ARGB) |
| `--color-reserve` | str | `FF00B050` | Farbe Reserve (ARGB) |
| `--color-wachtlokal` | str | `FF006400` | Farbe Wachtlokal (ARGB) |
| `--color-zuko2` | str | `FFFF8C00` | Farbe Zuko 2 (ARGB) |
| `--dry-run` | flag | false | Nur Konsole, keine Excel |
| `--generate-config` | flag | false | Beispiel-Config erzeugen |
| `-h`, `--help` | flag | | Hilfe anzeigen |

### Presets

| Preset | Beschreibung |
|---|---|
| `NORMALBESTAND` | 14 Personen, 12h/12h-Zyklus, Standard-Posten |
| `EINFACH` | Identisch mit NORMALBESTAND |
| `WOCHE` | Identisch mit NORMALBESTAND |

---

## Validierungsregeln

Das Programm prüft bei der Planerstellung:

| Regel | Fehlermeldung |
|---|---|
| Max. 14 Personen | `Total persons exceeds template limit of 14 rows` |
| Min. 1 Person | `At least one person is required` |
| AdA muss gerade sein | `AdA count must be even` |
| Posten-Summe = AdA | `Posts-Summe (X) ≠ AdA (Y)` |
| Wachtkdt + StV gerade | `Wachtlokal persons must be even` |
| Switch-Morning ≠ Switch-Evening | `must differ` |
| Switch-Morning < Switch-Evening | `must be <` |
| Template vorhanden | `Template not found` |
| Gültiger Preset | `Unknown preset` |

---

## Entwicklung

### Voraussetzungen

- Python >= 3.10
- openpyxl >= 3.1.0
- click >= 8.1.0

### Installation

```bash
# Produktiv
pip install -e .

# Entwickler (inkl. pytest)
pip install -e ".[dev]"
```

### Tests ausführen

```bash
pytest                         # Alle Tests
pytest tests/test_scheduler.py -v   # Scheduler im Detail
pytest tests/test_config.py -v      # Konfiguration
pytest tests/test_renderer.py -v    # Renderer
```

### Teststruktur

| Testmodul | Testet |
|---|---|
| `test_config.py` | Datenklassen, Total-Berechnung, Cycle-Berechnung |
| `test_presets.py` | Preset-Loading, Kopie-Verhalten |
| `test_scheduler.py` | Rotation, Abdeckung, Validierung, Edge-Cases |
| `test_renderer.py` | Excel-Rendering, ZIP-Merging, Farbzuweisung |
| `test_summary.py` | Konsolenausgabe |
| `test_template.py` | Template-Validierung, Spalten/Zeilen-Mapping |

### Code-Style

- Type Hints mit `from __future__ import annotations`
- Frozen Dataclasses für unveränderliche Konfiguration
- Docstrings in Englisch (technische Dokumentation)
- Kommandozeilen-Meldungen auf Deutsch
- Keine externen Abhängigkeiten ausser openpyxl und click

---

## Historische Anforderungen

_Ursprüngliche Projektanforderungen vom Start des Projekts:_

Ich will ein Programm schreiben das folgendes macht:

Ich habe das 'Form_06.071dfi.xlsx' als Grundlage. Es ist der Standard-Ablöseplan des Schweizer Militärs.

Das Programm generiert mir einen funktionierenden Ablöseplan aus dem 'Form_06.071dfi.xlsx', der in etwa so aussieht wie die von Hand erstellte Version 'Form_06.071dfi_6.6.xlsx'. Die Namen links sollen im generierten Fall standardmässig leer gelassen werden. Es soll den Ablöseplan mittels Farbe darstellen - so wie es aktuell ist. Die Farben kann man dann selber auswählen. Es soll bestimmte logiken eingebaut haben und für viele möglichkeiten eingesetzt werden können.

Man muss folgendes anpassen können:
- Anzahl Wachtkommandanten (Wachtkdt + Wacht Kdt StV) - Standard: 1 Wachtkdt, 1 StV
- Anzahl eingesetzte AdA (Angehörige der Armee, resp. Soldaten), die dem Wachtkdt (resp. StV) unterstellt sind.
- Anzahl Posten (im Beispiel unten 1, resp 2 Standorte + reserve / Patrouille)

Zum Beispiel: Es soll als einfachstes Beispiel: 2 Personen, 24h, einen posten. 12h ruhe / 12 arbeit. - oder 13h ruhe während dem Tag, 11h Arbeit pro Nacht und vice versa, da arbeit in der Nacht anstrengender ist.

Im Wachtbefehl steht akutell folgendes: 'Normalbestand (bewaffnete Wache) während der Woche'

| Funktion | Bestand | Standort |
| --- | --- | --- |
| Wachtkdt | 1 | Wachtlokal |
| Wachtkdt StV | 1 | Wachtlokal |
| Zutrittskontrolle Hauptstandort | 2 | Eingang |
| Zutrittskontrolle Nebenstandort | 2 | Eingang |
| Patrouille / Eingreifreserve | 2 | Eingang |
| Pause / Ausbildung gemäss Wachtkdt | 6 | Eingang |

Falls immer möglich soll die Pause mindestens 6h betragen und die Reserve soll zwischen zwei Einsätzen sein.

Was für weitere Infos sind noch notwendig?
