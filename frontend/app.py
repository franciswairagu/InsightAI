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


# Dashboard 
if page == "Dashboard":
    st.title("Dashboard")
    st.caption("Your data intelligence workspace.")

    try:
        response = list_datasets(limit=100, offset=0)
        datasets = response.get("datasets", [])

        total_datasets = response["total"]
        total_rows = sum(
            dataset["row_count"] for dataset in datasets
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Total datasets:", total_datasets)

        with col2:
            st.metric("Total records:", total_rows)

        with col3:
            st.metric(
                "Stored datasets",
                sum(
                    1 for dataset in datasets
                    if dataset["status"] == "stored"
                )
            )

        st.divider()

        st.subheader("Recent datasets")

        if datasets:
            st.dataframe(
                [
                    {
                        "Filename": dataset["original_filename"],
                        "Records": dataset["row_count"],
                        "Columns": dataset["column_count"],
                        "Status": dataset["status"],
                    }
                    for dataset in datasets
                ],
                width="stretch",
                hide_index=True
            )
        else:
            st.info(
                "No datasets yet. Visit Datasets to upload your first CSV."
            )

    except APIError as e:
        st.error(str(e))


# Dataset Management 
elif page == "Datasets":
    render_dataset_view()



elif page == "Ask InsightAI":
    render_ask_view()

elif page == " Query History":
    st.title("Query History")
    st.info("Saved query browsing will be implemented next.")