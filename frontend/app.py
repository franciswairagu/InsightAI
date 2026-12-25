import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import streamlit as st

from frontend.api_client import (
    APIError,
    list_datasets
)
from frontend.components.theme import apply_custom_theme
from frontend.components.dataset_view import render_dataset_view
from frontend.components.ask_view import render_ask_view
from frontend.components.dashboard_view import render_dashboard
from frontend.components.history_view import render_history_view


st.set_page_config(
    page_title="InsightAI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_custom_theme()

# Sidebar navigation 
with st.sidebar:
    st.title("InsightAI")
    st.caption("Ask your data anything.")

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Datasets",
            "Ask InsightAI",
            "Query History", 
        ],
        label_visibility="collapsed"
    )

    st.divider()
    st.caption("AI-powered business intelligence")


if page =="Dashboard":
    render_dashboard()

elif page == "Datasets":
    render_dataset_view()

elif page == "Ask InsightAI":
    render_ask_view()

elif page == "Query History":
    render_history_view()