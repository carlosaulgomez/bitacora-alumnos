from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm


PAGE_MARGIN = 1.7 * cm
PRIMARY_COLOR = colors.HexColor("#24324A")
SECONDARY_COLOR = colors.HexColor("#596579")
LINE_COLOR = colors.HexColor("#D8DEE8")
LIGHT_BACKGROUND = colors.HexColor("#F5F7FA")


def get_pdf_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "BitacoraTitle",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=PRIMARY_COLOR,
            spaceAfter=14,
            alignment=1,
        ),
        "section": ParagraphStyle(
            "BitacoraSection",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=13,
            textColor=PRIMARY_COLOR,
            spaceBefore=10,
            spaceAfter=5,
        ),
        "body": ParagraphStyle(
            "BitacoraBody",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9.6,
            leading=13.5,
            textColor=colors.HexColor("#202632"),
            spaceAfter=5,
        ),
        "muted": ParagraphStyle(
            "BitacoraMuted",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            textColor=SECONDARY_COLOR,
        ),
    }

