import filecmp
import os
import tempfile
from pathlib import Path

import pytest
from openpyxl import Workbook

from abloesung.template import (
    FIRST_TIME_COLUMN,
    PERSON_ROW_START,
    copy_template,
    get_person_row,
    get_time_column,
    load_template,
    validate_template,
)

TEMPLATE_PATH = str(Path(__file__).resolve().parent.parent / "Form_06.071dfi.xlsx")


class TestLoadTemplate:
    def test_loads_workbook(self):
        wb = load_template(TEMPLATE_PATH)
        assert wb is not None
        assert "Tabelle1" in wb.sheetnames

    def test_loads_actual_template(self):
        wb = load_template(TEMPLATE_PATH)
        ws = wb["Tabelle1"]
        assert ws.max_column >= 50
        assert ws.max_row >= 27

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            load_template("nonexistent.xlsx")


class TestCopyTemplate:
    def test_creates_identical_copy(self):
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
            dst = tmp.name
        try:
            result = copy_template(TEMPLATE_PATH, dst)
            assert result == dst
            assert os.path.exists(dst)
            assert filecmp.cmp(TEMPLATE_PATH, dst, shallow=False)
        finally:
            os.unlink(dst)

    def test_preserves_original(self):
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
            dst = tmp.name
        try:
            copy_template(TEMPLATE_PATH, dst)
            assert os.path.exists(TEMPLATE_PATH)
        finally:
            os.unlink(dst)

    def test_source_not_found(self):
        with pytest.raises(FileNotFoundError):
            copy_template("nonexistent.xlsx", "/tmp/out.xlsx")


class TestValidateTemplate:
    def test_accepts_valid_template(self):
        wb = load_template(TEMPLATE_PATH)
        assert validate_template(wb) is True

    def test_rejects_missing_sheet(self):
        wb = Workbook()
        ws = wb.active
        assert ws is not None
        ws.title = "WrongSheet"
        assert validate_template(wb) is False

    def test_rejects_insufficient_columns(self):
        wb = Workbook()
        ws = wb.active
        assert ws is not None
        ws.title = "Tabelle1"
        ws["A1"] = "test"
        assert validate_template(wb) is False

    def test_rejects_insufficient_rows(self):
        wb = Workbook()
        ws = wb.active
        assert ws is not None
        ws.title = "Tabelle1"
        for col_idx in range(1, 55):
            ws.cell(row=1, column=col_idx, value="x")
        assert validate_template(wb) is False


class TestGetTimeColumn:
    def test_start_hour(self):
        assert get_time_column(6, start_hour=6) == FIRST_TIME_COLUMN

    def test_hour_7(self):
        assert get_time_column(7, start_hour=6) == 5

    def test_hour_0(self):
        # (0-6)*2+3 = -9 → wraps around midnight
        assert get_time_column(0, start_hour=6) == -9

    def test_hour_18(self):
        # (18-6)*2+3 = 27
        assert get_time_column(18, start_hour=6) == 27

    def test_custom_start_hour(self):
        assert get_time_column(0, start_hour=0) == FIRST_TIME_COLUMN

    def test_half_hour_resolution(self):
        # Each hour maps to every other column (30-min resolution)
        assert get_time_column(7) - get_time_column(6) == 2


class TestGetPersonRow:
    def test_first_person(self):
        assert get_person_row(0) == PERSON_ROW_START

    def test_second_person(self):
        assert get_person_row(1) == PERSON_ROW_START + 1

    def test_last_person(self):
        assert get_person_row(13) == PERSON_ROW_START + 13
