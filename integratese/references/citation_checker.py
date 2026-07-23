"""Verificador de consistência entre citações no texto e lista de referências.

Compara citações autor-data encontradas no corpo do texto de cada artigo
com as entradas da lista de referências do mesmo artigo, detectando:
- Citações órfãs: citadas no texto mas ausentes na lista de referências
- Referências não utilizadas: presentes na lista mas nunca citadas no texto

Considera variações válidas do formato APA 7ª edição:
- Com parênteses: (Silva, 2020)
- Sem parênteses (narrativa): Silva (2020)
- Et al.: (Silva et al., 2020)
- Múltiplos autores: (Silva & Santos, 2020), (Silva, Santos & Lima, 2020)
- Com página: (Silva, 2020, p. 45)
- Sufixo de desambiguação: (Silva, 2020a)

Requisitos atendidos: 33.1, 33.2, 33.3, 33.4
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Optional

from integratese.models.validation import ValidationIssue

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Regex patterns for APA author-date citations
# ---------------------------------------------------------------------------

# Surname pattern: capitalized name, possibly hyphenated or with accented chars
_SURNAME = r"[A-ZÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑ][a-záàâãéèêíïóôõöúçñA-Z\w\-']+"

# Year pattern: 4-digit year, optionally followed by a/b/c suffix
_YEAR = r"\d{4}[a-z]?"

# Parenthetical citation: (Author, Year) with variations
# Matches:
#   (Silva, 2020)
#   (Silva & Santos, 2020)
#   (Silva, Santos, & Lima, 2020)
#   (Silva et al., 2020)
#   (Silva, 2020, p. 45)
#   (Silva, 2020a)
#   (Silva, 2020; Santos, 2019) — multiple citations in one parenthetical
_PARENTHETICAL_CITATION = re.compile(
    r"\("
    r"(?:"
    r"(?:[A-ZÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑ][a-záàâãéèêíïóôõöúçñA-Z\w\-']*"
    r"(?:\s+(?:et\s+al\.|&|e)\s*,?\s*"
    r"[A-ZÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑ][a-záàâãéèêíïóôõöúçñA-Z\w\-']*)*"
    r"(?:\s+et\s+al\.)?)"
    r",?\s*"
    r"\d{4}[a-z]?"
    r"(?:,\s*(?:p+\.|pp\.)\s*\d+(?:\s*[-–]\s*\d+)?)?"
    r"(?:\s*;\s*"
    r"(?:[A-ZÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑ][a-záàâãéèêíïóôõöúçñA-Z\w\-']*"
    r"(?:\s+(?:et\s+al\.|&|e)\s*,?\s*"
    r"[A-ZÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑ][a-záàâãéèêíïóôõöúçñA-Z\w\-']*)*"
    r"(?:\s+et\s+al\.)?)"
    r",?\s*"
    r"\d{4}[a-z]?"
    r"(?:,\s*(?:p+\.|pp\.)\s*\d+(?:\s*[-–]\s*\d+)?)?)*"
    r")"
    r"\)",
    re.UNICODE,
)

# Narrative citation: Author (Year) — author name outside parentheses
# Matches:
#   Silva (2020)
#   Silva e Santos (2020)
#   Silva & Santos (2020)
#   Silva et al. (2020)
#   Silva, Santos e Lima (2020)
_NARRATIVE_CITATION = re.compile(
    r"(?<![(\w])"  # Not preceded by ( or word char
    r"("
    + _SURNAME
    + r"(?:"
    r"(?:\s*,\s*|\s+(?:e|&)\s+)"
    + _SURNAME
    + r")*"
    r"(?:\s+et\s+al\.)?"
    r")"
    r"\s*\(\s*("
    + _YEAR
    + r")\s*"
    r"(?:,\s*(?:p+\.|pp\.)\s*\d+(?:\s*[-–]\s*\d+)?)?"
    r"\)",
    re.UNICODE,
)

# Pattern for extracting individual citations from a multi-citation parenthetical
# Used to split "(Silva, 2020; Santos, 2019)" into individual citations
_MULTI_CITATION_SPLIT = re.compile(
    r"("
    r"[A-ZÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑ][a-záàâãéèêíïóôõöúçñA-Z\w\-']*"
    r"(?:\s+(?:et\s+al\.|&|e)\s*,?\s*"
    r"[A-ZÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑ][a-záàâãéèêíïóôõöúçñA-Z\w\-']*)*"
    r"(?:\s+et\s+al\.)?"
    r")"
    r",?\s*"
    r"(\d{4}[a-z]?)",
    re.UNICODE,
)

# Pattern for extracting first author surname from a reference entry
# APA format starts with "Surname, F. M." or "Surname, F. M., & ..."
_REFERENCE_FIRST_AUTHOR = re.compile(
    r"^(" + _SURNAME + r")\s*,",
    re.UNICODE,
)

# Pattern for extracting year from a reference entry
# APA format has year in parentheses after authors: "Surname, F. M. (2020)."
_REFERENCE_YEAR = re.compile(
    r"\((" + _YEAR + r")\)",
    re.UNICODE,
)


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class CitationEntry:
    """Representa uma citação autor-data extraída do texto.

    Attributes:
        author_key: Sobrenome do primeiro autor (normalizado para comparação).
        year: Ano da citação (com possível sufixo a/b/c).
        raw_text: Texto original da citação como aparece no documento.
        paragraph_index: Índice do parágrafo onde a citação foi encontrada.
        is_et_al: Se a citação usa "et al.".
    """

    author_key: str
    year: str
    raw_text: str
    paragraph_index: int
    is_et_al: bool = False


@dataclass
class ReferenceEntry:
    """Representa uma entrada na lista de referências.

    Attributes:
        author_key: Sobrenome do primeiro autor (normalizado para comparação).
        year: Ano da publicação.
        raw_text: Texto completo da referência.
        paragraph_index: Índice do parágrafo na lista de referências.
    """

    author_key: str
    year: str
    raw_text: str
    paragraph_index: int


@dataclass
class CitationCheckResult:
    """Resultado da verificação de consistência citação-referência.

    Attributes:
        orphan_citations: Citações no texto sem referência correspondente.
        unused_references: Referências na lista que não são citadas no texto.
        matched_count: Número de citações com referência correspondente.
        total_citations: Total de citações encontradas no texto.
        total_references: Total de entradas na lista de referências.
    """

    orphan_citations: list[CitationEntry] = field(default_factory=list)
    unused_references: list[ReferenceEntry] = field(default_factory=list)
    matched_count: int = 0
    total_citations: int = 0
    total_references: int = 0


# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------


def normalize_surname(name: str) -> str:
    """Normaliza um sobrenome para comparação case-insensitive.

    Remove acentos não é necessário pois comparamos diretamente
    com lowercase. Remove espaços extras e hífens normalizados.

    Args:
        name: Sobrenome a normalizar.

    Returns:
        Sobrenome em lowercase, strip aplicado.
    """
    return name.strip().lower()


def extract_citations_from_text(
    paragraphs_text: list[str],
    *,
    start_index: int = 0,
) -> list[CitationEntry]:
    """Extrai todas as citações autor-data do texto dos parágrafos.

    Busca tanto citações parentéticas (Silva, 2020) quanto narrativas
    Silva (2020), considerando variações APA (et al., múltiplos autores).

    Args:
        paragraphs_text: Lista de strings contendo o texto de cada parágrafo.
        start_index: Índice base para numerar parágrafos no resultado.

    Returns:
        Lista de CitationEntry com todas as citações encontradas.
    """
    citations: list[CitationEntry] = []
    seen: set[tuple[str, str, int]] = set()  # (author_key, year, para_index)

    for i, text in enumerate(paragraphs_text):
        if not text:
            continue

        para_index = start_index + i

        # 1. Extract parenthetical citations
        for match in _PARENTHETICAL_CITATION.finditer(text):
            raw = match.group(0)
            # Extract individual author-year pairs from multi-citation
            for sub_match in _MULTI_CITATION_SPLIT.finditer(raw):
                author_part = sub_match.group(1)
                year = sub_match.group(2)

                # Get first author surname
                author_key = _extract_first_surname(author_part)
                is_et_al = "et al." in author_part

                key = (normalize_surname(author_key), year, para_index)
                if key not in seen:
                    seen.add(key)
                    citations.append(CitationEntry(
                        author_key=author_key,
                        year=year,
                        raw_text=raw,
                        paragraph_index=para_index,
                        is_et_al=is_et_al,
                    ))

        # 2. Extract narrative citations
        for match in _NARRATIVE_CITATION.finditer(text):
            author_part = match.group(1)
            year = match.group(2)

            # Skip if already found in parenthetical in same paragraph
            author_key = _extract_first_surname(author_part)
            is_et_al = "et al." in author_part

            key = (normalize_surname(author_key), year, para_index)
            if key not in seen:
                seen.add(key)
                raw = match.group(0)
                citations.append(CitationEntry(
                    author_key=author_key,
                    year=year,
                    raw_text=raw,
                    paragraph_index=para_index,
                    is_et_al=is_et_al,
                ))

    logger.debug("Extraídas %d citações do texto.", len(citations))
    return citations


def extract_references_from_list(
    paragraphs_text: list[str],
    *,
    start_index: int = 0,
) -> list[ReferenceEntry]:
    """Extrai entradas da lista de referências no formato APA.

    Para cada parágrafo não-vazio na lista de referências, extrai o
    sobrenome do primeiro autor e o ano de publicação.

    Args:
        paragraphs_text: Lista de strings contendo cada entrada de referência.
        start_index: Índice base para numerar parágrafos no resultado.

    Returns:
        Lista de ReferenceEntry com as referências extraídas.
    """
    references: list[ReferenceEntry] = []

    for i, text in enumerate(paragraphs_text):
        if not text or not text.strip():
            continue

        para_index = start_index + i
        text_stripped = text.strip()

        # Extract first author surname
        author_match = _REFERENCE_FIRST_AUTHOR.match(text_stripped)
        if not author_match:
            logger.debug(
                "Não foi possível extrair autor da referência (para %d): '%s'",
                para_index,
                text_stripped[:60],
            )
            continue

        author_key = author_match.group(1)

        # Extract year
        year_match = _REFERENCE_YEAR.search(text_stripped)
        if not year_match:
            logger.debug(
                "Não foi possível extrair ano da referência (para %d): '%s'",
                para_index,
                text_stripped[:60],
            )
            continue

        year = year_match.group(1)

        references.append(ReferenceEntry(
            author_key=author_key,
            year=year,
            raw_text=text_stripped,
            paragraph_index=para_index,
        ))

    logger.debug("Extraídas %d referências da lista.", len(references))
    return references


def check_citation_reference_consistency(
    citations: list[CitationEntry],
    references: list[ReferenceEntry],
) -> CitationCheckResult:
    """Verifica consistência entre citações no texto e lista de referências.

    Compara cada citação com a lista de referências usando sobrenome
    do primeiro autor + ano. Identifica citações órfãs (sem referência)
    e referências não utilizadas (nunca citadas).

    Args:
        citations: Citações extraídas do corpo do texto.
        references: Entradas extraídas da lista de referências.

    Returns:
        CitationCheckResult com órfãs, não utilizadas e contagens.
    """
    result = CitationCheckResult(
        total_citations=len(citations),
        total_references=len(references),
    )

    # Build reference lookup: (normalized_surname, year) -> list[ReferenceEntry]
    ref_lookup: dict[tuple[str, str], list[ReferenceEntry]] = {}
    for ref in references:
        key = (normalize_surname(ref.author_key), ref.year)
        ref_lookup.setdefault(key, []).append(ref)

    # Track which references have been matched
    matched_ref_keys: set[tuple[str, str]] = set()

    # Check each citation against references
    unique_citations: dict[tuple[str, str], CitationEntry] = {}
    for citation in citations:
        cit_key = (normalize_surname(citation.author_key), citation.year)

        # Try exact match (surname + year)
        if cit_key in ref_lookup:
            matched_ref_keys.add(cit_key)
            result.matched_count += 1
        else:
            # Try matching without year suffix (2020a -> 2020)
            base_year = citation.year[:4] if len(citation.year) > 4 else citation.year
            alt_key = (normalize_surname(citation.author_key), base_year)
            if alt_key in ref_lookup:
                matched_ref_keys.add(alt_key)
                result.matched_count += 1
            else:
                # Record orphan (deduplicate by author+year)
                if cit_key not in unique_citations:
                    unique_citations[cit_key] = citation
                    result.orphan_citations.append(citation)

    # Find unused references
    for ref in references:
        ref_key = (normalize_surname(ref.author_key), ref.year)
        if ref_key not in matched_ref_keys:
            # Also check if it's matched with suffix
            base_year = ref.year[:4] if len(ref.year) > 4 else ref.year
            alt_matched = any(
                normalize_surname(c.author_key) == normalize_surname(ref.author_key)
                and (c.year == ref.year or c.year[:4] == base_year)
                for c in citations
            )
            if not alt_matched:
                result.unused_references.append(ref)

    logger.info(
        "Verificação citação-referência: %d citações, %d referências, "
        "%d matches, %d órfãs, %d não utilizadas.",
        result.total_citations,
        result.total_references,
        result.matched_count,
        len(result.orphan_citations),
        len(result.unused_references),
    )

    return result


def generate_validation_issues(
    check_result: CitationCheckResult,
    article_label: str = "Artigo",
) -> list[ValidationIssue]:
    """Gera ValidationIssues a partir do resultado da verificação.

    Converte citações órfãs e referências não utilizadas em instâncias
    de ValidationIssue para inclusão no Relatório_Validação.

    Args:
        check_result: Resultado da verificação de consistência.
        article_label: Rótulo do artigo para localização (ex: "Artigo 1").

    Returns:
        Lista de ValidationIssue reportando inconsistências encontradas.
    """
    issues: list[ValidationIssue] = []

    # Orphan citations (cited but not in references)
    for orphan in check_result.orphan_citations:
        issues.append(ValidationIssue(
            severity="warning",
            category="orphan_citation",
            message=(
                f"Citação '{orphan.author_key}, {orphan.year}' encontrada no texto "
                f"mas sem entrada correspondente na lista de referências."
            ),
            location=f"{article_label}, parágrafo {orphan.paragraph_index}",
            suggestion=(
                f"Adicionar referência para {orphan.author_key} ({orphan.year}) "
                f"na lista de referências do {article_label}."
            ),
        ))

    # Unused references (in list but not cited)
    for unused in check_result.unused_references:
        issues.append(ValidationIssue(
            severity="warning",
            category="unused_reference",
            message=(
                f"Referência '{unused.author_key}, {unused.year}' na lista de referências "
                f"não é citada em nenhum ponto do texto."
            ),
            location=f"{article_label}, referência (parágrafo {unused.paragraph_index})",
            suggestion=(
                f"Remover a referência de {unused.author_key} ({unused.year}) "
                f"ou adicionar citação correspondente no texto do {article_label}."
            ),
        ))

    return issues


# ---------------------------------------------------------------------------
# High-level API
# ---------------------------------------------------------------------------


class CitationChecker:
    """Verificador de consistência entre citações e referências por artigo.

    Extrai citações do corpo do texto e entradas da lista de referências,
    compara-as e gera um relatório de inconsistências.

    Uso típico:
        checker = CitationChecker()
        result = checker.check_article(
            body_paragraphs=["Texto com (Silva, 2020)..."],
            reference_paragraphs=["Silva, A. B. (2020). Título..."],
            article_label="Artigo 1",
        )
        issues = result.issues  # List[ValidationIssue]
    """

    def check_article(
        self,
        body_paragraphs: list[str],
        reference_paragraphs: list[str],
        article_label: str = "Artigo",
        *,
        body_start_index: int = 0,
        ref_start_index: int = 0,
    ) -> CitationArticleResult:
        """Verifica consistência citação-referência para um artigo.

        Args:
            body_paragraphs: Textos dos parágrafos do corpo do artigo.
            reference_paragraphs: Textos das entradas da lista de referências.
            article_label: Rótulo do artigo para mensagens (ex: "Artigo 1").
            body_start_index: Índice base dos parágrafos do corpo.
            ref_start_index: Índice base dos parágrafos das referências.

        Returns:
            CitationArticleResult com resultado da verificação e issues.
        """
        # Extract citations from body text
        citations = extract_citations_from_text(
            body_paragraphs, start_index=body_start_index
        )

        # Extract reference entries
        references = extract_references_from_list(
            reference_paragraphs, start_index=ref_start_index
        )

        # Check consistency
        check_result = check_citation_reference_consistency(citations, references)

        # Generate validation issues
        issues = generate_validation_issues(check_result, article_label)

        logger.info(
            "%s: %d issues de citação-referência detectadas.",
            article_label,
            len(issues),
        )

        return CitationArticleResult(
            check_result=check_result,
            issues=issues,
            citations=citations,
            references=references,
        )


@dataclass
class CitationArticleResult:
    """Resultado completo da verificação de um artigo.

    Attributes:
        check_result: Resultado da comparação citação vs. referência.
        issues: Issues de validação geradas.
        citations: Citações extraídas do texto.
        references: Referências extraídas da lista.
    """

    check_result: CitationCheckResult
    issues: list[ValidationIssue] = field(default_factory=list)
    citations: list[CitationEntry] = field(default_factory=list)
    references: list[ReferenceEntry] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _extract_first_surname(author_text: str) -> str:
    """Extrai o primeiro sobrenome de um texto de autores de citação.

    Lida com variações:
    - "Silva" -> "Silva"
    - "Silva & Santos" -> "Silva"
    - "Silva, Santos e Lima" -> "Silva"
    - "Silva et al." -> "Silva"

    Args:
        author_text: Texto contendo nome(s) do(s) autor(es).

    Returns:
        Primeiro sobrenome encontrado.
    """
    # Split on common separators: &, e, ,
    text = author_text.strip()

    # Remove "et al." suffix
    text = re.sub(r"\s+et\s+al\.?\s*$", "", text, flags=re.IGNORECASE)

    # Split by separators to get first author
    parts = re.split(r"\s*(?:&|,|\be\b)\s*", text)

    if parts:
        # First part is the first author — extract just the surname
        first_author = parts[0].strip()
        # The surname is typically the first word (in a citation context)
        words = first_author.split()
        if words:
            return words[0]

    return text
