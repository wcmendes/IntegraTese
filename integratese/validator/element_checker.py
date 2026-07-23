"""Checker de elementos gráficos (tabelas e ilustrações).

Verifica se tabelas e ilustrações possuem título e indicação de fonte,
conforme as normas FUCAPE.

Validates: Requirements 14.4, 14.5, 14.6
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from integratese.models.validation import ValidationIssue


@dataclass
class ElementInfo:
    """Informações sobre um elemento gráfico detectado no documento.

    Attributes:
        element_type: Tipo do elemento ("Tabela", "Figura", "Quadro", "Gráfico").
        number: Número sequencial do elemento.
        has_title: Se o elemento possui título.
        has_source: Se o elemento possui indicação de fonte.
        location: Localização no documento (ex: "Artigo 2, parágrafo 15").
    """

    element_type: str
    number: int
    has_title: bool
    has_source: bool
    location: Optional[str] = None


# Regex para detectar títulos de elementos gráficos
TITLE_PATTERN = re.compile(
    r"^(Tabela|Figura|Quadro|Gráfico)\s+(\d+)\s*[\u2014\-\u2013]\s*(.+)",
    re.IGNORECASE,
)

# Regex para detectar indicação de fonte
SOURCE_PATTERN = re.compile(
    r"^Fonte\s*:\s*(.+)",
    re.IGNORECASE,
)


def detect_element_title(text: str) -> Optional[tuple[str, int, str]]:
    """Detecta se um texto é um título de elemento gráfico.

    Args:
        text: Texto do parágrafo a verificar.

    Returns:
        Tupla (tipo, número, título) se detectado, None caso contrário.
    """
    match = TITLE_PATTERN.match(text.strip())
    if match:
        element_type = match.group(1)
        number = int(match.group(2))
        title_text = match.group(3).strip()
        return (element_type, number, title_text)
    return None


def detect_source_indication(text: str) -> Optional[str]:
    """Detecta se um texto é uma indicação de fonte.

    Args:
        text: Texto do parágrafo a verificar.

    Returns:
        O texto da fonte se detectado, None caso contrário.
    """
    match = SOURCE_PATTERN.match(text.strip())
    if match:
        return match.group(1).strip()
    return None


class ElementChecker:
    """Verificador de conformidade de elementos gráficos.

    Verifica se tabelas e ilustrações possuem título na parte superior
    e indicação de fonte na parte inferior, conforme as normas FUCAPE.
    """

    def check_elements(
        self, paragraphs_text: list[str], article_label: Optional[str] = None
    ) -> list[ValidationIssue]:
        """Verifica conformidade de todos os elementos gráficos.

        Analisa a sequência de parágrafos procurando títulos de elementos
        gráficos e verificando se possuem indicação de fonte nas
        proximidades (até 10 parágrafos abaixo do título).

        Args:
            paragraphs_text: Lista de textos dos parágrafos do documento/artigo.
            article_label: Rótulo do artigo para localização (ex: "Artigo 1").

        Returns:
            Lista de ValidationIssue para elementos sem título ou sem fonte.
        """
        issues: list[ValidationIssue] = []
        elements_found: list[ElementInfo] = []

        # Primeira passagem: identificar todos os títulos de elementos
        title_indices: dict[int, tuple[str, int, str]] = {}
        for i, text in enumerate(paragraphs_text):
            title_info = detect_element_title(text)
            if title_info:
                title_indices[i] = title_info

        # Segunda passagem: para cada título encontrado, verificar se
        # há indicação de fonte nas proximidades (abaixo)
        for idx, (elem_type, number, title_text) in title_indices.items():
            has_source = False
            # Procurar fonte nos próximos parágrafos (até 10 ou próximo título)
            search_limit = min(idx + 11, len(paragraphs_text))
            for j in range(idx + 1, search_limit):
                # Parar se encontrar outro título de elemento
                if j in title_indices:
                    break
                if detect_source_indication(paragraphs_text[j]):
                    has_source = True
                    break

            location = article_label if article_label else None
            if location:
                location = f"{location}, {elem_type} {number}"
            else:
                location = f"{elem_type} {number}"

            elements_found.append(
                ElementInfo(
                    element_type=elem_type,
                    number=number,
                    has_title=True,
                    has_source=has_source,
                    location=location,
                )
            )

            if not has_source:
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="missing_source",
                        message=(
                            f"{elem_type} {number} não possui indicação de fonte."
                        ),
                        location=location,
                        suggestion=(
                            "Adicione 'Fonte: ...' abaixo do elemento conforme "
                            "normas FUCAPE."
                        ),
                    )
                )

        return issues

    def check_elements_have_titles(
        self,
        paragraphs_text: list[str],
        expected_elements: Optional[list[tuple[str, int]]] = None,
        article_label: Optional[str] = None,
    ) -> list[ValidationIssue]:
        """Verifica se os elementos esperados possuem título.

        Quando uma lista de elementos esperados é fornecida, compara
        com os títulos encontrados e reporta elementos sem título.

        Args:
            paragraphs_text: Lista de textos dos parágrafos.
            expected_elements: Lista de (tipo, número) esperados.
            article_label: Rótulo do artigo para localização.

        Returns:
            Lista de ValidationIssue para elementos sem título.
        """
        issues: list[ValidationIssue] = []

        if expected_elements is None:
            return issues

        # Encontrar todos os títulos existentes
        found_titles: set[tuple[str, int]] = set()
        for text in paragraphs_text:
            title_info = detect_element_title(text)
            if title_info:
                # Normalizar tipo para comparação case-insensitive
                found_titles.add((title_info[0].capitalize(), title_info[1]))

        # Verificar se cada elemento esperado tem título
        for elem_type, number in expected_elements:
            normalized = (elem_type.capitalize(), number)
            if normalized not in found_titles:
                location = article_label if article_label else None
                if location:
                    location = f"{location}, {elem_type} {number}"
                else:
                    location = f"{elem_type} {number}"

                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="missing_title",
                        message=(
                            f"{elem_type} {number} não possui título."
                        ),
                        location=location,
                        suggestion=(
                            f"Adicione título no formato: "
                            f"'{elem_type} {number} — Descrição' acima do elemento."
                        ),
                    )
                )

        return issues

    def check_keywords_after_resumo(
        self,
        paragraphs_text: list[str],
        article_label: Optional[str] = None,
    ) -> list[ValidationIssue]:
        """Verifica se palavras-chave estão presentes após o resumo.

        Procura por padrão 'Palavras-chave:' ou 'Keywords:' após
        seção de resumo/abstract.

        Args:
            paragraphs_text: Lista de textos dos parágrafos.
            article_label: Rótulo do artigo para localização.

        Returns:
            Lista de ValidationIssue se palavras-chave ausentes.
        """
        issues: list[ValidationIssue] = []

        # Procurar seção de resumo
        resumo_idx: Optional[int] = None
        for i, text in enumerate(paragraphs_text):
            text_upper = text.strip().upper()
            if text_upper in ("RESUMO", "ABSTRACT"):
                resumo_idx = i
                break

        if resumo_idx is None:
            return issues

        # Procurar palavras-chave nos próximos parágrafos após o resumo
        keywords_pattern = re.compile(
            r"^(Palavras[\-\s]chave|Keywords)\s*:", re.IGNORECASE
        )
        has_keywords = False
        search_limit = min(resumo_idx + 20, len(paragraphs_text))
        for j in range(resumo_idx + 1, search_limit):
            if keywords_pattern.match(paragraphs_text[j].strip()):
                has_keywords = True
                break

        if not has_keywords:
            location = article_label if article_label else "Documento"
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="missing_keywords",
                    message="Palavras-chave não encontradas após o resumo.",
                    location=location,
                    suggestion=(
                        "Adicione 'Palavras-chave: termo1; termo2; ...' "
                        "após o texto do resumo."
                    ),
                )
            )

        return issues
