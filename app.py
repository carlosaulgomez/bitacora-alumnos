from datetime import date, datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from src.database import (
    create_log,
    create_student,
    get_log,
    get_logs,
    get_student,
    get_students,
    init_db,
    update_log_pdf_path,
)
from src.models import CATEGORIES, STUDENT_STATES
from src.pdf_generator import generate_bitacora_pdf
from src.text_formatter import suggest_pedagogical_text
from src.transcriber import TranscriptionError, transcribe_audio
from src.utils import (
    allowed_audio_extensions_text,
    ensure_directories,
    required_fields_missing,
    save_uploaded_audio,
)


st.set_page_config(
    page_title="Bitácora de Alumnos",
    layout="wide",
)

ensure_directories()
init_db()


def row_to_dict(row) -> dict:
    return dict(row) if row is not None else {}


def student_label(student) -> str:
    return f"{student['apellido']}, {student['nombre']} - {student['curso']}"


def reset_current_log_state() -> None:
    st.session_state.pop("current_bitacora_id", None)
    st.session_state.pop("current_pdf_path", None)


def page_home() -> None:
    st.title("Bitácora de Observación para Pre-Kínder y Kínder")
    st.write(
        "Aplicación local para registrar observaciones pedagógicas a partir de audios "
        "exportados manualmente desde WhatsApp. No integra WhatsApp y no envía audios "
        "ni textos a servicios externos."
    )

    st.subheader("Flujo de trabajo")
    st.markdown(
        """
        1. Registrar alumno/a.
        2. Cargar audio exportado desde WhatsApp.
        3. Transcribir localmente con Whisper.
        4. Revisar y editar la transcripción.
        5. Guardar la bitácora.
        6. Generar y descargar el PDF formal.
        """
    )

    st.info(
        "La herramienta apoya el registro descriptivo y pedagógico. No debe usarse "
        "para emitir diagnósticos psicológicos, médicos ni etiquetas negativas."
    )


def page_students() -> None:
    st.title("Alumnos")

    with st.form("student_form", clear_on_submit=True):
        st.subheader("Crear alumno/a")
        col1, col2 = st.columns(2)
        with col1:
            nombre = st.text_input("Nombre *")
            curso = st.text_input("Curso *", placeholder="Ej.: Pre-Kínder A")
        with col2:
            apellido = st.text_input("Apellido *")
            fecha_nacimiento = st.text_input(
                "Fecha de nacimiento (opcional)",
                placeholder="YYYY-MM-DD",
            )
        estado = st.selectbox("Estado", STUDENT_STATES)
        submitted = st.form_submit_button("Crear alumno/a")

    if submitted:
        missing = required_fields_missing(
            [
                ("Nombre", nombre),
                ("Apellido", apellido),
                ("Curso", curso),
            ]
        )
        if missing:
            st.error(f"Complete los campos obligatorios: {', '.join(missing)}.")
        else:
            create_student(nombre, apellido, curso, fecha_nacimiento, estado)
            st.success("Alumno/a creado correctamente.")

    st.subheader("Alumnos registrados")
    students = get_students()
    if not students:
        st.caption("Aún no hay alumnos registrados.")
        return

    data = [
        {
            "ID": student["id"],
            "Nombre": student["nombre"],
            "Apellido": student["apellido"],
            "Curso": student["curso"],
            "Fecha nacimiento": student["fecha_nacimiento"] or "",
            "Estado": student["estado"],
            "Creado": student["created_at"],
        }
        for student in students
    ]
    st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)


def build_log_payload(student_id: int, student_course: str) -> dict:
    observation_date = st.session_state.get("fecha_observacion")
    observation_time = st.session_state.get("hora_observacion")
    return {
        "alumno_id": student_id,
        "curso": student_course,
        "fecha_observacion": observation_date.isoformat()
        if hasattr(observation_date, "isoformat")
        else str(observation_date),
        "hora_observacion": observation_time.strftime("%H:%M")
        if hasattr(observation_time, "strftime")
        else str(observation_time or ""),
        "educadora": st.session_state.get("educadora", "").strip(),
        "categoria": st.session_state.get("categoria", CATEGORIES[0]),
        "archivo_audio": st.session_state.get("audio_path"),
        "transcripcion_original": st.session_state.get("transcripcion_original", "").strip(),
        "texto_final": st.session_state.get("texto_final", "").strip(),
        "conducta_observada": st.session_state.get("conducta_observada", "").strip(),
        "intervencion_realizada": st.session_state.get("intervencion_realizada", "").strip(),
        "resultado": st.session_state.get("resultado", "").strip(),
        "seguimiento": st.session_state.get("seguimiento", "").strip(),
        "observaciones": st.session_state.get("observaciones", "").strip(),
    }


def validate_log_payload(payload: dict) -> list[str]:
    return required_fields_missing(
        [
            ("Educadora responsable", payload.get("educadora")),
            ("Categoría", payload.get("categoria")),
            ("Texto final revisado", payload.get("texto_final")),
        ]
    )


def save_current_log(student_id: int, student_course: str) -> int | None:
    payload = build_log_payload(student_id, student_course)
    missing = validate_log_payload(payload)
    if missing:
        st.error(f"Complete los campos obligatorios: {', '.join(missing)}.")
        return None

    log_id = create_log(payload)
    st.session_state.current_bitacora_id = log_id
    st.success(f"Bitácora guardada correctamente. ID: {log_id}")
    return log_id


def generate_pdf_for_log(log_id: int) -> Path | None:
    log = get_log(log_id)
    if log is None:
        st.error("No se encontró la bitácora guardada.")
        return None

    student = get_student(log["alumno_id"])
    if student is None:
        st.error("No se encontró el alumno asociado a la bitácora.")
        return None

    log_data = row_to_dict(log)
    log_data["curso"] = log["alumno_curso"]
    pdf_path = generate_bitacora_pdf(log_data, row_to_dict(student))
    update_log_pdf_path(log_id, str(pdf_path))
    st.session_state.current_pdf_path = str(pdf_path)
    st.success(f"PDF generado: {pdf_path}")
    return pdf_path


def page_new_log() -> None:
    st.title("Nueva Bitácora")
    students = get_students(active_only=True)
    if not students:
        st.warning("Primero registre al menos un alumno/a activo/a.")
        return

    selected_student = st.selectbox(
        "Alumno/a *",
        students,
        format_func=student_label,
        on_change=reset_current_log_state,
    )

    if selected_student is None:
        return

    st.caption(f"Curso asociado: {selected_student['curso']}")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.date_input(
            "Fecha de observación *",
            value=date.today(),
            key="fecha_observacion",
            on_change=reset_current_log_state,
        )
    with col2:
        st.time_input(
            "Hora aproximada",
            value=datetime.now().time().replace(second=0, microsecond=0),
            key="hora_observacion",
            on_change=reset_current_log_state,
        )
    with col3:
        st.selectbox(
            "Categoría *",
            CATEGORIES,
            key="categoria",
            on_change=reset_current_log_state,
        )

    st.text_input(
        "Educadora responsable *",
        key="educadora",
        on_change=reset_current_log_state,
    )

    uploaded_file = st.file_uploader(
        f"Archivo de audio ({allowed_audio_extensions_text()})",
        type=["ogg", "opus", "mp3", "m4a", "wav"],
        on_change=reset_current_log_state,
    )
    if uploaded_file:
        st.caption(f"Archivo cargado: {uploaded_file.name}")

    if st.button("Transcribir audio", disabled=uploaded_file is None):
        try:
            audio_path = save_uploaded_audio(uploaded_file)
            st.session_state.audio_path = str(audio_path)
            with st.spinner("Transcribiendo audio localmente. Esto puede tardar unos minutos..."):
                st.session_state.transcripcion_original = transcribe_audio(audio_path)
            if st.session_state.transcripcion_original:
                st.success("Transcripción completada.")
            else:
                st.warning("La transcripción terminó sin texto detectable.")
        except (ValueError, TranscriptionError) as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Ocurrió un error inesperado al transcribir: {exc}")

    st.text_area(
        "Transcripción original editable",
        key="transcripcion_original",
        height=150,
        on_change=reset_current_log_state,
    )

    if st.button("Sugerir redacción pedagógica"):
        source_text = st.session_state.get("transcripcion_original", "")
        suggestion = suggest_pedagogical_text(source_text)
        if suggestion:
            st.session_state.texto_final = suggestion
            reset_current_log_state()
            st.success("Sugerencia generada. Revísela y edítela antes de guardar.")
        else:
            st.warning("Ingrese o transcriba texto antes de generar una sugerencia.")

    st.text_area(
        "Texto final revisado *",
        key="texto_final",
        height=170,
        on_change=reset_current_log_state,
    )

    col_a, col_b = st.columns(2)
    with col_a:
        st.text_area(
            "Conducta observada",
            key="conducta_observada",
            height=120,
            on_change=reset_current_log_state,
        )
        st.text_area(
            "Resultado",
            key="resultado",
            height=120,
            on_change=reset_current_log_state,
        )
    with col_b:
        st.text_area(
            "Intervención realizada",
            key="intervencion_realizada",
            height=120,
            on_change=reset_current_log_state,
        )
        st.text_area(
            "Seguimiento sugerido",
            key="seguimiento",
            height=120,
            on_change=reset_current_log_state,
        )

    st.text_area(
        "Observaciones adicionales",
        key="observaciones",
        height=100,
        on_change=reset_current_log_state,
    )

    col_save, col_pdf = st.columns([1, 1])
    with col_save:
        if st.button("Guardar bitácora", type="primary"):
            save_current_log(selected_student["id"], selected_student["curso"])

    with col_pdf:
        if st.button("Generar PDF"):
            log_id = st.session_state.get("current_bitacora_id")
            if log_id is None:
                log_id = save_current_log(selected_student["id"], selected_student["curso"])
            if log_id:
                generate_pdf_for_log(log_id)

    pdf_path = st.session_state.get("current_pdf_path")
    if pdf_path and Path(pdf_path).exists():
        pdf_file = Path(pdf_path)
        st.download_button(
            "Descargar PDF",
            data=pdf_file.read_bytes(),
            file_name=pdf_file.name,
            mime="application/pdf",
        )


def page_history() -> None:
    st.title("Historial de Bitácoras")
    students = get_students()

    col1, col2 = st.columns(2)
    with col1:
        student_options = [None] + students
        selected = st.selectbox(
            "Filtrar por alumno/a",
            student_options,
            format_func=lambda item: "Todos" if item is None else student_label(item),
        )
    with col2:
        use_date_filter = st.checkbox("Filtrar por fecha")
        selected_date = (
            st.date_input("Fecha", value=date.today()) if use_date_filter else None
        )

    logs = get_logs(
        alumno_id=selected["id"] if selected else None,
        fecha_observacion=selected_date.isoformat() if selected_date else None,
    )

    if not logs:
        st.caption("No hay bitácoras para los filtros seleccionados.")
        return

    table = [
        {
            "ID": log["id"],
            "Alumno/a": f"{log['alumno_apellido']}, {log['alumno_nombre']}",
            "Curso": log["alumno_curso"],
            "Fecha": log["fecha_observacion"],
            "Hora": log["hora_observacion"] or "",
            "Educadora": log["educadora"],
            "Categoría": log["categoria"],
            "PDF": log["pdf_path"] or "",
        }
        for log in logs
    ]
    st.dataframe(pd.DataFrame(table), use_container_width=True, hide_index=True)

    st.subheader("Descargas")
    for log in logs:
        pdf_path = log["pdf_path"]
        label = f"Bitácora {log['id']} - {log['alumno_apellido']}, {log['alumno_nombre']}"
        if pdf_path and Path(pdf_path).exists():
            pdf_file = Path(pdf_path)
            st.download_button(
                label=f"Descargar PDF: {label}",
                data=pdf_file.read_bytes(),
                file_name=pdf_file.name,
                mime="application/pdf",
                key=f"download_{log['id']}",
            )
        else:
            st.caption(f"{label}: PDF no generado.")


def main() -> None:
    page = st.sidebar.radio(
        "Menú",
        ["Inicio", "Alumnos", "Nueva Bitácora", "Historial de Bitácoras"],
    )

    if page == "Inicio":
        page_home()
    elif page == "Alumnos":
        page_students()
    elif page == "Nueva Bitácora":
        page_new_log()
    elif page == "Historial de Bitácoras":
        page_history()


if __name__ == "__main__":
    main()
