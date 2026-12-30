import time
import jwt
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
from frontend.components.admin_view import render_admin_view


# Page configuration
st.set_page_config(
    page_title="Nexora — Discover what comes next.",
    page_icon="frontend/assets/brand/nexora-favicon.svg",
    layout="wide",
    initial_sidebar_state="collapsed",
)

apply_custom_theme()

# Validate Google ID token expiry
def google_token_is_expired():
    if not st.user.is_logged_in:
        return False

    token = st.user.tokens.get("id")

    if not token:
        return True

    try:
        claims = jwt.decode(
            token,
            options={
                "verify_signature": False,
                "verify_exp": False,
                "verify_iat": False,
                "verify_aud": False
            },
        )

        expiry = claims.get("exp")

        if expiry is None:
            return True

        return int(expiry) <= int(time.time())

    except (jwt.PyJWTError, TypeError, ValueError):
        return True

# Remove stale Google authentication sessions
if google_token_is_expired():
    st.session_state.pop("access_token", None)
    st.session_state.pop("backend_user", None)

    st.logout()
    st.stop()


# Page definitions
pages = [
    "Landing",
    "Sign In",
    "Dashboard",
    "Datasets",
    "Ask Nexora",
    "Query History",
]

backend_user = st.session_state.get("backend_user") or {}

if backend_user.get("role") == "admin":
    pages.append("Admin")

protected_pages = [
    "Dashboard",
    "Datasets",
    "Ask Nexora",
    "Query History",
    "Admin"
]


# Authentication helpers

def is_backend_authenticated():
    return bool(
        st.session_state.get("access_token")
        and st.session_state.get("backend_user")
    )


def clear_backend_session():
    st.session_state.pop("access_token", None)
    st.session_state.pop("backend_user", None)


def go_to(label):
    st.session_state.active_page = label
    st.query_params["page"] = label


def sign_out():
    clear_backend_session()
    st.session_state.active_page = "Landing"
    st.query_params["page"] = "Landing"
    st.logout()


# Restore active page
url_page = st.query_params.get("page")

if url_page in pages:
    page = url_page
elif st.session_state.get("active_page") in pages:
    page = st.session_state.active_page
else:
    page = "Landing"

# Backend authentication state
def is_backend_authenticated():
    return bool(
        st.session_state.get("access_token")
        and st.session_state.get("backend_user")
    )

# Google to Nexora authentication
# If Google login has succeeded but Nexora has not
# authenticated the user, exchange the Google token now.
#
# This runs BEFORE rendering public pages so the user
# is never left waiting on a second Dashboard button.

if st.user.is_logged_in and not is_backend_authenticated():

    try:
        google_id_token = st.user.tokens.get("id")

        if not google_id_token:
            raise ValueError("Google ID token is unavailable.")

        auth_response = authenticate_with_google(google_id_token)

        st.session_state.backend_user = auth_response["user"]
        st.session_state.access_token = auth_response["access_token"]

        # Successful authentication: go directly to Dashboard.
        st.session_state.active_page = "Dashboard"
        st.query_params["page"] = "Dashboard"

        st.rerun()

    except Exception as exc:
        st.session_state.pop("backend_user", None)
        st.session_state.pop("access_token", None)

        st.error(
            "Nexora could not complete authentication. "
            "Please sign in again."
        )

        print(
            f"Backend authentication failed: "
            f"{type(exc).__name__}: {exc}"
        )

        st.stop()

# Page protection
if page in protected_pages and not is_backend_authenticated():

    page = "Sign In" if st.user.is_logged_in else "Landing"

# Redirect authenticated users
if is_backend_authenticated() and page in ["Landing", "Sign In"]:
    page = "Dashboard"

# Synchronize page state
st.session_state.active_page = page

if st.query_params.get("page") != page:
    st.query_params["page"] = page

# Public pages
if page == "Landing":
    render_landing_page()
    st.stop()

if page == "Sign In":
    render_signin_page()
    st.stop()

# Final protection
if not is_backend_authenticated():
    st.session_state.active_page = "Sign In"
    st.query_params["page"] = "Sign In"
    st.rerun()



# Application navigation

with st.container(key="topbar"):

    brand, nav = st.columns(
        [1, 2.4],
        vertical_alignment="center",
    )

    with brand:
        brand_logo = Path(__file__).resolve().parent / "assets" / "brand" / "nexora-logo-light.svg"
        st.image(
            str(brand_logo),
            width=180,
        )

    with nav:
        with st.container(
            key="nav",
            horizontal=True,
            horizontal_alignment="right",
            gap="small",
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
                on_click=sign_out,
            )


# Protected application pages

if page == "Dashboard":
    render_dashboard()

elif page == "Datasets":
    render_dataset_view()

elif page == "Ask Nexora":
    render_ask_view()

elif page == "Query History":
    render_history_view()

elif page == "Admin":
    render_admin_view()