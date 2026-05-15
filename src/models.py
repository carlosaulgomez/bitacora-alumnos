from dataclasses import dataclass
from typing import Optional


CATEGORIES = [
    "Convivencia",
    "Emocional",
    "Lenguaje",
    "Motricidad",
    "Rutina",
    "Incidente",
    "Avance positivo",
    "Otro",
]

STUDENT_STATES = ["activo", "inactivo"]


@dataclass(frozen=True)
class Student:
    id: Optional[int]
    nombre: str
    apellido: str
    curso: str
    fecha_nacimiento: Optional[str] = None
    estado: str = "activo"


@dataclass(frozen=True)
class ObservationLog:
    id: Optional[int]
    alumno_id: int
    fecha_observacion: str
    hora_observacion: Optional[str]
    educadora: str
    categoria: str
    archivo_audio: Optional[str] = None
    transcripcion_original: Optional[str] = None
    texto_final: Optional[str] = None
    conducta_observada: Optional[str] = None
    intervencion_realizada: Optional[str] = None
    resultado: Optional[str] = None
    seguimiento: Optional[str] = None
    observaciones: Optional[str] = None
    pdf_path: Optional[str] = None

