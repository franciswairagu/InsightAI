import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import streamlit as st

from frontend.components.theme import apply_custom_theme
from frontend.components.dataset_view import render_dataset_view
from frontend.components.ask_view import render_ask_view
from frontend.components.dashboard_view import render_dashboard
from frontend.components.history_view import render_history_view


st.set_page_config(
    page_title="InsightAI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

apply_custom_theme()


pages = [
    ("Dashboard", ":material/dashboard:"),
    ("Datasets", ":material/database:"),
    ("Ask InsightAI", ":material/auto_awesome:"),
    ("Query History", ":material/history:"),
]

if "active_page" not in st.session_state:
    st.session_state.active_page = "Dashboard"


def go_to(label):
    st.session_state.active_page = label


# Brand and navigation in a single top bar
with st.container(key="topbar"):
    cols = st.columns([1.7, 1.15, 1.1, 1.4, 1.35], vertical_alignment="center")
    cols[0].markdown(
        '<div class="brand">Insight<span>AI</span></div>',
        unsafe_allow_html=True,
    )
    for index, (label, icon) in enumerate(pages):
        cols[index + 1].button(
            label,
            key=f"nav_{index}",
            icon=icon,
            type="primary" if st.session_state.active_page == label else "secondary",
            width="stretch",
            on_click=go_to,
            args=(label,),
        )

page = st.session_state.active_page


if page =="Dashboard":
    render_dashboard()

elif page == "Datasets":
    render_dataset_view()

elif page == "Ask InsightAI":
    render_ask_view()

elif page == "Query History":
    render_history_view()