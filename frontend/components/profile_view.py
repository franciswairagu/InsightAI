import pandas as pd
import streamlit as st


def render_dataset_profile(profile: dict):
    """
    Display dataset quality, column statatistics and frequency charts
    """

    overview = profile["overview"]
    quality = profile["data_quality"]
    columns = profile["columns"]

    st.subheader("Dataset Overview")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total rows", f"{overview["row_count"]:,}")

    with col2:
        st.metric("Total columns", overview["column_count"])

    with col3:
        st.metric("Duplicate rows", f"{overview["duplicate_rows"]:,}")

    with col4:
        st.metric(
            "Completeness",
            f"{quality['completeness_percentage']:.1f}%"
        )

    st.progress(
        min(max(quality["completeness_percentage"] / 100, 0), 1)
    )

    st.caption(
        f"{quality['missing_values']:,} missing values across the dataset."
    )

    st.divider()

    # Column summary 
    st.subheader("Column Analysis")

    column_summary = [
        {
            "Column": column["column_name"],
            "Type": column["column_type"],
            "Missing": column["missing_count"],
            "Missing (%)": column["missing_percentage"],
            "Distinct values": column["distinct_count"]
        }
        for column in columns
    ]

    st.dataframe(
        column_summary,
        width="stretch",
        hide_index=True
    )

    st.divider()

    # Detailed column inspection 
    st.subheader("Explore a Column")

    selected_column_name = st.selectbox(
        "Choose a column",
        options=[column["column_name"] for column in columns]
    )

    selected_column = next(
        column
        for column in columns
        if column["column_name"] == selected_column_name
    )

    st.markdown(f"**{selected_column['column_name']}**")
    st.caption(
        f"Type: {selected_column['column_type'].capitalize()} | "
        f"Distinct values: {selected_column['distinct_count']:,} | "
        f"Missing vallues: {selected_column['missing_count']:,}"
    )

    statistics = selected_column["statistics"]

    if statistics:
        st.write("**Summary statistics**")

        statistic_columns = st.columns(len(statistics))

        for index, (name, value) in enumerate(statistics.items()):
            with statistic_columns[index]:
                st.metric(
                    name.replace("_", " ").capitalize(),
                    value if value is not None else "N/A"
                )

    top_values = selected_column["top_values"]

    if top_values:
        st.write("**Most frequent values**")

        frequency_df = pd.DataFrame(top_values)

        st.bar_chart(
            frequency_df,
            x="value",
            y="count",
            horizontal=True
        )

    elif selected_column["column_type"] == "categorical":
        st.info("No non-null category values are available to chart.")