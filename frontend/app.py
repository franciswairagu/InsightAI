
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import streamlit_shadcn_ui as ui

from frontend.components.theme import apply_custom_theme
from frontend.components.dataset_view import render_dataset_view
from frontend.components.ask_view import render_ask_view
from frontend.components.dashboard_view import render_dashboard
from frontend.components.history_view import render_history_view
from frontend.components.landing_view import render_landing_page
from frontend.components.signin_view import render_signin_page
from frontend.services.auth_api import authenticate_with_google

st.set_page_config(
    page_title="InsightAI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

apply_custom_theme()


# All application pages, including public pages
pages = [
    "Landing",
    "Sign In",
    "Dashboard",
    "Datasets",
    "Ask InsightAI",
    "Query History",
]


# Restore the active page from URL or session state
url_page = st.query_params.get("page")

if url_page in pages:
    page = url_page
elif st.session_state.get("active_page") in pages:
    page = st.session_state.active_page
else:
    page = "Landing"

# Authentication protection
if not st.user.is_logged_in:
    if page not in ["Landing", "Sign In"]:
        page = "Landing"

# Synchronize page state
st.session_state.active_page = page

if st.query_params.get("page") != page:
    st.query_params["page"] = page

# Redirect authenticated users from public pages to Dashboard 
if st.user.is_logged_in and page in ["Landing", "Sign In"]:
    page = "Dashboard"
    st.session_state.active_page = page
    st.query_params["page"] = page


# Public landing page
if page == "Landing":
    render_landing_page()
    st.stop()


# Public sign-in page
if page == "Sign In":
    render_signin_page()
    st.stop()

# Backend authentication for logged-in users 
if st.user.is_logged_in and "backend_user" not in st.session_state:
    try:
        google_id_token = st.user.tokens["id"]

        auth_response = authenticate_with_google(google_id_token)

        st.session_state.backend_user = auth_response["user"]
        st.session_state.access_token = auth_response["access_token"]

        # st.success("Backend authentication successful!")
        # st.json({
        #     "user": auth_response["user"],
        #     "token_type": auth_response["token_type"],
        #     "access_token_received": auth_response["access_token"],
        # })

    except Exception as exc:
        st.error(f"Could not authenticate with InsightAI: {exc}")
        st.stop()

# Protect all application pages
if not st.user.is_logged_in:
    st.session_state.active_page = "Landing"
    st.query_params["page"] = "Landing"
    st.rerun()


# Navigation callback
def go_to(label):
    st.session_state.active_page = label
    st.query_params["page"] = label


# Application navigation
with st.container(key="topbar"):

    brand, nav = st.columns(
        [1, 2.4],
        vertical_alignment="center"
    )

    with brand:
        st.markdown(
            """
            <a href="?page=Landing" target="_self"
               style="text-decoration: none;">
                <div class="brand">
                    Insight<span>AI</span>
                </div>
            </a>
            """,
            unsafe_allow_html=True,
        )

    with nav:
        with st.container(
            key="nav",
            horizontal=True,
            horizontal_alignment="right",
            gap="small"
        ):

            for index, label in enumerate(pages[2:]):
                ui.button(
                    label,
                    key=f"nav_{index}",
                    variant=(
                        "default"
                        if page == label
                        else "outline"
                    ),
                    on_click=lambda label=label: go_to(label),
                )

            st.button(
                "Sign out",
                key="logout_button",
                on_click=st.logout
            )


# Application page routing
if page == "Dashboard":
    render_dashboard()

elif page == "Datasets":
    render_dataset_view()

elif page == "Ask InsightAI":
    render_ask_view()

elif page == "Query History":
    render_history_view()