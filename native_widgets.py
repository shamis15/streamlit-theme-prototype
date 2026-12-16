"""A gallery of native Streamlit widgets and elements, rendered with the applied theme."""

from __future__ import annotations

import datetime as dt

import sample_data

import streamlit as st

KEY = "gallery_"


def _inputs() -> None:
    st.subheader("Inputs")
    left, middle, right = st.columns(3)
    with left:
        st.text_input("Text input", "Streamlit", key=f"{KEY}text")
        st.text_area(
            "Text area", "A few words\nacross lines", height=90, key=f"{KEY}area"
        )
        st.number_input("Number input", 0, 100, 42, key=f"{KEY}number")
        st.date_input("Date input", dt.date(2026, 12, 10), key=f"{KEY}date")
        st.time_input("Time input", dt.time(9, 30), key=f"{KEY}time")
    with middle:
        st.selectbox(
            "Selectbox", ["North", "South", "East", "West"], key=f"{KEY}select"
        )
        st.multiselect(
            "Multiselect",
            ["North", "South", "East", "West"],
            ["North", "East"],
            key=f"{KEY}multi",
        )
        st.slider("Slider", 0, 100, 40, key=f"{KEY}slider")
        st.slider("Range slider", 0, 100, (20, 70), key=f"{KEY}range")
        st.select_slider(
            "Select slider", ["XS", "S", "M", "L", "XL"], "M", key=f"{KEY}select_slider"
        )
    with right:
        st.checkbox("Checkbox", True, key=f"{KEY}checkbox")
        st.toggle("Toggle", True, key=f"{KEY}toggle")
        st.radio("Radio", ["USD", "EUR", "GBP"], horizontal=True, key=f"{KEY}radio")
        st.pills(
            "Pills", ["Daily", "Weekly", "Monthly"], default="Weekly", key=f"{KEY}pills"
        )
        st.segmented_control(
            "Segmented control",
            ["Day", "Week", "Month"],
            default="Week",
            key=f"{KEY}segmented",
        )
        st.color_picker("Color picker", "#d83a4c", key=f"{KEY}color")
        st.feedback("stars", key=f"{KEY}feedback")


def _buttons() -> None:
    st.subheader("Buttons")
    columns = st.columns(5)
    columns[0].button("Primary", type="primary", key=f"{KEY}primary", width="stretch")
    columns[1].button("Secondary", key=f"{KEY}secondary", width="stretch")
    columns[2].button(
        "Tertiary", type="tertiary", key=f"{KEY}tertiary", width="stretch"
    )
    columns[3].button("Disabled", disabled=True, key=f"{KEY}disabled", width="stretch")
    columns[4].button(
        "With icon", icon=":material/download:", key=f"{KEY}icon", width="stretch"
    )
    columns = st.columns(5)
    columns[0].link_button("Link button", "https://streamlit.io", width="stretch")
    columns[1].download_button(
        "Download", "a,b\n1,2\n", "data.csv", key=f"{KEY}download", width="stretch"
    )
    with columns[2].popover("Popover", width="stretch"):
        st.write("Content inside a popover.")
        st.checkbox("An option", key=f"{KEY}popover_option")
    columns[3].menu_button(
        "Menu button",
        ["Export", "Open report", "Copy link"],
        key=f"{KEY}menu",
        width="stretch",
    )
    if columns[4].button("Show toast", key=f"{KEY}toast", width="stretch"):
        st.toast("Saved your changes", icon=":material/check_circle:")


def _status() -> None:
    st.subheader("Status and feedback")
    left, right = st.columns(2)
    with left:
        st.info("Info: a neutral message with a little context.")
        st.success("Success: the pipeline finished.")
        st.warning("Warning: the quota is almost used.")
        st.error("Error: the job could not start.")
    with right:
        st.progress(0.65, text="Uploading 65%")
        st.badge("Badge", color="blue")
        st.markdown(
            ":red-badge[Red] :orange-badge[Orange] :yellow-badge[Yellow] "
            ":green-badge[Green] :blue-badge[Blue] :violet-badge[Violet] :gray-badge[Gray]"
        )
        st.markdown(
            ":red[red] :orange[orange] :yellow[yellow] :green[green] :blue[blue] "
            ":violet[violet] :gray[gray] :primary[primary]"
        )
        st.caption("A caption sits under other elements.")


def _text() -> None:
    st.subheader("Text")
    left, right = st.columns(2)
    with left:
        st.title("Title", anchor=False)
        st.header("Header", anchor=False)
        st.subheader("Subheader", anchor=False)
        st.markdown(
            "Body text with **bold**, *italic*, `inline code` and a [link](https://streamlit.io)."
        )
        st.markdown("> A block quote that spans a sentence.")
        st.latex(r"\int_0^1 x^2\,dx = \tfrac{1}{3}")
    with right:
        st.code("def greet(name):\n    return f'Hello, {name}'", language="python")
        st.json({"theme": "cherry", "charts": ["bar", "line"], "ok": True}, expanded=1)
        st.divider()
        st.metric(
            "Revenue",
            "$48.2k",
            "+4.2%",
            chart_data=[3, 5, 4, 7, 8, 9, 12],
            chart_type="line",
        )


def _data() -> None:
    st.subheader("Data")
    customers = sample_data.customers_table(8)
    st.dataframe(
        customers,
        hide_index=True,
        width="stretch",
        column_config={
            "mrr": st.column_config.NumberColumn("MRR", format="$%d"),
            "health": st.column_config.ProgressColumn(
                "Health", min_value=0, max_value=1
            ),
            "active": st.column_config.CheckboxColumn("Active"),
        },
    )
    left, right = st.columns(2)
    with left:
        st.caption("st.data_editor")
        st.data_editor(
            customers.head(4), hide_index=True, key=f"{KEY}editor", width="stretch"
        )
    with right:
        st.caption("st.table")
        st.table(customers.head(4).drop(columns=["active"]))


def _layout() -> None:
    st.subheader("Layout")
    first, second, third = st.tabs(["Tab one", "Tab two", "Tab three"])
    first.write("Content of the first tab.")
    second.write("Content of the second tab.")
    third.write("Content of the third tab.")
    with st.expander("An expander"):
        st.write("Hidden until opened.")
    with st.container(border=True):
        st.write("A bordered container.")
        st.file_uploader("File uploader", key=f"{KEY}upload")


def render_widget_gallery() -> None:
    """Render every group of native widgets and elements."""
    st.caption(
        "Real Streamlit widgets and elements, drawn with the theme applied to the app."
    )
    _inputs()
    _buttons()
    _status()
    _text()
    _data()
    _layout()
