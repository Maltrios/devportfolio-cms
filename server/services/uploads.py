import os
from io import BytesIO
from pathlib import Path
from typing import Optional
from uuid import uuid4

from PIL import Image

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", BASE_DIR / "uploads"))
PROJECTS_DIR = UPLOAD_DIR / "projects"
PROJECTS_DIR.mkdir(parents=True, exist_ok=True)

PROJECTS_URL_PREFIX = "/uploads/projects/"
PROFILE_DIR = UPLOAD_DIR / "profile"
PROFILE_DIR.mkdir(parents=True, exist_ok=True)
PROFILE_URL_PREFIX = "/uploads/profile/"
MAX_PDF_BYTES = 10 * 1024 * 1024


MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 40_000_000

EXTENSIONS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}


class FileValidationError(ValueError):
    """Plik nie przeszedł walidacji."""


class ImageValidationError(FileValidationError):
    """Plik nie przeszedł walidacji obrazu."""




def inspect_image(data: bytes) -> tuple[str, int, int]:
    try:
        with Image.open(BytesIO(data)) as image:
            image_format = image.format
            width, height = image.size

            if image_format not in EXTENSIONS:
                raise ImageValidationError(
                    "Dozwolone formaty miniatury: WEBP, PNG lub JPG."
                )

            if width * height > MAX_PIXELS:
                raise ImageValidationError(
                    "Obraz ma zbyt dużą rozdzielczość."
                )

            image.verify()
    except ImageValidationError:
        raise
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise ImageValidationError("Plik nie jest prawidłowym obrazem.")

    return image_format, width, height


def display_filename(original: Optional[str], image_format: str) -> str:
    name = Path((original or "").replace("\\", "/")).name.strip()
    name = "".join(char for char in name if char.isprintable())[:255]
    return name or f"miniatura{EXTENSIONS[image_format]}"


def store_project_image(data: bytes, image_format: str) -> str:
    filename = f"{uuid4().hex}{EXTENSIONS[image_format]}"
    (PROJECTS_DIR / filename).write_bytes(data)
    return f"{PROJECTS_URL_PREFIX}{filename}"


def delete_project_image(image_url: Optional[str]) -> None:
    if not image_url or not image_url.startswith(PROJECTS_URL_PREFIX):
        return

    filename = Path(image_url[len(PROJECTS_URL_PREFIX):]).name
    if not filename:
        return

    (PROJECTS_DIR / filename).unlink(missing_ok=True)

def inspect_pdf(data: bytes) -> None:
    if not data.startswith(b"%PDF-"):
        raise FileValidationError("Plik nie jest prawidłowym dokumentem PDF.")


def store_profile_file(data: bytes, extension: str) -> str:
    filename = f"{uuid4().hex}{extension}"
    (PROFILE_DIR / filename).write_bytes(data)
    return f"{PROFILE_URL_PREFIX}{filename}"


def delete_profile_file(file_url: Optional[str]) -> None:
    if not file_url or not file_url.startswith(PROFILE_URL_PREFIX):
        return

    filename = Path(file_url[len(PROFILE_URL_PREFIX):]).name
    if not filename:
        return

    (PROFILE_DIR / filename).unlink(missing_ok=True)