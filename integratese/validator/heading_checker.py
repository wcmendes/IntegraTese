"""Checker de capitalização e formatação de títulos por nível hierárquico.

Verifica se os headings do documento final seguem as regras FUCAPE:
- Nível 1 (Seção_Primária): letras maiúsculas, negrito
- Nível 2 (Seção_Secundária): letras maiúsculas, sem negrito
- Nível 3 (Seção_Terciária): sentence case (inicial maiúscula, demais minúsculas), negrito
- Nível 4 (Seção_Quaternária): sentence case (inicial maiúscula, demais minúsculas), sem negrito
"""

from __future__ import annotations

from integratese.models.document import Heading, Paragraph
from integratese.models.validation import ValidationIssue


def _is_all_uppercase(text: str) -> bool:
    """Verifica se o texto está integralmente em letras maiúsculas.

    Ignora caracteres não-alfabéticos (números, pontuação, espaços).
    """
    alpha_chars = [c for c in text if c.isalpha()]
    if not alpha_chars:
        return True
    return all(c.isupper() for c in alpha_chars)


def _is_sentence_case(text: str) -> bool:
    """Verifica se o texto está em sentence case.

    Sentence case: primeira letra maiúscula, demais minúsculas.
    Ignora caracteres não-alfabéticos.
    """
    if not text:
        return True

    # Encontrar a primeira letra
    first_alpha_idx = None
    for i, c in enumerate(text):
        if c.isalpha():
            first_alpha_idx = i
            break

    if first_alpha_idx is None:
        return True

    # Primeira letra deve ser maiúscula
    if not text[first_alpha_idx].isupper():
        return False

    # Demais letras devem ser minúsculas
    for c in text[first_alpha_idx + 1:]:
        if c.isalpha() and c.isupper():
            return False

    return True


def _is_bold(paragraph: Paragraph) -> bool:
    """Verifica se todos os runs do parágrafo estão em negrito."""
    if not paragraph.runs:
        return False
    return all(run.bold for run in paragraph.runs)


def _is_not_bold(paragraph: Paragraph) -> bool:
    """Verifica se nenhum run do parágrafo está em negrito."""
    if not paragraph.runs:
        return True
    return all(not run.bold for run in paragraph.runs)


class HeadingChecker:
    """Verifica capitalização e formatação (negrito) de headings.

    Para cada heading no documento, verifica se o texto segue as regras
    de capitalização e se a formatação em negrito corresponde ao nível.
    """

    def check(
        self,
        headings: list[Heading],
        paragraphs: list[Paragraph],
    ) -> list[ValidationIssue]:
        """Executa a verificação de todos os headings.

        Args:
            headings: Lista de headings detectados no documento.
            paragraphs: Lista de parágrafos do documento (para acessar runs/bold).

        Returns:
            Lista de ValidationIssue para headings não conformes.
        """
        issues: list[ValidationIssue] = []

        for heading in headings:
            paragraph = self._get_paragraph(heading, paragraphs)
            issues.extend(self._check_capitalization(heading))
            if paragraph is not None:
                issues.extend(self._check_bold(heading, paragraph))

        return issues

    def _get_paragraph(
        self, heading: Heading, paragraphs: list[Paragraph]
    ) -> Paragraph | None:
        """Obtém o parágrafo correspondente ao heading pelo índice."""
        if 0 <= heading.paragraph_index < len(paragraphs):
            return paragraphs[heading.paragraph_index]
        return None

    def _check_capitalization(self, heading: Heading) -> list[ValidationIssue]:
        """Verifica se a capitalização do heading está conforme o nível."""
        issues: list[ValidationIssue] = []
        text = heading.text.strip()

        if not text:
            return issues

        if heading.level in (1, 2):
            # Devem estar em maiúsculas
            if not _is_all_uppercase(text):
                level_name = "Seção Primária" if heading.level == 1 else "Seção Secundária"
                issues.append(ValidationIssue(
                    severity="warning",
                    category="heading_case",
                    message=(
                        f"Título de {level_name} (nível {heading.level}) "
                        f"não está integralmente em maiúsculas: \"{text[:60]}\""
                    ),
                    location=f"Parágrafo {heading.paragraph_index}",
                    suggestion=(
                        f"Converter para maiúsculas: \"{text.upper()[:60]}\""
                    ),
                ))

        elif heading.level in (3, 4):
            # Devem estar em sentence case
            if not _is_sentence_case(text):
                level_name = "Seção Terciária" if heading.level == 3 else "Seção Quaternária"
                issues.append(ValidationIssue(
                    severity="warning",
                    category="heading_case",
                    message=(
                        f"Título de {level_name} (nível {heading.level}) "
                        f"não está em sentence case (inicial maiúscula, demais minúsculas): "
                        f"\"{text[:60]}\""
                    ),
                    location=f"Parágrafo {heading.paragraph_index}",
                    suggestion=(
                        "Converter para sentence case: primeira letra maiúscula, "
                        "demais letras minúsculas"
                    ),
                ))

        return issues

    def _check_bold(
        self, heading: Heading, paragraph: Paragraph
    ) -> list[ValidationIssue]:
        """Verifica se a formatação em negrito está conforme o nível."""
        issues: list[ValidationIssue] = []
        text = heading.text.strip()

        if not text:
            return issues

        if heading.level in (1, 3):
            # Devem estar em negrito
            if not _is_bold(paragraph):
                level_name = "Seção Primária" if heading.level == 1 else "Seção Terciária"
                issues.append(ValidationIssue(
                    severity="warning",
                    category="heading_bold",
                    message=(
                        f"Título de {level_name} (nível {heading.level}) "
                        f"deveria estar em negrito: \"{text[:60]}\""
                    ),
                    location=f"Parágrafo {heading.paragraph_index}",
                    suggestion="Aplicar negrito ao título",
                ))

        elif heading.level in (2, 4):
            # Não devem estar em negrito
            if not _is_not_bold(paragraph):
                level_name = "Seção Secundária" if heading.level == 2 else "Seção Quaternária"
                issues.append(ValidationIssue(
                    severity="warning",
                    category="heading_bold",
                    message=(
                        f"Título de {level_name} (nível {heading.level}) "
                        f"não deveria estar em negrito: \"{text[:60]}\""
                    ),
                    location=f"Parágrafo {heading.paragraph_index}",
                    suggestion="Remover negrito do título",
                ))

        return issues
