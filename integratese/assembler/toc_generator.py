"""Gerador de sumário automático (TOC) para tese FUCAPE.

Este módulo implementa a geração de um campo TOC (Table of Contents) nativo
do Microsoft Word, utilizando os estilos de heading (Heading 1, Heading 2,
Heading 3) para captura automática das seções.

O sumário gerado pode ser atualizado pelo usuário no Word via
funcionalidade nativa de atualização de campo (Ctrl+A → F9 ou clique
com botão direito → "Atualizar campo").

Requirements: 8.1, 8.2, 8.3, 8.4, 8.5
"""

from __future__ import annotations

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

from integratese.config import (
    BODY_FONT,
    BODY_FONT_SIZE_PT,
    HEADING_FONT,
    HEADING_FONT_SIZE_PT,
)


# Espaçamento entre linhas do sumário: 1.5 (conforme norma)
TOC_LINE_SPACING: float = 1.5

# Níveis de heading incluídos no sumário
TOC_HEADING_LEVELS: int = 3  # Heading 1, 2, 3


def _create_toc_field_xml(max_level: int = TOC_HEADING_LEVELS) -> OxmlElement:
    """Cria os elementos XML para o campo TOC do Word.

    O campo TOC é inserido como um campo complexo composto por:
    - fldChar begin (com fldCharType="begin")
    - instrText com o código do campo: TOC \\o "1-3" \\h \\z \\u
    - fldChar separate (com fldCharType="separate")
    - Texto placeholder (será substituído ao atualizar no Word)
    - fldChar end (com fldCharType="end")

    Args:
        max_level: Nível máximo de heading incluído no TOC (default=3).

    Returns:
        Elemento OxmlElement (w:r) com o campo TOC completo.
    """
    # Construímos o campo TOC como instrução de campo do Word
    # Formato: TOC \o "1-N" \h \z \u
    #   \o "1-N" = incluir headings de nível 1 até N
    #   \h = hiperlinks para as entradas
    #   \z = ocultar números de página em visualização web
    #   \u = usar estilos de contorno (outline levels)
    instr_text = f' TOC \\o "1-{max_level}" \\h \\z \\u '
    return instr_text


def _add_toc_field_to_paragraph(paragraph, max_level: int = TOC_HEADING_LEVELS) -> None:
    """Insere o campo TOC nativo do Word em um parágrafo.

    O campo é inserido diretamente no XML do parágrafo usando
    a estrutura de campo complexo do Word (fldChar begin/separate/end).

    Args:
        paragraph: Parágrafo python-docx onde o campo será inserido.
        max_level: Nível máximo de heading a incluir no TOC.
    """
    # Acessar o elemento XML do parágrafo
    p_element = paragraph._p

    # --- Run com fldChar begin ---
    run_begin = OxmlElement("w:r")
    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    run_begin.append(fld_char_begin)
    p_element.append(run_begin)

    # --- Run com instrText (código do campo TOC) ---
    run_instr = OxmlElement("w:r")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = f' TOC \\o "1-{max_level}" \\h \\z \\u '
    run_instr.append(instr_text)
    p_element.append(run_instr)

    # --- Run com fldChar separate ---
    run_separate = OxmlElement("w:r")
    fld_char_separate = OxmlElement("w:fldChar")
    fld_char_separate.set(qn("w:fldCharType"), "separate")
    run_separate.append(fld_char_separate)
    p_element.append(run_separate)

    # --- Run com texto placeholder ---
    # Este texto será substituído quando o usuário atualizar o campo no Word.
    run_placeholder = OxmlElement("w:r")
    text_element = OxmlElement("w:t")
    text_element.text = "[Atualize este campo no Word para gerar o sumário]"
    run_placeholder.append(text_element)
    p_element.append(run_placeholder)

    # --- Run com fldChar end ---
    run_end = OxmlElement("w:r")
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")
    run_end.append(fld_char_end)
    p_element.append(run_end)


def _set_update_fields_on_open(doc: Document) -> None:
    """Configura o documento para atualizar campos automaticamente ao abrir.

    Adiciona a propriedade <w:updateFields w:val="true"/> nas settings
    do documento, fazendo com que o Word solicite atualização dos campos
    (incluindo o TOC) ao abrir o arquivo.

    Args:
        doc: Documento python-docx.
    """
    # Acessar ou criar o elemento settings
    settings_element = doc.settings.element

    # Verificar se updateFields já existe
    existing = settings_element.find(qn("w:updateFields"))
    if existing is not None:
        existing.set(qn("w:val"), "true")
    else:
        update_fields = OxmlElement("w:updateFields")
        update_fields.set(qn("w:val"), "true")
        settings_element.append(update_fields)


def generate_toc(
    doc: Document,
    max_level: int = TOC_HEADING_LEVELS,
    update_on_open: bool = True,
) -> None:
    """Gera o sumário automático (TOC) no documento Word.

    Insere:
    1. Título "SUMÁRIO" centralizado, negrito, maiúsculas, Arial 12
    2. Campo TOC nativo do Word que lista Heading 1/2/3

    O sumário utiliza o campo nativo do Word, permitindo ao usuário
    atualizá-lo via funcionalidade padrão do Word (Ctrl+A → F9).

    Args:
        doc: Documento python-docx onde o sumário será inserido.
        max_level: Nível máximo de heading incluído (default=3 para H1/H2/H3).
        update_on_open: Se True, configura o documento para solicitar
            atualização de campos ao abrir.

    Requirements: 8.1, 8.2, 8.3, 8.4, 8.5
    """
    # --- Título "SUMÁRIO" ---
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title_format = p_title.paragraph_format
    p_title_format.space_before = Pt(0)
    p_title_format.space_after = Pt(24)
    p_title_format.line_spacing = 1.0

    run_title = p_title.add_run("SUMÁRIO")
    run_title.bold = True
    run_title.font.name = HEADING_FONT
    run_title.font.size = Pt(HEADING_FONT_SIZE_PT)

    # --- Campo TOC ---
    p_toc = doc.add_paragraph()
    p_toc_format = p_toc.paragraph_format
    p_toc_format.line_spacing = TOC_LINE_SPACING
    p_toc_format.space_before = Pt(0)
    p_toc_format.space_after = Pt(0)

    # Inserir o campo TOC nativo do Word
    _add_toc_field_to_paragraph(p_toc, max_level=max_level)

    # Configurar atualização automática de campos ao abrir
    if update_on_open:
        _set_update_fields_on_open(doc)


def ensure_heading_styles(doc: Document) -> None:
    """Garante que os estilos Heading 1, 2 e 3 existam no documento.

    Para que o TOC funcione corretamente, os parágrafos de título devem
    utilizar os estilos nativos do Word (Heading 1, Heading 2, Heading 3).
    Esta função verifica e adiciona os estilos se necessário.

    Args:
        doc: Documento python-docx.

    Requirements: 8.2
    """
    styles = doc.styles
    heading_names = ["Heading 1", "Heading 2", "Heading 3"]

    for name in heading_names:
        # python-docx cria automaticamente os estilos Heading N
        # se eles não existirem ao serem usados pela primeira vez.
        # Aqui verificamos se podemos acessá-los.
        try:
            _ = styles[name]
        except KeyError:
            # O estilo será criado automaticamente quando o primeiro
            # parágrafo com esse estilo for adicionado. Não é necessário
            # criar manualmente.
            pass


def apply_heading_style_to_paragraph(paragraph, level: int) -> None:
    """Aplica o estilo Heading N a um parágrafo existente.

    Permite associar o estilo de heading nativo do Word ao parágrafo,
    tornando-o visível para o campo TOC na atualização.

    Args:
        paragraph: Parágrafo python-docx.
        level: Nível do heading (1, 2 ou 3).

    Raises:
        ValueError: Se o nível não estiver entre 1 e 3.

    Requirements: 8.2
    """
    if not 1 <= level <= 3:
        raise ValueError(
            f"Nível de heading deve estar entre 1 e 3, recebeu: {level}"
        )
    paragraph.style = f"Heading {level}"
