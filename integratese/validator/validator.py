"""Orquestrador de validações de conformidade do documento.

Coordena a execução de múltiplos checkers de validação, agrega
os resultados em um ValidationReport unificado e classifica
os problemas por severidade.

Requisitos atendidos:
- 14.1: Produzir Relatório de Validação indicando problemas de conformidade
- 14.7: Classificar cada problema por severidade (error, warning)
  e indicar a localização exata no documento
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any, Optional

from integratese.models.metadata import Metadata
from integratese.models.validation import (
    DocumentStatistics,
    ValidationIssue,
    ValidationReport,
)


class BaseChecker(ABC):
    """Interface base para checkers de validação.

    Cada checker implementa a verificação de um aspecto específico
    de conformidade do documento (contagem de palavras, fontes de
    elementos gráficos, capitalização de headings, etc.).

    Para criar um novo checker, herde desta classe e implemente
    o método `check()`.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Nome identificador do checker para logs e relatórios."""
        ...

    @abstractmethod
    def check(self, doc: Any, metadata: Optional[Metadata] = None) -> list[ValidationIssue]:
        """Executa a verificação de conformidade.

        Args:
            doc: Documento a ser validado (pode ser python-docx Document,
                ParsedDocument ou outro formato conforme o checker).
            metadata: Metadados da tese (opcional, usado por checkers que
                precisam de informações como limites de palavras).

        Returns:
            Lista de ValidationIssue encontradas pelo checker.
        """
        ...


class Validator:
    """Orquestrador de validações de conformidade.

    Coordena a execução de múltiplos checkers registrados, agrega
    seus resultados em um ValidationReport unificado e classifica
    problemas por severidade.

    Uso típico:
        validator = Validator()
        validator.register_checker(WordCountChecker())
        validator.register_checker(ElementChecker())
        report = validator.validate(doc, metadata)

    Também pode ser inicializado com checkers pré-registrados:
        validator = Validator(checkers=[WordCountChecker(), ElementChecker()])
    """

    def __init__(self, checkers: Optional[list[BaseChecker]] = None) -> None:
        """Inicializa o orquestrador de validações.

        Args:
            checkers: Lista opcional de checkers a registrar na inicialização.
        """
        self._checkers: list[BaseChecker] = []
        if checkers:
            for checker in checkers:
                self.register_checker(checker)

    @property
    def checkers(self) -> list[BaseChecker]:
        """Lista de checkers registrados."""
        return list(self._checkers)

    def register_checker(self, checker: BaseChecker) -> None:
        """Registra um checker de validação.

        Args:
            checker: Instância de BaseChecker a ser registrada.

        Raises:
            TypeError: Se o checker não é uma instância de BaseChecker.
        """
        if not isinstance(checker, BaseChecker):
            raise TypeError(
                f"Checker deve ser instância de BaseChecker, "
                f"recebido: {type(checker).__name__}"
            )
        self._checkers.append(checker)

    def validate(
        self,
        doc: Any,
        metadata: Optional[Metadata] = None,
    ) -> ValidationReport:
        """Executa todas as validações e agrega os resultados.

        Orquestra a chamada a todos os checkers registrados, coleta
        as issues reportadas, classifica por severidade e gera um
        ValidationReport consolidado.

        Args:
            doc: Documento a ser validado.
            metadata: Metadados da tese (opcional).

        Returns:
            ValidationReport com todas as issues agregadas e estatísticas.
        """
        start_time = time.time()

        all_issues: list[ValidationIssue] = []

        for checker in self._checkers:
            try:
                issues = checker.check(doc, metadata)
                all_issues.extend(issues)
            except Exception as exc:
                # Falha em um checker não interrompe os demais
                all_issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="validator_error",
                        message=(
                            f"Checker '{checker.name}' falhou durante a execução: "
                            f"{type(exc).__name__}: {exc}"
                        ),
                        location=None,
                        suggestion=(
                            "Verifique se o documento está em formato válido "
                            "e tente novamente."
                        ),
                    )
                )

        elapsed = time.time() - start_time

        # Ordenar issues: errors primeiro, warnings depois
        sorted_issues = self._sort_issues(all_issues)

        report = ValidationReport(
            issues=sorted_issues,
            statistics=DocumentStatistics(
                processing_time_seconds=elapsed,
            ),
        )

        return report

    def _sort_issues(self, issues: list[ValidationIssue]) -> list[ValidationIssue]:
        """Ordena issues por severidade (errors primeiro, warnings depois).

        Args:
            issues: Lista de issues a ordenar.

        Returns:
            Lista ordenada com errors antes de warnings.
        """
        severity_order = {"error": 0, "warning": 1}
        return sorted(
            issues,
            key=lambda i: severity_order.get(i.severity, 2),
        )
