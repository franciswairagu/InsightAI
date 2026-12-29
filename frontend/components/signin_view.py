
import streamlit as st
from pathlib import Path


def render_signin_page():
    """Render the Nexora authentication page."""

    st.html("""
    <style>
    .stApp [data-testid="stMainBlockContainer"] {
        max-width: 560px;
    }

    .signin-logo {
        font-size: 39px;
        font-weight: 800;
        letter-spacing: -1.2px;
        color: #E8ECF5;
        text-align: center;
        margin: 32px 0 12px;
    }

    .signin-logo span,
    .signin-footer span {
        color: #FF2D8D;
    }

    .st-key-signin_card {
        background: #131D33;
        border: 1px solid #26334F;
        border-radius: 20px;
        padding: 36px 32px 24px;
        box-shadow: 0 18px 45px rgba(0,0,0,.35);
    }

    .signin-heading {
        text-align: center;
    }

    .stApp .signin-heading h1 {
        color: #E8ECF5;
        font-size: 28px;
        font-weight: 800;
        letter-spacing: -1px;
        padding: 0;
        margin: 0 0 10px;
    }

    .stApp .signin-heading p {
        color: #9AA6BF;
        font-size: 15px;
        line-height: 1.7;
        margin: 0 0 8px;
    }

    .signin-note {
        color: #9AA6BF;
        font-size: 12px;
        text-align: center;
    }

    .signin-footer {
        border-top: 1px solid #26334F;
        margin-top: 40px;
        padding-top: 24px;
        text-align: center;
        color: #9AA6BF;
    }

    .signin-footer strong {
        color: #E8ECF5;
        font-size: 15px;
    }

    .stApp .signin-footer p {
        color: #9AA6BF;
        font-size: 13px;
        line-height: 1.7;
        margin: 8px 0 12px;
    }

    .signin-footer small {
        font-size: 12px;
    }
    </style>
    """)

    brand_logo = Path(__file__).resolve().parent.parent / "assets" / "brand" / "nexora-logo-light.svg"
    st.image(
        str(brand_logo),
        width=180,
    )

    with st.container(key="signin_card"):

        st.html("""
        <div class="signin-heading">
            <h1>Discover what comes next.</h1>
            <p>
                AI-powered data intelligence for better business decisions.
                Sign in with Google to connect with your data.
            </p>
        </div>
        """)

        if st.user.is_logged_in:
            st.info("Completing your Nexora sign-in...")

        else:
            if st.button(
                "🌐 Continue with Google",
                icon=":material/login:",
                type="primary",
                width="stretch",
                key="google_signin",
            ):
                st.login()

            st.html(
                '<div class="signin-note">'
                'Secure authentication powered by Google.'
                '</div>'
            )

        if st.button(
            "← Go back home",
            type="tertiary",
            width="stretch",
            key="back_home",
        ):
            st.session_state.active_page = "Landing"
            st.query_params["page"] = "Landing"
            st.rerun()

    st.html("""
    <div class="signin-footer">
        <strong><span style="color:#FFFFFF;">NEX</span><span style="color:#FF2D8D;">ORA</span></strong>
        <p>
            An AI-powered business intelligence platform that turns raw datasets
            into actionable insights through natural-language queries, automated
            profiling and interactive visualization.
        </p>
        <small>© 2026 Nexora. All rights reserved.</small>
    </div>
    """)