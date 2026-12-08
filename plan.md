# Job Matching Portal Implementation Plan

## Phase 1: Project foundation

- [x] Create the package and directory structure from the project outline.
- [x] Add Python project metadata, dependencies, formatting/linting configuration, and common Makefile targets.
- [x] Add environment-based settings and safe `.env.example` defaults.
- [x] Add Docker Compose services for the API, Kafka, Redis, Postgres, and MLflow.
- [x] Document local setup and service startup instructions.

**Milestone:** Implemented. Compose configuration and the API health check test pass; live Compose startup was verified during Phase 2.

## Phase 2: Upload API and persistence

- [x] Define request and response schemas for CVs, JDs, and match results.
- [x] Implement CV and JD upload endpoints with file type and size validation.
- [x] Store uploaded documents and persist document metadata and processing status.
- [x] Publish `cv.uploaded` and `jd.created` events after successful persistence.
- [x] Add API smoke tests for successful uploads and invalid files.

**Milestone:** Implemented. Upload, persistence, and validation tests pass; Compose services and the API health check are verified locally.

## Phase 3: Document parsing and skills

- [ ] Implement PDF and DOCX text extraction.
- [ ] Split parsed CV text into experience, skills, and education sections.
- [ ] Load a skills taxonomy and implement dictionary-based skill extraction.
- [ ] Define the parsed-document output contract shared by workers and NLP modules.
- [ ] Add focused parser and skill extraction tests, including malformed and empty documents.

**Milestone:** Uploaded documents can be transformed into normalized text and skills.

## Phase 4: Event-driven workers

- [ ] Implement parser consumers for CV and JD events.
- [ ] Persist parsed content and extracted skills.
- [ ] Implement event ID idempotency using Redis `SET NX`.
- [ ] Add bounded retries and dead-letter routing for failed messages.
- [ ] Add integration tests for successful processing, duplicate events, retries, and DLQ routing.

**Milestone:** Events are processed reliably without duplicate document side effects.

## Phase 5: Baseline matching

- [ ] Define pair features for skill overlap, experience, and text similarity.
- [ ] Implement a weighted-sum baseline and a shared scoring interface.
- [ ] Generate `match.requested` events when relevant CV and JD records are available.
- [ ] Implement the matcher worker to score pairs and store ranked results in Redis.
- [ ] Publish `match.completed` and implement both match lookup endpoints.
- [ ] Add tests for feature generation, scoring, ranking, and API responses.

**Milestone:** Clients can retrieve ranked jobs for a CV and candidates for a JD.

## Phase 6: Model training and evaluation

- [ ] Prepare the labeled pair dataset and document the relevance labeling guide.
- [ ] Create reproducible train/test split IDs with a fixed seed.
- [ ] Implement training and log parameters, metrics, and artifacts to MLflow.
- [ ] Evaluate NDCG, MRR, precision, and calibration against the baseline.
- [ ] Add sentence embeddings and candidate retrieval if they improve measured results.
- [ ] Record model selection and evaluation results in the project documentation.

**Milestone:** A reproducible model is evaluated against the baseline with ranking metrics.

## Phase 7: Production readiness

- [ ] Add structured logs, service health checks, and operational metrics.
- [ ] Configure Prometheus scraping and useful Grafana dashboards.
- [ ] Build and verify API and worker container images.
- [ ] Add CI for linting, tests, and image builds.
- [ ] Add deployment workflow for merges to `main`, with required environment secrets configured outside source control.
- [ ] Review data retention, access control, and handling of sensitive CV content.

**Milestone:** The service is observable, tested in CI, and ready for controlled deployment.

## Recommended implementation order

Complete phases in order. Keep the baseline scoring path working before introducing a trained model, and keep NLP and ML modules independent of Kafka and Redis so they remain easy to test.
