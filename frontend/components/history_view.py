import pandas as pd
import streamlit as st

from frontend.api_client import (
    APIError,
    list_datasets,
    get_query_history,
    get_query_details
)
from frontend.components.ask_view import render_visualization


def render_history_view():
    st.title("Query History")
    st.caption(
        "Revisit previous questions, generated SQL and analytical results"
    )

    try:
        dataset_response = list_datasets(
            limit=100,
            offset=0
        )
        datasets = dataset_response.get("datasets", [])

        if not datasets:
            st.info("Upload a dataset before using query history.")
            return

        dataset_options = {
            f"{item["original_filename"]} (ID: {item["dataset_id"]})":
            item["dataset_id"]
            for item in datasets
        }

        selected_label = st.selectbox(
            "Select a dataset",
            options=list(dataset_options.keys())
        )

        dataset_id = dataset_options[selected_label]

        limit = st.selectbox(
            "Queries to display",
            options=[10, 20, 50, 100],
            index=1
        )

        history_response = get_query_history(
            dataset_id=dataset_id,
            limit=limit,
            offset=0
        )

        queries = history_response.get("queries", [])

        if not queries:
            st.info(
                "No saved queries for this dataset yet. "
                "Ask InsightAI a question to get started."
            )
            return

        st.subheader(f"{len(queries)} recent queries")

        for query in queries:
            with st.expander(
                query["question"],
                expanded=False
            ):
                st.caption(
                    f"Query ID: {query['id']} | "
                    f"Created: {query['created_at']}"
                )

                st.write("**Answer**")
                st.write(query["answer"])

                if st.button(
                    "View full query details",
                    key=f"query_details_{query['id']}"
                ):
                    st.session_state[
                        f"show_query_{query['id']}"
                    ] = True

                if st.session_state.get(
                    f"show_query_{query['id']}",
                    False
                ):
                    try:
                        details = get_query_details(query["id"])

                        st.divider()

                        st.write("**SQL query**")
                        st.code(
                            details["sql_query"],
                            language="sql"
                        )

                        st.write("**Explanation**")
                        st.write(details["explanation"])

                        results = details.get("results", {})
                        rows = results.get("rows", [])

                        st.write("**Query results**")

                        if rows:
                            st.dataframe(
                                pd.DataFrame(rows),
                                width="stretch",
                                hide_index=True
                            )

                        else:
                            st.info("The query returned no records.")

                        visualization = details.get("visualization")

                        st.divider()
                        st.subheader("Query Visualization")

                        if visualization and visualization.get("chart_type"):
                            render_visualization({
                                "visualization": visualization,
                                "results": results
                            })
                        else:
                            st.info("No visualization was generated for this query.")

                    except APIError as e:
                        st.error(str(e))

    except APIError as e:
        st.error(str(e))