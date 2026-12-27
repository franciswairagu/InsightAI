
import pandas as pd
import streamlit as st

from frontend.api_client import (
    APIError,
    list_datasets,
    get_dataset_profile,
    get_query_history,
)


DASHBOARD_DATASET_LIMIT = 10
RECENT_DATASET_LIMIT = 8
RECENT_ACTIVITY_LIMIT = 5


def _navigate_to_datasets():
    """Navigate to the Datasets page."""
    st.session_state.active_page = "Datasets"
    st.query_params["page"] = "Datasets"


def _load_all_datasets():
    """Retrieve all dataset summaries using API pagination."""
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


def _load_quality_data(datasets):
    """Load quality profiles for recent stored datasets."""
    stored = [
        dataset for dataset in datasets
        if dataset.get("status") == "stored"
    ][:DASHBOARD_DATASET_LIMIT]

    quality_rows = []
    completeness_values = []

    for dataset in stored:
        try:
            profile = get_dataset_profile(dataset["dataset_id"])
            quality = profile["data_quality"]

            completeness = quality["completeness_percentage"]
            completeness_values.append(completeness)

            quality_rows.append({
                "Dataset": dataset["original_filename"],
                "Completeness": f"{completeness:.1f}%",
                "Missing values": quality["missing_values"],
                "Duplicate rows": quality["duplicate_rows"],
            })

        except (APIError, KeyError, TypeError):
            continue

    average = (
        sum(completeness_values) / len(completeness_values)
        if completeness_values
        else None
    )

    return quality_rows, average, len(completeness_values)


def _load_recent_activity(datasets):
    """Retrieve and sort recent queries across stored datasets."""
    recent_datasets = [
        dataset for dataset in datasets
        if dataset.get("status") == "stored"
    ][:DASHBOARD_DATASET_LIMIT]

    activities = []

    for dataset in recent_datasets:
        try:
            response = get_query_history(
                dataset["dataset_id"],
                limit=5,
                offset=0,
            )

            for query in response.get("queries", []):
                activities.append({
                    "dataset": dataset["original_filename"],
                    "question": query["question"],
                    "answer": query["answer"],
                    "created_at": query["created_at"],
                    "query_id": query["id"],
                })

        except (APIError, KeyError, TypeError):
            continue

    activities.sort(
        key=lambda item: str(item["created_at"]),
        reverse=True,
    )

    return activities[:RECENT_ACTIVITY_LIMIT]


def _render_welcome():
    """Render the dashboard welcome section."""
    with st.container(key="dashboard_hero"):
        left, right = st.columns([3, 1], vertical_alignment="center")

        with left:
            st.markdown(
                '<div class="dashboard-eyebrow">YOUR ANALYTICS WORKSPACE</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                '<div class="dashboard-welcome-title">'
                'Turn your data into <span>decisions.</span>'
                '</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                '<div class="dashboard-welcome-description">'
                'Explore your datasets, monitor data quality, and '
                'get answers with AI-powered analytics.'
                '</div>',
                unsafe_allow_html=True,
            )

        with right:
            st.button(
                "Upload dataset",
                icon=":material/upload_file:",
                type="primary",
                width="stretch",
                on_click=_navigate_to_datasets,
            )


def _render_metrics(datasets, total, average_completeness):
    """Render the four main dashboard KPI cards."""
    total_rows = sum(
        dataset.get("row_count", 0)
        for dataset in datasets
    )

    stored_count = sum(
        1 for dataset in datasets
        if dataset.get("status") == "stored"
    )

    metrics = [
        ("TOTAL DATASETS", f"{total:,}", "All registered datasets"),
        ("TOTAL RECORDS", f"{total_rows:,}", "Records across your datasets"),
        ("STORED DATASETS", f"{stored_count:,}", "Successfully processed"),
        (
            "DATA COMPLETENESS",
            f"{average_completeness:.1f}%"
            if average_completeness is not None
            else "—",
            "Average across recent datasets",
        ),
    ]

    columns = st.columns(4)

    for index, (label, value, description) in enumerate(metrics):
        with columns[index]:
            with st.container(key=f"dashboard_metric_{index}"):
                st.markdown(
                    f'<div class="metric-label">{label}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'<div class="metric-value">{value}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'<div class="metric-description">{description}</div>',
                    unsafe_allow_html=True,
                )


def _render_section_heading(title, description=None):
    """Consistent section heading."""
    st.markdown(
        f'<div class="dashboard-section-title">{title}</div>',
        unsafe_allow_html=True,
    )

    if description:
        st.markdown(
            f'<div class="dashboard-section-description">'
            f'{description}</div>',
            unsafe_allow_html=True,
        )


def _render_data_quality(quality_rows, average, profile_count):
    """Render data quality summary and dataset-level details."""
    _render_section_heading(
        "Data quality",
        "Monitor the completeness and reliability of your uploaded data.",
    )

    if not quality_rows:
        st.info("Upload a dataset to start monitoring data quality.")
        return

    left, right = st.columns([1, 2], gap="large")

    with left:
        with st.container(key="dashboard_quality_card"):
            st.markdown(
                '<div class="metric-label">AVERAGE COMPLETENESS</div>',
                unsafe_allow_html=True,
            )

            st.markdown(
                f'<div class="quality-score">{average:.1f}%</div>',
                unsafe_allow_html=True,
            )

            st.progress(
                min(max(average / 100, 0), 1)
            )

            st.caption(
                f"Calculated from {profile_count} recent stored datasets."
            )

    with right:
        with st.container(key="dashboard_quality_table"):
            st.dataframe(
                pd.DataFrame(quality_rows),
                width="stretch",
                hide_index=True,
            )


def _render_recent_datasets(datasets):
    """Render the latest uploaded datasets."""
    _render_section_heading(
        "Recent datasets",
        "A quick look at the data you've recently uploaded.",
    )

    recent = datasets[:RECENT_DATASET_LIMIT]

    if not recent:
        st.info("No datasets yet. Upload your first CSV to get started.")
        return

    dataset_rows = []

    for item in recent:
        dataset_rows.append({
            "Dataset": item.get("original_filename", "Untitled"),
            "Records": f'{item.get("row_count", 0):,}',
            "Columns": item.get("column_count", 0),
            "Status": item.get("status", "unknown").capitalize(),
            "Uploaded": str(item.get("created_at", ""))[:16],
        })

    with st.container(key="dashboard_recent_datasets"):
        st.dataframe(
            pd.DataFrame(dataset_rows),
            width="stretch",
            hide_index=True,
        )


def _render_recent_activity(activities):
    """Render the latest questions asked to InsightAI."""
    _render_section_heading(
        "Recent AI activity",
        "Your latest questions and the answers generated by InsightAI.",
    )

    if not activities:
        st.info(
            "No saved questions yet. Visit Ask InsightAI to start exploring."
        )
        return

    for activity in activities:
        with st.expander(activity["question"]):
            st.caption(
                f'Dataset: {activity["dataset"]}  ·  '
                f'Query ID: {activity["query_id"]}  ·  '
                f'{str(activity["created_at"])[:16]}'
            )

            st.write(activity["answer"])


def render_dashboard():
    """Render the complete InsightAI dashboard."""
    try:
        with st.spinner("Loading your analytics workspace..."):
            datasets, total = _load_all_datasets()

            quality_rows, average, profile_count = _load_quality_data(
                datasets
            )

            activities = _load_recent_activity(datasets)

        _render_welcome()

        st.markdown('<div class="dashboard-section-gap"></div>',
                    unsafe_allow_html=True)

        _render_metrics(datasets, total, average)

        st.markdown('<div class="dashboard-section-gap"></div>',
                    unsafe_allow_html=True)

        _render_data_quality(
            quality_rows,
            average,
            profile_count,
        )

        st.markdown('<div class="dashboard-section-gap"></div>',
                    unsafe_allow_html=True)

        _render_recent_datasets(datasets)

        st.markdown('<div class="dashboard-section-gap"></div>',
                    unsafe_allow_html=True)

        _render_recent_activity(activities)

    except APIError as error:
        st.error(f"Unable to load dashboard data: {error}")
