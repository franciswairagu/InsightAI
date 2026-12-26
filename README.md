# InsightAI

**Ask questions about your data. Get insights, not just queries.**

InsightAI is an AI-powered business intelligence platform that allows users to upload CSV datasets, explore their data, and ask questions in natural language. It translates questions into SQL, executes validated queries against PostgreSQL, and presents results in a user-friendly interface.

The goal is to make data analysis more accessible by allowing users to interact with their datasets without needing to write SQL manually.

---

## Features

- **CSV Upload:** Upload CSV datasets and register their metadata.
- **Dynamic Data Storage:** Store uploaded datasets in dynamically generated PostgreSQL tables.
- **Dataset Management:** Browse uploaded datasets and inspect their schemas.
- **AI-Powered Questions:** Ask natural-language questions about your data.
- **SQL Generation:** Use Google's Gemini API to translate questions into SQL.
- **SQL Validation:** Validate generated SQL before execution.
- **Query Execution:** Execute supported read-only queries against PostgreSQL.
- **Data Profiling:** Explore dataset statistics, missing values, completeness, and duplicate records.
- **Visualizations:** Generate visual representations of query results.
- **Query History:** Review previous questions and their results.
- **Docker Support:** Run the application and its database using Docker Compose.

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
          +--------+--------+
          |                 |
          v                 v
     POSTGRESQL          GEMINI API
          |                 |
          v                 v
    DATA STORAGE       SQL GENERATION
          |
          v
    QUERY EXECUTION
          |
          v
    RESULTS & INSIGHTS
          |
          v
      FRONTEND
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
│       │   └── v1/
│       ├── core/
│       ├── db/
│       ├── models/
│       ├── schemas/
│       ├── services/
│       └── main.py
│
├── frontend/
│   ├── components/
│   │   ├── dashboard_view.py
│   │   ├── dataset_view.py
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
- PostgreSQL (for local development)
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

Use your own database credentials and API key. Never commit `.env` or expose API keys in source code.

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

Backend API:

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

Ensure your `.env` file contains the Docker database configuration:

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

Users upload CSV files through the Streamlit interface.

The backend processes the uploaded file, identifies its columns and data types, and creates a corresponding PostgreSQL table under the `uploaded_data` schema.

Dataset metadata and column information are stored separately.

### 2. Natural-Language Questions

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

### 3. AI SQL Generation

The backend sends relevant dataset schema information and the user's question to Gemini.

Gemini generates a SQL query based on the available dataset.

### 4. SQL Validation and Execution

Generated SQL is validated before execution.

The application is designed to restrict generated queries to supported read-only operations.

Valid queries are executed against PostgreSQL, and their results are returned to the frontend.

### 5. Results and Visualization

InsightAI presents the query results and, where appropriate, generates visualizations to help users understand their data.

Query history allows users to revisit previous analyses.

---

## API Overview

The backend exposes versioned REST endpoints under:

```text
/api/v1/
```

Core functionality includes:

| Functionality | Endpoint |
|---|---|
| Upload dataset | `POST /api/v1/datasets/upload` |
| List datasets | `GET /api/v1/datasets` |
| Dataset schema | `GET /api/v1/datasets/{dataset_id}/schema` |
| Dataset profile | `GET /api/v1/datasets/{dataset_id}/profile` |
| Ask a question | `POST /api/v1/...` |
| Query history | `GET /api/v1/...` |

For the complete endpoint definitions, visit `/docs` while the backend is running.

---

## Security Considerations

- Keep API keys and database credentials in environment variables.
- Never commit `.env` files.
- Validate uploaded files before processing.
- Restrict generated SQL to read-only operations.
- Validate SQL before execution.
- Apply appropriate file-size limits.
- Avoid exposing database credentials to the frontend.
- Use authentication and authorization before exposing the application publicly.

---

## Current Development Status

InsightAI is under active development.

The core application includes dataset ingestion, PostgreSQL storage, AI-assisted SQL generation, query execution, data profiling, and query history.

Current development priorities include:

- Improving the user interface with Shadcn components.
- Strengthening error handling and validation.
- Improving the analytics and visualization experience.
- Testing the complete Docker deployment workflow.
- Preparing the application for production deployment.

---

## Future Improvements

- User authentication and workspace management.
- Support for Excel and additional data formats.
- More advanced visualizations.
- Interactive dashboards.
- Exporting query results.
- Improved AI-generated explanations.
- Query optimization and caching.
- Production-ready deployment and monitoring.

---

## Contributing

Contributions, suggestions, and feedback are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Test your changes.
5. Submit a pull request.

---

## License

Add your preferred open-source license here before public distribution.

---

**InsightAI — Turn your data into decisions.**