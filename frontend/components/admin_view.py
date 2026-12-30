import pandas as pd
import streamlit as st

from frontend.api_client import (
    APIError,
    get_admin_stats,
    list_admin_datasets,
    list_admin_users,
    update_admin_user_role,
)


def _render_header():
    st.markdown(
        """
        <div style="margin-bottom: 1.5rem;">
            <div style="
                color: #FF2D8D;
                font-size: .72rem;
                font-weight: 700;
                letter-spacing: .14em;
                margin-bottom: .5rem;
            ">NEXORA CONTROL CENTER</div>
            <h1 style="margin-bottom: .3rem;">Administration</h1>
            <p style="color: #9AA6BF;">
                Manage platform users, datasets and administrative access.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    ) 


def _render_overview():
    st.subheader("Platform overview")

    try:
        stats = get_admin_stats()

    except APIError as e:
        st.error(f"Could not load platform statistics: {e}")
        return

    metrics = [
        ("Total user", stats["total_users"]),
        ("Administrators", stats["admin_users"]),
        ("Total datasets", stats["total_datasets"]),
        ("Stored datasets", stats["stored_datasets"]),
        ("Total records", f'{stats["total_records"]:,}'),
        ("Queries executed", f'{stats["total_queries"]:,}'),
    ]

    columns = st.columns(3)

    for index, (label, value) in enumerate(metrics):
        with columns[index % 3]:
            st.metric(label, value)

    st.divider()

    st.markdown("### Platform activity")

    left, right = st.columns(2)

    with left:
        st.markdown("**User accounts**")
        st.metric("Registered accounts", stats["total_users"])
        st.metric("Admin accounts", stats["admin_users"])

    with right:
        st.markdown("**Data intelligence**")
        st.metric("Datasets stored", stats["stored_datasets"])
        st.metric("Queries processed", stats["total_queries"])


def _render_users():
    st.subheader("User management")
    st.caption("Search registered accounts and manage their access roles.")

    search = st.text_input(
        "Search users",
        placeholder="Search by name or email...",
        key="admin_user_search"
    )

    limit = 25
    page = st.number_input(
        "Page",
        min_value=1,
        value=1,
        step=1,
        key="admin_users_page",
    )

    offset = (page - 1) * limit

    try:
        response = list_admin_users(
            limit=limit,
            offset=offset,
            search=search,
        )

    except APIError as e:
        st.error(f"Could not load users: {e}")
        return

    users = response["users"]
    total = response["total"]

    st.caption(f"{total:,} registered user(s)")

    if not users:
        st.info("No matching users found.")
        return

    # Normalize API response into individual dictionaries.
    user_records = pd.DataFrame(users).to_dict(orient="records")

    # Display user accounts.
    user_df = pd.DataFrame(user_records)

    display_columns = [
        "user_id",
        "full_name",
        "email",
        "role",
        "created_at",
    ]

    st.dataframe(
        user_df[display_columns],
        width="stretch",
        hide_index=True,
    )

    st.divider()
    st.markdown("### Manage user role")

    # Build account selector using individual user records.
    user_options = {
        f'{user["full_name"] or "Unnamed"} — {user["email"]} '
        f'(ID: {user["user_id"]})': user
        for user in user_records
    }

    selected_label = st.selectbox(
        "Select account",
        options=list(user_options.keys()),
        key="admin_selected_user",
    )

    selected_user = user_options[selected_label]

    # Get the role belonging to this specific account.
    current_role = str(selected_user["role"])

    st.write(f"Current role: **{current_role.upper()}**")

    role_options = ["user", "admin"]

    selected_role = st.selectbox(
        "New role",
        options=role_options,
        index=role_options.index(current_role),
        key=f'admin_role_{selected_user["user_id"]}',
    )

    if selected_role != current_role:
        st.warning(
            f"You are changing this account from "
            f"{current_role} to {selected_role}."
        )

        if st.button(
            "Update user role",
            type="primary",
            key="admin_update_role",
        ):
            try:
                update_admin_user_role(
                    selected_user["user_id"],
                    selected_role,
                )
                st.success("User role updated successfully.")
                st.rerun()

            except APIError as error:
                st.error(f"Role update failed: {error}")


def _render_datasets():
    st.subheader("Dataset oversight")
    st.caption(
        "Review datasets across the Nexora platform and their ownership."
    )

    limit = 25

    page = st.number_input(
        "Dataset_page",
        min_value=1,
        value=1,
        step=1,
        key="admin_datasets_page",
    )

    try:
        response = list_admin_datasets(
            limit=limit,
            offset=(page - 1) * limit,
        )
    
    except APIError as e:
        st.error(f"Could not load datasets: {e}")
        return

    datasets = response["datasets"]

    st.caption(
        f'{response["total"]:,} dataset(s) registered'
    )

    if not datasets:
        st.info("No datasets have been registered.")
        return

    dataset_df = pd.DataFrame(datasets)

    display_columns = [
        "dataset_id",
        "original_filename",
        "owner_email",
        "row_count",
        "column_count",
        "status",
        "created_at",
    ]

    st.dataframe(
        dataset_df[display_columns],
        width="stretch",
        hide_index=True, 
    )


def render_admin_view():
    user = st.session_state.get("backend_user", {})

    if user.get("role") != "admin":
        st.error("Administrator access is required.")
        return

    _render_header()

    overview_tab, users_tab, datasets_tab = st.tabs(
        ["Overview", "Users", "Datasets"]
    )

    with overview_tab:
        _render_overview()

    with users_tab:
        _render_users()

    with datasets_tab:
        _render_datasets()