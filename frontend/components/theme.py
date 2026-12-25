import streamlit as st


def apply_custom_theme():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        :root {
            --navy: #0E1A33;
            --pink: #FF2D8D;
            --pink-dark: #D91A73;
            --ink: #16213A;
            --muted: #5F6B85;
            --line: #E4E8F0;
            --canvas: #F7F8FB;
            --card: #FFFFFF;
        }

        .stApp { background: var(--canvas); }
        .stApp, .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label,
        .stApp input, .stApp textarea, .stApp button {
            font-family: 'Inter', -apple-system, 'Segoe UI', sans-serif !important;
        }
        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stMainBlockContainer"] {
            max-width: 1440px;
            padding: 2.5rem 2.5rem 4rem;
            width:100%;
        }

        /* Type */
        .stApp h1, .stApp h2, .stApp h3 { color: var(--ink); letter-spacing: -0.022em; }
        .stApp h1 { font-size: 2rem; font-weight: 700; padding-bottom: .25rem; }
        .stApp h2 { font-size: 1.2rem; font-weight: 600; }
        .stApp h3 { font-size: 1.05rem; font-weight: 600; }
        .stApp p, .stApp label { color: var(--ink); }
        [data-testid="stCaptionContainer"] p { color: var(--muted); font-size: .95rem; }
        hr { border-color: var(--line) !important; margin: 1rem 0 !important; }

        /* Top bar: brand and navigation in one card */
        .st-key-topbar {
            background: var(--navy);
            border-radius: 16px;
            padding: .8rem 1.1rem;
            margin-bottom: 1.75rem;
            box-shadow: 0 10px 30px rgba(14,26,51,.16);
        }
        .stApp .brand { color: #fff; font-size: 1.3rem; font-weight: 700; letter-spacing: -.03em; white-space: nowrap; }
        .brand span { color: var(--pink); }

        .st-key-topbar .stButton > button {
            background: transparent;
            border: 0;
            border-radius: 9px;
            min-height: 2.4rem;
            white-space: nowrap;
        }
        .st-key-topbar .stButton > button p,
        .st-key-topbar .stButton > button span { color: #AEB9D0; font-size: .875rem; font-weight: 500; }
        .st-key-topbar .stButton > button:hover { background: rgba(255,255,255,.07); }
        .st-key-topbar .stButton > button:hover p,
        .st-key-topbar .stButton > button:hover span { color: #fff; }
        .st-key-topbar .stButton > button[kind="primary"] {
            background: rgba(255,255,255,.11);
            box-shadow: inset 0 -2px 0 var(--pink);
        }
        .st-key-topbar .stButton > button[kind="primary"] p { color: #fff; }
        .st-key-topbar .stButton > button[kind="primary"] span { color: var(--pink); }

        .st-key-topbar [data-testid="stMarkdownContainer"]:has(.brand) { margin: 0; }
        .stApp .brand { line-height: 2.4rem; }
        [data-testid="stCaptionContainer"] { opacity: 1; }

        /* Page buttons */
        .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
            border-radius: 10px;
            min-height: 2.75rem;
            transition: background .15s, border-color .15s;
        }
        [data-testid="stMain"] button[kind^="primary"] { background: var(--pink-dark); border-color: var(--pink-dark); }
        [data-testid="stMain"] button[kind^="primary"]:hover { background: #B9145F; border-color: #B9145F; }
        [data-testid="stMain"] button[kind^="primary"] p { color: #fff; font-weight: 600; }
        .st-key-topbar button[kind="primary"] { background: rgba(255,255,255,.11) !important; }

        /* Cards */
        [data-testid="stForm"], [data-testid="stMetric"], [data-testid="stExpander"] details {
            background: var(--card);
            border: 1px solid var(--line);
            border-radius: 16px;
            box-shadow: 0 1px 2px rgba(14,26,51,.04), 0 8px 24px rgba(14,26,51,.05);
        }
        [data-testid="stForm"] { padding: 1.5rem; }
        [data-testid="stMetric"] { padding: 1.25rem 1.4rem; }
        [data-testid="stMetricLabel"] p { color: var(--muted); }
        [data-testid="stMetricValue"] { color: var(--ink); font-weight: 700; }
        [data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }
        [data-testid="stAlert"] { border-radius: 12px; }

        /* Inputs */
        [data-baseweb="select"] > div, [data-baseweb="textarea"], [data-baseweb="input"] {
            background: var(--card);
            border: 1px solid var(--line);
            border-radius: 10px;
        }
        [data-baseweb="textarea"]:focus-within, [data-baseweb="input"]:focus-within,
        [data-baseweb="select"] > div:focus-within {
            border-color: var(--pink);
            box-shadow: 0 0 0 3px rgba(255,45,141,.14);
        }
        input, textarea { color: var(--ink) !important; background: transparent !important; }

        @media (max-width: 768px) {
            [data-testid="stMainBlockContainer"] { padding: 3.5rem 1rem 3rem; }
        }


        /* Dashboard welcome section */
        .st-key-dashboard_hero {
            background: linear-gradient(115deg, #0E1A33 0%, #192C50 100%);
            border-radius: 18px;
            padding: 1.8rem 2rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 12px 30px rgba(14, 26, 51, .13);
        }

        .st-key-dashboard_hero .dashboard-eyebrow {
            color: #FF8DBD;
            font-size: .7rem;
            font-weight: 700;
            letter-spacing: .13em;
            margin-bottom: .65rem;
        }

        .st-key-dashboard_hero .dashboard-welcome-title {
            color: #FFFFFF;
            font-size: 1.85rem;
            font-weight: 700;
            letter-spacing: -.04em;
            line-height: 1.2;
            margin-bottom: .55rem;
        }

        .st-key-dashboard_hero .dashboard-welcome-title span {
            color: #FF2D8D;
        }

        .st-key-dashboard_hero .dashboard-welcome-description {
            color: #C2CCE0;
            font-size: .9rem;
            line-height: 1.6;
            max-width: 540px;
        }

        /* Dashboard KPI cards */
        [class*="st-key-dashboard_metric_"] {
            background: #FFFFFF;
            border: 1px solid #E4E8F0;
            border-radius: 15px;
            padding: 1.2rem 1.25rem;
            min-height: 135px;
            box-shadow: 0 4px 15px rgba(14, 26, 51, .035);
        }

        .metric-label {
            color: #69758D;
            font-size: .68rem;
            font-weight: 700;
            letter-spacing: .07em;
            margin-bottom: .65rem;
        }

        .metric-value {
            color: #0E1A33;
            font-size: 1.8rem;
            font-weight: 700;
            letter-spacing: -.04em;
            line-height: 1.2;
        }

        .metric-description {
            color: #8490A5;
            font-size: .76rem;
            margin-top: .55rem;
        }

        /* Dashboard section headings */
        .dashboard-section-title {
            color: #16213A;
            font-size: 1.2rem;
            font-weight: 700;
            letter-spacing: -.025em;
            margin-bottom: .2rem;
        }

        .dashboard-section-description {
            color: #748098;
            font-size: .84rem;
            margin-bottom: 1rem;
        }

        .dashboard-section-gap {
            height: 1.5rem;
        }

        /* Data quality card */
        .st-key-dashboard_quality_card {
            background: #FFFFFF;
            border: 1px solid #E4E8F0;
            border-radius: 15px;
            padding: 1.4rem;
            min-height: 190px;
            box-shadow: 0 4px 15px rgba(14, 26, 51, .035);
        }

        .quality-score {
            color: #0E1A33;
            font-size: 2.4rem;
            font-weight: 700;
            letter-spacing: -.05em;
            margin: .5rem 0 1rem;
        }

        .st-key-dashboard_quality_card [data-testid="stProgressBar"] > div > div {
            background-color: #FF2D8D;
        }

        .st-key-dashboard_quality_table {
            background: #FFFFFF;
            border: 1px solid #E4E8F0;
            border-radius: 15px;
            padding: .75rem;
            min-height: 190px;
        }

        /* Recent dataset table */
        .st-key-dashboard_recent_datasets {
            background: #FFFFFF;
            border: 1px solid #E4E8F0;
            border-radius: 15px;
            padding: .65rem;
            box-shadow: 0 4px 15px rgba(14, 26, 51, .035);
        }

        /* Dashboard expanders */
        .stApp [data-testid="stExpander"] {
            margin-bottom: .55rem;
        }

        @media (max-width: 768px) {
            .st-key-dashboard_hero {
                padding: 1.3rem;
            }

            .st-key-dashboard_hero .dashboard-welcome-title {
                font-size: 1.45rem;
            }

            .metric-value {
                font-size: 1.45rem;
            }
        }

        /* Hide Streamlit's Deploy button */
        [data-testid="stAppDeployButton"] {
            display: none !important;
        }


        /* Dataset workspace tabs */
        .stApp [data-testid="stTabs"] [data-baseweb="tab-list"] {
            gap: 1.5rem;
            border-bottom: 1px solid var(--line);
        }

        .stApp [data-testid="stTabs"] button[data-baseweb="tab"] {
            color: var(--muted);
            font-weight: 600;
            padding: .8rem .35rem;
        }

        .stApp [data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {
            color: var(--pink-dark);
        }

        .stApp [data-testid="stTabs"] [data-baseweb="tab-highlight"] {
            background-color: var(--pink);
        }

        /* Datasets navigation tabs */
        .stApp [data-testid="stTabs"] [data-baseweb="tab-list"] {
            display: flex;
            gap: .5rem;
            background: #0E1A33;
            padding: .55rem;
            border-radius: 12px;
            border-bottom: none;
        }

        .stApp [data-testid="stTabs"] button[data-baseweb="tab"] {
            background: transparent;
            border: none;
            border-radius: 8px;
            padding: .65rem 1.25rem;
            color: #FFFFFF !important;
            font-weight: 600;
            transition: background .2s ease;
        }

        .stApp [data-testid="stTabs"] button[data-baseweb="tab"] p {
            color: #FFFFFF !important;
            font-size: .9rem;
            font-weight: 600;
        }

        .stApp [data-testid="stTabs"] button[data-baseweb="tab"]:hover {
            background: rgba(255, 255, 255, .12);
        }

        .stApp [data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {
            background: #FF2D8D;
            color: #FFFFFF !important;
        }

        .stApp [data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] p {
            color: #FFFFFF !important;
        }

        /* Remove default Streamlit tab indicator */
        .stApp [data-testid="stTabs"] [data-baseweb="tab-highlight"] {
            background: transparent;
        }

        /* Page subtitles */
        .stApp [data-testid="stCaptionContainer"] p {
            color: #64718A;
            font-size: 1rem;
            line-height: 1.65;
            font-weight: 400;
        }

        /* Section descriptions */
        .stApp .dashboard-section-description {
            color: #64718A;
            font-size: .95rem;
            line-height: 1.55;
            margin-bottom: 1.15rem;
        }

        /* Dataset section headings */
        .stApp [data-testid="stMain"] h2 {
            font-size: 1.3rem;
            font-weight: 650;
            margin-bottom: .45rem;
        }

        .stApp [data-testid="stMain"] h3 {
            font-size: 1.12rem;
            font-weight: 650;
        }

        /* Dataset upload help and supporting text */
        .stApp [data-testid="stFileUploader"] section small {
            font-size: .85rem;
            color: #64718A;
        }

        .stApp [data-testid="stMain"] .stMarkdown p {
            line-height: 1.6;
        }


        </style>
        """,
        unsafe_allow_html=True,
    )