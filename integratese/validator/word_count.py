"""Checker de contagem de palavras por seção.

Verifica se resumos e seções-chave respeitam os limites de palavras
definidos pelas normas FUCAPE:
- Resumo geral: 150 a 500 palavras
- Resumo de artigo: máximo 250 palavras

Validates: Requirements 14.2, 14.3, 38.1, 38.2, 38.3, 38.4, 38.5
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from integratese.models.validation import ValidationIssue


def count_words(text: str) -> int:
    """Conta o número de palavras em um texto.

    Palavras são separadas por espaço em branco. Tokens vazios
    (decorrentes de múltiplos espaços) são ignorados.

    Args:
        text: Texto para contagem.

    Returns:
        Número de palavras no texto.
    """
    if not text:
        return 0
    return len(text.split())


@dataclass
class SectionWordCount:
    """Resultado da contagem de palavras de uma seção."""

    section_name: str
    word_count: int
    min_limit: Optional[int] = None
    max_limit: Optional[int] = None

    @property
    def is_within_limits(self) -> bool:
        """Verifica se a contagem está dentro dos limites."""
        if self.min_limit is not None and self.word_count < self.min_limit:
            return False
        if self.max_limit is not None and self.word_count > self.max_limit:
            return False
        return True

    @property
    def is_below_minimum(self) -> bool:
        """Verifica se está abaixo do mínimo."""
        if self.min_limit is not None:
            return self.word_count < self.min_limit
        return False

    @property
    def is_above_maximum(self) -> bool:
        """Verifica se excede o máximo."""
        if self.max_limit is not None:
            return self.word_count > self.max_limit
        return False


class WordCountChecker:
    """Verificador de contagem de palavras por seção.

    Calcula a contagem de palavras de seções específicas e verifica
    se estão dentro dos limites definidos pelas normas FUCAPE.
    """

    # Limites de palavras por tipo de seção
    RESUMO_GERAL_MIN = 150
    RESUMO_GERAL_MAX = 500
    RESUMO_ARTIGO_MAX = 250

    def check_resumo_geral(self, text: str) -> list[ValidationIssue]:
        """Verifica contagem de palavras do resumo geral.

        O resumo geral deve conter entre 150 e 500 palavras.

        Args:
            text: Texto do resumo geral.

        Returns:
            Lista de issues encontradas (vazia se ok).
        """
        issues: list[ValidationIssue] = []
        wc = count_words(text)

        if wc < self.RESUMO_GERAL_MIN:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="word_count",
                    message=(
                        f"Resumo geral contém {wc} palavras, "
                        f"abaixo do mínimo de {self.RESUMO_GERAL_MIN}."
                    ),
                    location="Resumo geral",
                    suggestion=(
                        f"O resumo geral deve ter entre {self.RESUMO_GERAL_MIN} e "
                        f"{self.RESUMO_GERAL_MAX} palavras."
                    ),
                )
            )
        elif wc > self.RESUMO_GERAL_MAX:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="word_count",
                    message=(
                        f"Resumo geral contém {wc} palavras, "
                        f"acima do máximo de {self.RESUMO_GERAL_MAX}."
                    ),
                    location="Resumo geral",
                    suggestion=(
                        f"O resumo geral deve ter entre {self.RESUMO_GERAL_MIN} e "
                        f"{self.RESUMO_GERAL_MAX} palavras."
                    ),
                )
            )

        return issues

    def check_resumo_artigo(
        self, text: str, article_number: int
    ) -> list[ValidationIssue]:
        """Verifica contagem de palavras do resumo de um artigo.

        O resumo de cada artigo deve conter no máximo 250 palavras.

        Args:
            text: Texto do resumo do artigo.
            article_number: Número do artigo (1-based).

        Returns:
            Lista de issues encontradas (vazia se ok).
        """
        issues: list[ValidationIssue] = []
        wc = count_words(text)

        if wc > self.RESUMO_ARTIGO_MAX:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="word_count",
                    message=(
                        f"Resumo do Artigo {article_number} contém {wc} palavras, "
                        f"acima do máximo de {self.RESUMO_ARTIGO_MAX}."
                    ),
                    location=f"Artigo {article_number}, Resumo",
                    suggestion=(
                        f"O resumo do artigo deve ter no máximo "
                        f"{self.RESUMO_ARTIGO_MAX} palavras."
                    ),
                )
            )

        return issues

    def check_abstract_geral(self, text: str) -> list[ValidationIssue]:
        """Verifica contagem de palavras do abstract geral.

        O abstract geral segue os mesmos limites do resumo geral
        (150-500 palavras).

        Args:
            text: Texto do abstract geral.

        Returns:
            Lista de issues encontradas (vazia se ok).
        """
        issues: list[ValidationIssue] = []
        wc = count_words(text)

        if wc < self.RESUMO_GERAL_MIN:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="word_count",
                    message=(
                        f"Abstract geral contém {wc} palavras, "
                        f"abaixo do mínimo de {self.RESUMO_GERAL_MIN}."
                    ),
                    location="Abstract geral",
                    suggestion=(
                        f"O abstract geral deve ter entre {self.RESUMO_GERAL_MIN} e "
                        f"{self.RESUMO_GERAL_MAX} palavras."
                    ),
                )
            )
        elif wc > self.RESUMO_GERAL_MAX:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="word_count",
                    message=(
                        f"Abstract geral contém {wc} palavras, "
                        f"acima do máximo de {self.RESUMO_GERAL_MAX}."
                    ),
                    location="Abstract geral",
                    suggestion=(
                        f"O abstract geral deve ter entre {self.RESUMO_GERAL_MIN} e "
                        f"{self.RESUMO_GERAL_MAX} palavras."
                    ),
                )
            )

        return issues

    def count_section(
        self,
        text: str,
        section_name: str,
        min_limit: Optional[int] = None,
        max_limit: Optional[int] = None,
    ) -> SectionWordCount:
        """Conta palavras de uma seção genérica e retorna resultado estruturado.

        Args:
            text: Texto da seção.
            section_name: Nome da seção para relatório.
            min_limit: Limite mínimo de palavras (opcional).
            max_limit: Limite máximo de palavras (opcional).

        Returns:
            SectionWordCount com resultado da contagem e limites.
        """
        wc = count_words(text)
        return SectionWordCount(
            section_name=section_name,
            word_count=wc,
            min_limit=min_limit,
            max_limit=max_limit,
        )

    def check_all_sections(
        self,
        resumo_geral: Optional[str] = None,
        abstract_geral: Optional[str] = None,
        resumos_artigos: Optional[dict[int, str]] = None,
        introducao_geral: Optional[str] = None,
        conclusao_geral: Optional[str] = None,
    ) -> tuple[list[ValidationIssue], dict[str, int]]:
        """Verifica contagem de palavras de todas as seções relevantes.

        Args:
            resumo_geral: Texto do resumo geral.
            abstract_geral: Texto do abstract geral.
            resumos_artigos: Dict {número_artigo: texto_resumo}.
            introducao_geral: Texto da introdução geral.
            conclusao_geral: Texto da conclusão geral.

        Returns:
            Tupla com (lista de issues, dicionário seção -> contagem).
        """
        issues: list[ValidationIssue] = []
        word_counts: dict[str, int] = {}

        if resumo_geral is not None:
            word_counts["Resumo geral"] = count_words(resumo_geral)
            issues.extend(self.check_resumo_geral(resumo_geral))

        if abstract_geral is not None:
            word_counts["Abstract geral"] = count_words(abstract_geral)
            issues.extend(self.check_abstract_geral(abstract_geral))

        if resumos_artigos:
            for article_num, texto in resumos_artigos.items():
                section_name = f"Resumo Artigo {article_num}"
                word_counts[section_name] = count_words(texto)
                issues.extend(self.check_resumo_artigo(texto, article_num))

        if introducao_geral is not None:
            word_counts["Introdução geral"] = count_words(introducao_geral)

        if conclusao_geral is not None:
            word_counts["Conclusão geral"] = count_words(conclusao_geral)

        return issues, word_counts
