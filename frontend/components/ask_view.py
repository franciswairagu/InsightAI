import streamlit as st
import plotly.express as px
import pandas as pd

from frontend.api_client import (
    APIError,
    list_datasets,
    ask_question
)


def render_visualization(result):
    visualization = result.get("visualization")

    if not visualization:
        return

    chart_type = visualization.get("chart_type")
    x_column = visualization.get("x_column")
    y_column = visualization.get("y_column")

    results = result.get("results", {})
    rows = results.get("rows", [])

    if not rows or not x_column or not y_column:
        return

    dataframe = pd.DataFrame(rows)

    if x_column not in dataframe.columns:
        return

    if y_column not in dataframe.columns:
        return

    # Treat the x-axis as discrete categories 
    dataframe[x_column] = dataframe[x_column].astype(str)

    # Convert numeric-looking result values into actual numbers
    dataframe[y_column] = pd.to_numeric(
        dataframe[y_column],
        errors="coerce"
    )

    dataframe = dataframe.dropna(subset=[y_column])

    if dataframe.empty:
        st.info("No valid numeric value available for visualization.")
        return

    st.subheader("Data visualization")

    if chart_type == "pie":
        fig = px.pie(
            dataframe,
            names=x_column,
            values=y_column,
            title=f"{y_column} by {x_column}"
        )

    elif chart_type == "bar":
        fig = px.bar(
            dataframe,
            x=x_column,
            y=y_column,
            orientation="v",
            title=f"{y_column} by {x_column}"
        )

        fig.update_xaxes(type="category")
        fig.update_yaxes(rangemode="tozero")

    elif chart_type == "line":
        dataframe[x_column] = pd.to_datetime(
            dataframe[x_column],
            errors="coerce"
        )
        fig = px.line(
            dataframe,
            x=x_column,
            y=y_column,
            markers=True,
            title=f"{y_column} over {x_column}"
        )

    else:
        st.info("No suitable visualization is available for this query.")
        return

    fig.update_layout(
        template="plotly_white",
        title_x=0,
        font=dict(color="#101F3C")
    )

    st.plotly_chart(fig, width="stretch")


def render_kpi(result):
    results = result.get("results", {})
    
    columns = results.get("columns", [])
    rows = results.get("rows", [])

    # KPI queries should return exactly one row 
    if len(rows) != 1 or not columns:
        return False

    row = rows[0]
    metrics = []

    for column in columns:
        value = row.get(column)

        if value is None or isinstance(value, bool):
            continue


        try:
            numeric_value = float(value)
        except (ValueError, TypeError):
            return False

        # Make the column name readable 
        label = column.replace("_", " ").title()

        # Format percentages without multiplying again 
        if "percentage" in column.lower() or "percent" in column.lower():
            display_value = f"{numeric_value:,.2f}%"

        elif numeric_value.is_integer():
            display_value = f"{numeric_value:,.0f}"
        else:
            display_value = f"{numeric_value:,.2f}"

        metrics.append({
            "label": label,
            "value": display_value
        })

    if not metrics:
        return False

    st.subheader("Key Metrics")

    # Display a maximum of four KPI cards per row 
    for  start in range(0, len(metrics), 4):
        metric_batch = metrics[start:start + 4]
        ui_columns = st.columns(len(metric_batch))

        for ui_column, metric in zip(ui_columns, metric_batch):
            with ui_column:
                st.metric(
                    label=metric["label"],
                    value=metric["value"]
                )

    return True



def render_ask_view():
    st.title("Ask Nexora")
    st.caption(
        "Ask questions about your data in plain English. Nexora generates "
        "and validates SQL, then presents the results as understandable insights."
    )

    # Load available datasets 
    try:
        response = list_datasets(limit=100, offset=0)

        # Support the common paginated response shapes 
        if isinstance(response, list):
            datasets = response

        else:
            datasets = (
                response.get("datasets")
                or response.get("items")
                or []
            )

    except APIError as e:
        st.error(f"Could not load datasets: {e}")
        return

    if not datasets:
        st.info("No datasets available. Upload a CSV before asking questions.")
        return
    
    # Build dataset selection 
    dataset_options = {}

    for dataset in datasets:
        dataset_id = dataset["dataset_id"]
        filename = dataset.get("original_filename", f"Dataset {dataset_id}")
        status = dataset.get("status", "unknown")

        label = f"{filename} -- ID {dataset_id} ({status})"
        dataset_options[label] = dataset_id

    st.subheader("Choose your dataset")

    selected_label = st.selectbox(
        "Dataset",
        options=list(dataset_options.keys())
    )

    selected_dataset_id = dataset_options[selected_label]

    st.divider()

    st.subheader("What would you like to know?")

    with st.form("ask_nexora_form"):
        question = st.text_area(
            "Your question",
            placeholder=(
                "Example: What are the top 5 products by total sales?"
            ),
            height=100
        )

        submitted = st.form_submit_button(
            "Ask Nexora",
            type="primary",
            width="stretch"
        )

    if submitted:
        if not question.strip():
            st.warning("Please enter a question.")
            return

        with st.spinner("Analyzing your data..."):
            try:
                result = ask_question(
                    dataset_id=selected_dataset_id,
                    question=question.strip()
                )

                st.session_state["latest_query_result"] = result

            except APIError as e:
                st.error(f"Query failed: {e}")
                return

    # Display the latest successful result 
    result = st.session_state.get("latest_query_result")

    # if result:
    #     st.write("DEBUG - Visualization metadata:")
    #     st.json(result.get("visualization"))

    #     st.write("DEBUG - Query results:")
    #     st.json(result.get("results"))

    if not result:
        return

    st.divider()
    st.subheader("Nexora's answer")

    st.success(result.get("answer", "No answer was returned."))

    # SQL explanation and generated SQL 
    with st.expander("View SQL query and explanation"):
        st.write(result.get("explanation", "No explanation available."))

        st.code(
            result.get("sql", ""),
            language="sql",
        )

    # Actual query results 
    results = result.get("results", {})
    columns = results.get("columns", [])
    rows = results.get("rows", [])

    st.subheader("Querry results")

    if rows:
        dataframe = pd.DataFrame(rows, columns=columns)
        st.dataframe(dataframe, width="stretch")

        st.caption(
            f"Returned {results.get('row_count', len(rows))} rows."
        )

    else:
        st.info("The query returned no records.")

    st.caption(f"Query ID: {result.get('query_id', 'unavailable')}")

    has_kpi = render_kpi(result)

    if not has_kpi:
        render_visualization(result)

    # st.write("Complete query response")
    # st.json(result)
    # st.write("Generated SQL")
    # st.code(result.get("sql"), language="sql")

    # st.write("Visualization metadata")
    # st.json(result.get("visualization"))

    # st.write("Query results")
    # st.json(result.get("results"))