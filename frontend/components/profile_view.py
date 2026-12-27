
import re

import pandas as pd
import plotly.express as px
import streamlit as st


def _is_identifier_column(column_name: str) -> bool:
    """Identify columns that represent record identifiers."""
    normalized = re.sub(
        r"(?<=[a-z0-9])(?=[A-Z])",
        "_",
        column_name
    )

    tokens = re.findall(r"[a-zA-Z0-9]+", normalized.lower())

    return any(
        token in {"id", "identifier", "uuid"}
        for token in tokens
    )


def _render_automatic_charts(columns: list):
    """Choose and render appropriate charts for dataset columns."""

    chart_data = []

    for column in columns:
        name = column["column_name"]
        column_type = column["column_type"]
        distinct_count = column["distinct_count"]

        # Avoid plotting record identifiers.
        if _is_identifier_column(name):
            continue

        # Continuous numeric columns: histogram.
        if column_type == "numeric" and distinct_count > 10:
            histogram = column.get("histogram", [])

            if histogram:
                chart_df = pd.DataFrame([
                    {
                        "Range": (
                            f"{item['bin_start']:g} - "
                            f"{item['bin_end']:g}"
                        ),
                        "Count": item["count"]
                    }
                    for item in histogram
                ])

                chart_data.append({
                    "title": name,
                    "description": "Numerical distribution",
                    "data": chart_df,
                    "x": "Range",
                    "y": "Count"
                })

        # Discrete numeric and categorical columns: frequency chart.
        elif column_type in {"numeric", "categorical"}:
            top_values = column.get("top_values", [])

            if top_values:
                chart_df = pd.DataFrame(top_values)

                chart_data.append({
                    "title": name,
                    "description": "Most frequent values",
                    "data": chart_df,
                    "x": "value",
                    "y": "count"
                })

    if not chart_data:
        st.info("No suitable columns were found for automatic visualization.")
        return

    chart_columns = st.columns(2)

    for index, chart in enumerate(chart_data):
        with chart_columns[index % 2]:
            st.markdown(f"**{chart['title']}**")
            st.caption(chart["description"])

            st.bar_chart(
                chart["data"],
                x=chart["x"],
                y=chart["y"],
                horizontal=True
            )


def render_insights(insights: list):
    """Display automatically generated dataset insights"""

    st.subheader("What InsightAI discovered")

    if not insights:
        st.info("No significant patterns were detected.")
        return

    warning_count = sum(
        1 for insight in insights
        if insight["severity"] == "warning"
    )

    info_count = len(insights) - warning_count

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total insights", len(insights))

    with col2:
        st.metric("Warnings", warning_count)

    with col3:
        st.metric("Observations", info_count)

    st.divider()

    for insight in insights:
        severity = insight["severity"]

        if severity == "warning":
            st.warning(
                f"**{insight['title']}**\n\n"
                f"{insight['description']}"
            )
        else:
            st.info(
                f"**{insight['title']}**\n\n"
                f"{insight['description']}"
            )

def render_dataset_profile(profile: dict):
    """
    Display dataset quality, column statistics and visual analytics.
    """

    overview = profile["overview"]
    quality = profile["data_quality"]
    columns = profile["columns"]

    st.subheader("Dataset Overview")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total rows", f"{overview['row_count']:,}")

    with col2:
        st.metric("Total columns", overview["column_count"])

    with col3:
        st.metric("Duplicate rows", f"{overview['duplicate_rows']:,}")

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

    # Automated insights 
    render_insights(profile.get("insights", []))

    render_recommendations(
        profile.get("recommendations", [])
    )

    st.divider()

    render_correlation_heatmap(
        profile.get("correlation_matrix")
    )

    render_correlations(
        profile.get("correlations", [])
    )

    st.divider()

    # Automatic visual analytics
    st.subheader("Automatic Visual Analytics")

    st.caption(
        "InsightAI selects visualizations based on each column's "
        "data type and number of distinct values."
    )

    _render_automatic_charts(columns)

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
        f"Missing values: {selected_column['missing_count']:,}"
    )

    statistics = selected_column["statistics"]

    if statistics:
        st.write("**Summary statistics**")

        statistic_items = list(statistics.items())

        for row_start in range(0, len(statistic_items), 5):
            statistic_columns = st.columns(5)

            row_statistics = statistic_items[
                row_start: row_start + 5
            ]

            for column, (label, value) in zip(
                statistic_columns,
                row_statistics
            ):
                with column:
                    st.metric(
                        label=label.replace("_", " ").title(),
                        value=value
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


def render_correlation_heatmap(correlation_matrix):
    st.subheader("Correlation Heatmap")

    if not correlation_matrix:
        st.info("No correlation matrix is available.")
        return

    columns = correlation_matrix["columns"]
    values = correlation_matrix["values"]

    if not columns or not values:
        st.info("There is insufficient numeric data for a heatmap.")
        return
    
    import plotly.graph_objects as go

    fig = go.Figure(
        data=go.Heatmap(
            z=values,
            x=columns,
            y=columns,
            zmin=-1,
            zmax=1,
            zmid=0,
            colorscale=[
                [0.0, "#D73027"],
                [0.5, "#F7F7F7"],
                [1.0, "#4575B4"]
            ],
            colorbar={
                "title": "Correlation"
            },
            hovertemplate=(
                "%{y} vs %{x}<br>"
                "Correlation: %{z:.3f}"
                "<extra></extra>"
            ),
            text=[
                [
                    f"{value:.2f}" if value is not None else ""
                    for value in row 
                ]
                for row in values
            ],
            texttemplate="%{text}",
            xgap=2,
            ygap=2
        )
    )

    fig.update_layout(
        title="Pearson Correlation Matrix",
        height=max(450, len(columns) * 75),
        xaxis_title="Variables",
        yaxis_title="Variables",
        xaxis=dict(side="bottom"),
        yaxis=dict(autorange="reversed"),
        margin=dict(l=20, r=20, t=60, b=20)
    )

    st.plotly_chart(fig, width="stretch")

    st.caption(
        "Blue indicates positive correlation, red indicates "
        "negative correlation, and neutral colors indicate "
        "weak or no linear correlation. Correlation does not "
        "imply causation."
    )


def render_correlations(correlations):
    st.subheader("Correlation Analysis")

    if not correlations:
        st.info(
            "No notable correlations were found. "
            "This can happen when numeric columns have " 
            "weak linear relationships or insufficient data."
        )
        return

    df = pd.DataFrame(correlations)

    df["relationship"] = (
        df["column_1"] + " ↔ " + df["column_2"]
    )

    df = df.sort_values(
        "correlation",
        key=lambda values: values.abs()
    )

    fig = px.bar(
        df,
        x="correlation",
        y="relationship",
        orientation="h",
        text="correlation",
        hover_data=["sample_size"],
        range_x=[-1, 1],
        title="Pearson correlation coefficients"
    )

    fig.add_vline(
        x=0,
        line_dash="dash",
        line_color="gray"
    )

    fig.update_layout(
        xaxis_title="Correlation coefficient",
        yaxis_title="Variable pair",
        height=max(350, len(df) * 45),
        showlegend=False
    )

    fig.update_traces(
        texttemplate="%{text:.3f}",
        textposition="outside"
    )

    st.plotly_chart(fig, width="stretch")

    st.caption(
        "Values closer to +1 indicate positive relationships; "
        "values closer to -1 indicate negative relationships. "
        "Correlation does not imply causation."
    )

    st.dataframe(
        df[
            [
                "column_1",
                "column_2",
                "correlation",
                "sample_size"
            ]
        ],
        width="stretch",
        hide_index=True
    )


def render_recommendations(recommendations):
    st.subheader("Data Quality Recommendations")

    if not recommendations:
        st.success("No data issues requiring recommendations were detected.")
        return

    st.caption("Practical suggestions to help improve your dataset "
               "before performing fut=rther analysis.")

    priority_order = {
        "high": 0,
        "medium": 1,
        "low": 2
    }

    sorted_recommendations = sorted(
        recommendations,
        key=lambda item: priority_order.get(
            item.get("priority", "low").lower(), 3
        ),
    )

    for recommendation in sorted_recommendations:
        priority = recommendation.get("priority", "low").lower()
        column_name = recommendation.get("column_name")

        priority_colors = {
            "high": "🔴",
            "medium": "🟠",
            "low": "🔵",
        }

        priority_icon = priority_colors.get(priority, "ℹ️")

        with st.container(border=True):
            header_col, priority_col = st.columns([4, 1])

            with header_col:
                title = recommendation.get("title", "Recommendation")
                st.markdown(f"**{title}**")

                if column_name:
                    st.caption(f"Column: {column_name}")

            with priority_col:
                st.markdown(
                    f"{priority_icon} **{priority.capitalize()}**"
                )

            st.write(recommendation.get("description", ""))

            st.markdown("**Suggested action**")
            st.write(recommendation.get("suggested_action", ""))