
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import streamlit_shadcn_ui as ui

from frontend.components.theme import apply_custom_theme
from frontend.components.dataset_view import render_dataset_view
from frontend.components.ask_view import render_ask_view
from frontend.components.dashboard_view import render_dashboard
from frontend.components.history_view import render_history_view
from frontend.components.landing_view import render_landing_page


st.set_page_config(
    page_title="InsightAI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

apply_custom_theme()


pages = ["Dashboard", "Datasets", "Ask InsightAI", "Query History"]

# Landing page is the default entry point.
if "active_page" not in st.session_state:
    st.session_state.active_page = "Landing"


def go_to(label):
    st.session_state.active_page = label


page = st.session_state.active_page


# Show landing page before entering the application.
if page == "Landing":
    render_landing_page()
    st.stop()


# Brand and navigation in a single top bar
with st.container(key="topbar"):
    brand, nav = st.columns([1, 2.4], vertical_alignment="center")

    brand.markdown(
        '<div class="brand">Insight<span>AI</span></div>',
        unsafe_allow_html=True,
    )

    with nav:
        with st.container(
            key="nav",
            horizontal=True,
            horizontal_alignment="right",
            gap="small"
        ):
            for index, label in enumerate(pages):
                ui.button(
                    label,
                    key=f"nav_{index}",
                    variant=(
                        "default"
                        if page == label
                        else "outline"
                    ),
                    on_click=lambda label=label: go_to(label),
                )


# Application page routing
if page == "Dashboard":
    render_dashboard()

elif page == "Datasets":
    render_dataset_view()

elif page == "Ask InsightAI":
    render_ask_view()

elif page == "Query History":
    render_history_view()