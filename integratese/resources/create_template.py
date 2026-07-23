"""Script utilitário para gerar o template base FUCAPE como .docx.

Este script cria o arquivo fucape_template.docx com os estilos básicos
configurados conforme as normas FUCAPE (Heading 1/2/3, Normal, margens).

Execute: python -m integratese.resources.create_template
"""

from pathlib import Path

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH


def create_fucape_template() -> Path:
    """Cria o arquivo fucape_template.docx com estilos FUCAPE configurados."""
    doc = Document()

    # Configurar margens FUCAPE
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(3.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.0)

    # Configurar estilo Normal
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Arial"
    normal_style.font.size = Pt(12)
    normal_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal_style.paragraph_format.space_before = Pt(6)
    normal_style.paragraph_format.space_after = Pt(6)
    normal_style.paragraph_format.line_spacing = 2.0
    normal_style.paragraph_format.first_line_indent = Cm(1.25)

    # Configurar Heading 1
    h1_style = doc.styles["Heading 1"]
    h1_style.font.name = "Arial"
    h1_style.font.size = Pt(12)
    h1_style.font.bold = True
    h1_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h1_style.paragraph_format.space_before = Pt(24)
    h1_style.paragraph_format.space_after = Pt(24)
    h1_style.paragraph_format.line_spacing = 1.0
    h1_style.paragraph_format.first_line_indent = Cm(0)

    # Configurar Heading 2
    h2_style = doc.styles["Heading 2"]
    h2_style.font.name = "Arial"
    h2_style.font.size = Pt(12)
    h2_style.font.bold = False
    h2_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h2_style.paragraph_format.space_before = Pt(24)
    h2_style.paragraph_format.space_after = Pt(24)
    h2_style.paragraph_format.line_spacing = 1.0
    h2_style.paragraph_format.first_line_indent = Cm(0)

    # Configurar Heading 3
    h3_style = doc.styles["Heading 3"]
    h3_style.font.name = "Arial"
    h3_style.font.size = Pt(12)
    h3_style.font.bold = True
    h3_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h3_style.paragraph_format.space_before = Pt(24)
    h3_style.paragraph_format.space_after = Pt(24)
    h3_style.paragraph_format.line_spacing = 1.0
    h3_style.paragraph_format.first_line_indent = Cm(0)

    # Adicionar um parágrafo placeholder para que o documento não esteja vazio
    p = doc.add_paragraph(style="Normal")
    p.add_run("[Template FUCAPE - Este documento serve como base de estilos]")

    # Salvar no diretório de recursos
    output_path = Path(__file__).parent / "fucape_template.docx"
    doc.save(str(output_path))
    return output_path


if __name__ == "__main__":
    path = create_fucape_template()
    print(f"Template criado em: {path}")
