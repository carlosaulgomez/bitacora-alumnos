import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Iterable

from dotenv import load_dotenv
import os


BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

ALLOWED_AUDIO_EXTENSIONS = {".ogg", ".opus", ".mp3", ".m4a", ".wav"}


def get_env_path(key: str, default: str) -> Path:
    value = os.getenv(key, default)
    path = Path(value)
    return path if path.is_absolute() else BASE_DIR / path


def database_path() -> Path:
    return get_env_path("DATABASE_PATH", "data/bitacoras.db")


def upload_dir() -> Path:
    return get_env_path("UPLOAD_DIR", "uploads/audios")


def pdf_output_dir() -> Path:
    return get_env_path("PDF_OUTPUT_DIR", "outputs/pdfs")


def ensure_directories() -> None:
    for path in [database_path().parent, upload_dir(), pdf_output_dir()]:
        path.mkdir(parents=True, exist_ok=True)


def normalize_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def strip_accents(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(char for char in normalized if not unicodedata.combining(char))


def safe_filename(value: str, fallback: str = "archivo") -> str:
    normalized = strip_accents(value).strip()
    normalized = re.sub(r"[^A-Za-z0-9._-]+", "_", normalized)
    normalized = re.sub(r"_+", "_", normalized).strip("._-")
    return normalized or fallback


def is_allowed_audio(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_AUDIO_EXTENSIONS


def allowed_audio_extensions_text() -> str:
    return ", ".join(sorted(ALLOWED_AUDIO_EXTENSIONS))


def save_uploaded_audio(uploaded_file, destination: Path | None = None) -> Path:
    if uploaded_file is None:
        raise ValueError("No se recibió ningún archivo de audio.")

    original_name = uploaded_file.name
    if not is_allowed_audio(original_name):
        raise ValueError(
            f"Formato no permitido. Use: {allowed_audio_extensions_text()}."
        )

    destination = destination or upload_dir()
    destination.mkdir(parents=True, exist_ok=True)
    extension = Path(original_name).suffix.lower()
    stem = safe_filename(Path(original_name).stem, fallback="audio")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = destination / f"{timestamp}_{stem}{extension}"

    with file_path.open("wb") as output:
        output.write(uploaded_file.getbuffer())

    return file_path


def required_fields_missing(fields: Iterable[tuple[str, str | None]]) -> list[str]:
    missing = []
    for label, value in fields:
        if not normalize_spaces(value or ""):
            missing.append(label)
    return missing

