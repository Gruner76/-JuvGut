"""Template Reader & Validator for Swiss military guard duty schedule.

Loads, copies, and validates the Excel template (Form_06.071dfi.xlsx).
The template has 48 time columns (C-AX) at 30-minute resolution and
14 person rows (14-27).
"""

from __future__ import annotations

import shutil
from pathlib import Path

from openpyxl import Workbook, load_workbook

SHEET_NAME = "Tabelle1"
FIRST_TIME_COLUMN = 3  # Column C (1-based)
PERSON_ROW_START = 14
PERSON_ROWS = 14
TIME_COLUMNS = 48  # C→AX = 24h at 30-min resolution
MIN_COLUMNS = 50  # AX = col index 50
MIN_ROWS = 27


def load_template(template_path: str) -> Workbook:
    """Load an Excel template workbook."""
    path = Path(template_path)
    if not path.exists():
        raise FileNotFoundError(f"Template not found: {template_path}")
    return load_workbook(str(path))


def copy_template(src: str, dst: str) -> str:
    """Copy a template file without modifying the original."""
    src_path = Path(src)
    if not src_path.exists():
        raise FileNotFoundError(f"Source template not found: {src}")
    shutil.copy2(str(src_path), dst)
    return dst


def validate_template(workbook: Workbook) -> bool:
    """Validate workbook matches expected template structure.

    Checks: ``Tabelle1`` sheet, max_column >= 50, max_row >= 27,
    column C (index 3) within used range.
    """
    if SHEET_NAME not in workbook.sheetnames:
        return False

    ws = workbook[SHEET_NAME]

    if ws.max_column < MIN_COLUMNS:
        return False
    if ws.max_row < MIN_ROWS:
        return False
    if ws.max_column < FIRST_TIME_COLUMN:
        return False

    return True


def get_time_column(hour: int, start_hour: int = 0) -> int:
    """Map hour to 1-based column index.

    Column C (3) = start_hour. 30-min resolution: hour 6→3, hour 7→5.
    Formula: ``(hour - start_hour) * 2 + 3``.
    """
    return (hour - start_hour) * 2 + FIRST_TIME_COLUMN


def get_person_row(person_index: int) -> int:
    """Map 0-based person index to 1-based row (starts at 14)."""
    return person_index + PERSON_ROW_START
