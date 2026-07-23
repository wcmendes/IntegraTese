"""Detector de referências duplicadas entre artigos.

Compara as listas de referências de diferentes artigos para identificar
obras que aparecem em mais de um artigo (mesmo autor e mesmo ano).

Requisitos: 34.1, 34.2, 34.3
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from integratese.models.validation import ValidationIssue

# Regex para extrair autor(es) e ano de uma referência no formato APA
# Exemplos:
#   "Silva, J. (2020). Título..."
#   "Silva, J., & Santos, M. (2021). Título..."
#   "Silva, J. et al. (2019). Título..."
AUTHOR_YEAR_PATTERN = re.compile(
    r"^(.+?)\s*\((\d{4}[a-z]?)\)",
    re.MULTILINE,
)

# Padrão alternativo para capturar sobrenome principal
SURNAME_PATTERN = re.compile(
    r"^([A-ZÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑ][a-záàâãéèêíïóôõöúçñ]+(?:\s(?:de|da|do|dos|das|van|von|del|el))?\s*,?)",
    re.UNICODE,
)


@dataclass
class DuplicateReference:
    """Representa uma referência duplicada encontrada entre artigos."""

    author_key: str
    year: str
    articles: list[str]  # nomes dos artigos onde aparece
    reference_texts: dict[str, str] = field(default_factory=dict)  # artigo -> texto


@dataclass
class DuplicateCheckResult:
    """Resultado da verificação de referências duplicadas."""

    duplicates: list[DuplicateReference] = field(default_factory=list)
    total_references_checked: int = 0
    articles_checked: int = 0


class DuplicateRefChecker:
    """Detector de referências duplicadas entre artigos.

    Identifica obras que aparecem em listas de referências de
    diferentes artigos, usando autor e ano como critério de duplicidade.
    """

    def normalize_author(self, author_text: str) -> str:
        """Normaliza o nome do autor para comparação.

        Remove espaços extras, pontuação desnecessária e converte para
        lowercase para comparação case-insensitive.

        Args:
            author_text: Texto do autor como aparece na referência.

        Returns:
            String normalizada do autor para comparação.
        """
        # Remover espaços extras
        normalized = " ".join(author_text.split())
        # Remover pontuação final (vírgulas, pontos)
        normalized = normalized.rstrip(".,;: ")
        # Converter para lowercase
        normalized = normalized.lower()
        # Remover "&" e "and" para normalizar co-autorias
        normalized = normalized.replace(" & ", ", ")
        normalized = normalized.replace(" and ", ", ")
        # Remover "et al." para comparação
        normalized = re.sub(r"\s*et\s+al\.?\s*", "", normalized)
        return normalized.strip()

    def extract_author_year(
        self, reference_text: str
    ) -> Optional[tuple[str, str]]:
        """Extrai o autor e ano de uma referência.

        Tenta extrair usando o padrão APA: "Autor(es) (Ano)."

        Args:
            reference_text: Texto completo da referência.

        Returns:
            Tupla (autor_normalizado, ano) ou None se não detectado.
        """
        text = reference_text.strip()
        if not text:
            return None

        match = AUTHOR_YEAR_PATTERN.match(text)
        if match:
            author_raw = match.group(1)
            year = match.group(2)
            author_normalized = self.normalize_author(author_raw)
            if author_normalized:
                return (author_normalized, year)

        return None

    def check_duplicates(
        self,
        references_by_article: dict[str, list[str]],
    ) -> DuplicateCheckResult:
        """Verifica referências duplicadas entre artigos.

        Args:
            references_by_article: Dicionário {nome_artigo: [textos_referências]}.

        Returns:
            DuplicateCheckResult com duplicatas encontradas.
        """
        result = DuplicateCheckResult()
        result.articles_checked = len(references_by_article)

        # Mapear (autor, ano) -> {artigo: texto_referência}
        ref_map: dict[tuple[str, str], dict[str, str]] = {}

        for article_name, references in references_by_article.items():
            for ref_text in references:
                result.total_references_checked += 1
                author_year = self.extract_author_year(ref_text)
                if author_year is None:
                    continue

                key = author_year
                if key not in ref_map:
                    ref_map[key] = {}
                # Guardar apenas a primeira ocorrência por artigo
                if article_name not in ref_map[key]:
                    ref_map[key][article_name] = (
                        ref_text[:150] + "..." if len(ref_text) > 150 else ref_text
                    )

        # Identificar duplicatas (aparecem em mais de um artigo)
        for (author_key, year), article_refs in ref_map.items():
            if len(article_refs) > 1:
                duplicate = DuplicateReference(
                    author_key=author_key,
                    year=year,
                    articles=sorted(article_refs.keys()),
                    reference_texts=article_refs,
                )
                result.duplicates.append(duplicate)

        # Ordenar por autor para saída consistente
        result.duplicates.sort(key=lambda d: (d.author_key, d.year))

        return result

    def generate_issues(
        self, check_result: DuplicateCheckResult
    ) -> list[ValidationIssue]:
        """Gera ValidationIssues a partir do resultado de verificação.

        Args:
            check_result: Resultado da verificação de duplicatas.

        Returns:
            Lista de ValidationIssue para referências duplicadas.
        """
        issues: list[ValidationIssue] = []

        for dup in check_result.duplicates:
            articles_str = ", ".join(dup.articles)
            msg = (
                f"Referência duplicada entre artigos: "
                f"{dup.author_key} ({dup.year}) — "
                f"aparece em: {articles_str}"
            )

            # Mostrar as variantes de texto como sugestão
            variants = []
            for article, text in dup.reference_texts.items():
                variants.append(f"  [{article}]: {text}")
            suggestion = (
                "Verifique se a duplicata é intencional.\n"
                + "\n".join(variants)
            )

            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="duplicate_reference",
                    message=msg,
                    location=f"Artigos: {articles_str}",
                    suggestion=suggestion,
                )
            )

        return issues
