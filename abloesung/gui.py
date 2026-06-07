from __future__ import annotations

import os
import tempfile

import pandas as pd
import streamlit as st

from abloesung.config import AblösungConfig, ColorScheme, PostConfig
from abloesung.gui_constraints import (
    get_sdt_options,
    get_max_stv,
    validate_all,
)
from abloesung.presets import get_preset, list_presets
from abloesung.renderer import render_schedule
from abloesung.scheduler import ScheduleResult, generate_schedule

st.set_page_config(
    page_title="Ablösungsplan-Generator",
    page_icon="🎖️",
    layout="wide",
)

st.title("Ablösungsplan-Generator")

COLOR_PRESETS: dict[str, str] = {
    "Blau": "#8FABC4",
    "Grün": "#90C695",
    "Orange": "#FF8C00",
    "Rot": "#FF6B6B",
    "Lila": "#9B59B6",
    "Cyan": "#45B7D1",
    "Grau": "#808080",
    "Braun": "#A0522D",
    "Pink": "#E91E8C",
    "Gold": "#F1C40F",
}

Ruhe_PALETTE: dict[str, str] = {
    "Hellblau": "#8FABC4",
    "Hellgrün": "#98FB98",
    "Hellgrau": "#B0B0B0",
    "Beige": "#FDEBD0",
    "Creme": "#FEF9E7",
}

Einsatz_PALETTE: dict[str, str] = {
    "Grau": "#808080",
    "Orange": "#FF8C00",
    "Blau": "#2E86C1",
    "Grün": "#27AE60",
    "Rot": "#E74C3C",
    "Lila": "#8E44AD",
    "Cyan": "#17A2B8",
    "Gold": "#D4AC0D",
}

if "posts" not in st.session_state:
    st.session_state.posts = [
        {"type": "Zuko 1", "name": "", "persons": 2, "color": "#17A2B8"},
        {"type": "Zuko 2", "name": "", "persons": 2, "color": "#FF8C00"},
        {"type": "Reserve", "name": "Reserve", "persons": 2, "color": "#90C695"},
        {"type": "Pause", "name": "Pause", "persons": 6, "color": "#8FABC4"},
    ]
if "selected_preset" not in st.session_state:
    st.session_state.selected_preset = "NORMALBESTAND"
if "wachtkdt" not in st.session_state:
    st.session_state.wachtkdt = 1
if "stv" not in st.session_state:
    st.session_state.stv = 1
if "sdt" not in st.session_state:
    st.session_state.sdt = 12
if "switch_morning" not in st.session_state:
    st.session_state.switch_morning = 7
if "switch_evening" not in st.session_state:
    st.session_state.switch_evening = 20
if "wachtlokal_color" not in st.session_state:
    st.session_state.wachtlokal_color = "#98FB98"
if "names" not in st.session_state:
    st.session_state.names = ["Wachtkdt", "StV"] + [f"Sdt {i+1}" for i in range(12)]
if "use_names" not in st.session_state:
    st.session_state.use_names = False
if "schedule_generated" not in st.session_state:
    st.session_state.schedule_generated = False


def load_preset(preset_name: str) -> None:
    preset = get_preset(preset_name)
    default_post_colors = ["#2E86C1", "#5DADE2", "#A9DFBF", "#C6EFCE"]
    st.session_state.posts = [
        {
            "type": p.name,
            "name": p.name if p.name in ("Reserve", "Pause") else "",
            "persons": p.persons,
            "color": default_post_colors[i % len(default_post_colors)],
        }
        for i, p in enumerate(preset.posts)
    ]
    st.session_state.wachtkdt = preset.wachtkdt
    st.session_state.stv = preset.stv
    st.session_state.sdt = preset.ada
    st.session_state.switch_morning = preset.wachtlokal_switch_morning
    st.session_state.switch_evening = preset.wachtlokal_switch_evening
    st.session_state.schedule_generated = False


def get_post_display_name(post: dict) -> str:
    if post["type"] == "Reserve":
        return "Reserve"
    elif post["type"] == "Pause":
        return "Pause"
    elif post["type"] == "Eigene":
        return post["name"] if post["name"] else "Eigener Posten"
    return post["name"] if post["name"] else post["type"]


def _color_picker_with_presets(
    label: str,
    key: str,
    current_value: str,
    presets: dict[str, str],
) -> str:
    col1, col2 = st.columns([1, 3])
    with col1:
        preset_name = st.selectbox(
            label,
            list(presets.keys()),
            key=f"{key}_preset",
            label_visibility="collapsed",
        )
    with col2:
        use_custom = st.checkbox("Eigen", key=f"{key}_custom", value=False)
        if use_custom:
            color = st.color_picker(
                "Farbe",
                value=current_value,
                key=f"{key}_custom_picker",
                label_visibility="collapsed",
            )
        else:
            color = presets[preset_name]
    return color


with st.sidebar:
    st.header("Konfiguration")

    preset_names = list_presets() + ["Benutzerdefiniert"]
    selected = st.selectbox(
        "Presets",
        preset_names,
        index=preset_names.index(st.session_state.selected_preset)
        if st.session_state.selected_preset in preset_names
        else len(preset_names) - 1,
    )
    if selected != st.session_state.selected_preset:
        st.session_state.selected_preset = selected
        if selected != "Benutzerdefiniert":
            load_preset(selected)
        st.rerun()

    st.divider()

    st.subheader("Kommandanten")
    col1, col2 = st.columns(2)
    with col1:
        wachtkdt = st.number_input(
            "Wachtkdt",
            min_value=1,
            max_value=4,
            value=st.session_state.wachtkdt,
            key="wachtkdt_input",
        )
        st.session_state.wachtkdt = wachtkdt
    with col2:
        max_stv = get_max_stv(wachtkdt, st.session_state.sdt)
        stv = st.number_input(
            "StV",
            min_value=1,
            max_value=max(1, max_stv),
            value=min(st.session_state.stv, max(1, max_stv)),
            key="stv_input",
        )
        st.session_state.stv = stv

    rhythm_options = {"12/12h": (7, 19), "11/13h": (7, 20)}
    rhythm = st.selectbox(
        "Wachtrhythmus",
        list(rhythm_options.keys()),
        key="rhythm_select",
    )
    st.session_state.switch_morning, st.session_state.switch_evening = rhythm_options[rhythm]

    st.subheader("Soldaten (Sdt)")
    sdt_options = get_sdt_options(wachtkdt, stv)
    if sdt_options:
        current_sdt = st.session_state.sdt
        sdt_index = sdt_options.index(current_sdt) if current_sdt in sdt_options else 0
        sdt = st.selectbox(
            "Anzahl Sdt",
            sdt_options,
            index=sdt_index,
            key="sdt_input",
        )
        st.session_state.sdt = sdt
    else:
        st.warning("Keine gültige Sdt-Zahl für diese Konfiguration.")
        sdt = 0

    st.divider()

    st.subheader("Farben")

    st.caption("Wachtlokal (Einsatzzeit Wachtkdt/StV)")
    st.session_state.wachtlokal_color = _color_picker_with_presets(
        "Wachtlokal",
        "wachtlokal_color",
        st.session_state.wachtlokal_color,
        Einsatz_PALETTE,
    )

    st.divider()

    st.subheader("Posten")

    post_types = ["Zuko 1", "Zuko 2", "Reserve", "Pause", "Eigene"]

    posts_to_remove: list[int] = []
    for i, post in enumerate(st.session_state.posts):
        col1, col2, col3, col4 = st.columns([2, 3, 1, 1])
        with col1:
            post_type = st.selectbox(
                f"Typ {i + 1}",
                post_types,
                index=post_types.index(post["type"]) if post["type"] in post_types else 0,
                key=f"post_type_{i}",
                label_visibility="collapsed",
            )
            st.session_state.posts[i]["type"] = post_type

        with col2:
            if post_type == "Eigene":
                custom_name = st.text_input(
                    f"Name {i + 1}",
                    value=post.get("name", ""),
                    key=f"post_name_{i}",
                    label_visibility="collapsed",
                    placeholder="Postenname eingeben...",
                )
                st.session_state.posts[i]["name"] = custom_name
            else:
                st.session_state.posts[i]["name"] = post_type

        with col3:
            new_count = st.number_input(
                f"Anzahl {i + 1}",
                min_value=1,
                max_value=12,
                value=post["persons"],
                key=f"post_count_{i}",
                label_visibility="collapsed",
            )
            st.session_state.posts[i]["persons"] = new_count

        with col4:
            current_color = post.get("color", "#808080")
            color = st.color_picker(
                f"Farbe {i + 1}",
                value=current_color,
                key=f"post_color_{i}",
                label_visibility="collapsed",
            )
            st.session_state.posts[i]["color"] = color

        col5, _ = st.columns([1, 5])
        with col5:
            if st.button("🗑️", key=f"remove_{i}"):
                posts_to_remove.append(i)

    for i in reversed(posts_to_remove):
        st.session_state.posts.pop(i)
    if posts_to_remove:
        st.rerun()

    if st.button("+ Post hinzufügen"):
        st.session_state.posts.append({"type": "Zuko 1", "name": "", "persons": 1, "color": "#17A2B8"})
        st.rerun()

    st.divider()

    st.subheader("Wachtlokal Wechsel")
    col1, col2 = st.columns(2)
    with col1:
        switch_morning = st.number_input(
            "Morgens",
            min_value=0,
            max_value=23,
            value=st.session_state.switch_morning,
            key="switch_morning_input",
        )
        st.session_state.switch_morning = switch_morning
    with col2:
        switch_evening = st.number_input(
            "Abends",
            min_value=0,
            max_value=23,
            value=st.session_state.switch_evening,
            key="switch_evening_input",
        )
        st.session_state.switch_evening = switch_evening

    st.divider()

    st.subheader("Zyklus")
    posts_sum = sum(p["persons"] for p in st.session_state.posts)
    pairs = sdt // 2
    if pairs > 0:
        cycle_length = 24
        work_per_pair = cycle_length / pairs
        rest_per_pair = cycle_length - work_per_pair
        st.info(f"**{pairs} Paare** rotieren im 24h-Zyklus")
        st.caption(f"Je {work_per_pair:.1f}h Arbeit / {rest_per_pair:.1f}h Ruhe")
    else:
        st.warning("Keine Soldaten konfiguriert.")

    st.divider()

    errors = validate_all(wachtkdt, stv, sdt, posts_sum, switch_morning, switch_evening)
    if errors:
        for err in errors:
            st.error(err)
    else:
        st.success("✓ Konfiguration gültig")

    st.divider()

    st.subheader("Soldaten-Namen")
    use_names = st.checkbox(
        "Namen einfügen",
        value=st.session_state.use_names,
        help="Aktivieren um Namen im Plan zu verwenden",
    )
    st.session_state.use_names = use_names

    if use_names:
        total_persons = wachtkdt + stv + sdt
        for i in range(total_persons):
            if i < wachtkdt:
                default = "Wachtkdt"
                label = f"Wachtkdt {i + 1}"
            elif i < wachtkdt + stv:
                default = "StV"
                label = f"StV {i - wachtkdt + 1}"
            else:
                default = f"Sdt {i - wachtkdt - stv + 1}"
                label = f"Sdt {i - wachtkdt - stv + 1}"

            name = st.text_input(
                label,
                value=st.session_state.names[i] if i < len(st.session_state.names) else default,
                key=f"soldier_name_{i}",
                label_visibility="collapsed",
                placeholder=default,
            )
            if i < len(st.session_state.names):
                st.session_state.names[i] = name if name else default
            else:
                st.session_state.names.append(name if name else default)

st.header("Vorschau")

if st.button("🗓️ Plan generieren", type="primary", width="stretch"):
    with st.spinner("Plan wird generiert..."):
        posts = []
        for p in st.session_state.posts:
            display_name = get_post_display_name(p)
            color_hex = p.get("color", "#808080")
            color_argb = "FF" + color_hex.lstrip("#").upper()
            posts.append(PostConfig(name=display_name, persons=p["persons"], color=color_argb))

        total_persons = wachtkdt + stv + sdt
        if st.session_state.use_names:
            names = []
            for i in range(total_persons):
                if i < len(st.session_state.names) and st.session_state.names[i]:
                    names.append(st.session_state.names[i])
                else:
                    if i < wachtkdt:
                        names.append(f"Wachtkdt {i + 1}")
                    elif i < wachtkdt + stv:
                        names.append(f"StV {i - wachtkdt + 1}")
                    else:
                        names.append(f"Sdt {i - wachtkdt - stv + 1}")
        else:
            names = []

        wl_color_argb = "FF" + st.session_state.wachtlokal_color.lstrip("#").upper()

        config = AblösungConfig(
            wachtkdt=wachtkdt,
            stv=stv,
            ada=sdt,
            posts=posts,
            shift_hours=12,
            rest_hours=12,
            start_hour=0,
            wachtlokal_switch_morning=switch_morning,
            wachtlokal_switch_evening=switch_evening,
            output="abloesung.xlsx",
            template="Form_06.071dfi.xlsx",
            colors=ColorScheme(wachtlokal=wl_color_argb),
            names=names,
            dry_run=True,
        )

        schedule = generate_schedule(config)
        st.session_state.schedule = schedule
        st.session_state.config = config
        st.session_state.schedule_generated = True

if st.session_state.schedule_generated and "schedule" in st.session_state:
    schedule: ScheduleResult = st.session_state.schedule
    config: AblösungConfig = st.session_state.config

    person_names: list[str] = []
    for i in range(config.wachtkdt):
        if config.names and i < len(config.names) and config.names[i]:
            person_names.append(config.names[i])
        else:
            person_names.append(f"Wachtkdt {i + 1}")
    for i in range(config.stv):
        idx = config.wachtkdt + i
        if config.names and idx < len(config.names) and config.names[idx]:
            person_names.append(config.names[idx])
        else:
            person_names.append(f"StV {i + 1}")
    for i in range(config.ada):
        idx = config.wachtkdt + config.stv + i
        if config.names and idx < len(config.names) and config.names[idx]:
            person_names.append(config.names[idx])
        else:
            person_names.append(f"Sdt {i + 1}")

    total = len(person_names)

    def _build_grid(schedule: ScheduleResult, total_persons: int) -> list[list[str]]:
        grid: list[list[str]] = [["Ruhe"] * 48 for _ in range(total_persons)]
        for entry in schedule.entries:
            start = entry.start_half_hour
            end = entry.end_half_hour
            pid = entry.person_id
            if pid >= total_persons:
                continue
            label = entry.post_name
            if start < end:
                for s in range(start, end):
                    grid[pid][s] = label
            else:
                for s in range(start, 48):
                    grid[pid][s] = label
                for s in range(0, end):
                    grid[pid][s] = label
        return grid

    grid = _build_grid(schedule, total)

    time_labels: list[str] = []
    for slot in range(48):
        h = slot // 2
        m = (slot % 2) * 30
        time_labels.append(f"{h:02d}:{m:02d}")

    st.subheader("Zeitplan")

    rows: list[dict[str, str]] = []
    for idx, name in enumerate(person_names):
        row: dict[str, str] = {"Person": name}
        for slot in range(48):
            row[time_labels[slot]] = grid[idx][slot]
        rows.append(row)

    df = pd.DataFrame(rows)

    _POST_COLORS: dict[str, str] = {"Ruhe": "#C6EFCE", "Pause": "#C6EFCE"}
    for p in st.session_state.posts:
        display_name = get_post_display_name(p)
        _POST_COLORS[display_name] = p.get("color", "#808080")

    _WACHTLOKAL_COLOR = st.session_state.wachtlokal_color

    def _color_cell(val: str) -> str:
        if val == "Wachtlokal":
            bg = _WACHTLOKAL_COLOR
        elif val == "Ruhe" or val == "Pause":
            bg = _POST_COLORS.get("Ruhe", "#C6EFCE")
        else:
            bg = _POST_COLORS.get(val)
        if bg is None:
            return ""
        brightness = sum(int(bg.lstrip("#")[i:i+2], 16) for i in (0, 2, 4)) / 3
        fg = "white" if brightness < 140 else "black"
        return f"background-color: {bg}; color: {fg}"

    styled = df.style.map(_color_cell, subset=time_labels)
    st.dataframe(styled, width="stretch", height=min(400, 36 + total * 30))

    st.subheader("Legende")
    legend_items = [{"Posten": "Ruhe / Pause", "Farbe": _POST_COLORS.get("Ruhe", "#C6EFCE")}]
    legend_items.append({"Posten": "Wachtlokal", "Farbe": _WACHTLOKAL_COLOR})
    for p in st.session_state.posts:
        display_name = get_post_display_name(p)
        if display_name not in ("Ruhe", "Pause"):
            color = p.get("color", "#808080")
            legend_items.append({"Posten": display_name, "Farbe": color})
    legend_df = pd.DataFrame(legend_items)
    st.dataframe(legend_df, width="stretch", hide_index=True)

    st.subheader("Arbeitsstunden")

    _WORK_STATES = {"Zuko 1", "Zuko 2", "Reserve"}
    hours_rows: list[dict[str, object]] = []
    for idx, name in enumerate(person_names):
        work_slots = sum(1 for s in range(48) if grid[idx][s] in _WORK_STATES)
        rest_slots = sum(1 for s in range(48) if grid[idx][s] in ("Ruhe", "Pause"))
        wl_slots = sum(1 for s in range(48) if grid[idx][s] == "Wachtlokal")
        hours_rows.append({
            "Person": name,
            "Einsatz (h)": work_slots * 0.5,
            "Ruhe (h)": rest_slots * 0.5,
            "Wachtlokal (h)": wl_slots * 0.5,
        })

    hours_df = pd.DataFrame(hours_rows)
    st.dataframe(hours_df, width="stretch")

    st.subheader("Export")

    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".xlsx")
    os.close(tmp_fd)

    try:
        render_schedule(
            template_path=config.template,
            output_path=tmp_path,
            schedule=schedule,
            config=config,
        )
        with open(tmp_path, "rb") as f:
            excel_bytes = f.read()
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

    st.download_button(
        label="📥 Excel herunterladen",
        data=excel_bytes,
        file_name="abloesung.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )
else:
    st.info("Klicke auf 'Plan generieren' um eine Vorschau zu sehen.")
