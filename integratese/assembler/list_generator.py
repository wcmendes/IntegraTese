"""Gerador de listas de ilustrações e tabelas para o documento final.

Este módulo implementa a geração automática das listas pré-textuais
conforme normas FUCAPE:
- Lista de Ilustrações (figuras, quadros, gráficos)
- Lista de Tabelas

A geração é condicionada a um threshold mínimo de 5 itens:
somente listas com 5+ itens são incluídas no documento final.

Formatação:
- Título: centralizado, negrito, maiúsculas, Arial 12
- Conteúdo: tipo do elemento, número, descrição (travessão), página
- Espaçamento entre entradas: 1,5

Requirements: 17.1, 17.2, 17.3, 17.4
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from integratese.config import (
    BODY_FONT,
    BODY_FONT_SIZE_PT,
    HEADING_FONT,
    HEADING_FONT_SIZE_PT,
    LIST_GENERATION_THRESHOLD,
)
from integratese.models.config import TemplateConfig


@dataclass
class ListEntry:
    """Representa uma entrada em uma lista de ilustrações ou tabelas.

    Attributes:
        element_type: Tipo do elemento (ex: "Figura", "Tabela", "Quadro", "Gráfico").
        number: Número de ordem do elemento dentro do artigo/documento.
        description: Descrição textual do elemento (título da legenda).
        page_number: Número da página onde o elemento aparece no documento final.
    """

    element_type: str
    number: int
    description: str
    page_number: int


class ListGenerator:
    """Gera listas de ilustrações e tabelas para o documento final.

    Implementa o threshold de 5 itens para geração e formata cada lista
    conforme as normas FUCAPE: título centralizado em negrito/maiúsculas,
    conteúdo com tipo, número, descrição e página em espaçamento 1,5.

    Args:
        config: Configuração de estilos do template. Usa defaults FUCAPE se None.
    """

    def __init__(self, config: Optional[TemplateConfig] = None) -> None:
        self.config = config or TemplateConfig()
        self.threshold = LIST_GENERATION_THRESHOLD

    def should_generate_illustration_list(self, entries: list[ListEntry]) -> bool:
        """Determina se a lista de ilustrações deve ser gerada.

        A lista só é gerada quando há 5 ou mais ilustrações (figuras,
        quadros, gráficos) no documento final.

        Args:
            entries: Lista de entradas de ilustrações encontradas.

        Returns:
            True se a lista deve ser gerada (5+ itens), False caso contrário.
        """
        return len(entries) >= self.threshold

    def should_generate_table_list(self, entries: list[ListEntry]) -> bool:
        """Determina se a lista de tabelas deve ser gerada.

        A lista só é gerada quando há 5 ou mais tabelas no documento final.

        Args:
            entries: Lista de entradas de tabelas encontradas.

        Returns:
            True se a lista deve ser gerada (5+ itens), False caso contrário.
        """
        return len(entries) >= self.threshold

    def generate_illustration_list(
        self, doc: Document, entries: list[ListEntry]
    ) -> bool:
        """Gera a lista de ilustrações no documento se o threshold for atingido.

        Insere a seção "LISTA DE ILUSTRAÇÕES" com título centralizado,
        negrito, maiúsculas, Arial 12, seguido das entradas em espaçamento 1,5.

        Args:
            doc: Documento python-docx onde a lista será inserida.
            entries: Entradas de ilustrações (figuras, quadros, gráficos).

        Returns:
            True se a lista foi gerada, False se omitida (threshold não atingido).
        """
        if not self.should_generate_illustration_list(entries):
            return False

        self._add_list_title(doc, "LISTA DE ILUSTRAÇÕES")
        self._add_list_entries(doc, entries)
        doc.add_page_break()
        return True

    def generate_table_list(
        self, doc: Document, entries: list[ListEntry]
    ) -> bool:
        """Gera a lista de tabelas no documento se o threshold for atingido.

        Insere a seção "LISTA DE TABELAS" com título centralizado,
        negrito, maiúsculas, Arial 12, seguido das entradas em espaçamento 1,5.

        Args:
            doc: Documento python-docx onde a lista será inserida.
            entries: Entradas de tabelas encontradas no documento.

        Returns:
            True se a lista foi gerada, False se omitida (threshold não atingido).
        """
        if not self.should_generate_table_list(entries):
            return False

        self._add_list_title(doc, "LISTA DE TABELAS")
        self._add_list_entries(doc, entries)
        doc.add_page_break()
        return True

    def generate_lists(
        self,
        doc: Document,
        illustration_entries: list[ListEntry],
        table_entries: list[ListEntry],
    ) -> dict[str, bool]:
        """Gera ambas as listas (ilustrações e tabelas) conforme threshold.

        Método de conveniência que gera ambas as listas em sequência,
        respeitando o threshold de 5 itens para cada uma independentemente.

        Args:
            doc: Documento python-docx onde as listas serão inseridas.
            illustration_entries: Entradas de ilustrações.
            table_entries: Entradas de tabelas.

        Returns:
            Dicionário indicando quais listas foram geradas:
            {"illustrations": bool, "tables": bool}
        """
        illustrations_generated = self.generate_illustration_list(
            doc, illustration_entries
        )
        tables_generated = self.generate_table_list(doc, table_entries)

        return {
            "illustrations": illustrations_generated,
            "tables": tables_generated,
        }

    def _add_list_title(self, doc: Document, title_text: str) -> None:
        """Adiciona o título da lista formatado conforme FUCAPE.

        Formatação: centralizado, negrito, maiúsculas, Arial 12.

        Args:
            doc: Documento python-docx.
            title_text: Texto do título (já em maiúsculas).
        """
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_format = p_title.paragraph_format
        p_format.space_before = Pt(0)
        p_format.space_after = Pt(0)
        p_format.line_spacing = 1.0

        run = p_title.add_run(title_text)
        run.bold = True
        run.font.name = self.config.heading_font
        run.font.size = Pt(self.config.heading_size)

    def _add_list_entries(self, doc: Document, entries: list[ListEntry]) -> None:
        """Adiciona as entradas da lista com espaçamento 1,5.

        Cada entrada segue o formato:
        "Tipo N — Descrição .............. Página"

        Args:
            doc: Documento python-docx.
            entries: Lista de entradas a serem adicionadas.
        """
        for entry in entries:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p_format = p.paragraph_format
            p_format.line_spacing = 1.5
            p_format.space_before = Pt(0)
            p_format.space_after = Pt(0)

            # Formato: "Tipo N — Descrição ......... página"
            entry_text = (
                f"{entry.element_type} {entry.number} "
                f"\u2014 {entry.description}"
            )
            run_text = p.add_run(entry_text)
            run_text.font.name = self.config.body_font
            run_text.font.size = Pt(self.config.body_size)

            # Número da página (separado para possível formatação futura com tab/leader)
            run_page = p.add_run(f"  {entry.page_number}")
            run_page.font.name = self.config.body_font
            run_page.font.size = Pt(self.config.body_size)
