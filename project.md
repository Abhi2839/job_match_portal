# Job Matching Portal

## Overview

The Job Matching Portal is an event-driven application for matching candidates to jobs. A FastAPI service accepts CV and job-description (JD) uploads, workers parse and enrich the documents, and a matching worker scores candidate–job pairs. NLP and ML code are kept separate from the API and infrastructure integrations.

## Architecture

```text
Client
  │
  ├── POST /cvs ──┐
  └── POST /jds ──┴──> FastAPI ──> file storage
                           │
                           └──> Kafka events
                                  │
                         parser worker
                       parse text and skills
                                  │
                           match.requested
                                  │
                         matcher worker
                          score candidates
                           │            │
                         Redis    match.completed
                           │
                    match lookup API
```

Kafka and Redis are infrastructure dependencies, not part of the NLP modules. The API exposes match lookup endpoints, while background workers handle document processing and scoring.

## Main components

| Area | Responsibility |
| --- | --- |
| `app/` | FastAPI startup, validated CV/JD upload routes and schemas, SQLAlchemy metadata persistence, configuration, logging, file storage, and Kafka event publishing. |
| `workers/` | Kafka consumers for parsing and matching, event idempotency, retries, and dead-letter routing. |
| `nlp/` | PDF/DOCX text extraction, CV section splitting, skill extraction using a taxonomy, and embeddings. |
| `ml/` | Feature construction, shared scoring, baseline and trained models, evaluation, and candidate retrieval. |
| `data/` | Small sample inputs, processed data, relevance labels, and saved split IDs. Sensitive or large raw files should not be committed. |
| `models/` | Local model artifacts; MLflow is the source of truth for model tracking. |
| `tests/` | Unit and API smoke tests, plus worker integration tests using Testcontainers for Kafka and Redis. |
| `infra/` | API/worker Dockerfiles, Docker Compose services, Prometheus configuration, and Grafana dashboards. |
| `.github/workflows/` | CI checks and image builds, and deployment on merges to `main`. |

## Event and request flow

1. A client submits a CV or JD to the corresponding upload endpoint.
2. The API stores the file and publishes a `cv.uploaded` or `jd.created` event.
3. The parser worker extracts text and skills.
4. A `match.requested` event triggers the matcher worker.
5. The matcher calls the shared scoring code, stores match results in Redis, and publishes `match.completed`.
6. Clients retrieve job matches for a CV or candidate matches for a JD through the match lookup endpoints.

Workers use event IDs for idempotent processing. Failed events are handled through retry and dead-letter routing.

## Project layout

```text
app/
  api/          Upload and match routes; Pydantic schemas
  core/         Environment-based settings and logging
  services/     File storage and event publishing
workers/        Kafka consumers, idempotency, retries, and DLQ
nlp/            Document parsing, sections, skills, and embeddings
ml/             Features, scoring, training, evaluation, and retrieval
data/           Samples, labels, and split IDs
models/         Local model artifacts
notebooks/      Exploration only; production logic belongs in modules
tests/          Unit, integration, and API smoke tests
infra/          Docker, Compose, Prometheus, and Grafana
.github/        CI and deployment workflows
```

## Configuration and development

Use `.env.example` as the template for local Kafka, Redis, and database settings. Keep credentials and secrets out of the repository. The `Makefile` provides the common commands for starting services, testing, training, and linting; see `README.md` for the setup steps and current results.

## Data and evaluation

The labeled pair dataset is `data/labels/pairs.csv`, with relevance values from 0 to 3. Follow `data/labels/labeling_guide.md` when creating labels. Keep split IDs under `data/splits/` so training and evaluation use reproducible train/test partitions. Evaluate ranking with NDCG, MRR, and precision, and check calibration as part of model evaluation.
