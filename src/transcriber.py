import os
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path


class TranscriptionError(Exception):
    """Error controlado para mostrar mensajes claros en la interfaz."""


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def validate_audio_with_ffmpeg(audio_path: Path) -> None:
    if not ffmpeg_available():
        raise TranscriptionError(
            "No se encontró ffmpeg. Instálelo y vuelva a intentar la transcripción."
        )

    command = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(audio_path),
        "-f",
        "null",
        "-",
    ]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise TranscriptionError(
            "ffmpeg tardó demasiado en procesar el audio. Revise el archivo o pruebe con uno más corto."
        ) from exc

    if completed.returncode != 0:
        detail = completed.stderr.strip() or "El archivo no pudo ser leído."
        raise TranscriptionError(f"No se pudo procesar el audio con ffmpeg: {detail}")


@lru_cache(maxsize=2)
def _load_model(
    model_name_or_path: str,
    device: str,
    compute_type: str,
    local_files_only: bool,
):
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise TranscriptionError(
            "No está instalado faster-whisper. Ejecute: pip install -r requirements.txt"
        ) from exc

    try:
        return WhisperModel(
            model_name_or_path,
            device=device,
            compute_type=compute_type,
            local_files_only=local_files_only,
        )
    except Exception as exc:
        raise TranscriptionError(
            "No se pudo cargar el modelo local de Whisper. "
            "Revise la configuración del modelo o descargue los archivos necesarios."
        ) from exc


def transcribe_audio(audio_path: Path) -> str:
    audio_path = Path(audio_path)
    if not audio_path.exists():
        raise TranscriptionError("El archivo de audio no existe.")

    validate_audio_with_ffmpeg(audio_path)

    model_name_or_path = os.getenv("WHISPER_MODEL_PATH") or os.getenv(
        "WHISPER_MODEL_SIZE", "base"
    )
    device = os.getenv("WHISPER_DEVICE", "cpu")
    compute_type = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
    language = os.getenv("WHISPER_LANGUAGE", "es") or None
    local_files_only = os.getenv("WHISPER_LOCAL_FILES_ONLY", "false").lower() == "true"

    model = _load_model(model_name_or_path, device, compute_type, local_files_only)

    try:
        segments, _info = model.transcribe(
            str(audio_path),
            language=language,
            beam_size=5,
            vad_filter=True,
        )
        text = " ".join(segment.text.strip() for segment in segments).strip()
        return text
    except Exception as exc:
        raise TranscriptionError(
            "No se pudo transcribir el audio. Revise que el archivo sea válido y que el modelo local esté disponible."
        ) from exc

