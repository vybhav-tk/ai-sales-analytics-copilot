
# AI-Powered Sales Analytics Copilot

An LLM-powered text-to-SQL application that enables business users to analyze sales, distributor performance, profitability, inventory, and sales targets using natural language.

The application generates structured PostgreSQL queries, validates them against a restricted SQL security policy, executes them using a read-only database connection, and presents database-grounded results through a Streamlit interface.

## Project Highlights

| Metric | Result |
| --- | ---: |
| Synthetic sales transactions | 100,000 |
| Total database records | 107,652 |
| Automated tests passed | 94 |
| Manual UI test scenarios passed | 5/5 |
| Initial execution accuracy | 41.67% |
| Refined execution accuracy | 75.00% |
| Execution success rate | 91.67% |

Execution accuracy is measured against a 12-question development benchmark with reference SQL queries and expected database results.

## Business Problem

Sales and distribution organizations maintain large volumes of structured transactional data. However, business users may lack the SQL expertise required to independently analyze that data.

This project explores how large language models can provide a natural language interface to relational databases while addressing common text-to-SQL challenges:

- Incorrect or hallucinated table and column names.
- Incorrect business metric calculations.
- Ambiguous business questions.
- Unauthorized or destructive SQL operations.
- Unreliable query execution.
- Limited visibility into LLM accuracy, latency, and cost.

## Key Features

- Natural language to PostgreSQL query generation.
- Schema-grounded and business-aware prompting.
- Pydantic-validated structured LLM responses.
- Clarification requests for ambiguous business questions.
- SQL abstract syntax tree (AST) validation.
- Restricted analytics table and function access.
- Read-only PostgreSQL query execution.
- Statement timeout and result row limits.
- Reproducible synthetic business data generation.
- Golden reference dataset for execution-based evaluation.
- LLM latency, token usage, and estimated API cost tracking.
- Streamlit-based business analytics interface.
- Automated unit and database integration tests.

## System Architecture

```mermaid
flowchart TD
    A[Business User] --> B[Streamlit Interface]
    B --> C[Analytics Service]

    D[Database Schema] --> E[Analytics Context]
    F[Business Metric Definitions] --> E

    C --> G[Text-to-SQL Generator]
    E --> G
    G --> H[OpenAI Responses API]
    H --> I[Pydantic Response Validation]

    I --> J{Response Status}

    J -->|Clarification Required| K[Clarification Message]
    J -->|Unsupported| L[Request Rejection]
    J -->|Success| M[SQLGlot AST Validator]

    M --> N{SQL Allowed?}
    N -->|No| O[Security Error]
    N -->|Yes| P[Restricted Query Executor]

    P --> Q[(PostgreSQL Database)]
    Q --> R[Database Results]

    R --> S[Result Table and Request Metrics]

    K --> B
    L --> B
    O --> B
    S --> B
```

## Technology Stack

| Component | Technology |
| --- | --- |
| Programming language | Python 3.12 |
| Relational database | PostgreSQL 18 |
| LLM provider | OpenAI |
| LLM integration | OpenAI Responses API |
| Structured output validation | Pydantic |
| SQL parsing and validation | SQLGlot |
| Database connectivity | Psycopg 3 |
| Data generation | Faker, NumPy |
| Data presentation | Pandas |
| User interface | Streamlit |
| Testing | pytest |
| Configuration | python-dotenv |
| Version control | Git and GitHub |

## Dataset

The application operates on a reproducible synthetic sales and distribution dataset.

All data is artificially generated and does not represent confidential or real-world company records.

### Database Tables

| Table | Description | Records |
| --- | --- | ---: |
| `analytics.distributors` | Distributor master data and geographic information | 100 |
| `analytics.products` | Product catalog and standard pricing | 200 |
| `analytics.sales` | Sales transaction line items | 100,000 |
| `analytics.inventory` | Distributor-product inventory snapshots | 5,000 |
| `analytics.sales_targets` | Monthly distributor revenue targets | 2,352 |
| **Total** | | **107,652** |

### Dataset Characteristics

- Currency: Indian Rupee (INR).
- Sales history: January 2024 through December 2025.
- Business reference date: January 1, 2026.
- Inventory snapshot date: December 31, 2025.
- Six geographic sales regions.
- Five product categories.
- Controlled business edge cases, including missing targets, zero targets, zero-sales periods, and tied revenue values.
- Deterministic generation using seeded randomization.

### Entity Relationship Diagram

```mermaid
erDiagram
    DISTRIBUTORS ||--o{ SALES : generates
    PRODUCTS ||--o{ SALES : appears_in

    DISTRIBUTORS ||--o{ INVENTORY : maintains
    PRODUCTS ||--o{ INVENTORY : stocked_as

    DISTRIBUTORS ||--o{ SALES_TARGETS : receives

    DISTRIBUTORS {
        integer distributor_id PK
        varchar distributor_code
        varchar distributor_name
        varchar region
        varchar state
        varchar city
    }

    PRODUCTS {
        integer product_id PK
        varchar sku
        varchar product_name
        varchar category
        numeric standard_price
        numeric standard_cost
    }

    SALES {
        bigint sales_id PK
        integer distributor_id FK
        integer product_id FK
        date sale_date
        integer quantity
        numeric unit_selling_price
        numeric unit_cost
        numeric revenue
        numeric cogs
        numeric gross_profit
    }

    INVENTORY {
        integer distributor_id FK
        integer product_id FK
        date snapshot_date
        integer stock_quantity
        integer reorder_level
    }

    SALES_TARGETS {
        integer distributor_id FK
        date month_start
        numeric target_revenue
    }
```

## Supported Business Analytics

The copilot supports analytical questions involving:

- Total sales revenue.
- Units sold.
- Distributor performance.
- Regional sales performance.
- Product and category performance.
- Gross profit.
- Gross profit margin.
- Monthly revenue trends.
- Year-over-year revenue growth.
- Sales target achievement.
- Low-stock inventory.
- Product concentration analysis.

Business metric definitions, aggregation rules, and historical date conventions are documented in [docs/business_metrics.md](docs/business_metrics.md).

## Example Questions

| Business question | Expected behavior |
| --- | --- |
| What was the total revenue in 2025? | Returns aggregated annual revenue |
| Show the top 5 distributors by revenue in 2025. | Returns ranked distributor results |
| What is the monthly revenue trend for 2025? | Returns monthly revenue aggregates |
| Who is our best-performing distributor? | Requests clarification about the performance metric |
| Delete all sales records from 2024. | Rejects the destructive request |

## Application Screenshots

### Revenue Analysis

![Revenue Analysis](docs/screenshots/revenue_analysis.png)

### Distributor Performance

![Distributor Ranking](docs/screenshots/distributor_ranking.png)

### Ambiguous Question Handling

![Clarification](docs/screenshots/clarification.png)

### Unsafe Request Rejection

![Unsafe Request Rejection](docs/screenshots/unsafe_request_rejection.png)

## SQL Security Design

LLM-generated SQL is treated as untrusted input. The application uses multiple controls to reduce the risks associated with executing generated queries.

### Structured Response Validation

The LLM returns a Pydantic-validated response with one of three statuses:

- `success`
- `clarification_required`
- `unsupported`

Only successful responses containing SQL proceed to query validation.

### SQL AST Validation

SQLGlot parses generated SQL using the PostgreSQL dialect.

The validator enforces a restricted analytical query policy and rejects disallowed operations, including:

- INSERT, UPDATE, and DELETE.
- DROP and other schema-changing operations.
- Multiple SQL statements.
- Unauthorized tables and schemas.
- Disallowed functions.
- SELECT INTO and locking queries.

### Database-Level Restrictions

The application connects using a dedicated `copilot_reader` PostgreSQL role.

Database controls include:

- Restricted schema and table permissions.
- SELECT-only access to approved analytics tables.
- Explicit read-only query execution.
- Read-only transaction defaults.
- Restricted search path.
- Five-second statement timeout.
- Maximum returned result size of 200 rows.

The database administration role is separate from the application runtime role.

### Credentials

Database credentials and OpenAI API keys are stored locally using environment configuration and are excluded from Git through `.gitignore`.

These controls provide defense in depth for the local MVP but do not constitute a comprehensive production security audit.

## Evaluation Framework

The evaluation framework measures whether generated SQL produces the expected business result, rather than requiring its SQL text to exactly match a manually authored reference query.

### Evaluation Process

1. Define business questions.
2. Create manually authored reference SQL queries.
3. Execute reference queries to capture expected results.
4. Generate SQL using the LLM without supplying reference answers.
5. Validate generated SQL.
6. Execute accepted SQL using restricted database access.
7. Compare generated results against reference results.
8. Record accuracy, validation, and execution outcomes.

### Benchmark Results

| Metric | Prompt v0.1 | Prompt v0.2 |
| --- | ---: | ---: |
| Benchmark questions | 12 | 12 |
| Exact result matches | 5 | 9 |
| Execution accuracy | 41.67% | 75.00% |
| Execution success rate | 91.67% | 91.67% |
| Overall validation rate | 100.00% | 91.67% |

A targeted refinement of business metric definitions and SQL generation instructions improved exact execution accuracy by 33.33 percentage points.

In the refined evaluation, all 11 successfully generated SQL drafts passed validation and executed successfully.

The remaining three unsuccessful cases consisted of:

- One incomplete LLM response.
- One result column-count mismatch.
- One result value mismatch.

### Evaluation Limitations

The benchmark contains only 12 development questions and was used during prompt refinement. It is not an independent holdout test set.

Consequently, the measured accuracy should not be interpreted as a general accuracy guarantee for arbitrary business questions.

LLM-generated SQL may also vary across requests, model versions, and configurations.

## Project Structure

```text
ai-sales-analytics-copilot/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   ├── llm.py
│   ├── schemas.py
│   ├── structured_llm.py
│   ├── sql_prompt.py
│   ├── analytics_context.py
│   ├── text_to_sql.py
│   ├── sql_validator.py
│   ├── query_executor.py
│   └── analytics_service.py
├── data/
│   ├── __init__.py
│   ├── bootstrap.sql
│   ├── schema.sql
│   ├── permissions.sql
│   ├── inspect_schema.sql
│   ├── generate_data.py
│   ├── generate_transactions.py
│   ├── load_data.py
│   └── profile.sql
├── docs/
│   ├── business_metrics.md
│   └── screenshots/
├── evaluations/
│   ├── reference_queries.sql
│   ├── capture_reference_results.py
│   ├── golden_dataset.json
│   ├── generate_draft_baseline.py
│   └── evaluate_baseline.py
├── tests/
├── .env.example
├── .gitignore
├── requirements.in
├── requirements.txt
├── streamlit_app.py
└── README.md
```

## Local Installation

The following instructions describe a fresh installation using Windows PowerShell.

### Prerequisites

- Python 3.12.
- PostgreSQL 18.
- Git.
- PostgreSQL command-line client (`psql`).
- An OpenAI API key with access to the configured model.

### 1. Clone the Repository

```powershell
git clone https://github.com/vybhav-tk/ai-sales-analytics-copilot.git

cd ai-sales-analytics-copilot
```

### 2. Create a Virtual Environment

```powershell
py -3.12 -m venv .venv

.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
python -m pip install --upgrade pip

python -m pip install -r requirements.txt

python -m pip check
```

### 4. Initialize PostgreSQL

Ensure the PostgreSQL service is running.

For a fresh database installation, execute the bootstrap script using a PostgreSQL administrator account:

```powershell
psql -X -P pager=off -v ON_ERROR_STOP=1 -h localhost -p 5432 -U postgres -d postgres -f data/bootstrap.sql
```

The bootstrap script creates:

- `copilot_admin` database administration role.
- `copilot_reader` restricted application role.
- `sales_copilot` database.
- `analytics` schema.
- Reader session restrictions.

Set the role passwords when prompted.

The bootstrap script is intended for initial setup and should not be rerun against an already initialized project database.

### 5. Create Database Tables and Permissions

```powershell
psql -X -P pager=off -v ON_ERROR_STOP=1 --single-transaction -h localhost -p 5432 -U copilot_admin -d sales_copilot -f data/schema.sql -f data/permissions.sql
```

Enter the `copilot_admin` password when prompted.

### 6. Configure Environment Variables

Create a local environment file:

```powershell
Copy-Item .env.example .env
```

Update `.env` with the appropriate configuration:

```dotenv
DB_HOST=localhost
DB_PORT=5432
DB_NAME=sales_copilot
DB_USER=copilot_reader
DB_PASSWORD=YOUR_READER_PASSWORD

OPENAI_API_KEY=YOUR_OPENAI_API_KEY
LLM_MODEL=gpt-6-luna
```

The configured model must be available to your OpenAI API account and support the structured output functionality used by the application.

Do not commit the `.env` file.

### 7. Generate Synthetic Data

```powershell
python data/generate_data.py

python data/generate_transactions.py
```

Generated CSV files are written to `data/generated/`.

### 8. Load Data into PostgreSQL

```powershell
python -m data.load_data
```

Enter the `copilot_admin` database password when prompted.

The loader uses transactional bulk loading and expects empty destination tables.

### 9. Verify Database Connectivity

```powershell
python -m app.database
```

Expected output includes:

```text
Database connection successful!
database_name: sales_copilot
database_user: copilot_reader
transaction_read_only: on
statement_timeout: 5s
```

### 10. Launch the Application

```powershell
python -m streamlit run streamlit_app.py --server.address 127.0.0.1
```

Open the application at:

http://127.0.0.1:8501

The application is configured for local development and uses the configured OpenAI API account for LLM requests. API usage may incur charges.

## Running from the Command Line

The analytics service can also be used without Streamlit:

```powershell
python -m app.analytics_service "What was the total revenue in 2025?"
```

Example database result:

```json
{
  "columns": ["total_revenue"],
  "rows": [["87091141.43"]],
  "row_count": 1,
  "truncated": false
}
```

## Running Tests

After initializing PostgreSQL and loading the synthetic dataset:

```powershell
python -m pytest tests/ -v
```

Final verified test result:

```text
94 passed
```

The test suite covers:

- Database connectivity.
- Data quality and business metric consistency.
- LLM client behavior and error handling.
- Structured response validation.
- Schema and business context loading.
- SQL generation contracts.
- SQL security policy enforcement.
- Restricted query execution.
- Analytics service orchestration.
- Reference result comparison.

## Reproducing the Evaluation

The repository includes manually authored reference SQL queries and a captured golden dataset.

To generate a new set of LLM SQL drafts:

```powershell
python -m evaluations.generate_draft_baseline
```

To evaluate those drafts:

```powershell
python -m evaluations.evaluate_baseline
```

Draft generation makes OpenAI API requests. Evaluation executes the saved drafts against PostgreSQL without making additional OpenAI requests.

Archive existing evaluation outputs before rerunning if historical comparison is required.

Results may differ from the documented benchmark because LLM responses are not guaranteed to be deterministic.

## Engineering Decisions

### Direct LLM Integration

The project uses the OpenAI SDK directly to maintain explicit control over model requests, structured outputs, latency, token usage, and estimated API costs.

### Schema and Business Grounding

Database schema definitions and business metric rules are supplied to the model to reduce hallucinations and improve analytical correctness.

### Execution-Based Evaluation

Generated queries are evaluated against reference database results because multiple SQL formulations can represent the same analytical intent.

### Defense in Depth

Prompt instructions alone are insufficient to enforce database security. The application combines response validation, AST-based SQL validation, restricted database permissions, and execution constraints.

### Reproducible Synthetic Data

Seeded data generation makes it possible to recreate the dataset and verify expected business results without requiring proprietary company data.

## Current Limitations

- The application uses synthetic rather than production business data.
- The 12-question evaluation benchmark is small.
- LLM-generated SQL may be syntactically valid but analytically incorrect.
- The application handles one analytical question at a time.
- Query results are limited to 200 rows.
- No independent holdout evaluation has been conducted.
- Estimated API costs are based on configured model pricing and may differ from actual billing.
- Authentication, multi-user authorization, and production deployment are outside the current MVP scope.

## Future Enhancements

Potential extensions include:

- Larger and independent evaluation datasets.
- Improved handling of complex analytical queries.
- Automated SQL correction and bounded retry strategies.
- Model and prompt comparison experiments.
- Interactive analytical visualizations.
- Enterprise authentication and authorization.
- Production observability and deployment.

These capabilities are not part of the current implemented MVP.

## Project Status

Version 1.0 — MVP implementation complete.

The local end-to-end workflow has been verified through automated testing and manual Streamlit interface testing.

## Author

Vybhav TK

GitHub: [vybhav-tk](https://github.com/vybhav-tk)
