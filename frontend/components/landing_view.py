from textwrap import dedent
import streamlit as st
from pathlib import Path


def render_landing_page():
    """Render the public Nexora landing page."""

    st.html(
        dedent("""
        <style>
        .stApp [data-testid="stMainBlockContainer"] { max-width: 1184px; }

        .landing-wrapper {
            max-width: 1120px;
            margin: 0 auto;
        }

        .landing-brand {
            font-size: 40px;
            font-weight: 800;
            color: #E8ECF5;
            letter-spacing: -1.2px;
            margin-bottom: 75px;
        }

        .landing-brand span {
            color: #FF2D8D;
        }

        .hero {
            background: linear-gradient(135deg, #0E1A33 0%, #192B50 100%);
            border-radius: 24px;
            padding: 76px 65px;
            color: white;
            position: relative;
            overflow: hidden;
            margin-bottom: 65px;
        }

        .hero-tag {
            display: inline-block;
            color: #FF8FBE;
            background: rgba(255,45,141,0.13);
            border: 1px solid rgba(255,45,141,0.3);
            border-radius: 30px;
            padding: 8px 15px;
            font-size: 13px;
            font-weight: 600;
            margin-bottom: 25px;
        }

        .stApp .hero h1 {
            font-size: clamp(38px, 5vw, 58px);
            line-height: 1.12;
            letter-spacing: -2px;
            font-weight: 800;
            color: white;
            max-width: 680px;
            margin-bottom: 22px;
        }

        .stApp .hero h1 span {
            color: #FF2D8D;
        }

        .stApp .hero p {
            font-size: 17px;
            line-height: 1.8;
            color: #D3DCEC;
            max-width: 590px;
            margin-bottom: 0;
        }

        .hero-note {
            color: #AEBBD1;
            font-size: 13px;
            margin-top: 18px;
        }

        .landing-section-title {
            font-size: 31px;
            font-weight: 800;
            letter-spacing: -1px;
            color: #E8ECF5;
            text-align: center;
            margin-bottom: 12px;
        }

        .landing-section-subtitle {
            text-align: center;
            color: #9AA6BF;
            font-size: 16px;
            margin-bottom: 38px;
        }

        .feature-card {
            background: #131D33;
            border: 1px solid #26334F;
            border-radius: 17px;
            padding: 25px;
            min-height: 190px;
            margin-bottom: 16px;
        }

        .feature-icon {
            background: rgba(255,45,141,0.14);
            width: 45px;
            height: 45px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 12px;
            font-size: 22px;
            margin-bottom: 17px;
        }

        .stApp .feature-card h3 {
            color: #E8ECF5;
            font-size: 17px;
            font-weight: 750;
            margin-bottom: 9px;
        }

        .stApp .feature-card p {
            color: #9AA6BF;
            font-size: 14px;
            line-height: 1.65;
            margin: 0;
        }

        .step-card {
            text-align: center;
            padding: 25px 18px;
        }

        .step-number {
            background: #D91A73;
            color: white;
            border-radius: 50%;
            width: 42px;
            height: 42px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 17px;
            font-weight: 700;
        }

        .stApp .step-card h3 {
            color: #E8ECF5;
            font-size: 17px;
            font-weight: 750;
        }

        .stApp .step-card p {
            color: #9AA6BF;
            font-size: 14px;
            line-height: 1.6;
        }

        .landing-footer {
            border-top: 1px solid #26334F;
            padding: 25px 0;
            margin-top: 65px;
            color: #9AA6BF;
            font-size: 13px;
        }

        @media (max-width: 700px) {
            .hero {
                padding: 42px 25px;
            }

            .landing-brand {
                margin-bottom: 40px;
            }
        }
        </style>
        """),
    )

    brand_logo = Path(__file__).resolve().parent.parent / "assets" / "brand" / "nexora-logo-light.svg"
    st.image(
        str(brand_logo),
        width=180,
    )

    st.html(
        dedent("""
        <div class="landing-wrapper">
            <div class="hero">
                <div class="hero-tag">
                    ✦ AI-POWERED DATA INTELLIGENCE
                </div>

                <h1>
                    Discover what
                    <span>comes next.</span>
                </h1>

                <p>
                    Stop struggling with spreadsheets and complex queries.
                    Upload your data, ask questions in plain English, and
                    uncover insights that help you make smarter decisions.
                </p>

                <div class="hero-note">
                    No SQL expertise required. Just bring your data.
                </div>
            </div>
        </div>
        """),
    )

    # Landing page navigation 
    def go_to_signin():
        st.session_state.active_page = "Sign In"
        st.query_params["page"] = "Sign In"

    _, button_col, _ = st.columns([1, 2, 1])

    with button_col:
        get_started, sign_in = st.columns(2, gap="medium")

        with get_started:
            if st.button(
                "Get Started →",
                type="primary",
                width="stretch",
                key="landing_get_started",
            ):
                st.session_state.active_page = "Sign In"
                st.query_params["page"] = "Sign In"
                st.rerun()

        with sign_in:
            if st.button(
                "Sign In",
                type="secondary",
                width="stretch",
                key="landing_sign_in",
            ):
                st.session_state.active_page = "Sign In"
                st.query_params["page"] = "Sign In"
                st.rerun()

    st.html("<br><br>")

    st.html(
        dedent("""
        <div class="landing-section-title">
            Everything you need to understand your data
        </div>
        <div class="landing-section-subtitle">
            Powerful analytics, made simple through AI.
        </div>
        """),
    )

    features = [
        (
            "📂",
            "Upload your data",
            "Bring your datasets into Nexora and prepare them for intelligent analysis.",
        ),
        (
            "💬",
            "Ask in plain English",
            "Ask questions about your data without having to write SQL queries yourself.",
        ),
        (
            "⚡",
            "AI-powered analysis",
            "Transform natural-language questions into validated database queries.",
        ),
        (
            "📊",
            "Discover insights",
            "Explore query results, data profiles, and visualizations to understand your information.",
        ),
        (
            "🧹",
            "Understand data quality",
            "Identify missing values, duplicates, and other data-quality issues.",
        ),
        (
            "🕘",
            "Track your analysis",
            "Revisit previous questions and results through your query history.",
        ),
    ]

    for start in range(0, len(features), 3):
        columns = st.columns(3)

        for col, feature in zip(columns, features[start:start + 3]):
            icon, title, description = feature

            with col:
                st.html(
                    f"""
                    <div class="feature-card">
                        <div class="feature-icon">{icon}</div>
                        <h3>{title}</h3>
                        <p>{description}</p>
                    </div>
                    """,
                )

    st.html("<br><br>")

    st.html(
        dedent("""
        <div class="landing-section-title">
            From raw data to real insights
        </div>
        <div class="landing-section-subtitle">
            Three simple steps to get started.
        </div>
        """),
    )

    steps = [
        ("01", "Upload", "Upload a CSV dataset you want to explore."),
        ("02", "Ask", "Ask Nexora questions about your data."),
        ("03", "Discover", "Explore results and uncover useful insights."),
    ]

    columns = st.columns(3)

    for col, (number, title, description) in zip(columns, steps):
        with col:
            st.html(
                f"""
                <div class="step-card">
                    <div class="step-number">{number}</div>
                    <h3>{title}</h3>
                    <p>{description}</p>
                </div>
                """,
            )

    st.html(
        dedent("""
        <div class="landing-footer">
            <strong><span style="color:#FFFFFF;">NEX</span><span style="color:#FF2D8D;">ORA</span></strong>
            &nbsp; · &nbsp; Turn your data into decisions.
            <span style="float:right;">AI-powered analytics</span>
        </div>
        """),
    )