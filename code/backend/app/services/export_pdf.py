"""Render a print-ready PDF from the shared export table model."""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from weasyprint import CSS, HTML

from app.services.export_data import build_export

APP_DIR = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = APP_DIR / "templates" / "pdf"


def pdf_bytes(view: dict, view_kind: str, ids: str = "all", week: str = "both") -> bytes:
    """Return one A4 landscape page for each selected class, teacher or room."""
    data = build_export(view, view_kind, ids, week)
    environment = Environment(
        loader=FileSystemLoader(TEMPLATE_DIR),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = environment.get_template("routine.html")
    html = template.render(data=data)
    css = CSS(filename=str(TEMPLATE_DIR / "routine.css"))
    return HTML(string=html).write_pdf(stylesheets=[css])
