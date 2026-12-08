from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

from fastapi import UploadFile

CHUNK_SIZE = 64 * 1024
MAX_FILENAME_LENGTH = 255
ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


class UnsupportedDocumentTypeError(ValueError):
    pass


class InvalidDocumentError(ValueError):
    pass


class UploadTooLargeError(ValueError):
    pass


@dataclass(frozen=True)
class StoredUpload:
    storage_key: str
    original_filename: str
    media_type: str
    size_bytes: int


def _safe_filename(filename: str | None) -> str:
    normalized = (filename or "").replace("\\", "/")
    safe_name = normalized.rsplit("/", 1)[-1].strip()
    if not safe_name or len(safe_name) > MAX_FILENAME_LENGTH:
        raise InvalidDocumentError("A filename between 1 and 255 characters is required.")
    return safe_name


def _validate_content(path: Path, extension: str) -> None:
    with path.open("rb") as source:
        header = source.read(8)

    if extension == ".pdf" and header.startswith(b"%PDF-"):
        return

    if extension == ".docx" and header.startswith(b"PK"):
        try:
            with ZipFile(path) as archive:
                names = set(archive.namelist())
        except BadZipFile as exc:
            raise InvalidDocumentError("The uploaded DOCX file is not a valid document.") from exc
        if "[Content_Types].xml" in names and "word/document.xml" in names:
            return

    raise InvalidDocumentError("The uploaded file content does not match its file type.")


async def store_upload(
    upload: UploadFile,
    destination_dir: Path,
    max_size_bytes: int,
) -> StoredUpload:
    filename = _safe_filename(upload.filename)
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise UnsupportedDocumentTypeError("Only PDF and DOCX files are supported.")

    storage_key = f"{uuid4()}{extension}"
    destination_dir.mkdir(parents=True, exist_ok=True)
    temporary_path = destination_dir / f".{storage_key}.upload"
    final_path = destination_dir / storage_key
    total_size = 0

    try:
        with temporary_path.open("wb") as target:
            while chunk := await upload.read(CHUNK_SIZE):
                total_size += len(chunk)
                if total_size > max_size_bytes:
                    raise UploadTooLargeError(
                        f"File exceeds the {max_size_bytes}-byte upload limit."
                    )
                target.write(chunk)

        if total_size == 0:
            raise InvalidDocumentError("The uploaded file is empty.")
        _validate_content(temporary_path, extension)
        temporary_path.replace(final_path)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    return StoredUpload(
        storage_key=storage_key,
        original_filename=filename,
        media_type=MEDIA_TYPES[extension],
        size_bytes=total_size,
    )


def delete_upload(storage_key: str, destination_dir: Path) -> None:
    (destination_dir / storage_key).unlink(missing_ok=True)
