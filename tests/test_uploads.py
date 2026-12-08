from collections.abc import Iterator
from io import BytesIO
from pathlib import Path
from uuid import UUID
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.routes_upload import get_event_publisher
from app.core.config import Settings, get_settings
from app.db import get_db
from app.main import app
from app.models import Base, Document
from app.services.events import EventPublishError


class FakeEventPublisher:
    def __init__(self) -> None:
        self.events: list[tuple[str, UUID, str]] = []
        self.fail = False

    def publish(self, topic: str, document_id: UUID, document_type: str) -> None:
        if self.fail:
            raise EventPublishError("Kafka is unavailable.")
        self.events.append((topic, document_id, document_type))


@pytest.fixture
def api_context(tmp_path: Path) -> Iterator[tuple[TestClient, Session, FakeEventPublisher, Path]]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = Session(engine, expire_on_commit=False)
    publisher = FakeEventPublisher()
    upload_dir = tmp_path / "uploads"
    settings = Settings(
        upload_dir=str(upload_dir),
        max_upload_size_bytes=2048,
    )

    def override_db() -> Iterator[Session]:
        yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_event_publisher] = lambda: publisher
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        with TestClient(app) as client:
            yield client, session, publisher, upload_dir
    finally:
        app.dependency_overrides.clear()
        session.close()
        engine.dispose()


def _docx_bytes() -> bytes:
    content = BytesIO()
    with ZipFile(content, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", "<document/>")
    return content.getvalue()


def test_cv_upload_persists_file_and_publishes_event(
    api_context: tuple[TestClient, Session, FakeEventPublisher, Path],
) -> None:
    client, session, publisher, upload_dir = api_context

    response = client.post(
        "/cvs",
        files={"file": ("../../candidate.pdf", b"%PDF-1.7\nresume text", "application/pdf")},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["document_type"] == "cv"
    assert body["filename"] == "candidate.pdf"
    assert body["status"] == "pending"
    document = session.scalar(select(Document).where(Document.id == UUID(body["id"])))
    assert document is not None
    assert (upload_dir / document.storage_key).is_file()
    assert publisher.events == [("cv.uploaded", document.id, "cv")]


def test_jd_docx_upload_publishes_created_event(
    api_context: tuple[TestClient, Session, FakeEventPublisher, Path],
) -> None:
    client, _, publisher, _ = api_context

    response = client.post(
        "/jds",
        files={
            "file": (
                "role.docx",
                _docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    assert response.status_code == 201
    assert response.json()["document_type"] == "jd"
    assert publisher.events[0][0] == "jd.created"


@pytest.mark.parametrize(
    ("filename", "content", "expected_status"),
    [
        ("resume.txt", b"plain text", 415),
        ("resume.pdf", b"not a PDF", 400),
        ("resume.pdf", b"%PDF-" + b"x" * 2048, 413),
    ],
)
def test_upload_rejects_unsupported_invalid_and_oversized_files(
    api_context: tuple[TestClient, Session, FakeEventPublisher, Path],
    filename: str,
    content: bytes,
    expected_status: int,
) -> None:
    client, session, publisher, upload_dir = api_context

    response = client.post("/cvs", files={"file": (filename, content, "application/octet-stream")})

    assert response.status_code == expected_status
    assert session.scalar(select(Document)) is None
    assert publisher.events == []
    assert not upload_dir.exists() or not any(upload_dir.iterdir())


def test_event_failure_returns_document_id_and_marks_event_pending(
    api_context: tuple[TestClient, Session, FakeEventPublisher, Path],
) -> None:
    client, session, publisher, _ = api_context
    publisher.fail = True

    response = client.post(
        "/cvs",
        files={"file": ("resume.pdf", b"%PDF-1.7\nresume text", "application/pdf")},
    )

    assert response.status_code == 503
    document_id = UUID(response.json()["detail"]["document_id"])
    document = session.get(Document, document_id)
    assert document is not None
    assert document.status == "event_pending"
