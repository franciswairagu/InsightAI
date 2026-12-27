# InsightAI

**Ask questions about your data. Get insights, not just queries.**

InsightAI is an AI-powered business intelligence platform that helps users explore datasets, understand patterns, and extract insights using natural language.

Users can upload CSV and Excel files, inspect dataset structures, explore data quality statistics, and ask questions without writing SQL manually.

Powered by FastAPI, PostgreSQL, and Google's Gemini API, InsightAI translates natural-language questions into SQL, validates generated queries, executes supported read-only operations, and presents results through an interactive Streamlit interface.

The goal is to make data analysis more accessible by combining AI-assisted querying with practical data exploration and visualization tools.

---

## Features

### Dataset Management
- **CSV Upload:** Upload CSV datasets for analysis.
- **Excel Upload:** Support for `.xlsx` and `.xls` files.
- **File Validation:** Validate uploaded files, formats, and structures before storage.
- **20 MB Upload Limit:** Support uploads of files up to 20 MB.
- **Dynamic Data Storage:** Automatically create PostgreSQL tables for uploaded datasets.
- **Dataset Metadata:** Store dataset information, column mappings, inferred data types, and upload timestamps.
- **Dataset Overview:** Browse uploaded datasets and view record counts, column counts, and processing status.
- **Dataset Deletion:** Permanently delete datasets, their associated PostgreSQL tables, metadata, and query history.

### Data Exploration and Profiling
- **Dataset Profiles:** Explore descriptive statistics and dataset characteristics.
- **Summary Statistics:** Examine measures such as mean, median, standard deviation, minimum, maximum, and other statistical indicators.
- **Data Quality Analysis:** Identify missing values, duplicate records, and completeness issues.
- **Outlier Analysis:** Identify potential outliers in numerical data.
- **Schema Inspection:** Explore database table structures, column names, and inferred data types.

### AI-Powered Analytics
- **Natural-Language Questions:** Ask questions about datasets using everyday language.
- **AI SQL Generation:** Use Google's Gemini API to translate questions into SQL.
- **SQL Validation:** Validate generated SQL using SQLGlot before execution.
- **Read-Only Query Execution:** Execute supported queries against PostgreSQL.
- **Results and Insights:** Present query results in an accessible format.
- **Visualizations:** Generate charts based on query results.
- **Query History:** Save and revisit previous questions, generated SQL, results, and visualizations.

### User Interface and Deployment
- **Interactive Dashboard:** Explore dataset information and analytical insights.
- **Modern UI:** A customized interface using Streamlit and streamlit-shadcn-ui.
- **REST API:** FastAPI backend with documented endpoints.
- **Database Migrations:** Manage database schema changes using Alembic.
- **Docker Support:** Run the frontend, backend, and PostgreSQL database using Docker Compose.

---

## Architecture

InsightAI uses a frontend-backend architecture.

```text
                    USER
                      |
                      v
             STREAMLIT FRONTEND
                      |
                      | HTTP / REST API
                      v
               FASTAPI BACKEND
                      |
          +-----------+-----------+
          |           |           |
          v           v           v
      POSTGRESQL   GEMINI API   DATA SERVICES
          |           |           |
          v           v           v
     DATA STORAGE  SQL GENERATION  PROFILING
          |           |
          v           v
     QUERY EXECUTION <--- SQL VALIDATION
          |
          v
    RESULTS & VISUALIZATIONS
          |
          v
      STREAMLIT UI
```

### Technology Stack

| Component | Technology |
|---|---|
| Frontend | Streamlit |
| UI components | streamlit-shadcn-ui |
| Backend | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| AI integration | Google Gemini API |
| SQL validation | SQLGlot |
| Data processing | Pandas |
| Excel processing | openpyxl, xlrd |
| Containerization | Docker |
| Language | Python 3.12 |

---

## Project Structure

```text
InsightAI/
│
├── backend/
│   └── app/
│       ├── api/
│       │   └── routes/
│       ├── core/
│       ├── database/
│       │   ├── base.py
│       │   ├── connection.py
│       │   ├── session.py
│       │   ├── dataset_models.py
│       │   └── query_models.py
│       ├── schemas/
│       ├── services/
│       └── main.py
│
├── frontend/
│   ├── components/
│   │   ├── landing_view.py
│   │   ├── dashboard_view.py
│   │   ├── dataset_view.py
│   │   ├── profile_view.py
│   │   ├── ask_view.py
│   │   ├── history_view.py
│   │   └── theme.py
│   ├── api_client.py
│   └── app.py
│
├── migrations/
│   └── versions/
│
├── .streamlit/
│   └── config.toml
│
├── Dockerfile.backend
├── Dockerfile.frontend
├── docker-compose.yml
├── .dockerignore
├── .gitignore
├── alembic.ini
├── requirements.txt
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.12
- PostgreSQL
- Docker Engine and Docker Compose (for containerized deployment)
- Google Gemini API key

### 1. Clone the repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd InsightAI
```

### 2. Create a virtual environment

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
DATABASE_URL=postgresql+psycopg://USERNAME:PASSWORD@localhost:5432/insightai

SECRET_KEY=your_secret_key

GEMINI_API_KEY=your_gemini_api_key

CORS_ORIGINS=http://localhost:8501
```

Use your own database credentials and API key.

**Never commit `.env` or expose API keys in source code.**

### 5. Set up the database

Create a PostgreSQL database named `insightai`, then apply migrations:

```bash
alembic upgrade head
```

### 6. Run the backend

From the project root:

```bash
python -m uvicorn backend.app.main:app --reload
```

Backend:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

### 7. Run the frontend

Open another terminal, activate the virtual environment, and run:

```bash
streamlit run frontend/app.py
```

Frontend:

```text
http://localhost:8501
```

---

## Running with Docker

InsightAI can also run as a multi-container application.

### 1. Configure Docker environment variables

Ensure your `.env` file contains:

```env
POSTGRES_DB=insightai
POSTGRES_USER=insightai
POSTGRES_PASSWORD=your_database_password

DOCKER_DATABASE_URL=postgresql+psycopg://insightai:your_database_password@db:5432/insightai

GEMINI_API_KEY=your_gemini_api_key
SECRET_KEY=your_secret_key
```

Use matching credentials in the database URL and PostgreSQL configuration.

### 2. Build the containers

```bash
sudo docker-compose build
```

### 3. Start the application

```bash
sudo docker-compose up -d
```

### 4. Check container status

```bash
sudo docker-compose ps
```

### 5. View logs

```bash
sudo docker-compose logs -f backend
```

Or:

```bash
sudo docker-compose logs -f frontend
```

### 6. Stop the application

```bash
sudo docker-compose down
```

The PostgreSQL database uses a persistent Docker volume. Stopping the containers does not normally delete stored database data.

**Important:** Avoid `docker-compose down -v` unless you intentionally want to remove the database volume and its contents.

---

## How It Works

### 1. Dataset Upload

Users upload CSV or Excel files through the Streamlit interface.

The backend validates and processes the uploaded file, identifies its columns and data types, and creates a corresponding PostgreSQL table under the `uploaded_data` schema.

Dataset metadata and column information are stored separately.

### 2. Data Profiling

InsightAI analyzes uploaded datasets and generates descriptive statistics and data quality information.

Users can explore:
- Numerical summary statistics.
- Missing values.
- Duplicate records.
- Potential outliers.
- Dataset dimensions and column information.

### 3. Natural-Language Questions

Users select a dataset and submit questions such as:

```text
How many records are in this dataset?
```

```text
What is the average sales value?
```

```text
Which product has the highest quantity?
```

### 4. AI SQL Generation

The backend sends relevant dataset schema information and the user's question to Gemini.

Gemini generates a SQL query based on the available dataset.

### 5. SQL Validation and Execution

Generated SQL is parsed and validated using SQLGlot before execution.

The application is designed to restrict generated queries to supported read-only operations.

Valid queries are executed against PostgreSQL, and their results are returned to the frontend.

### 6. Results and Visualization

InsightAI presents query results and generates appropriate visualizations to help users understand their data.

Query history allows users to revisit previous analyses, including their questions, SQL queries, results, and visualizations.

### 7. Dataset Management

Users can browse uploaded datasets, inspect their profiles and database schemas, and permanently delete datasets they no longer need.

Deletion removes the associated physical PostgreSQL table, metadata, and query history.

---

## API Overview

The backend exposes versioned REST endpoints under:

```text
/api/v1/
```

Core functionality includes:

| Functionality | Method | Endpoint |
|---|---|---|
| Upload dataset | POST | `/api/v1/datasets/upload` |
| List datasets | GET | `/api/v1/datasets` |
| Dataset details | GET | `/api/v1/datasets/{dataset_id}` |
| Delete dataset | DELETE | `/api/v1/datasets/{dataset_id}` |
| Dataset schema | GET | `/api/v1/datasets/{dataset_id}/schema` |
| Dataset profile | GET | `/api/v1/datasets/{dataset_id}/profile` |
| Ask a question | POST | `/api/v1/datasets/{dataset_id}/query` |
| Query history | GET | `/api/v1/datasets/{dataset_id}/queries` |

For complete endpoint definitions, visit `/docs` while the backend is running.

---

## Security Considerations

- Keep API keys and database credentials in environment variables.
- Never commit `.env` files.
- Validate uploaded files before processing.
- Enforce upload size limits.
- Restrict generated SQL to supported read-only operations.
- Validate SQL before execution.
- Avoid exposing database credentials to the frontend.
- Use authentication and authorization before exposing the application publicly.
- Apply appropriate database permissions and connection security.
- Use encrypted connections when connecting to external databases.

---

## Current Development Status

InsightAI is under active development.

The core application currently includes:

- CSV and Excel dataset ingestion.
- Dynamic PostgreSQL table creation.
- Dataset metadata and schema management.
- Dataset deletion.
- AI-assisted SQL generation using Gemini.
- SQL validation and query execution.
- Data profiling and statistical summaries.
- Data quality analysis.
- Query visualizations.
- Query history.
- Docker-based application deployment.

Development is focused on improving reliability, usability, and preparing the platform for broader use.

---

## Future Improvements

### Data Connectivity
- **Direct Database Connections:** Allow users to connect external databases directly to InsightAI instead of uploading files.
- Support PostgreSQL, MySQL, and Microsoft SQL Server.
- Securely store and manage database connection credentials.
- Provide database, schema, and table discovery.
- Support multiple database connections per workspace.
- Implement read-only database access by default.
- Enable AI-powered querying against connected databases.

### Analytics and Reporting
- Interactive dashboards with customizable charts.
- Export query results to CSV and Excel.
- More advanced visualizations.
- Scheduled reports and automated insights.
- Improved AI-generated explanations and recommendations.
- Query optimization and caching.

### Platform and Infrastructure
- User authentication and workspace management.
- Role-based access control.
- Improved multi-user support.
- Background processing for large datasets.
- Production-ready deployment and monitoring.
- Improved automated testing and CI/CD.

---

## Contributing

Contributions, suggestions, and feedback are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Test your changes.
5. Submit a pull request.

---
