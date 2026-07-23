"""Formatador de tabelas conforme normas IBGE/FUCAPE.

Aplica formatação de tabelas para tese de doutorado:
- Título: acima, centralizado, "Tabela N — Título", Arial 10
- Conteúdo: Arial 10
- Fonte: abaixo, "Fonte: ...", Arial 10
- Sem bordas laterais (apenas linhas horizontais superior e inferior)
- Notas: abaixo da fonte, Arial 10
"""

from __future__ import annotations

import logging
from typing import Optional

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.table import Table
from docx.text.paragraph import Paragraph

from integratese.models.config import TemplateConfig

logger = logging.getLogger(__name__)

# Constantes
_DEFAULT_CAPTION_FONT = "Arial"
_DEFAULT_CAPTION_SIZE_PT = 10.0


class TableFormatter:
    """Formatador de tabelas no padrão IBGE/FUCAPE.

    Args:
        template: Configuração de estilos do template. Se None, usa defaults FUCAPE.
    """

    def __init__(self, template: Optional[TemplateConfig] = None) -> None:
        self.template = template or TemplateConfig()

    @property
    def caption_font(self) -> str:
        """Fonte para legendas de tabelas."""
        return self.template.caption_font

    @property
    def caption_size(self) -> float:
        """Tamanho da fonte para legendas de tabelas (pt)."""
        return self.template.caption_size

    def format_title(self, paragraph: Paragraph, number: int, title: str) -> None:
        """Formata o título de uma tabela: 'Tabela N — Título'.

        O título é posicionado acima da tabela, centralizado, em Arial 10.

        Args:
            paragraph: Parágrafo python-docx onde inserir o título.
            number: Número de ordem da tabela.
            title: Texto do título (sem 'Tabela N —').
        """
        # Limpar conteúdo existente
        paragraph.clear()

        # Montar texto: "Tabela N — Título"
        full_text = f"Tabela {number} \u2014 {title}"
        run = paragraph.add_run(full_text)
        run.font.name = self.caption_font
        run.font.size = Pt(self.caption_size)
        run.bold = False

        # Alinhamento centralizado
        paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

        logger.debug("Título de tabela formatado: '%s'", full_text)

    def format_content(self, table: Table) -> None:
        """Aplica formatação de conteúdo à tabela: Arial 10, espaço simples.

        Conforme manual FUCAPE: conteúdo da tabela em fonte Arial 10,
        espaço simples entre linhas.

        Args:
            table: Tabela python-docx a formatar.
        """
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.space_before = Pt(0)
                    paragraph.paragraph_format.space_after = Pt(0)
                    paragraph.paragraph_format.line_spacing = 1.0
                    for run in paragraph.runs:
                        run.font.name = self.caption_font
                        run.font.size = Pt(self.caption_size)

        logger.debug("Conteúdo de tabela formatado: %d linhas", len(table.rows))

    def format_source(self, paragraph: Paragraph, source_text: str) -> None:
        """Formata a indicação de fonte abaixo da tabela: 'Fonte: ...', Arial 10.

        Args:
            paragraph: Parágrafo python-docx onde inserir a fonte.
            source_text: Texto da fonte (sem 'Fonte: ').
        """
        paragraph.clear()

        full_text = f"Fonte: {source_text}"
        run = paragraph.add_run(full_text)
        run.font.name = self.caption_font
        run.font.size = Pt(self.caption_size)
        run.bold = False

        # Fonte alinhada à esquerda por padrão (norma IBGE)
        paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

        logger.debug("Fonte de tabela formatada: '%s'", full_text)

    def format_notes(self, paragraph: Paragraph, notes_text: str) -> None:
        """Formata notas/legendas abaixo da fonte da tabela: Arial 10.

        Args:
            paragraph: Parágrafo python-docx onde inserir as notas.
            notes_text: Texto das notas.
        """
        paragraph.clear()

        run = paragraph.add_run(notes_text)
        run.font.name = self.caption_font
        run.font.size = Pt(self.caption_size)
        run.bold = False

        paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

        logger.debug("Notas de tabela formatadas: '%s'", notes_text[:50])

    def remove_lateral_borders(self, table: Table) -> None:
        """Remove bordas laterais da tabela (norma IBGE).

        Mantém apenas bordas superior e inferior (linhas horizontais).

        Args:
            table: Tabela python-docx.
        """
        tbl = table._tbl
        tbl_pr = tbl.tblPr

        if tbl_pr is None:
            tbl_pr = OxmlElement("w:tblPr")
            tbl.insert(0, tbl_pr)

        # Remover bordas existentes e recriar apenas horizontais
        borders = OxmlElement("w:tblBorders")

        # Borda superior (top) — linha fina
        top = OxmlElement("w:top")
        top.set(qn("w:val"), "single")
        top.set(qn("w:sz"), "4")
        top.set(qn("w:space"), "0")
        top.set(qn("w:color"), "000000")
        borders.append(top)

        # Borda inferior (bottom) — linha fina
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "4")
        bottom.set(qn("w:space"), "0")
        bottom.set(qn("w:color"), "000000")
        borders.append(bottom)

        # Sem bordas laterais (left e right como "none")
        left = OxmlElement("w:left")
        left.set(qn("w:val"), "none")
        left.set(qn("w:sz"), "0")
        left.set(qn("w:space"), "0")
        borders.append(left)

        right = OxmlElement("w:right")
        right.set(qn("w:val"), "none")
        right.set(qn("w:sz"), "0")
        right.set(qn("w:space"), "0")
        borders.append(right)

        # Borda horizontal interna (insideH) — linha fina
        inside_h = OxmlElement("w:insideH")
        inside_h.set(qn("w:val"), "single")
        inside_h.set(qn("w:sz"), "4")
        inside_h.set(qn("w:space"), "0")
        inside_h.set(qn("w:color"), "000000")
        borders.append(inside_h)

        # Sem borda vertical interna (insideV)
        inside_v = OxmlElement("w:insideV")
        inside_v.set(qn("w:val"), "none")
        inside_v.set(qn("w:sz"), "0")
        inside_v.set(qn("w:space"), "0")
        borders.append(inside_v)

        # Remover bordas anteriores do tblPr
        existing_borders = tbl_pr.find(qn("w:tblBorders"))
        if existing_borders is not None:
            tbl_pr.remove(existing_borders)

        tbl_pr.append(borders)

        logger.debug("Bordas laterais removidas da tabela")

    def format_table_complete(
        self,
        table: Table,
        title_paragraph: Paragraph,
        source_paragraph: Paragraph,
        number: int,
        title: str,
        source_text: str,
        notes_paragraph: Optional[Paragraph] = None,
        notes_text: Optional[str] = None,
    ) -> None:
        """Aplica formatação completa a uma tabela (título + conteúdo + fonte + notas + bordas).

        Método de conveniência que aplica todas as regras de formatação IBGE/FUCAPE.

        Args:
            table: Tabela python-docx.
            title_paragraph: Parágrafo para o título (acima da tabela).
            source_paragraph: Parágrafo para a fonte (abaixo da tabela).
            number: Número de ordem da tabela.
            title: Texto do título.
            source_text: Texto da fonte.
            notes_paragraph: Parágrafo para notas (opcional, abaixo da fonte).
            notes_text: Texto das notas (opcional).
        """
        self.format_title(title_paragraph, number, title)
        self.format_content(table)
        self.format_source(source_paragraph, source_text)
        self.remove_lateral_borders(table)

        if notes_paragraph is not None and notes_text is not None:
            self.format_notes(notes_paragraph, notes_text)

        logger.info(
            "Tabela %d formatada completamente: '%s'",
            number,
            title[:50],
        )
