
import streamlit as st

from api_client import (
    APIError,
    upload_dataset,
    list_datasets,
    get_dataset_schema,
    get_dataset_profile,
)
from frontend.components.profile_view import render_dataset_profile


def render_dataset_view():
    st.title("Datasets")
    st.caption("Upload, manage and inspect your data.")

    # CSV upload
    st.subheader("Upload a dataset")

    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=["csv"],
        help="Maximum upload size: 5MB.",
    )

    if uploaded_file is not None:
        st.caption(
            f"Selected: {uploaded_file.name} "
            f"({uploaded_file.size / 1024:.1f} KB)"
        )

        if st.button("Upload dataset", type="primary"):
            try:
                with st.spinner("Uploading and storing your dataset..."):
                    response = upload_dataset(uploaded_file)

                dataset = response["dataset"]
                dataset_id = dataset["dataset_id"]

                st.success(
                    f"{dataset['filename']} uploaded successfully!"
                )

                st.write(
                    f"**Rows:** {dataset['row_count']} | "
                    f"**Columns:** {dataset['column_count']} | "
                    f"**Dataset ID:** {dataset_id}"
                )

                # Profile generation is independent of upload success.
                try:
                    with st.spinner("Generating dataset profile..."):
                        profile = get_dataset_profile(dataset_id)

                    st.session_state.dataset_profile = profile
                    st.success("Dataset profile generated successfully!")

                except APIError as error:
                    st.session_state.dataset_profile = None
                    st.warning(
                        "Upload succeeded, but profile generation failed: "
                        f"{error}"
                    )

                # Select the newly uploaded dataset after rerun.
                st.session_state.selected_dataset_id = dataset_id

                st.rerun()

            except APIError as error:
                st.error(str(error))

    st.divider()

    # Retrieve datasets
    st.subheader("Your datasets")

    try:
        response = list_datasets(limit=100, offset=0)
        datasets = response.get("datasets", [])

    except APIError as error:
        st.error(str(error))
        return

    if not datasets:
        st.info("No datasets available. Upload a CSV file to get started.")
        return

    # Summary metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total datasets", response["total"])

    with col2:
        st.metric(
            "Total rows",
            sum(dataset["row_count"] for dataset in datasets),
        )

    with col3:
        st.metric(
            "Total columns",
            sum(dataset["column_count"] for dataset in datasets),
        )

    st.divider()

    # Dataset library
    st.subheader("Dataset library")

    st.dataframe(
        [
            {
                "ID": dataset["dataset_id"],
                "Filename": dataset["original_filename"],
                "Rows": dataset["row_count"],
                "Columns": dataset["column_count"],
                "Status": dataset["status"],
                "Uploaded": dataset["created_at"],
            }
            for dataset in datasets
        ],
        width="stretch",
        hide_index=True,
    )

    # Dataset inspection
    st.divider()
    st.subheader("Inspect a dataset")

    dataset_options = {
        dataset["dataset_id"]: dataset
        for dataset in datasets
    }

    selected_ids = list(dataset_options.keys())

    default_index = 0
    previous_selection = st.session_state.get("selected_dataset_id")

    if previous_selection in selected_ids:
        default_index = selected_ids.index(previous_selection)

    selected_id = st.selectbox(
        "Select a dataset",
        options=selected_ids,
        index=default_index,
        key="selected_dataset_id",
        format_func=lambda dataset_id: (
            f"{dataset_options[dataset_id]['original_filename']} "
            f"ID: {dataset_id}"
        ),
    )

    # Retrieve dataset schema
    if st.button("View dataset schema"):
        try:
            with st.spinner("Retrieving dataset schema..."):
                schema_response = get_dataset_schema(selected_id)

            st.success("Dataset schema retrieved.")

            st.write(
                f"**Database table:** "
                f"`{schema_response['schema']}."
                f"{schema_response['table_name']}`"
            )

            st.dataframe(
                schema_response["columns"],
                width="stretch",
                hide_index=True,
            )

        except APIError as error:
            st.error(str(error))

    # Retrieve dataset profile manually when needed.
    if "dataset_profile" not in st.session_state:
        st.session_state.dataset_profile = None

    if st.button("View dataset profile", type="primary"):
        try:
            with st.spinner("Analyzing your dataset..."):
                st.session_state.dataset_profile = get_dataset_profile(
                    selected_id
                )

            st.success("Dataset profile retrieved successfully.")

        except APIError as error:
            st.error(str(error))
            st.session_state.dataset_profile = None

    # Keep the profile visible during Streamlit reruns.
    profile = st.session_state.dataset_profile

    if profile and profile["dataset_id"] == selected_id:
        st.divider()
        st.subheader(f"Profile: {profile['filename']}")
        render_dataset_profile(profile)
