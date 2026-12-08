from pathlib import Path
from typing import Annotated, Protocol
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.schemas import CVUploadResponse, JDUploadResponse
from app.core.config import Settings, get_settings
from app.db import get_db
from app.models import Document
from app.services.events import EventPublishError, KafkaEventPublisher
from app.services.storage import (
    UnsupportedDocumentTypeError,
    UploadTooLargeError,
    delete_upload,
    store_upload,
)

router = APIRouter(tags=["uploads"])


class EventPublisher(Protocol):
    def publish(self, topic: str, document_id: UUID, document_type: str) -> None: ...


def get_event_publisher() -> EventPublisher:
    return KafkaEventPublisher(get_settings().kafka_bootstrap_servers)


def _upload_error_response(exc: ValueError) -> HTTPException:
    if isinstance(exc, UnsupportedDocumentTypeError):
        return HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc))
    if isinstance(exc, UploadTooLargeError):
        return HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail=str(exc))
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


async def _create_document(
    document_type: str,
    upload: UploadFile,
    session: Session,
    publisher: EventPublisher,
    settings: Settings,
) -> Document:
    destination_dir = Path(settings.upload_dir)
    try:
        stored = await store_upload(upload, destination_dir, settings.max_upload_size_bytes)
    except ValueError as exc:
        raise _upload_error_response(exc) from exc

    document = Document(
        document_type=document_type,
        original_filename=stored.original_filename,
        storage_key=stored.storage_key,
        media_type=stored.media_type,
        size_bytes=stored.size_bytes,
    )
    try:
        session.add(document)
        session.flush()
        session.commit()
    except SQLAlchemyError as exc:
        session.rollback()
        delete_upload(stored.storage_key, destination_dir)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document metadata could not be persisted.",
        ) from exc

    event_type = "cv.uploaded" if document_type == "cv" else "jd.created"
    try:
        publisher.publish(event_type, document.id, document_type)
    except EventPublishError as exc:
        document.status = "event_pending"
        try:
            session.commit()
        except SQLAlchemyError as db_exc:
            session.rollback()
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    f"Document {document.id} was stored, but its event status could not be updated."
                ),
            ) from db_exc
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "message": "Document was stored, but its Kafka event could not be published.",
                "document_id": str(document.id),
            },
        ) from exc

    return document


def _response(document: Document) -> dict[str, object]:
    return {
        "id": document.id,
        "document_type": document.document_type,
        "filename": document.original_filename,
        "media_type": document.media_type,
        "size_bytes": document.size_bytes,
        "status": document.status,
        "created_at": document.created_at,
    }


@router.post("/cvs", response_model=CVUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_cv(
    file: Annotated[UploadFile, File(description="Candidate CV as PDF or DOCX")],
    session: Annotated[Session, Depends(get_db)],
    publisher: Annotated[EventPublisher, Depends(get_event_publisher)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    document = await _create_document("cv", file, session, publisher, settings)
    return _response(document)


@router.post("/jds", response_model=JDUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_jd(
    file: Annotated[UploadFile, File(description="Job description as PDF or DOCX")],
    session: Annotated[Session, Depends(get_db)],
    publisher: Annotated[EventPublisher, Depends(get_event_publisher)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    document = await _create_document("jd", file, session, publisher, settings)
    return _response(document)
