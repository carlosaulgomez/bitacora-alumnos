import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from src.utils import database_path, ensure_directories


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    ensure_directories()
    connection = sqlite3.connect(db_path or database_path())
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS alumnos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                apellido TEXT NOT NULL,
                curso TEXT NOT NULL,
                fecha_nacimiento TEXT,
                estado TEXT DEFAULT 'activo',
                created_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bitacoras (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alumno_id INTEGER NOT NULL,
                fecha_observacion TEXT NOT NULL,
                hora_observacion TEXT,
                educadora TEXT NOT NULL,
                categoria TEXT NOT NULL,
                archivo_audio TEXT,
                transcripcion_original TEXT,
                texto_final TEXT,
                conducta_observada TEXT,
                intervencion_realizada TEXT,
                resultado TEXT,
                seguimiento TEXT,
                observaciones TEXT,
                pdf_path TEXT,
                created_at TEXT,
                FOREIGN KEY(alumno_id) REFERENCES alumnos(id)
            )
            """
        )
        conn.commit()


def create_student(
    nombre: str,
    apellido: str,
    curso: str,
    fecha_nacimiento: str | None = None,
    estado: str = "activo",
) -> int:
    created_at = datetime.now().isoformat(timespec="seconds")
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO alumnos
                (nombre, apellido, curso, fecha_nacimiento, estado, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                nombre.strip(),
                apellido.strip(),
                curso.strip(),
                (fecha_nacimiento or "").strip() or None,
                estado,
                created_at,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_students(active_only: bool = False) -> list[sqlite3.Row]:
    query = "SELECT * FROM alumnos"
    params: tuple[Any, ...] = ()
    if active_only:
        query += " WHERE estado = ?"
        params = ("activo",)
    query += " ORDER BY apellido COLLATE NOCASE, nombre COLLATE NOCASE"

    with get_connection() as conn:
        return conn.execute(query, params).fetchall()


def get_student(student_id: int) -> sqlite3.Row | None:
    with get_connection() as conn:
        return conn.execute("SELECT * FROM alumnos WHERE id = ?", (student_id,)).fetchone()


def create_log(data: dict[str, Any]) -> int:
    created_at = datetime.now().isoformat(timespec="seconds")
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO bitacoras (
                alumno_id,
                fecha_observacion,
                hora_observacion,
                educadora,
                categoria,
                archivo_audio,
                transcripcion_original,
                texto_final,
                conducta_observada,
                intervencion_realizada,
                resultado,
                seguimiento,
                observaciones,
                pdf_path,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["alumno_id"],
                data["fecha_observacion"],
                data.get("hora_observacion"),
                data["educadora"],
                data["categoria"],
                data.get("archivo_audio"),
                data.get("transcripcion_original"),
                data.get("texto_final"),
                data.get("conducta_observada"),
                data.get("intervencion_realizada"),
                data.get("resultado"),
                data.get("seguimiento"),
                data.get("observaciones"),
                data.get("pdf_path"),
                created_at,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def update_log_pdf_path(log_id: int, pdf_path: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE bitacoras SET pdf_path = ? WHERE id = ?",
            (pdf_path, log_id),
        )
        conn.commit()


def get_log(log_id: int) -> sqlite3.Row | None:
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT
                b.*,
                a.nombre AS alumno_nombre,
                a.apellido AS alumno_apellido,
                a.curso AS alumno_curso
            FROM bitacoras b
            JOIN alumnos a ON a.id = b.alumno_id
            WHERE b.id = ?
            """,
            (log_id,),
        ).fetchone()


def get_logs(
    alumno_id: int | None = None,
    fecha_observacion: str | None = None,
) -> list[sqlite3.Row]:
    query = """
        SELECT
            b.*,
            a.nombre AS alumno_nombre,
            a.apellido AS alumno_apellido,
            a.curso AS alumno_curso
        FROM bitacoras b
        JOIN alumnos a ON a.id = b.alumno_id
        WHERE 1 = 1
    """
    params: list[Any] = []

    if alumno_id:
        query += " AND b.alumno_id = ?"
        params.append(alumno_id)

    if fecha_observacion:
        query += " AND b.fecha_observacion = ?"
        params.append(fecha_observacion)

    query += " ORDER BY b.fecha_observacion DESC, b.created_at DESC"

    with get_connection() as conn:
        return conn.execute(query, tuple(params)).fetchall()

