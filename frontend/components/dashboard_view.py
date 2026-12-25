import pandas as pd
import streamlit as st

from frontend.api_client import (
    APIError,
    list_datasets,
    get_dataset_profile,
    get_query_history
)


DASHBOARD_DATASET_LIMIT = 10        

def _load_all_dataset():
    """Retrieve all dataset summaries using API pagination"""
    first_page = list_datasets(limit=100, offset=0)

    datasets = first_page.get("datasets", [])
    total = first_page.get("total", 0)

    offset = len(datasets)

    while offset < total:
        page = list_datasets(limit=100, offset=offset)
        page_datasets = page.get("datasets", [])

        if not page_datasets:
            break

        datasets.extend(page_datasets)
        offset += len(page_datasets)

    return datasets, total


def _render_metrics(datasets, total):
    total_rows = sum(
        dataset.get("row_count", 0)
        for dataset in datasets
    )

    stored = [
        dataset for dataset in datasets
        if dataset.get("status") == "stored"
    ]

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total datasets", f"{total:,}")

    with col2:
        st.metric("Total records", f"{total_rows:,}")

    with col3:
        st.metric("Stored datasets", f"{len(stored):,}")


def _render_data_quality(datasets):
    st.subheader("Data Quality Overview")

    stored = [
        dataset for dataset in datasets
        if dataset.get("status") == "stored"
    ][:DASHBOARD_DATASET_LIMIT]

    if not stored:
        st.info("Upload a dataset to see its quality metrics")
        return

    completeness_values = []
    quality_rows = []

    with st.spinner("Loading dataset quality summaries..."):
        for dataset in stored:
            try:
                profile = get_dataset_profile(
                    dataset["dataset_id"]
                )

                completeness = profile["data_quality"][
                    "completeness_percentage"
                ]

                completeness_values.append(completeness)

                quality_rows.append({
                    "Dataset": dataset["original_filename"],
                    "Completeness": completeness,
                    "Missing values": profile["data_quality"][
                        "missing_values"
                    ],
                    "Duplicate rows": profile["data_quality"][
                        "duplicate_rows"
                    ]
                })

            except (APIError, KeyError, TypeError):
                continue

    if not completeness_values:
        st.info("Quality metrics are currently unavailable")
        return

    average = sum(completeness_values) / len(completeness_values)

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Average completeness",
            f"{average:.1f}%"
        )
        st.progress(min(max(average / 100, 0), 1))
        st.caption(
            f"Based on {len(completeness_values)} recent datasets."
        )

    with col2:
        st.dataframe(
            pd.DataFrame(quality_rows),
            width="stretch",
            hide_index=True 
        )


def _render_recent_datasets(datasets):
    st.subheader("Recent Datasets")

    recent = datasets[:10]

    if not recent:
        st.info(
            "No datasets yet. Visit Datasets to upload your first CSV."
        )
        return

    dataset_rows = [
        {
            "Dataset": item["original_filename"],
            "Records": item["row_count"],
            "Columns": item["column_count"],
            "Status": item["status"],
            "Uploaded": str(item["created_at"])[:16]
        }
        for item in recent
    ]

    st.dataframe(
        pd.DataFrame(dataset_rows),
        width="stretch",
        hide_index=True 
    )


def _render_recent_activity(datasets):
    st.subheader("Recent Query Activity")

    recent_datasets = datasets[:DASHBOARD_DATASET_LIMIT]
    activities = []

    for dataset in recent_datasets:
        try:
            response = get_query_history(
                dataset["dataset_id"],
                limit=5,
                offset=0
            )

            for query in response.get("queries", []):
                activities.append({
                    "dataset": dataset["original_filename"],
                    "question": query["question"],
                    "answer": query["answer"],
                    "created_at": query["created_at"],
                    "query_id": query["id"]
                })

        except (APIError, KeyError, TypeError):
            continue

    activities.sort(
        key=lambda item: item["created_at"],
        reverse=True  
    )

    if not activities:
        st.info(
            "No saved questions yet. Start by asking InsightAI a question."
        )
        return

    for activity in activities[:5]:
        with st.expander(activity["question"]):
            st.caption(
                f"Dataset: {activity['dataset']} | "
                f"Query ID: {activity['query_id']}"
            )
            st.write(activity["answer"])


def render_dashboard():
    st.title("Dashboard")
    st.caption(
        "Your data intelligence workspace. "
        "An overview of your datasets and analytical activity."
    ) 

    try:
        with st.spinner("Loading your workspace..."):
            datasets, total = _load_all_dataset()

        _render_metrics(datasets, total)

        st.divider()

        _render_data_quality(datasets)

        st.divider()

        _render_recent_datasets(datasets)

        st.divider()

        _render_recent_activity(datasets)

    except APIError as e:
        st.error(str(e))