import os
import pytest
from pathlib import Path

from openpyxl import load_workbook

from abloesung.config import AblösungConfig, ColorScheme, PostConfig
from abloesung.renderer import render_schedule
from abloesung.scheduler import ScheduleEntry, ScheduleResult
from abloesung.template import FIRST_TIME_COLUMN, PERSON_ROW_START


TEMPLATE_PATH = str(Path(__file__).parent.parent / "Form_06.071dfi.xlsx")


@pytest.fixture
def simple_schedule():
    """2 persons, 1 post, 12h shift (no commanders)."""
    entries = [
        ScheduleEntry(0, "Post1", 0, 24, "work"),
        ScheduleEntry(0, "Pause", 24, 0, "ruhe"),
        ScheduleEntry(1, "Post1", 24, 0, "work"),
        ScheduleEntry(1, "Pause", 0, 24, "ruhe"),
    ]
    persons = {0: "AdA 1", 1: "AdA 2"}
    return ScheduleResult(entries, persons)


@pytest.fixture
def simple_config(tmp_path):
    return AblösungConfig(
        wachtkdt=0,
        stv=0,
        ada=2,
        posts=[PostConfig("Post1", 1), PostConfig("Pause", 1)],
        shift_hours=12,
        rest_hours=12,
        output=str(tmp_path / "output.xlsx"),
    )


class TestRenderCreatesFile:
    def test_creates_output_file(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        result = render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)
        assert os.path.exists(result)

    def test_returns_output_path(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        result = render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)
        assert result == output

    def test_does_not_modify_template(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        original_size = os.path.getsize(TEMPLATE_PATH)
        render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)
        assert os.path.getsize(TEMPLATE_PATH) == original_size


class TestColorsApplied:
    def test_work_color_applied(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)

        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None

        # Person 0 works slots 0-23 → columns 3-26
        cell = ws.cell(row=PERSON_ROW_START, column=FIRST_TIME_COLUMN)
        assert cell.fill.start_color.rgb == simple_config.colors.work

    def test_work_color_full_range(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)

        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None

        for col in range(FIRST_TIME_COLUMN, FIRST_TIME_COLUMN + 24):
            cell = ws.cell(row=PERSON_ROW_START, column=col)
            assert cell.fill.start_color.rgb == simple_config.colors.work

    def test_ruhe_has_work_color(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)

        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None

        # Person 0 rests slots 24-47 → columns 27-50
        cell = ws.cell(row=PERSON_ROW_START, column=FIRST_TIME_COLUMN + 24)
        assert cell.fill.start_color.rgb == simple_config.colors.work

    def test_wrap_around_midnight(self, tmp_path):
        entries = [
            ScheduleEntry(0, "Post1", 36, 12, "work"),
            ScheduleEntry(0, "Pause", 12, 36, "ruhe"),
        ]
        persons = {0: "AdA 1"}
        schedule = ScheduleResult(entries, persons)
        config = AblösungConfig(
            wachtkdt=0, stv=0, ada=1,
            posts=[PostConfig("Post1", 1)],
            shift_hours=12, rest_hours=12,
        )
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, schedule, config)

        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None

        # Slots 36-47 → columns 39-50
        for col in range(FIRST_TIME_COLUMN + 36, FIRST_TIME_COLUMN + 48):
            cell = ws.cell(row=PERSON_ROW_START, column=col)
            assert cell.fill.start_color.rgb == config.colors.work

        # Slots 0-11 → columns 3-14
        for col in range(FIRST_TIME_COLUMN, FIRST_TIME_COLUMN + 12):
            cell = ws.cell(row=PERSON_ROW_START, column=col)
            assert cell.fill.start_color.rgb == config.colors.work


class TestWachtkdtRow:
    def test_wachtkdt_has_wachtlokal_color(self, tmp_path):
        entries = [
            ScheduleEntry(0, "Wachtlokal", 0, 24, "wachtlokal"),
            ScheduleEntry(0, "Ruhe", 24, 0, "ruhe"),
            ScheduleEntry(1, "Wachtlokal", 24, 0, "wachtlokal"),
            ScheduleEntry(1, "Ruhe", 0, 24, "ruhe"),
        ]
        persons = {0: "Wachtkdt 1", 1: "StV 1"}
        schedule = ScheduleResult(entries, persons)
        config = AblösungConfig(
            wachtkdt=1, stv=1, ada=0,
            posts=[],
            shift_hours=12, rest_hours=12,
        )
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, schedule, config)

        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None

        # Wachtkdt (person_id=0) works slots 0-23 → columns 3-26
        cell = ws.cell(row=PERSON_ROW_START, column=FIRST_TIME_COLUMN)
        assert cell.fill.start_color.rgb == config.colors.wachtlokal

    def test_reserve_color(self, tmp_path):
        entries = [
            ScheduleEntry(0, "Reserve", 0, 24, "reserve"),
            ScheduleEntry(0, "Pause", 24, 0, "ruhe"),
        ]
        persons = {0: "AdA 1"}
        schedule = ScheduleResult(entries, persons)
        config = AblösungConfig(
            wachtkdt=0, stv=0, ada=1,
            posts=[PostConfig("Reserve", 1)],
            shift_hours=12, rest_hours=12,
        )
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, schedule, config)

        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None

        cell = ws.cell(row=PERSON_ROW_START, column=FIRST_TIME_COLUMN)
        assert cell.fill.start_color.rgb == config.colors.reserve

    def test_zuko2_color(self, tmp_path):
        entries = [
            ScheduleEntry(0, "Zuko 2", 0, 24, "zuko2"),
            ScheduleEntry(0, "Pause", 24, 0, "ruhe"),
        ]
        persons = {0: "AdA 1"}
        schedule = ScheduleResult(entries, persons)
        config = AblösungConfig(
            wachtkdt=0, stv=0, ada=1,
            posts=[PostConfig("Post1", 0), PostConfig("Pause", 1)],
            shift_hours=12, rest_hours=12,
        )
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, schedule, config)

        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None

        cell = ws.cell(row=PERSON_ROW_START, column=FIRST_TIME_COLUMN)
        assert cell.fill.start_color.rgb == config.colors.zuko2


class TestNamesWritten:
    def test_names_written_when_provided(self, simple_schedule, tmp_path):
        config = AblösungConfig(
            wachtkdt=0, stv=0, ada=2,
            posts=[PostConfig("Post1", 1), PostConfig("Pause", 1)],
            shift_hours=12, rest_hours=12,
            names=["Mueller Hans", "Schmidt Peter"],
        )
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, config)

        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None

        assert ws.cell(row=PERSON_ROW_START, column=1).value == "Mueller Hans"
        assert ws.cell(row=PERSON_ROW_START + 1, column=1).value == "Schmidt Peter"

    def test_empty_names_leaves_blank(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)

        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None

        assert ws.cell(row=PERSON_ROW_START, column=1).value is None

    def test_partial_names_only_writes_some(self, simple_schedule, tmp_path):
        config = AblösungConfig(
            wachtkdt=0, stv=0, ada=2,
            posts=[PostConfig("Post1", 1), PostConfig("Pause", 1)],
            shift_hours=12, rest_hours=12,
            names=["Mueller Hans"],
        )
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, config)

        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None

        assert ws.cell(row=PERSON_ROW_START, column=1).value == "Mueller Hans"
        assert ws.cell(row=PERSON_ROW_START + 1, column=1).value is None

    def test_empty_string_name_not_written(self, simple_schedule, tmp_path):
        config = AblösungConfig(
            wachtkdt=0, stv=0, ada=2,
            posts=[PostConfig("Post1", 1), PostConfig("Pause", 1)],
            shift_hours=12, rest_hours=12,
            names=["", "Schmidt Peter"],
        )
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, config)

        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None

        assert ws.cell(row=PERSON_ROW_START, column=1).value is None
        assert ws.cell(row=PERSON_ROW_START + 1, column=1).value == "Schmidt Peter"


class TestInvalidTemplate:
    def test_nonexistent_template_raises(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        with pytest.raises(FileNotFoundError):
            render_schedule("nonexistent.xlsx", output, simple_schedule, simple_config)


class TestLegend:
    def test_legend_work_color_in_cell(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)
        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None
        assert ws.cell(row=9, column=8).fill.start_color.rgb == simple_config.colors.work

    def test_legend_reserve_color(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)
        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None
        assert ws.cell(row=9, column=19).fill.start_color.rgb == simple_config.colors.reserve

    def test_legend_wachtlokal_color(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)
        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None
        assert ws.cell(row=9, column=27).fill.start_color.rgb == simple_config.colors.wachtlokal

    def test_legend_zuko1_color(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)
        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None
        assert ws.cell(row=10, column=8).fill.start_color.rgb == simple_config.colors.zuko1

    def test_legend_zuko2_color(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)
        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None
        assert ws.cell(row=10, column=19).fill.start_color.rgb == simple_config.colors.zuko2

    def test_legend_labels(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)
        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None
        assert ws.cell(row=9, column=10).value == "Ruhe"
        assert ws.cell(row=9, column=21).value == "Reserve"
        assert ws.cell(row=9, column=29).value == "Wachtlokal"
        assert ws.cell(row=10, column=10).value == "Zuko 1"
        assert ws.cell(row=10, column=21).value == "Zuko 2"


class TestTimeAxis:
    def test_no_time_labels_written(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)
        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None
        assert ws.cell(row=12, column=FIRST_TIME_COLUMN).value is None
        assert ws.cell(row=12, column=FIRST_TIME_COLUMN + 2).value is None
        assert ws.cell(row=12, column=FIRST_TIME_COLUMN + 46).value is None

    def test_odd_columns_are_empty(self, simple_schedule, simple_config, tmp_path):
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, simple_config)
        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None
        assert ws.cell(row=12, column=FIRST_TIME_COLUMN + 1).value is None
        assert ws.cell(row=12, column=FIRST_TIME_COLUMN + 3).value is None

    def test_custom_start_hour_no_labels(self, simple_schedule, tmp_path):
        config = AblösungConfig(
            wachtkdt=0, stv=0, ada=2,
            posts=[PostConfig("Post1", 1), PostConfig("Pause", 1)],
            shift_hours=12, rest_hours=12,
            start_hour=22,
            output=str(tmp_path / "output.xlsx"),
        )
        output = str(tmp_path / "output.xlsx")
        render_schedule(TEMPLATE_PATH, output, simple_schedule, config)
        wb = load_workbook(output)
        ws = wb.active
        assert ws is not None
        assert ws.cell(row=12, column=FIRST_TIME_COLUMN).value is None
        assert ws.cell(row=12, column=FIRST_TIME_COLUMN + 2).value is None
        assert ws.cell(row=12, column=FIRST_TIME_COLUMN + 4).value is None
