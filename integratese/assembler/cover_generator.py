"""Gerador de páginas de capa e pré-textuais da tese FUCAPE.

Este módulo implementa a geração das seguintes páginas:
- Capa (cover page)
- Folha de rosto (title page)
- Folha de aprovação (approval page)
- Dedicatória (dedication)
- Epígrafe (epigraph)

Segue as normas de formatação do template FUCAPE conforme especificado
no manual de formatação e normalização de trabalhos acadêmicos.

Requirements: 2.2, 2.3, 23.1, 23.2, 23.3
"""

from __future__ import annotations

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from integratese.config import (
    BODY_FONT,
    BODY_FONT_SIZE_PT,
    DEDICATORIA_TOP_MARGIN_CM,
    DEDICATORIA_LEFT_INDENT_CM,
    EPIGRAFE_BOTTOM_MARGIN_CM,
    EPIGRAFE_LEFT_INDENT_CM,
    PAGE_HEIGHT_CM,
    MARGIN_TOP_CM,
    MARGIN_BOTTOM_CM,
)
from integratese.models.metadata import Metadata


def _add_empty_paragraphs(doc: Document, count: int) -> None:
    """Adiciona parágrafos vazios (espaços simples) ao documento.

    Args:
        doc: Documento python-docx.
        count: Número de parágrafos vazios a inserir.
    """
    for _ in range(count):
        p = doc.add_paragraph()
        # Garantir espaçamento simples (single spacing)
        p_format = p.paragraph_format
        p_format.space_before = Pt(0)
        p_format.space_after = Pt(0)
        p_format.line_spacing = 1.0


def _add_centered_bold_paragraph(
    doc: Document,
    text: str,
    font_name: str = BODY_FONT,
    font_size: float = BODY_FONT_SIZE_PT,
    uppercase: bool = True,
) -> None:
    """Adiciona um parágrafo centralizado e em negrito.

    Args:
        doc: Documento python-docx.
        text: Texto do parágrafo.
        font_name: Nome da fonte.
        font_size: Tamanho da fonte em pontos.
        uppercase: Se True, converte texto para maiúsculas.
    """
    display_text = text.upper() if uppercase else text
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_format = p.paragraph_format
    p_format.space_before = Pt(0)
    p_format.space_after = Pt(0)
    p_format.line_spacing = 1.0
    run = p.add_run(display_text)
    run.bold = True
    run.font.name = font_name
    run.font.size = Pt(font_size)


def _add_page_break(doc: Document) -> None:
    """Adiciona uma quebra de página ao documento."""
    doc.add_page_break()


def generate_cover_page(doc: Document, metadata: Metadata) -> None:
    """Gera a página de capa conforme normas FUCAPE.

    Layout da capa:
    - Nome da instituição (centralizado, negrito, maiúsculas, Arial 12)
    - 4 espaços simples
    - Nome do autor (centralizado, negrito, maiúsculas, Arial 12)
    - 11 espaços simples
    - Título (centralizado, negrito, maiúsculas, Arial 12)
    - Subtítulo se houver (centralizado, negrito, minúsculas, Arial 12)
    - 21 espaços simples
    - Cidade (centralizado, negrito, maiúsculas, Arial 12)
    - Ano (centralizado, negrito, Arial 12)

    Args:
        doc: Documento python-docx onde a capa será inserida.
        metadata: Metadados da tese com informações do autor, título, etc.
    """
    # Instituição (unidade)
    _add_centered_bold_paragraph(doc, metadata.unidade, uppercase=True)

    # 4 espaços simples entre instituição e autor
    _add_empty_paragraphs(doc, 4)

    # Nome do autor
    _add_centered_bold_paragraph(doc, metadata.autor, uppercase=True)

    # 11 espaços simples entre autor e título
    _add_empty_paragraphs(doc, 11)

    # Título (maiúsculas)
    _add_centered_bold_paragraph(doc, metadata.titulo, uppercase=True)

    # Subtítulo (minúsculas) se presente
    if metadata.subtitulo:
        _add_centered_bold_paragraph(
            doc, metadata.subtitulo, uppercase=False
        )

    # 21 espaços simples entre título e cidade
    _add_empty_paragraphs(doc, 21)

    # Cidade (maiúsculas)
    _add_centered_bold_paragraph(doc, metadata.cidade, uppercase=True)

    # Ano (sem uppercase forçado — é numérico)
    _add_centered_bold_paragraph(doc, str(metadata.ano), uppercase=False)

    # Quebra de página
    _add_page_break(doc)


def generate_title_page(doc: Document, metadata: Metadata) -> None:
    """Gera a folha de rosto conforme normas FUCAPE.

    Layout da folha de rosto:
    - Nome do autor (centralizado, negrito, maiúsculas, Arial 12)
    - 11 espaços simples
    - Título e subtítulo (centralizado, negrito, título maiúsculas, subtítulo minúsculas, Arial 12)
    - 6 espaços simples
    - Natureza do trabalho (recuado, Arial 12, espaçamento simples)
    - Orientador (recuado, Arial 12)
    - 11 espaços simples
    - Cidade (centralizado, negrito, maiúsculas, Arial 12)
    - Ano (centralizado, negrito, Arial 12)

    Args:
        doc: Documento python-docx onde a folha de rosto será inserida.
        metadata: Metadados da tese.
    """
    # Nome do autor
    _add_centered_bold_paragraph(doc, metadata.autor, uppercase=True)

    # 11 espaços simples
    _add_empty_paragraphs(doc, 11)

    # Título (maiúsculas)
    _add_centered_bold_paragraph(doc, metadata.titulo, uppercase=True)

    # Subtítulo (minúsculas) se presente
    if metadata.subtitulo:
        _add_centered_bold_paragraph(
            doc, metadata.subtitulo, uppercase=False
        )

    # 6 espaços simples
    _add_empty_paragraphs(doc, 6)

    # Natureza do trabalho (recuado 8cm da margem esquerda)
    nature_text = (
        f"Tese apresentada ao {metadata.programa} da "
        f"{metadata.unidade} como requisito parcial para a "
        f"obtenção do título de Doutor."
    )
    p_nature = doc.add_paragraph()
    p_nature.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_format = p_nature.paragraph_format
    p_format.left_indent = Cm(8)
    p_format.space_before = Pt(0)
    p_format.space_after = Pt(0)
    p_format.line_spacing = 1.0
    run = p_nature.add_run(nature_text)
    run.font.name = BODY_FONT
    run.font.size = Pt(BODY_FONT_SIZE_PT)

    # Orientador
    p_advisor = doc.add_paragraph()
    p_advisor.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_format_adv = p_advisor.paragraph_format
    p_format_adv.left_indent = Cm(8)
    p_format_adv.space_before = Pt(12)
    p_format_adv.space_after = Pt(0)
    p_format_adv.line_spacing = 1.0
    run_adv = p_advisor.add_run(f"Orientador: {metadata.orientador}")
    run_adv.font.name = BODY_FONT
    run_adv.font.size = Pt(BODY_FONT_SIZE_PT)

    # 11 espaços simples
    _add_empty_paragraphs(doc, 11)

    # Cidade (maiúsculas)
    _add_centered_bold_paragraph(doc, metadata.cidade, uppercase=True)

    # Ano
    _add_centered_bold_paragraph(doc, str(metadata.ano), uppercase=False)

    # Quebra de página
    _add_page_break(doc)


def generate_approval_page(doc: Document, metadata: Metadata) -> None:
    """Gera a folha de aprovação conforme normas FUCAPE.

    Layout:
    - Nome do autor (centralizado, negrito, maiúsculas, Arial 12)
    - 3 espaços simples
    - Título e subtítulo (centralizado, negrito, título maiúsculas, subtítulo minúsculas)
    - 3 espaços simples
    - Natureza do trabalho (justificado, Arial 12)
    - 2 espaços simples
    - Data de aprovação (à esquerda, Arial 12)
    - 2 espaços simples
    - Membros da banca (nome, titulação, instituição — cada um separado por 2 espaços)

    Args:
        doc: Documento python-docx.
        metadata: Metadados da tese com informações da banca.
    """
    # Nome do autor
    _add_centered_bold_paragraph(doc, metadata.autor, uppercase=True)

    # 3 espaços simples
    _add_empty_paragraphs(doc, 3)

    # Título
    _add_centered_bold_paragraph(doc, metadata.titulo, uppercase=True)

    # Subtítulo se presente
    if metadata.subtitulo:
        _add_centered_bold_paragraph(
            doc, metadata.subtitulo, uppercase=False
        )

    # 3 espaços simples
    _add_empty_paragraphs(doc, 3)

    # Natureza do trabalho
    nature_text = (
        f"Tese apresentada ao {metadata.programa} da "
        f"{metadata.unidade} como requisito parcial para a "
        f"obtenção do título de Doutor."
    )
    p_nature = doc.add_paragraph()
    p_nature.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_format = p_nature.paragraph_format
    p_format.space_before = Pt(0)
    p_format.space_after = Pt(0)
    p_format.line_spacing = 1.0
    run = p_nature.add_run(nature_text)
    run.font.name = BODY_FONT
    run.font.size = Pt(BODY_FONT_SIZE_PT)

    # 2 espaços simples
    _add_empty_paragraphs(doc, 2)

    # Data de aprovação (placeholder — data preenchida pelo aluno)
    p_date = doc.add_paragraph()
    p_date.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_format_date = p_date.paragraph_format
    p_format_date.space_before = Pt(0)
    p_format_date.space_after = Pt(0)
    p_format_date.line_spacing = 1.0
    run_date = p_date.add_run("Aprovada em ___/___/______")
    run_date.font.name = BODY_FONT
    run_date.font.size = Pt(BODY_FONT_SIZE_PT)

    # 2 espaços simples
    _add_empty_paragraphs(doc, 2)

    # Membros da banca
    for member in metadata.banca:
        # Linha com nome e titulação
        p_member = doc.add_paragraph()
        p_member.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_format_m = p_member.paragraph_format
        p_format_m.space_before = Pt(0)
        p_format_m.space_after = Pt(0)
        p_format_m.line_spacing = 1.0

        run_name = p_member.add_run(member.nome)
        run_name.font.name = BODY_FONT
        run_name.font.size = Pt(BODY_FONT_SIZE_PT)

        # Titulação e instituição
        p_inst = doc.add_paragraph()
        p_inst.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_format_inst = p_inst.paragraph_format
        p_format_inst.space_before = Pt(0)
        p_format_inst.space_after = Pt(0)
        p_format_inst.line_spacing = 1.0

        run_inst = p_inst.add_run(
            f"{member.titulacao} — {member.instituicao}"
        )
        run_inst.font.name = BODY_FONT
        run_inst.font.size = Pt(BODY_FONT_SIZE_PT)

        # 2 espaços entre membros
        _add_empty_paragraphs(doc, 2)

    # Quebra de página
    _add_page_break(doc)


def generate_dedication(doc: Document, text: str) -> None:
    """Gera a página de dedicatória conforme normas FUCAPE.

    Posicionamento:
    - 15 cm da margem superior
    - Recuado 10 cm da margem esquerda
    - Fonte Arial 12, espaçamento 1.5
    - Sem título na página

    A implementação usa parágrafos vazios para alcançar o
    posicionamento de 15cm a partir do topo.

    Args:
        doc: Documento python-docx.
        text: Texto da dedicatória.

    Requirements: 23.1
    """
    # Calcular quantos parágrafos vazios são necessários para alcançar 15cm do topo.
    # Com fonte Arial 12 e espaçamento simples, cada linha ocupa ~0.5cm (aprox).
    # A margem superior é 3cm, então precisamos de 15 - 3 = 12cm de espaço.
    # Com espaçamento simples Arial 12 (~14.4pt por linha = ~0.508cm), 
    # precisamos de ~24 linhas vazias.
    # Usamos spacing_before no parágrafo para posicionar exatamente.
    
    # Adicionar espaço antes (15cm - margem superior de 3cm = 12cm do topo do conteúdo)
    space_from_content_top_cm = DEDICATORIA_TOP_MARGIN_CM - MARGIN_TOP_CM
    
    # Criar parágrafo com espaço antes para posicionamento
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_format = p.paragraph_format
    p_format.space_before = Cm(space_from_content_top_cm)
    p_format.space_after = Pt(0)
    p_format.line_spacing = 1.5
    p_format.left_indent = Cm(DEDICATORIA_LEFT_INDENT_CM)

    run = p.add_run(text)
    run.font.name = BODY_FONT
    run.font.size = Pt(BODY_FONT_SIZE_PT)

    # Quebra de página
    _add_page_break(doc)


def generate_epigraph(doc: Document, text: str, authorship: str) -> None:
    """Gera a página de epígrafe conforme normas FUCAPE.

    Posicionamento:
    - 2 cm da margem inferior
    - Recuado 7 cm da margem esquerda
    - Fonte Arial 12, espaçamento 1.5
    - Com indicação de autoria entre parênteses
    - Sem título na página

    A implementação usa spacing_before para posicionar o texto
    próximo à parte inferior da página.

    Args:
        doc: Documento python-docx.
        text: Texto da epígrafe (citação).
        authorship: Indicação de autoria (ex: "Autor, Ano").

    Requirements: 23.2, 23.3
    """
    # Para posicionar a 2cm da margem inferior, calculamos o espaço
    # necessário a partir do topo da página.
    # Área útil = PAGE_HEIGHT - MARGIN_TOP - MARGIN_BOTTOM = 29.7 - 3 - 2 = 24.7cm
    # Posição desejada: 2cm da margem inferior = área útil - 2cm = 22.7cm do topo do conteúdo
    # Estimativa: texto da epígrafe ~2cm, então space_before ~20.7cm
    usable_height_cm = PAGE_HEIGHT_CM - MARGIN_TOP_CM - MARGIN_BOTTOM_CM
    # Posicionar de forma que a parte inferior do texto fique a 2cm do bottom
    # Reservar ~2.5cm para o texto + autoria
    text_estimate_cm = 2.5
    space_before_cm = usable_height_cm - EPIGRAFE_BOTTOM_MARGIN_CM - text_estimate_cm

    # Texto da epígrafe
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_format = p.paragraph_format
    p_format.space_before = Cm(space_before_cm)
    p_format.space_after = Pt(0)
    p_format.line_spacing = 1.5
    p_format.left_indent = Cm(EPIGRAFE_LEFT_INDENT_CM)

    run = p.add_run(f'"{text}"')
    run.font.name = BODY_FONT
    run.font.size = Pt(BODY_FONT_SIZE_PT)

    # Autoria entre parênteses
    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_format_auth = p_auth.paragraph_format
    p_format_auth.space_before = Pt(0)
    p_format_auth.space_after = Pt(0)
    p_format_auth.line_spacing = 1.5
    p_format_auth.left_indent = Cm(EPIGRAFE_LEFT_INDENT_CM)

    run_auth = p_auth.add_run(f"({authorship})")
    run_auth.font.name = BODY_FONT
    run_auth.font.size = Pt(BODY_FONT_SIZE_PT)

    # Quebra de página
    _add_page_break(doc)
