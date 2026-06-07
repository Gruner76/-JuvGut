"""Excel Renderer for Ablösungsplan-Generator.

Applies color-coded schedules to the Excel template using openpyxl.
Loads a template, applies fill colors per state, writes person names,
and saves the result.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import zipfile
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from abloesung.config import AblösungConfig
from abloesung.scheduler import ScheduleResult
from abloesung.template import (
    PERSON_ROW_START,
    FIRST_TIME_COLUMN,
    TIME_COLUMNS,
    load_template,
    validate_template,
)


def _update_legend(ws: Worksheet, config: AblösungConfig) -> None:
    colors = config.colors

    pause_post = next((p for p in config.posts if p.name == "Pause"), None)
    pause_color = pause_post.color if pause_post else colors.work

    legend_items = [
        (9, 8, 10, pause_color, "Ruhe / Pause"),
        (9, 19, 21, colors.wachtlokal, "Wachtlokal"),
    ]

    work_posts = [p for p in config.posts if p.name != "Pause"]
    positions = [(9, 27, 29), (10, 8, 10), (10, 19, 21)]

    for i, post in enumerate(work_posts[:3]):
        row, color_col, label_col = positions[i]
        legend_items.append((row, color_col, label_col, post.color, post.name))

    for row, color_col, label_col, color_hex, label in legend_items:
        cell = ws.cell(row=row, column=color_col)
        cell.fill = PatternFill(start_color=color_hex, end_color=color_hex, fill_type="solid")
        ws.cell(row=row, column=label_col, value=label)


def _state_to_fill(state: str, config: AblösungConfig) -> PatternFill | None:
    colors = config.colors
    color_map = {
        "work": colors.work,
        "ruhe": colors.work,
        "wachtlokal": colors.wachtlokal,
    }

    post_color_map: dict[str, str] = {}
    for post in config.posts:
        post_color_map[post.name] = post.color

    argb = color_map.get(state)
    if argb is None:
        return None
    return PatternFill(start_color=argb, end_color=argb, fill_type="solid")


def _merge_template_preserve(template_path: str, temp_path: str, output_path: str) -> None:
    """Merge openpyxl-modified temp file with original template.

    openpyxl strips drawings, printerSettings, and other non-cell elements.
    This function restores them from the original template.
    sheet1.xml, sheet1.xml.rels, and styles.xml come from temp (internally consistent).
    Everything else comes from the template.
    """
    template_zip = zipfile.ZipFile(template_path, "r")
    temp_zip = zipfile.ZipFile(temp_path, "r")

    temp_from_openpyxl = {"xl/worksheets/sheet1.xml", "xl/worksheets/_rels/sheet1.xml.rels", "xl/styles.xml"}

    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in template_zip.namelist():
            if item in temp_from_openpyxl:
                zout.writestr(item, temp_zip.read(item))
            else:
                zout.writestr(item, template_zip.read(item))

        for item in temp_zip.namelist():
            if item not in template_zip.namelist() and item not in temp_from_openpyxl:
                zout.writestr(item, temp_zip.read(item))

    template_zip.close()
    temp_zip.close()


def render_schedule(
    template_path: str,
    output_path: str,
    schedule: ScheduleResult,
    config: AblösungConfig,
) -> str:
    """Render a schedule onto the Excel template and save.

    Steps: load template → apply colors → write names → save temp →
    merge with original template to preserve drawings/printer settings.
    Never modifies the original template file.
    """
    wb = load_template(template_path)
    if not validate_template(wb):
        raise ValueError(f"Template '{template_path}' failed validation")

    ws = wb.active
    assert ws is not None, "Workbook has no active sheet"

    _update_legend(ws, config)

    post_color_map: dict[str, str] = {}
    for post in config.posts:
        post_color_map[post.name] = post.color

    for entry in schedule.entries:
        argb = post_color_map.get(entry.post_name)
        if argb is None:
            if entry.state == "wachtlokal":
                argb = config.colors.wachtlokal
            else:
                continue

        fill = PatternFill(start_color=argb, end_color=argb, fill_type="solid")

        person_row = entry.person_id + PERSON_ROW_START
        start_col = entry.start_half_hour + FIRST_TIME_COLUMN
        end_col = entry.end_half_hour + FIRST_TIME_COLUMN

        if end_col > start_col:
            for col in range(start_col, end_col):
                ws.cell(row=person_row, column=col).fill = fill
        else:
            for col in range(start_col, FIRST_TIME_COLUMN + TIME_COLUMNS):
                ws.cell(row=person_row, column=col).fill = fill
            for col in range(FIRST_TIME_COLUMN, end_col):
                ws.cell(row=person_row, column=col).fill = fill

    for person_id, name in schedule.persons.items():
        row = person_id + PERSON_ROW_START
        if person_id < len(config.names) and config.names[person_id]:
            ws.cell(row=row, column=1, value=config.names[person_id])

    temp_fd, temp_path = tempfile.mkstemp(suffix=".xlsx")
    os.close(temp_fd)

    try:
        wb.save(temp_path)
        _merge_template_preserve(template_path, temp_path, output_path)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    return output_path
