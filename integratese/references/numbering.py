"""Numeração independente de elementos por artigo.

Implementa a renumeração de figuras, tabelas, quadros, equações,
notas de rodapé e apêndices/anexos de forma independente para cada
artigo, reiniciando os contadores a partir de 1 (ou letra A).

Utiliza regex para detectar padrões de numeração em legendas e
títulos de elementos gráficos no texto dos parágrafos.
"""

from __future__ import annotations

import re
import string
from dataclasses import dataclass, field
from typing import Optional

from integratese.models.document import (
    ArticleContent,
    Equation,
    Footnote,
    Paragraph,
    Section,
)

# ---------------------------------------------------------------------------
# Regex patterns para detecção de numeração em legendas/títulos
# ---------------------------------------------------------------------------

# Padrão para legendas de figuras: "Figura 1", "Figura 10", etc.
_FIGURE_PATTERN = re.compile(
    r"(Figura)\s+(\d+)", re.IGNORECASE
)

# Padrão para legendas de tabelas: "Tabela 1", "Tabela 10", etc.
_TABLE_PATTERN = re.compile(
    r"(Tabela)\s+(\d+)", re.IGNORECASE
)

# Padrão para legendas de quadros: "Quadro 1", "Quadro 10", etc.
_CHART_PATTERN = re.compile(
    r"(Quadro)\s+(\d+)", re.IGNORECASE
)

# Padrão para legendas de gráficos: "Gráfico 1", "Gráfico 10", etc.
_GRAPH_PATTERN = re.compile(
    r"(Gráfico)\s+(\d+)", re.IGNORECASE
)

# Padrão para numeração de equações: "(1)", "(2)", "(10)", "(2.1)", etc.
_EQUATION_NUMBER_PATTERN = re.compile(
    r"\((\d+(?:\.\d+)?)\)\s*$"
)

# Padrão para apêndices: "APÊNDICE A", "APÊNDICE B", "Apêndice A", etc.
_APPENDIX_PATTERN = re.compile(
    r"(AP[ÊE]NDICE|Apêndice|apêndice)\s+([A-Z])", re.IGNORECASE
)

# Padrão para anexos: "ANEXO A", "ANEXO B", "Anexo A", etc.
_ANNEX_PATTERN = re.compile(
    r"(ANEXO|Anexo|anexo)\s+([A-Z])", re.IGNORECASE
)


# ---------------------------------------------------------------------------
# Data model para mapeamento de numeração
# ---------------------------------------------------------------------------


@dataclass
class NumberingMap:
    """Mapeamento de numeração antiga para nova por tipo de elemento.

    Armazena as correspondências entre numeração original e a nova
    numeração sequencial a partir de 1 dentro do artigo.
    """

    figures: dict[int, int] = field(default_factory=dict)
    tables: dict[int, int] = field(default_factory=dict)
    charts: dict[int, int] = field(default_factory=dict)
    graphs: dict[int, int] = field(default_factory=dict)
    equations: dict[str, str] = field(default_factory=dict)
    footnotes: dict[int, int] = field(default_factory=dict)
    appendices: dict[str, str] = field(default_factory=dict)
    annexes: dict[str, str] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Funções de renumeração
# ---------------------------------------------------------------------------


def _collect_paragraphs_from_sections(sections: list[Section]) -> list[Paragraph]:
    """Coleta todos os parágrafos de uma lista de seções recursivamente."""
    paragraphs: list[Paragraph] = []
    for section in sections:
        paragraphs.extend(section.paragraphs)
        paragraphs.extend(_collect_paragraphs_from_sections(section.subsections))
    return paragraphs


def _get_all_article_paragraphs(article: ArticleContent) -> list[Paragraph]:
    """Retorna todos os parágrafos de um artigo (seções + referências + apêndices + anexos)."""
    paragraphs: list[Paragraph] = []
    paragraphs.extend(_collect_paragraphs_from_sections(article.sections))
    paragraphs.extend(article.references)
    paragraphs.extend(_collect_paragraphs_from_sections(article.appendices))
    paragraphs.extend(_collect_paragraphs_from_sections(article.annexes))
    return paragraphs


def renumber_figures(paragraphs: list[Paragraph]) -> dict[int, int]:
    """Renumera figuras sequencialmente a partir de 1 nos parágrafos fornecidos.

    Detecta padrões "Figura N" nas legendas e atribui nova numeração
    sequencial. Retorna mapeamento {número_antigo: número_novo}.

    Modifica o texto dos parágrafos in-place.
    """
    old_to_new: dict[int, int] = {}
    counter = 1

    for paragraph in paragraphs:
        match = _FIGURE_PATTERN.search(paragraph.text)
        if match:
            old_num = int(match.group(2))
            if old_num not in old_to_new:
                old_to_new[old_num] = counter
                counter += 1

            new_num = old_to_new[old_num]
            paragraph.text = _FIGURE_PATTERN.sub(
                lambda m: f"{m.group(1)} {new_num}", paragraph.text, count=1
            )

    return old_to_new


def renumber_tables(paragraphs: list[Paragraph]) -> dict[int, int]:
    """Renumera tabelas sequencialmente a partir de 1 nos parágrafos fornecidos.

    Detecta padrões "Tabela N" nas legendas e atribui nova numeração
    sequencial. Retorna mapeamento {número_antigo: número_novo}.

    Modifica o texto dos parágrafos in-place.
    """
    old_to_new: dict[int, int] = {}
    counter = 1

    for paragraph in paragraphs:
        match = _TABLE_PATTERN.search(paragraph.text)
        if match:
            old_num = int(match.group(2))
            if old_num not in old_to_new:
                old_to_new[old_num] = counter
                counter += 1

            new_num = old_to_new[old_num]
            paragraph.text = _TABLE_PATTERN.sub(
                lambda m: f"{m.group(1)} {new_num}", paragraph.text, count=1
            )

    return old_to_new


def renumber_charts(paragraphs: list[Paragraph]) -> dict[int, int]:
    """Renumera quadros sequencialmente a partir de 1 nos parágrafos fornecidos.

    Detecta padrões "Quadro N" nas legendas e atribui nova numeração
    sequencial. Retorna mapeamento {número_antigo: número_novo}.

    Modifica o texto dos parágrafos in-place.
    """
    old_to_new: dict[int, int] = {}
    counter = 1

    for paragraph in paragraphs:
        match = _CHART_PATTERN.search(paragraph.text)
        if match:
            old_num = int(match.group(2))
            if old_num not in old_to_new:
                old_to_new[old_num] = counter
                counter += 1

            new_num = old_to_new[old_num]
            paragraph.text = _CHART_PATTERN.sub(
                lambda m: f"{m.group(1)} {new_num}", paragraph.text, count=1
            )

    return old_to_new


def renumber_graphs(paragraphs: list[Paragraph]) -> dict[int, int]:
    """Renumera gráficos sequencialmente a partir de 1 nos parágrafos fornecidos.

    Detecta padrões "Gráfico N" nas legendas e atribui nova numeração
    sequencial. Retorna mapeamento {número_antigo: número_novo}.

    Modifica o texto dos parágrafos in-place.
    """
    old_to_new: dict[int, int] = {}
    counter = 1

    for paragraph in paragraphs:
        match = _GRAPH_PATTERN.search(paragraph.text)
        if match:
            old_num = int(match.group(2))
            if old_num not in old_to_new:
                old_to_new[old_num] = counter
                counter += 1

            new_num = old_to_new[old_num]
            paragraph.text = _GRAPH_PATTERN.sub(
                lambda m: f"{m.group(1)} {new_num}", paragraph.text, count=1
            )

    return old_to_new


def renumber_equations(equations: list[Equation]) -> dict[str, str]:
    """Renumera equações sequencialmente a partir de 1.

    Atribui nova numeração às equações que possuem número
    (campo `number` não-None). Retorna mapeamento {número_antigo: número_novo}.

    Modifica os objetos Equation in-place.
    """
    old_to_new: dict[str, str] = {}
    counter = 1

    for equation in equations:
        if equation.number is not None:
            old_number = equation.number
            new_number = str(counter)
            old_to_new[old_number] = new_number
            equation.number = new_number
            counter += 1

    return old_to_new


def renumber_footnotes(footnotes: list[Footnote]) -> dict[int, int]:
    """Renumera notas de rodapé sequencialmente a partir de 1.

    Atribui nova numeração sequencial às notas de rodapé do artigo.
    Retorna mapeamento {id_antigo: id_novo}.

    Modifica os objetos Footnote in-place.
    """
    old_to_new: dict[int, int] = {}
    counter = 1

    for footnote in footnotes:
        old_id = footnote.footnote_id
        old_to_new[old_id] = counter
        footnote.footnote_id = counter
        counter += 1

    return old_to_new


def rename_appendices(sections: list[Section]) -> dict[str, str]:
    """Renomeia apêndices com letras maiúsculas sequenciais (A, B, C...).

    Detecta padrões "APÊNDICE X" nos títulos das seções de apêndice e
    atribui nova letra sequencial a partir de A. Retorna mapeamento
    {letra_antiga: letra_nova}.

    Modifica os objetos Section in-place (título).
    """
    old_to_new: dict[str, str] = {}
    letters = string.ascii_uppercase

    for i, section in enumerate(sections):
        if i >= len(letters):
            break  # Máximo 26 apêndices

        new_letter = letters[i]
        match = _APPENDIX_PATTERN.search(section.title)
        if match:
            old_letter = match.group(2)
            old_to_new[old_letter] = new_letter
            # Substituir a letra no título preservando o prefixo original
            section.title = _APPENDIX_PATTERN.sub(
                lambda m, nl=new_letter: f"{m.group(1)} {nl}",
                section.title,
                count=1,
            )
        else:
            # Seção de apêndice sem padrão reconhecido — atribuir letra
            old_to_new[new_letter] = new_letter
            section.title = f"APÊNDICE {new_letter} — {section.title}"

    return old_to_new


def rename_annexes(sections: list[Section]) -> dict[str, str]:
    """Renomeia anexos com letras maiúsculas sequenciais (A, B, C...).

    Detecta padrões "ANEXO X" nos títulos das seções de anexo e
    atribui nova letra sequencial a partir de A. Retorna mapeamento
    {letra_antiga: letra_nova}.

    Modifica os objetos Section in-place (título).
    """
    old_to_new: dict[str, str] = {}
    letters = string.ascii_uppercase

    for i, section in enumerate(sections):
        if i >= len(letters):
            break  # Máximo 26 anexos

        new_letter = letters[i]
        match = _ANNEX_PATTERN.search(section.title)
        if match:
            old_letter = match.group(2)
            old_to_new[old_letter] = new_letter
            # Substituir a letra no título preservando o prefixo original
            section.title = _ANNEX_PATTERN.sub(
                lambda m, nl=new_letter: f"{m.group(1)} {nl}",
                section.title,
                count=1,
            )
        else:
            # Seção de anexo sem padrão reconhecido — atribuir letra
            old_to_new[new_letter] = new_letter
            section.title = f"ANEXO {new_letter} — {section.title}"

    return old_to_new


def renumber_article_elements(article: ArticleContent) -> NumberingMap:
    """Renumera todos os elementos de um artigo de forma independente.

    Reinicia contadores de figuras, tabelas, quadros, gráficos,
    equações, notas de rodapé e apêndices/anexos a partir de 1
    (ou letra A para apêndices/anexos).

    Esta é a função principal que orquestra toda a renumeração
    para um artigo individual.

    Args:
        article: Conteúdo do artigo com todos os elementos.

    Returns:
        NumberingMap com os mapeamentos old→new para cada tipo de elemento.
    """
    # Coletar todos os parágrafos do artigo
    all_paragraphs = _get_all_article_paragraphs(article)

    # Renumerar cada tipo de elemento
    numbering_map = NumberingMap()
    numbering_map.figures = renumber_figures(all_paragraphs)
    numbering_map.tables = renumber_tables(all_paragraphs)
    numbering_map.charts = renumber_charts(all_paragraphs)
    numbering_map.graphs = renumber_graphs(all_paragraphs)
    numbering_map.equations = renumber_equations(article.equations)
    numbering_map.footnotes = renumber_footnotes(article.footnotes)
    numbering_map.appendices = rename_appendices(article.appendices)
    numbering_map.annexes = rename_annexes(article.annexes)

    return numbering_map
