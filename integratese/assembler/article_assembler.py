"""Assembler para modo artigo isolado.

Gera um documento Word (.docx) formatado conforme normas FUCAPE para um
artigo acadêmico individual, sem a estrutura completa da tese.

Estrutura do documento gerado:
1. Página de informações (título, autor, titulação, vínculo institucional,
   e-mail, ORCID, resumo, palavras-chave, abstract, keywords)
2. Texto do artigo com formatação FUCAPE

Formatação aplicada:
- Margens: superior 3cm, inferior 2cm, esquerda 3cm, direita 2cm
- Espaçamento simples entre linhas
- Sem espaço entre parágrafos
- Recuo de parágrafo de 1,25cm na primeira linha
- Numeração de elementos gráficos a partir de 1

Requirements: 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 11.7
"""

from __future__ import annotations

import copy
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.table import Table
from docx.text.paragraph import Paragraph

from integratese.models.config import TemplateConfig
from integratese.models.metadata import Metadata
from integratese.styles.figure_formatter import FigureFormatter
from integratese.styles.table_formatter import TableFormatter

logger = logging.getLogger(__name__)


@dataclass
class ArticleMetadata:
    """Metadados específicos para formatação do artigo isolado.

    Contém as informações exibidas na página de informações do artigo.
    """

    titulo: str
    autor: str
    titulacao: str = ""
    vinculo_institucional: str = ""
    email: str = ""
    orcid: str = ""
    resumo: str = ""
    palavras_chave: list[str] = field(default_factory=list)
    abstract: str = ""
    keywords: list[str] = field(default_factory=list)

    @classmethod
    def from_metadata(cls, metadata: Metadata) -> ArticleMetadata:
        """Cria ArticleMetadata a partir de um objeto Metadata da tese.

        Args:
            metadata: Metadados gerais da tese.

        Returns:
            ArticleMetadata com campos preenchidos a partir dos metadados.
        """
        return cls(
            titulo=metadata.titulo,
            autor=metadata.autor,
            titulacao="",  # Não disponível no Metadata geral
            vinculo_institucional=metadata.unidade,
            email="",
            orcid="",
            resumo=metadata.resumo,
            palavras_chave=list(metadata.palavras_chave),
            abstract=metadata.abstract,
            keywords=list(metadata.keywords),
        )


# Configuração específica do modo artigo isolado (Apêndice K do manual FUCAPE)
_ARTICLE_TEMPLATE = TemplateConfig(
    margin_top=3.0,
    margin_bottom=2.0,
    margin_left=3.0,
    margin_right=2.0,
    body_font="Times New Roman",
    body_size=12.0,
    body_line_spacing=1.0,  # Simples
    body_paragraph_indent=1.25,
    body_spacing_before=0.0,  # Sem espaço entre parágrafos
    body_spacing_after=0.0,  # Sem espaço entre parágrafos
    body_alignment="justify",
    heading_font="Times New Roman",
    heading_size=12.0,
    heading_spacing_before=24.0,
    heading_spacing_after=24.0,
    heading_line_spacing=1.0,
    caption_font="Times New Roman",
    caption_size=10.0,
)


class ArticleAssembler:
    """Assembler para geração de artigo isolado no padrão FUCAPE.

    Gera um documento Word completo com página de informações seguida
    do texto do artigo, aplicando formatação conforme normas FUCAPE.

    Args:
        template: Configuração de template. Se None, usa config de artigo isolado.
    """

    def __init__(self, template: Optional[TemplateConfig] = None) -> None:
        self.template = template or _ARTICLE_TEMPLATE
        self._table_formatter = TableFormatter(self.template)
        self._figure_formatter = FigureFormatter(self.template)

    def assemble(
        self,
        article_metadata: ArticleMetadata,
        source_doc: Optional[Document] = None,
        skip_info_page: bool = False,
    ) -> Document:
        """Monta o documento do artigo isolado completo.

        Quando skip_info_page=True e source_doc fornecido, trabalha IN-PLACE
        sobre uma cópia do documento fonte, preservando imagens, numeração,
        campos Zotero e conteúdo complexo. Apenas aplica formatação FUCAPE.

        Quando skip_info_page=False, cria documento com página de informações
        seguida do conteúdo transferido do documento fonte.

        Args:
            article_metadata: Metadados do artigo (título, autor, resumo, etc.).
            source_doc: Documento fonte com o texto do artigo (opcional).
            skip_info_page: Se True, pula a página de informações e aplica
                apenas a formatação ao conteúdo do documento fonte.

        Returns:
            Documento Word formatado pronto para salvar.
        """
        if skip_info_page and source_doc is not None:
            # Abordagem IN-PLACE: trabalha sobre cópia do documento fonte,
            # preservando imagens, numeração, campos Zotero e formatação complexa.
            from io import BytesIO

            buf = BytesIO()
            source_doc.save(buf)
            buf.seek(0)
            doc_copy = Document(buf)
            doc_copy = self._format_in_place(doc_copy)
            logger.info("Artigo isolado formatado in-place: '%s'", article_metadata.titulo[:60])
            return doc_copy
        else:
            # Abordagem original: cria novo documento com info page + transfere conteúdo
            doc = Document()
            self._apply_page_setup(doc)

            if not skip_info_page:
                self._build_info_page(doc, article_metadata)

            if source_doc is not None:
                self._insert_article_content(doc, source_doc)

            logger.info("Artigo isolado montado: '%s'", article_metadata.titulo[:60])
            return doc

    # ------------------------------------------------------------------
    # Formatação IN-PLACE (preserva imagens, numeração, Zotero fields)
    # ------------------------------------------------------------------

    def _format_in_place(self, doc: Document) -> Document:
        """Aplica formatação FUCAPE ao documento existente sem recriar conteúdo.

        Preserva: imagens, numeração de headings, campos Zotero, elementos
        complexos de XML. Apenas altera propriedades de formatação.

        Args:
            doc: Documento python-docx (cópia do fonte).

        Returns:
            O mesmo documento com formatação aplicada.
        """
        # 1. Configurar margens
        for section in doc.sections:
            section.page_width = Cm(21.0)
            section.page_height = Cm(29.7)
            section.orientation = WD_ORIENT.PORTRAIT
            section.top_margin = Cm(self.template.margin_top)
            section.bottom_margin = Cm(self.template.margin_bottom)
            section.left_margin = Cm(self.template.margin_left)
            section.right_margin = Cm(self.template.margin_right)

        # 2. Formatar parágrafos com tracking de seção resumo/abstract
        in_abstract_section = False
        for paragraph in doc.paragraphs:
            style_name = paragraph.style.name if paragraph.style else ""
            text = paragraph.text.strip()

            # Detectar seções de resumo/abstract (próximos parágrafos sem recuo)
            if style_name.startswith("Heading"):
                text_upper = text.upper()
                if text_upper in ("RESUMO", "ABSTRACT"):
                    in_abstract_section = True
                else:
                    in_abstract_section = False
                self._format_heading_in_place(paragraph, style_name)
            else:
                self._format_body_in_place(paragraph, in_abstract_section)
                # Sair da seção abstract ao encontrar palavras-chave
                text_lower = text.lower()
                if text_lower.startswith("keywords:"):
                    in_abstract_section = False

        # 3. Formatar tabelas
        for table in doc.tables:
            self._format_table_in_place(table)

        return doc

    def _format_heading_in_place(self, paragraph: Paragraph, style_name: str) -> None:
        """Aplica formatação de heading SEM alterar texto/numeração.

        Preserva o texto original incluindo numeração (ex: "1 INTRODUÇÃO").
        Apenas aplica formatação de fonte, espaçamento e alinhamento.

        Args:
            paragraph: Parágrafo com estilo de heading.
            style_name: Nome do estilo (ex: 'Heading 1', 'Heading 2').
        """
        level = 1
        if "2" in style_name:
            level = 2
        elif "3" in style_name:
            level = 3
        elif "4" in style_name:
            level = 4

        # Configurar formato do parágrafo
        pf = paragraph.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.space_before = Pt(self.template.heading_spacing_before)
        pf.space_after = Pt(self.template.heading_spacing_after)
        pf.line_spacing = self.template.heading_line_spacing
        pf.first_line_indent = Cm(0)  # Sem recuo para headings

        # Negrito conforme nível (Apêndice K FUCAPE):
        # Nível 1 e 2: negrito; Nível 3: negrito; Nível 4: sem negrito
        is_bold = level <= 3

        # Aplicar fonte a todos os runs SEM alterar texto
        for run in paragraph.runs:
            run.font.name = self.template.heading_font
            run.font.size = Pt(self.template.heading_size)
            run.bold = is_bold

    def _format_body_in_place(
        self, paragraph: Paragraph, in_abstract_section: bool = False
    ) -> None:
        """Aplica formatação de corpo de texto SEM alterar conteúdo.

        Preserva: imagens (w:drawing), campos Zotero (w:fldChar),
        runs com italic (palavras estrangeiras), todo conteúdo XML.

        Args:
            paragraph: Parágrafo de corpo de texto.
            in_abstract_section: Se True, não aplica recuo (seção resumo/abstract).
        """
        text = paragraph.text.strip().lower()

        # Configurar formato do parágrafo
        pf = paragraph.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.space_before = Pt(self.template.body_spacing_before)
        pf.space_after = Pt(self.template.body_spacing_after)
        pf.line_spacing = self.template.body_line_spacing

        # Determinar recuo: sem recuo para resumo/abstract e palavras-chave
        no_indent = (
            in_abstract_section
            or text.startswith("palavras-chave:")
            or text.startswith("palavras chave:")
            or text.startswith("keywords:")
        )
        if no_indent:
            pf.first_line_indent = Cm(0)
        else:
            pf.first_line_indent = Cm(self.template.body_paragraph_indent)

        # Aplicar fonte a todos os runs SEM alterar texto ou italic
        for run in paragraph.runs:
            run.font.name = self.template.body_font
            run.font.size = Pt(self.template.body_size)
            # Preservar italic (palavras estrangeiras etc.)
            # Não resetar run.bold — preserve se havia algum negrito intencional
            # (exceto em corpo normal onde não deveria haver)

    def _format_table_in_place(self, table: Table) -> None:
        """Aplica formatação de tabela: Times New Roman 10, sem bordas laterais, header bold.

        Args:
            table: Tabela python-docx.
        """
        # Aplicar formatação de conteúdo (fonte Arial/Times 10, espaçamento)
        self._table_formatter.format_content(table)
        # Remover bordas laterais
        self._table_formatter.remove_lateral_borders(table)
        # Negrito na primeira linha (cabeçalho)
        if table.rows:
            for cell in table.rows[0].cells:
                for para in cell.paragraphs:
                    for run in para.runs:
                        run.bold = True

    @staticmethod
    def extract_metadata_from_doc(source_doc: Document) -> ArticleMetadata:
        """Extrai metadados automaticamente de um documento fonte.

        Tenta detectar título (primeiro Heading 1 ou texto em negrito),
        resumo (texto após "RESUMO"), abstract (texto após "ABSTRACT"),
        palavras-chave e keywords a partir do conteúdo do documento.

        Args:
            source_doc: Documento Word fonte.

        Returns:
            ArticleMetadata com campos preenchidos a partir do documento.
        """
        titulo = ""
        resumo = ""
        abstract = ""
        palavras_chave: list[str] = []
        keywords: list[str] = []
        autor = ""

        collecting = None  # "resumo", "abstract", None

        for para in source_doc.paragraphs:
            text = para.text.strip()
            style = para.style.name if para.style else ""

            # Detectar título (primeiro Heading 1)
            if not titulo and style.startswith("Heading 1"):
                titulo = text
                collecting = None
                continue

            # Detectar RESUMO
            if text.upper() == "RESUMO":
                collecting = "resumo"
                continue

            # Detectar ABSTRACT
            if text.upper() == "ABSTRACT":
                collecting = "abstract"
                continue

            # Detectar palavras-chave
            if text.lower().startswith("palavras-chave:") or text.lower().startswith("palavras chave:"):
                kw_text = text.split(":", 1)[1].strip().rstrip(".")
                palavras_chave = [k.strip() for k in kw_text.split(";") if k.strip()]
                collecting = None
                continue

            # Detectar keywords
            if text.lower().startswith("keywords:"):
                kw_text = text.split(":", 1)[1].strip().rstrip(".")
                keywords = [k.strip() for k in kw_text.split(";") if k.strip()]
                collecting = None
                continue

            # Coletar texto de resumo/abstract
            if collecting == "resumo" and text:
                if resumo:
                    resumo += " " + text
                else:
                    resumo = text
            elif collecting == "abstract" and text:
                if abstract:
                    abstract += " " + text
                else:
                    abstract = text

            # Se encontrou outro heading, parar de coletar
            if style.startswith("Heading") and collecting:
                collecting = None

        return ArticleMetadata(
            titulo=titulo or "Artigo",
            autor=autor,
            resumo=resumo,
            palavras_chave=palavras_chave,
            abstract=abstract,
            keywords=keywords,
        )

    def _apply_page_setup(self, doc: Document) -> None:
        """Aplica configuração de página (margens, tamanho A4).

        Args:
            doc: Documento python-docx a configurar.
        """
        for section in doc.sections:
            section.page_width = Cm(21.0)
            section.page_height = Cm(29.7)
            section.orientation = WD_ORIENT.PORTRAIT
            section.top_margin = Cm(self.template.margin_top)
            section.bottom_margin = Cm(self.template.margin_bottom)
            section.left_margin = Cm(self.template.margin_left)
            section.right_margin = Cm(self.template.margin_right)

    def _build_info_page(self, doc: Document, meta: ArticleMetadata) -> None:
        """Constrói a página de informações do artigo.

        Insere na ordem: título, autor, titulação, vínculo institucional,
        e-mail, ORCID, resumo, palavras-chave, abstract, keywords.

        Args:
            doc: Documento python-docx onde inserir a página.
            meta: Metadados do artigo.
        """
        # Título — centralizado, negrito, maiúsculas, Arial 12
        title_para = doc.add_paragraph()
        title_para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_para.paragraph_format.space_before = Pt(0)
        title_para.paragraph_format.space_after = Pt(12)
        title_para.paragraph_format.line_spacing = 1.0
        run = title_para.add_run(meta.titulo.upper())
        run.bold = True
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)

        # Autor — centralizado, Arial 12
        self._add_info_line(doc, meta.autor, bold=True, alignment=WD_ALIGN_PARAGRAPH.CENTER)

        # Titulação — se fornecida
        if meta.titulacao:
            self._add_info_line(doc, meta.titulacao, alignment=WD_ALIGN_PARAGRAPH.CENTER)

        # Vínculo institucional — se fornecido
        if meta.vinculo_institucional:
            self._add_info_line(
                doc, meta.vinculo_institucional, alignment=WD_ALIGN_PARAGRAPH.CENTER
            )

        # E-mail — se fornecido
        if meta.email:
            self._add_info_line(doc, meta.email, alignment=WD_ALIGN_PARAGRAPH.CENTER)

        # ORCID — se fornecido
        if meta.orcid:
            self._add_info_line(doc, meta.orcid, alignment=WD_ALIGN_PARAGRAPH.CENTER)

        # Resumo
        if meta.resumo:
            self._add_section_label(doc, "RESUMO")
            self._add_abstract_text(doc, meta.resumo)

        # Palavras-chave
        if meta.palavras_chave:
            kw_text = f"Palavras-chave: {'; '.join(meta.palavras_chave)}."
            self._add_keywords_line(doc, kw_text)

        # Abstract
        if meta.abstract:
            self._add_section_label(doc, "ABSTRACT")
            self._add_abstract_text(doc, meta.abstract)

        # Keywords
        if meta.keywords:
            kw_text = f"Keywords: {'; '.join(meta.keywords)}."
            self._add_keywords_line(doc, kw_text)

        # Quebra de página após a página de informações
        doc.add_page_break()

    def _add_info_line(
        self,
        doc: Document,
        text: str,
        bold: bool = False,
        alignment: int = WD_ALIGN_PARAGRAPH.LEFT,
    ) -> Paragraph:
        """Adiciona uma linha de informação ao documento.

        Args:
            doc: Documento python-docx.
            text: Texto da linha.
            bold: Se deve ser negrito.
            alignment: Alinhamento do parágrafo.

        Returns:
            O parágrafo adicionado.
        """
        para = doc.add_paragraph()
        para.paragraph_format.alignment = alignment
        para.paragraph_format.space_before = Pt(0)
        para.paragraph_format.space_after = Pt(0)
        para.paragraph_format.line_spacing = 1.0
        run = para.add_run(text)
        run.bold = bold
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        return para

    def _add_section_label(self, doc: Document, label: str) -> Paragraph:
        """Adiciona um rótulo de seção (RESUMO, ABSTRACT) ao documento.

        Args:
            doc: Documento python-docx.
            label: Texto do rótulo (ex: 'RESUMO', 'ABSTRACT').

        Returns:
            O parágrafo adicionado.
        """
        para = doc.add_paragraph()
        para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        para.paragraph_format.space_before = Pt(12)
        para.paragraph_format.space_after = Pt(6)
        para.paragraph_format.line_spacing = 1.0
        run = para.add_run(label)
        run.bold = True
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        return para

    def _add_abstract_text(self, doc: Document, text: str) -> Paragraph:
        """Adiciona o texto do resumo/abstract formatado.

        Conforme manual FUCAPE: parágrafo único sem recuo de primeira linha,
        espaçamento 1,5 entre linhas, justificado, Arial 12.

        Args:
            doc: Documento python-docx.
            text: Texto do resumo ou abstract.

        Returns:
            O parágrafo adicionado.
        """
        para = doc.add_paragraph()
        para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        para.paragraph_format.space_before = Pt(0)
        para.paragraph_format.space_after = Pt(0)
        para.paragraph_format.line_spacing = 1.5
        para.paragraph_format.first_line_indent = Cm(0)
        run = para.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        return para

    def _add_keywords_line(self, doc: Document, text: str) -> Paragraph:
        """Adiciona linha de palavras-chave/keywords formatada.

        Sem recuo de primeira linha, conforme manual FUCAPE.

        Args:
            doc: Documento python-docx.
            text: Texto completo (ex: 'Palavras-chave: x; y; z.').

        Returns:
            O parágrafo adicionado.
        """
        para = doc.add_paragraph()
        para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        para.paragraph_format.space_before = Pt(6)
        para.paragraph_format.space_after = Pt(0)
        para.paragraph_format.line_spacing = 1.5
        para.paragraph_format.first_line_indent = Cm(0)
        run = para.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.bold = False
        return para

    def _insert_article_content(self, doc: Document, source_doc: Document) -> None:
        """Insere o conteúdo do artigo fonte no documento final.

        Percorre os parágrafos e tabelas do documento fonte, aplica a formatação
        do artigo isolado e numera elementos gráficos a partir de 1.

        Args:
            doc: Documento final onde inserir o conteúdo.
            source_doc: Documento fonte com o texto do artigo.
        """
        counters = ElementCounters()

        for element in self._iter_body_elements(source_doc):
            if isinstance(element, Paragraph):
                self._transfer_paragraph(doc, element, counters, source_doc)
            elif isinstance(element, Table):
                self._transfer_table(doc, element, counters, source_doc)

    def _iter_body_elements(self, doc: Document):
        """Itera sobre elementos do body do documento na ordem do XML.

        Yields:
            Paragraph ou Table na ordem em que aparecem.
        """
        from docx.oxml.ns import qn as _qn

        body = doc.element.body
        for child in body:
            if child.tag == _qn("w:p"):
                yield Paragraph(child, doc)
            elif child.tag == _qn("w:tbl"):
                yield Table(child, doc)

    def _transfer_paragraph(
        self, doc: Document, source_para: Paragraph, counters: "ElementCounters",
        source_doc: Optional[Document] = None,
    ) -> None:
        """Transfere um parágrafo do fonte para o documento final com formatação.

        Detecta se o parágrafo é um título de ilustração ou tabela para
        aplicar numeração adequada.

        Args:
            doc: Documento final.
            source_para: Parágrafo do documento fonte.
            counters: Contadores de elementos gráficos.
            source_doc: Documento fonte (necessário para transferência de imagens).
        """
        text = source_para.text.strip()

        # Detectar captions de figuras/quadros/gráficos
        fig_match = re.match(
            r"^(Figura|Quadro|Gráfico)\s+\d+\s*[\u2014\-\u2013]\s*(.+)$",
            text,
            re.IGNORECASE,
        )
        if fig_match:
            illustration_type = fig_match.group(1).capitalize()
            # Normalizar tipo
            if illustration_type == "Figura":
                number = counters.next_figure()
            elif illustration_type == "Quadro":
                number = counters.next_chart()
            else:
                number = counters.next_graph()

            title = fig_match.group(2).strip()
            para = doc.add_paragraph()
            self._figure_formatter.format_title(para, illustration_type, number, title)
            return

        # Detectar captions de tabelas
        table_match = re.match(
            r"^Tabela\s+\d+\s*[\u2014\-\u2013]\s*(.+)$",
            text,
            re.IGNORECASE,
        )
        if table_match:
            number = counters.next_table()
            title = table_match.group(1).strip()
            para = doc.add_paragraph()
            self._table_formatter.format_title(para, number, title)
            return

        # Detectar fonte (abaixo de tabela/ilustração)
        source_match = re.match(r"^Fonte:\s*(.+)$", text, re.IGNORECASE)
        if source_match:
            source_text = source_match.group(1).strip()
            para = doc.add_paragraph()
            # Aplica formatação Arial 10
            para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            para.paragraph_format.space_before = Pt(0)
            para.paragraph_format.space_after = Pt(0)
            para.paragraph_format.line_spacing = 1.0
            run = para.add_run(f"Fonte: {source_text}")
            run.font.name = self.template.caption_font
            run.font.size = Pt(self.template.caption_size)
            run.bold = False
            return

        # Detectar se é heading
        style_name = source_para.style.name if source_para.style else ""
        if style_name.startswith("Heading"):
            self._transfer_heading(doc, source_para, style_name)
            return

        # Parágrafo normal — aplicar formatação de artigo isolado
        self._add_body_paragraph(doc, source_para, source_doc)

    def _transfer_heading(
        self, doc: Document, source_para: Paragraph, style_name: str
    ) -> None:
        """Transfere um heading do fonte aplicando formatação FUCAPE.

        Args:
            doc: Documento final.
            source_para: Parágrafo heading do documento fonte.
            style_name: Nome do estilo (ex: 'Heading 1').
        """
        text = source_para.text.strip()
        level = 1
        if "2" in style_name:
            level = 2
        elif "3" in style_name:
            level = 3
        elif "4" in style_name:
            level = 4

        para = doc.add_paragraph()
        para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        para.paragraph_format.space_before = Pt(self.template.heading_spacing_before)
        para.paragraph_format.space_after = Pt(self.template.heading_spacing_after)
        para.paragraph_format.line_spacing = self.template.heading_line_spacing

        # Aplicar case e negrito conforme nível (artigo isolado - Apêndice K FUCAPE)
        # Títulos: maiúsculas, negrito
        # Subtítulos: primeira letra de cada palavra maiúscula, negrito
        if level == 1:
            formatted_text = text.upper()
            bold = True
        elif level == 2:
            # Subtítulo: Title Case + negrito (manual: "primeira letra de cada palavra em maiúsculo e negrito")
            formatted_text = text.title()
            bold = True
        elif level == 3:
            # Preserve original case
            formatted_text = text
            bold = True
        else:  # level 4
            formatted_text = text
            bold = False

        run = para.add_run(formatted_text)
        run.bold = bold
        run.font.name = self.template.heading_font
        run.font.size = Pt(self.template.heading_size)

    def _add_body_paragraph(
        self, doc: Document, source_para: Paragraph,
        source_doc: Optional[Document] = None,
    ) -> None:
        """Adiciona um parágrafo de corpo de texto com formatação de artigo isolado.

        Transfere o texto e aplica: Arial 12, espaçamento simples, sem espaço
        entre parágrafos, recuo 1.25cm.

        Se o parágrafo contém imagens (w:drawing, w:pict) ou campos Zotero
        (w:fldChar), usa deep copy do XML para preservar esses elementos,
        and transfers image relationships to the target document.

        Args:
            doc: Documento final.
            source_para: Parágrafo fonte.
            source_doc: Documento fonte (necessário para transferência de imagens).
        """
        # Check for complex content FIRST (images or Zotero fields)
        # This must happen BEFORE the empty text check because image paragraphs
        # have empty text but contain <w:drawing> elements
        source_xml = source_para._element.xml
        has_complex_content = (
            'w:drawing' in source_xml
            or 'w:pict' in source_xml
            or 'w:fldChar' in source_xml
        )

        if has_complex_content:
            # Deep copy the entire paragraph XML to preserve images and fields
            new_elem = copy.deepcopy(source_para._element)

            # Transfer image relationships from source to target document
            if source_doc is not None:
                self._transfer_image_relationships(new_elem, source_doc, doc)

            doc.element.body.append(new_elem)
            # Apply formatting to the copied paragraph
            new_para = Paragraph(new_elem, doc)
            new_para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            new_para.paragraph_format.space_before = Pt(self.template.body_spacing_before)
            new_para.paragraph_format.space_after = Pt(self.template.body_spacing_after)
            new_para.paragraph_format.line_spacing = self.template.body_line_spacing
            new_para.paragraph_format.first_line_indent = Cm(self.template.body_paragraph_indent)
            return

        text = source_para.text
        if not text.strip():
            # Preservar parágrafos vazios (pode ser intencional)
            doc.add_paragraph()
            return

        if has_complex_content:
            # Deep copy the entire paragraph XML to preserve images and fields
            new_elem = copy.deepcopy(source_para._element)

            # Transfer image relationships from source to target document
            if source_doc is not None:
                self._transfer_image_relationships(new_elem, source_doc, doc)

            doc.element.body.append(new_elem)
            # Apply formatting to the copied paragraph
            new_para = Paragraph(new_elem, doc)
            new_para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            new_para.paragraph_format.space_before = Pt(self.template.body_spacing_before)
            new_para.paragraph_format.space_after = Pt(self.template.body_spacing_after)
            new_para.paragraph_format.line_spacing = self.template.body_line_spacing
            new_para.paragraph_format.first_line_indent = Cm(self.template.body_paragraph_indent)
            return

        para = doc.add_paragraph()
        para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        para.paragraph_format.space_before = Pt(self.template.body_spacing_before)
        para.paragraph_format.space_after = Pt(self.template.body_spacing_after)
        para.paragraph_format.line_spacing = self.template.body_line_spacing
        para.paragraph_format.first_line_indent = Cm(self.template.body_paragraph_indent)

        # Transferir runs preservando italic (para palavras estrangeiras etc.)
        for source_run in source_para.runs:
            run = para.add_run(source_run.text)
            run.font.name = self.template.body_font
            run.font.size = Pt(self.template.body_size)
            run.bold = source_run.bold
            run.italic = source_run.italic

        # Se não havia runs (texto via .text), adicionar como run único
        if not source_para.runs and text:
            run = para.add_run(text)
            run.font.name = self.template.body_font
            run.font.size = Pt(self.template.body_size)

    def _transfer_image_relationships(
        self, element, source_doc: Document, target_doc: Document
    ) -> None:
        """Transfer image relationships from source to target document.

        Finds all embedded image references (a:blip r:embed and v:imagedata r:id)
        in the element XML, copies the image parts from the source document to the
        target document, and updates the relationship IDs in the element.

        Args:
            element: The deep-copied XML element containing image references.
            source_doc: Source document that owns the original image relationships.
            target_doc: Target document where images should be added.
        """
        # Handle DrawingML images (a:blip with r:embed)
        blip_tag = qn('a:blip')
        embed_attr = qn('r:embed')
        for blip in element.iter(blip_tag):
            embed_id = blip.get(embed_attr)
            if embed_id:
                try:
                    source_rel = source_doc.part.rels[embed_id]
                    image_part = source_rel.target_part
                    # Add image to target document and get new relationship ID
                    new_rel_id = target_doc.part.relate_to(image_part, source_rel.reltype)
                    # Update the reference in the copied element
                    blip.set(embed_attr, new_rel_id)
                except (KeyError, AttributeError):
                    pass

        # Handle VML images (v:imagedata with r:id)
        vml_ns = '{urn:schemas-microsoft-com:vml}'
        rid_attr = qn('r:id')
        for imagedata in element.iter(f'{vml_ns}imagedata'):
            rid = imagedata.get(rid_attr)
            if rid:
                try:
                    source_rel = source_doc.part.rels[rid]
                    image_part = source_rel.target_part
                    new_rel_id = target_doc.part.relate_to(image_part, source_rel.reltype)
                    imagedata.set(rid_attr, new_rel_id)
                except (KeyError, AttributeError):
                    pass

        # Handle r:link attributes (linked images, less common)
        link_attr = qn('r:link')
        for blip in element.iter(blip_tag):
            link_id = blip.get(link_attr)
            if link_id:
                try:
                    source_rel = source_doc.part.rels[link_id]
                    image_part = source_rel.target_part
                    new_rel_id = target_doc.part.relate_to(image_part, source_rel.reltype)
                    blip.set(link_attr, new_rel_id)
                except (KeyError, AttributeError):
                    pass

    def _transfer_table(
        self, doc: Document, source_table: Table, counters: "ElementCounters",
        source_doc: Optional[Document] = None,
    ) -> None:
        """Transfere uma tabela do documento fonte com formatação FUCAPE.

        Cria uma nova tabela no documento final, copia o conteúdo das células,
        aplica formatação Arial 10, remove bordas laterais, e aplica negrito
        na primeira linha (cabeçalho).

        Args:
            doc: Documento final.
            source_table: Tabela do documento fonte.
            counters: Contadores de elementos gráficos.
            source_doc: Documento fonte (para referência futura).
        """
        rows = len(source_table.rows)
        cols = len(source_table.columns)

        if rows == 0 or cols == 0:
            return

        # Criar tabela no documento final
        new_table = doc.add_table(rows=rows, cols=cols)

        # Copiar conteúdo das células
        for i, row in enumerate(source_table.rows):
            for j, cell in enumerate(row.cells):
                target_cell = new_table.cell(i, j)
                target_cell.text = cell.text

        # Aplicar formatação FUCAPE
        self._table_formatter.format_content(new_table)
        self._table_formatter.remove_lateral_borders(new_table)

        # Negrito na primeira linha (cabeçalho)
        if rows > 0:
            for cell in new_table.rows[0].cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.bold = True


@dataclass
class ElementCounters:
    """Contadores de numeração de elementos gráficos para o artigo.

    Todos os contadores iniciam em 0 e são incrementados sob demanda.
    O primeiro elemento recebe número 1.
    """

    _figure_count: int = 0
    _table_count: int = 0
    _chart_count: int = 0  # Quadro
    _graph_count: int = 0  # Gráfico

    def next_figure(self) -> int:
        """Retorna o próximo número de figura e incrementa o contador."""
        self._figure_count += 1
        return self._figure_count

    def next_table(self) -> int:
        """Retorna o próximo número de tabela e incrementa o contador."""
        self._table_count += 1
        return self._table_count

    def next_chart(self) -> int:
        """Retorna o próximo número de quadro e incrementa o contador."""
        self._chart_count += 1
        return self._chart_count

    def next_graph(self) -> int:
        """Retorna o próximo número de gráfico e incrementa o contador."""
        self._graph_count += 1
        return self._graph_count

    @property
    def figure_count(self) -> int:
        """Contagem atual de figuras."""
        return self._figure_count

    @property
    def table_count(self) -> int:
        """Contagem atual de tabelas."""
        return self._table_count

    @property
    def chart_count(self) -> int:
        """Contagem atual de quadros."""
        return self._chart_count

    @property
    def graph_count(self) -> int:
        """Contagem atual de gráficos."""
        return self._graph_count
