# Job Matching Portal

An event-driven service for parsing candidate CVs and job descriptions, then returning ranked matches. The API, workers, NLP processing, and ML code are kept in separate modules.

## Requirements

- Python 3.11 or newer
- Docker Desktop with Docker Compose
- Make (optional; commands can also be run directly)

## Local setup

1. Copy `.env.example` to `.env` and replace `POSTGRES_PASSWORD` with a local development password. The example contains placeholders, not usable credentials.
2. Start the API and infrastructure:

   ```powershell
   docker compose -f infra/docker-compose.yml up --build -d
   ```

3. Check the API:

   ```powershell
   Invoke-RestMethod http://localhost:8000/health
   ```

   Expected response: `{"status":"ok"}`.

4. Open the local service endpoints:

   | Service | Address |
   | --- | --- |
   | API health | <http://localhost:8000/health> |
   | Kafka (host listener) | `localhost:29092` |
   | Redis | `localhost:6379` |
   | PostgreSQL | `localhost:5432` |
   | MLflow | <http://localhost:5000> |

Stop the services with `docker compose -f infra/docker-compose.yml down`. Add `-v` only when intentionally removing local service volumes and their data.

## Python development

Create and activate a virtual environment, then install the project and development dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

Run checks with:

```powershell
python -m pytest
ruff check .
ruff format --check .
```

Common commands are also available as `make up`, `make down`, `make test`, and `make lint` where Make is installed. `make train` will be used once the training module is implemented.

## Project layout

- `app/`: FastAPI application, configuration, and service integrations.
- `workers/`: Kafka consumers and event processing.
- `nlp/`: document parsing, skill extraction, and embeddings.
- `ml/`: matching features, scoring, training, and evaluation.
- `data/`: small non-sensitive samples, labels, and splits.
- `infra/`: Docker Compose and service configuration.
- `tests/`: automated tests.

Keep credentials and sensitive CV/JD files out of version control. See [project.md](project.md) for the architecture overview and [plan.md](plan.md) for implementation phases.
