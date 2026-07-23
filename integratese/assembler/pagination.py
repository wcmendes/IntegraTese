"""Módulo de paginação para o documento de tese FUCAPE.

Implementa a inserção de números de página em algarismos arábicos
no canto superior direito do documento, com a contagem iniciando a
partir da folha de rosto mas exibindo o número somente a partir da
primeira folha da parte textual (introdução).

A paginação utiliza seções do Word (w:sectPr) com headers distintos:
- Seção pré-textual antes da folha de rosto: sem paginação.
- Seção da folha de rosto até antes da introdução: contagem oculta
  (page numbering start=1, mas sem campo PAGE no header).
- Seção textual (a partir da introdução): campo PAGE visível no
  header com alinhamento à direita.

Requirements: 4.8
"""

from __future__ import annotations

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn, nsmap
from docx.section import Section
from docx.shared import Pt

from integratese.config import BODY_FONT, BODY_FONT_SIZE_PT


def _create_page_number_field() -> OxmlElement:
    """Cria o elemento XML de campo PAGE para numeração de página.

    Retorna um elemento <w:fldSimple w:instr=" PAGE "> contendo
    um run com placeholder para o número de página.

    Returns:
        Elemento OxmlElement representando o campo PAGE do Word.
    """
    fld_simple = OxmlElement("w:fldSimple")
    fld_simple.set(qn("w:instr"), " PAGE ")

    # Run interno com placeholder text
    run = OxmlElement("w:r")
    run_props = OxmlElement("w:rPr")

    # Fonte Arial
    r_fonts = OxmlElement("w:rFonts")
    r_fonts.set(qn("w:ascii"), BODY_FONT)
    r_fonts.set(qn("w:hAnsi"), BODY_FONT)
    run_props.append(r_fonts)

    # Tamanho 12pt (valor em half-points: 12 * 2 = 24)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(BODY_FONT_SIZE_PT * 2)))
    run_props.append(sz)

    sz_cs = OxmlElement("w:szCs")
    sz_cs.set(qn("w:val"), str(int(BODY_FONT_SIZE_PT * 2)))
    run_props.append(sz_cs)

    run.append(run_props)

    # Texto placeholder
    text_elem = OxmlElement("w:t")
    text_elem.text = "1"
    run.append(text_elem)

    fld_simple.append(run)
    return fld_simple


def _set_page_number_start(section: Section, start: int) -> None:
    """Define o número inicial de página para uma seção.

    Configura o atributo w:pgNumType no sectPr da seção
    para iniciar a contagem em 'start'.

    Args:
        section: Seção do python-docx.
        start: Número inicial da página (1-indexed).
    """
    sect_pr = section._sectPr
    pg_num_type = sect_pr.find(qn("w:pgNumType"))
    if pg_num_type is None:
        pg_num_type = OxmlElement("w:pgNumType")
        sect_pr.append(pg_num_type)
    pg_num_type.set(qn("w:start"), str(start))


def _add_page_number_to_header(section: Section) -> None:
    """Adiciona campo PAGE ao header da seção, alinhado à direita.

    Cria ou acessa o header default da seção e insere um parágrafo
    com alinhamento à direita contendo o campo de número de página.

    Args:
        section: Seção do python-docx cujo header receberá o número.
    """
    header = section.header
    header.is_linked_to_previous = False

    # Limpar conteúdo existente do header
    for paragraph in header.paragraphs:
        p_elem = paragraph._element
        p_elem.getparent().remove(p_elem)

    # Criar parágrafo no header com alinhamento à direita
    p = header.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_format = p.paragraph_format
    p_format.space_before = Pt(0)
    p_format.space_after = Pt(0)

    # Inserir campo PAGE via lxml
    page_field = _create_page_number_field()
    p._element.append(page_field)


def _clear_header(section: Section) -> None:
    """Remove conteúdo do header de uma seção (sem número de página).

    Desvincula o header de seções anteriores e limpa seu conteúdo.

    Args:
        section: Seção cujo header será limpo.
    """
    header = section.header
    header.is_linked_to_previous = False

    # Limpar todos os parágrafos do header
    for paragraph in header.paragraphs:
        p_elem = paragraph._element
        p_elem.getparent().remove(p_elem)

    # Adicionar parágrafo vazio para manter header válido
    header.add_paragraph()


def insert_pagination(
    doc: Document,
    pretextual_section_count: int = 1,
    textual_start_page: int | None = None,
) -> None:
    """Insere paginação no documento conforme normas FUCAPE.

    A contagem de páginas inicia na folha de rosto (segunda página
    física do documento), mas o número só é exibido a partir da
    primeira página do conteúdo textual (introdução).

    Este método assume que o documento já possui seções configuradas
    com quebras de seção entre as partes pré-textuais e textuais.
    Se o documento tiver apenas uma seção, a paginação é aplicada
    integralmente.

    Estratégia de seções:
    - Seções com índice < pretextual_section_count: header vazio,
      sem exibição de número.
    - Seções com índice >= pretextual_section_count: header com
      campo PAGE no canto superior direito.

    A contagem inicia em 1 na folha de rosto (segunda página da capa).

    Args:
        doc: Documento python-docx já montado.
        pretextual_section_count: Número de seções antes da parte
            textual (seções cujo header ficará vazio). Default: 1
            (apenas a primeira seção = capa + pré-textuais sem número).
        textual_start_page: Número da página em que inicia a parte
            textual. Se None, será calculado automaticamente como
            pretextual_section_count + 1 (a folha de rosto é página 1).
    """
    sections = list(doc.sections)

    if not sections:
        return

    if len(sections) == 1:
        # Documento com seção única: aplicar paginação simples
        section = sections[0]
        _set_page_number_start(section, 1)
        _add_page_number_to_header(section)
        return

    # Processar seções do documento
    for idx, section in enumerate(sections):
        if idx < pretextual_section_count:
            # Seção pré-textual: sem número de página visível
            _clear_header(section)
        else:
            # Seção textual: exibir número de página
            _add_page_number_to_header(section)

    # Configurar início da contagem na primeira seção textual
    if pretextual_section_count < len(sections):
        textual_section = sections[pretextual_section_count]
        start_page = textual_start_page or (pretextual_section_count + 1)
        _set_page_number_start(textual_section, start_page)


def apply_thesis_pagination(doc: Document) -> None:
    """Aplica paginação conforme normas FUCAPE para tese completa.

    Comportamento padrão para teses:
    - A capa é a página 0 (não contada).
    - A contagem inicia na folha de rosto (página 1).
    - O número de página é exibido somente a partir da introdução
      (primeira página da parte textual).

    Este método percorre as seções do documento e identifica a
    divisão entre pré-textual e textual pela posição das seções.
    Para documentos com seção única, aplica paginação simples
    começando da página 1.

    Args:
        doc: Documento python-docx da tese montada.
    """
    sections = list(doc.sections)

    if not sections:
        return

    if len(sections) == 1:
        # Seção única: numerar tudo a partir de 1
        _set_page_number_start(sections[0], 1)
        _add_page_number_to_header(sections[0])
        return

    # Para teses com múltiplas seções:
    # Seção 0 = capa (sem contagem, sem exibição)
    # Seção 1 = folha de rosto até fim do pré-textual (contagem inicia em 1,
    #            sem exibição)
    # Seção 2+ = textual (exibição do número)

    # Primeira seção (capa): sem número
    _clear_header(sections[0])

    if len(sections) >= 2:
        # Segunda seção (pré-textual após capa): contagem inicia mas sem exibição
        _clear_header(sections[1])
        _set_page_number_start(sections[1], 1)

    # Seções textuais (a partir da terceira): exibir número
    for section in sections[2:]:
        _add_page_number_to_header(section)
