from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from src.utils import pdf_output_dir, safe_filename
from templates.pdf_styles import (
    LIGHT_BACKGROUND,
    LINE_COLOR,
    PAGE_MARGIN,
    PRIMARY_COLOR,
    get_pdf_styles,
)


def _value(value: object, default: str = "No informado") -> str:
    if value is None:
        return default
    text = str(value).strip()
    return text or default


def _paragraph(text: object, style):
    return Paragraph(escape(_value(text, default="Sin registro.")), style)


def _filename(apellido: str, nombre: str, fecha: str) -> str:
    date_part = (fecha or datetime.now().date().isoformat()).replace("-", "")
    apellido_part = safe_filename(apellido, fallback="APELLIDO").upper()
    nombre_part = safe_filename(nombre, fallback="NOMBRE").upper()
    return f"bitacora_{apellido_part}_{nombre_part}_{date_part}.pdf"


def _build_general_data_table(bitacora: dict, alumno: dict, styles: dict) -> Table:
    full_name = f"{_value(alumno.get('nombre'))} {_value(alumno.get('apellido'))}"
    data = [
        ["Alumno/a", full_name, "Curso", _value(bitacora.get("curso") or alumno.get("curso"))],
        ["Fecha", _value(bitacora.get("fecha_observacion")), "Hora", _value(bitacora.get("hora_observacion"))],
        ["Educadora", _value(bitacora.get("educadora")), "Categoría", _value(bitacora.get("categoria"))],
    ]

    table_data = []
    for row in data:
        table_data.append(
            [
                Paragraph(f"<b>{escape(row[0])}</b>", styles["body"]),
                Paragraph(escape(row[1]), styles["body"]),
                Paragraph(f"<b>{escape(row[2])}</b>", styles["body"]),
                Paragraph(escape(row[3]), styles["body"]),
            ]
        )

    table = Table(table_data, colWidths=[2.2 * cm, 6.0 * cm, 2.0 * cm, 5.6 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BACKGROUND),
                ("BOX", (0, 0), (-1, -1), 0.6, LINE_COLOR),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE_COLOR),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return table


def _add_section(story: list, title: str, content: object, styles: dict) -> None:
    story.append(Paragraph(escape(title), styles["section"]))
    story.append(_paragraph(content, styles["body"]))


def _draw_footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setStrokeColor(LINE_COLOR)
    canvas.line(PAGE_MARGIN, 1.35 * cm, LETTER[0] - PAGE_MARGIN, 1.35 * cm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#596579"))
    canvas.drawString(PAGE_MARGIN, 1.0 * cm, "Documento generado localmente por Bitácora de Observación.")
    canvas.drawRightString(LETTER[0] - PAGE_MARGIN, 1.0 * cm, f"Página {doc.page}")
    canvas.restoreState()


def generate_bitacora_pdf(
    bitacora: dict,
    alumno: dict,
    output_dir: Path | None = None,
) -> Path:
    output_dir = output_dir or pdf_output_dir()
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / _filename(
        alumno.get("apellido", ""),
        alumno.get("nombre", ""),
        bitacora.get("fecha_observacion", ""),
    )

    styles = get_pdf_styles()
    document = SimpleDocTemplate(
        str(pdf_path),
        pagesize=LETTER,
        rightMargin=PAGE_MARGIN,
        leftMargin=PAGE_MARGIN,
        topMargin=PAGE_MARGIN,
        bottomMargin=1.7 * cm,
        title="Bitácora de Observación Conductual",
    )

    story = [
        Paragraph("Bitácora de Observación Conductual", styles["title"]),
        _build_general_data_table(bitacora, alumno, styles),
        Spacer(1, 0.2 * cm),
    ]

    _add_section(story, "Descripción objetiva de la situación", bitacora.get("texto_final"), styles)
    _add_section(story, "Conducta observada", bitacora.get("conducta_observada"), styles)
    _add_section(story, "Intervención realizada", bitacora.get("intervencion_realizada"), styles)
    _add_section(story, "Resultado", bitacora.get("resultado"), styles)
    _add_section(story, "Seguimiento sugerido", bitacora.get("seguimiento"), styles)
    _add_section(story, "Observaciones adicionales", bitacora.get("observaciones"), styles)

    story.append(Spacer(1, 0.35 * cm))
    generated_at = datetime.now().strftime("%d-%m-%Y %H:%M")
    story.append(Paragraph(f"Fecha de generación del PDF: {generated_at}", styles["muted"]))
    story.append(Spacer(1, 1.1 * cm))

    signature = Table(
        [["", ""], ["Firma educadora", "Nombre y timbre institucional"]],
        colWidths=[7.0 * cm, 7.0 * cm],
    )
    signature.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, 1), (0, 1), 0.8, PRIMARY_COLOR),
                ("LINEABOVE", (1, 1), (1, 1), 0.8, PRIMARY_COLOR),
                ("ALIGN", (0, 1), (-1, 1), "CENTER"),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica"),
                ("FONTSIZE", (0, 1), (-1, 1), 8.5),
                ("TEXTCOLOR", (0, 1), (-1, 1), colors.HexColor("#596579")),
                ("TOPPADDING", (0, 1), (-1, 1), 6),
            ]
        )
    )
    story.append(signature)

    document.build(story, onFirstPage=_draw_footer, onLaterPages=_draw_footer)
    return pdf_path

