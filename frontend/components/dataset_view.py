
import pandas as pd
import streamlit as st

from frontend.api_client import (
    APIError,
    upload_dataset,
    list_datasets,
    get_dataset_schema,
    get_dataset_profile,
    delete_dataset,
)

from frontend.components.profile_view import render_dataset_profile


def _render_upload():
    """Render CSV upload and automatic profiling."""
    st.subheader("Upload a dataset")
    st.caption("Add CSV or Excel files to your InsightAI workspace. Maximum size: 20 MB.")

    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=["csv", "xlsx", "xls"],
        help="Supported formats: CSV, XLSX and XLS. Maximum size: 20MB.",
        max_upload_size=20,
        key="dataset_uploader",
    )

    if uploaded_file is None:
        return

    st.caption(
        f"Selected: {uploaded_file.name} "
        f"({uploaded_file.size / 1024:.1f} KB)"
    )

    if st.button(
        "Upload dataset",
        type="primary",
        icon=":material/upload_file:",
    ):
        try:
            with st.spinner("Uploading and storing your dataset..."):
                response = upload_dataset(uploaded_file)

            dataset = response["dataset"]
            dataset_id = dataset["dataset_id"]

            st.session_state.selected_dataset_id = dataset_id

            try:
                with st.spinner("Generating dataset profile..."):
                    profile = get_dataset_profile(dataset_id)

                st.session_state.dataset_profile = profile

            except APIError as error:
                st.session_state.dataset_profile = None
                st.warning(
                    "Dataset uploaded, but automatic profiling failed: "
                    f"{error}"
                )

            st.success(
                f"{dataset['filename']} uploaded successfully!"
            )

            st.rerun()

        except APIError as error:
            st.error(str(error))


def _render_overview(datasets, total):
    """Render dataset summary and library."""
    st.subheader("Workspace overview")

    total_rows = sum(
        dataset.get("row_count", 0)
        for dataset in datasets
    )

    total_columns = sum(
        dataset.get("column_count", 0)
        for dataset in datasets
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total datasets", f"{total:,}")

    with col2:
        st.metric("Total records", f"{total_rows:,}")

    with col3:
        st.metric("Total columns", f"{total_columns:,}")

    st.divider()

    st.subheader("Dataset library")
    st.caption("Browse the datasets available in your workspace.")

    if not datasets:
        st.info("No datasets available. Upload a CSV or Excel workbook to get started.")
        return

    dataset_rows = [
        {
            "ID": dataset["dataset_id"],
            "Dataset": dataset["original_filename"],
            "Records": f'{dataset["row_count"]:,}',
            "Columns": dataset["column_count"],
            "Status": dataset["status"].capitalize(),
            "Uploaded": str(dataset["created_at"])[:16],
        }
        for dataset in datasets
    ]

    st.dataframe(
        pd.DataFrame(dataset_rows),
        width="stretch",
        hide_index=True,
    )


def _dataset_selector(datasets, key):
    """Provide a dataset selector for profile or schema inspection."""
    dataset_options = {
        dataset["dataset_id"]: dataset
        for dataset in datasets
    }

    selected_ids = list(dataset_options.keys())

    previous_selection = st.session_state.get("selected_dataset_id")

    default_index = (
        selected_ids.index(previous_selection)
        if previous_selection in selected_ids
        else 0
    )

    return st.selectbox(
        "Select a dataset",
        options=selected_ids,
        index=default_index,
        key=key,
        format_func=lambda dataset_id: (
            f'{dataset_options[dataset_id]["original_filename"]} '
            f'(ID: {dataset_id})'
        ),
    )


def _render_profiles(datasets):
    """Render dataset profiling tools."""
    st.subheader("Data profiles")
    st.caption(
        "Understand the quality, structure and statistical properties "
        "of your uploaded datasets."
    )

    if not datasets:
        st.info("Upload a dataset before viewing its profile.")
        return

    selected_id = _dataset_selector(
        datasets,
        key="profile_dataset_selector",
    )

    profile = st.session_state.get("dataset_profile")

    if (
        profile is None
        or profile.get("dataset_id") != selected_id
    ):
        st.info(
            "No profile is currently loaded for this dataset. "
            "Generate or retrieve its profile below."
        )

    if st.button(
        "Generate / refresh profile",
        type="primary",
        icon=":material/analytics:",
    ):
        try:
            with st.spinner("Analyzing your dataset..."):
                profile = get_dataset_profile(selected_id)

            st.session_state.dataset_profile = profile
            st.success("Dataset profile retrieved successfully.")

        except APIError as error:
            st.error(str(error))
            st.session_state.dataset_profile = None
            profile = None

    # Keep the profile visible across Streamlit reruns.
    profile = st.session_state.get("dataset_profile")

    if profile and profile.get("dataset_id") == selected_id:
        st.divider()
        render_dataset_profile(profile)


def _render_schema(datasets):
    """Render database schema inspection."""
    st.subheader("Dataset schema")
    st.caption(
        "Inspect how InsightAI stores your dataset in PostgreSQL, "
        "including database column names and inferred data types."
    )

    if not datasets:
        st.info("Upload a dataset before inspecting its schema.")
        return

    selected_id = _dataset_selector(
        datasets,
        key="schema_dataset_selector",
    )

    if st.button(
        "Retrieve schema",
        type="primary",
        icon=":material/table_chart:",
    ):
        try:
            with st.spinner("Retrieving dataset schema..."):
                schema_response = get_dataset_schema(selected_id)

            st.session_state.dataset_schema = schema_response
            st.session_state.dataset_schema_id = selected_id

        except APIError as error:
            st.error(str(error))
            st.session_state.dataset_schema = None
            st.session_state.dataset_schema_id = None

    schema_response = st.session_state.get("dataset_schema")

    if (
        schema_response
        and st.session_state.get("dataset_schema_id") == selected_id
    ):
        st.divider()

        st.success("Dataset schema retrieved.")

        st.markdown(
            f'**Database table:** '
            f'`{schema_response["schema"]}.'
            f'{schema_response["table_name"]}`'
        )

        st.dataframe(
            pd.DataFrame(schema_response["columns"]),
            width="stretch",
            hide_index=True,
        )


def _render_delete_dataset(datasets):
    """Allow users to delete a dataset with explicit confirmation"""

    success_message = st.session_state.pop(
        "dataset_delete_success",
        None
    )

    if success_message:
        st.success(success_message)

    st.divider()
    st.subheader("Delete Dataset")
    st.caption(
        "Permanently remove a dataset, its stored records, "
        "metadata and associated query history."
    )

    if not datasets:
        st.info("There are no datasets available to delete.0")

    dataset_options = {
        int(dataset["dataset_id"]): dataset
        for dataset in datasets
    }

    selected_id = st.selectbox(
        "Select a dataset",
        options=list(dataset_options.keys()),
        format_func=lambda dataset_id: (
            f'{dataset_options[dataset_id]["original_filename"]} '
            f'(ID: {dataset_id})'
        ),
        key="delete_dataset_selector",
    )

    if not dataset_options:
        st.info("There are no datasets available to delete.")
        return

    if selected_id is None:
        st.info("Select a dataset to continue.")
        return

    selected_dataset = dataset_options[selected_id]

    st.warning(
        f"You are selecting **{selected_dataset['original_filename']}** "
        f"(ID: {selected_id}). This action cannot be undone."
    )

    if st.button(
        "Delete dataset",
        type="secondary",
        icon=":material/delete:",
        key="start_dataset_deletion",
    ):
        st.session_state.pending_dataset_deletion = selected_id

    pending_id = st.session_state.get(
        "pending_dataset_deletion"
    )

    if pending_id is None:
        return

    if pending_id not in dataset_options:
        st.session_state.pending_dataset_deletion = None
        return

    pending_dataset = dataset_options[pending_id]

    st.error(
        f"Are you sure you want to permanently delete "
        f"**{pending_dataset['original_filename']}**?"
    )

    confirm_col, cancel_col = st.columns(2)

    with confirm_col:
        if st.button(
            "Yes, delete permanently",
            type="primary",
            icon=":material/delete_forever:",
            key=f"confirm_delete_{pending_id}",
        ):
            try:
                with st.spinner("Deleting dataset..."):
                    response = delete_dataset(pending_id)

                # Clear cached data associated with this dataset
                for key in (
                    "selected_dataset_id",
                    "dataset_profile",
                    "dataset_schema",
                    "dataset_schema_id",
                ):
                    st.session_state.pop(key, None)

                st.session_state.pending_dataset_deletion = None

                st.session_state.dataset_delete_success = (
                    response.get(
                        "message",
                        "Dataset deleted successfully."
                    )
                )

                st.rerun()

            except APIError as e:
                st.error(f"Dataset deletion failed: {e}")

    with cancel_col:
        if st.button(
            "Cancel",
            key=f"cancel_delete_{pending_id}"
        ):
            st.session_state.pending_dataset_deletion = None
            st.rerun()


def render_dataset_view():
    """Render the organized Datasets workspace."""
    st.title("Datasets")
    st.caption(
        "Manage your data, monitor quality and inspect database structures."
    )

    try:
        with st.spinner("Loading your datasets..."):
            response = list_datasets(limit=100, offset=0)

        datasets = response.get("datasets", [])
        total = response.get("total", 0)

        overview_tab, profiles_tab, schema_tab = st.tabs([
            "Overview",
            "Data profiles",
            "Schema",
        ])

        with overview_tab:
            _render_upload()
            st.divider()
            _render_overview(datasets, total)
            _render_delete_dataset(datasets)

        with profiles_tab:
            _render_profiles(datasets)

        with schema_tab:
            _render_schema(datasets)

    except APIError as error:
        st.error(f"Unable to load datasets: {error}")
