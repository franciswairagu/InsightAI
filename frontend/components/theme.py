
import streamlit as st


def apply_custom_theme():
    st.markdown(
        """
        <style>
        /* Main background */
        .stApp {
            background-color: #FFFFFF;
        }

        /* Headings */
        h1, h2, h3, h4 {
            color: #101F3C !important;
        }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background-color: #101F3C;
        }

        [data-testid="stSidebar"] * {
            color: #FFFFFF !important;
        }

        /* Buttons */
        .stButton > button {
            background-color: #FF2D8D;
            color: #FFFFFF;
            border: 1px solid #FF2D8D;
            border-radius: 8px;
            font-weight: 600;
        }

        .stButton > button:hover {
            background-color: #E91E78;
            border-color: #E91E78;
            color: #FFFFFF;
        }

        /* Success messages */
        [data-testid="stAlert"][kind="success"] {
            background-color: #E8F7EF;
            border: 1px solid #A7E3C1;
        }

        [data-testid="stAlert"][kind="success"] p {
            color: #14532D !important;
        }

        /* Error messages */
        [data-testid="stAlert"][kind="error"] p {
            color: #991B1B !important;
        }

        /* Metric cards */
        [data-testid="stMetric"] {
            background-color: #F2F5FA;
            padding: 16px;
            border-radius: 10px;
        }

        [data-testid="stMetricLabel"],
        [data-testid="stMetricValue"] {
            color: #101F3C;
        }

        /* Inputs */
        input, textarea {
            color: #101F3C !important;
            background-color: #FFFFFF !important;
        }

        /* Dividers */
        hr {
            border-color: #E5EAF2;
        }
        </style>
        """,
        unsafe_allow_html=True
    )
