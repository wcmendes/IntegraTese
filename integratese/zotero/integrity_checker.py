"""Verificador de integridade de campos Zotero.

Compara a contagem de campos Zotero entre documentos fonte e o documento
final, gerando alertas para campos perdidos e avisos para campos não
preserváveis.

Requisitos atendidos:
- 3.4: Registrar aviso quando Campo_Zotero não puder ser preservado
- 25.1: Contar campos nos documentos fonte e comparar com o final
- 25.2: Alertar com número de campos perdidos e documentos fonte afetados
- 25.3: Incluir contagem (fonte vs. final) no Relatório de Validação
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from integratese.models.document import ZoteroField
from integratese.models.validation import ValidationIssue, ValidationReport


@dataclass
class SourceFieldCount:
    """Contagem de campos Zotero de um documento fonte específico.

    Attributes:
        source_path: Caminho do documento fonte.
        citation_count: Número de campos de citação.
        bibliography_count: Número de campos de bibliografia.
        total: Total de campos Zotero no documento.
    """

    source_path: Path
    citation_count: int = 0
    bibliography_count: int = 0

    @property
    def total(self) -> int:
        """Total de campos Zotero neste documento fonte."""
        return self.citation_count + self.bibliography_count


@dataclass
class IntegrityReport:
    """Relatório de integridade dos campos Zotero.

    Attributes:
        source_counts: Contagem por documento fonte.
        final_count: Total de campos no documento final.
        total_source_count: Total de campos em todos os documentos fonte.
        lost_fields: Número de campos perdidos na integração.
        affected_sources: Documentos fonte com campos perdidos.
        warnings: Avisos sobre campos não preserváveis.
    """

    source_counts: list[SourceFieldCount] = field(default_factory=list)
    final_count: int = 0
    warnings: list[str] = field(default_factory=list)
    non_preservable_fields: list[NonPreservableField] = field(default_factory=list)

    @property
    def total_source_count(self) -> int:
        """Total de campos em todos os documentos fonte."""
        return sum(sc.total for sc in self.source_counts)

    @property
    def lost_fields(self) -> int:
        """Número de campos perdidos durante a integração."""
        diff = self.total_source_count - self.final_count
        return max(0, diff)

    @property
    def has_lost_fields(self) -> bool:
        """Verifica se houve perda de campos."""
        return self.lost_fields > 0

    @property
    def affected_sources(self) -> list[Path]:
        """Documentos fonte com campos que podem ter sido perdidos.

        Retorna os documentos fonte que contribuíram com campos,
        quando há perda detectada.
        """
        if not self.has_lost_fields:
            return []
        return [sc.source_path for sc in self.source_counts if sc.total > 0]


@dataclass
class NonPreservableField:
    """Registro de um campo Zotero que não pôde ser preservado.

    Attributes:
        source_document: Documento fonte do campo.
        field_type: Tipo do campo (citation ou bibliography).
        code: Código instrText do campo.
        result: Texto visível do campo.
        reason: Motivo pelo qual o campo não é preservável.
        paragraph_index: Índice do parágrafo no documento fonte.
    """

    source_document: Path
    field_type: str
    code: str
    result: str
    reason: str
    paragraph_index: int


class ZoteroIntegrityChecker:
    """Verificador de integridade de campos Zotero.

    Compara campos extraídos dos documentos fonte com campos presentes
    no documento final, gerando alertas e avisos conforme necessário.
    """

    def count_source_fields(
        self, source_fields: list[ZoteroField]
    ) -> list[SourceFieldCount]:
        """Conta campos Zotero agrupados por documento fonte.

        Args:
            source_fields: Lista de campos Zotero extraídos dos documentos fonte.

        Returns:
            Lista de contagens por documento fonte.
        """
        counts_by_path: dict[Path, SourceFieldCount] = {}

        for zf in source_fields:
            path = zf.source_document
            if path not in counts_by_path:
                counts_by_path[path] = SourceFieldCount(source_path=path)

            count = counts_by_path[path]
            if zf.field_type == "citation":
                count.citation_count += 1
            elif zf.field_type == "bibliography":
                count.bibliography_count += 1

        return list(counts_by_path.values())

    def count_final_fields(self, final_fields: list[ZoteroField]) -> int:
        """Conta o total de campos Zotero no documento final.

        Args:
            final_fields: Lista de campos Zotero presentes no documento final.

        Returns:
            Total de campos no documento final.
        """
        return len(final_fields)

    def check_integrity(
        self,
        source_fields: list[ZoteroField],
        final_fields: list[ZoteroField],
        non_preservable: Optional[list[NonPreservableField]] = None,
    ) -> IntegrityReport:
        """Verifica a integridade dos campos Zotero após integração.

        Compara a contagem de campos nos documentos fonte com a contagem
        no documento final, identificando perdas e campos não preserváveis.

        Args:
            source_fields: Campos Zotero extraídos dos documentos fonte.
            final_fields: Campos Zotero presentes no documento final.
            non_preservable: Lista opcional de campos não preserváveis identificados
                durante a transferência.

        Returns:
            IntegrityReport com contagens, perdas e avisos.
        """
        source_counts = self.count_source_fields(source_fields)
        final_count = self.count_final_fields(final_fields)

        report = IntegrityReport(
            source_counts=source_counts,
            final_count=final_count,
            non_preservable_fields=non_preservable or [],
        )

        # Gerar avisos para campos não preserváveis
        if non_preservable:
            for np_field in non_preservable:
                warning = (
                    f"Campo Zotero não preservável em '{np_field.source_document.name}' "
                    f"(parágrafo {np_field.paragraph_index}): {np_field.reason}. "
                    f"Texto visível: \"{np_field.result}\""
                )
                report.warnings.append(warning)

        return report

    def generate_validation_issues(
        self, report: IntegrityReport
    ) -> list[ValidationIssue]:
        """Gera issues de validação a partir do relatório de integridade.

        Converte o relatório de integridade em ValidationIssues para
        inclusão no Relatório de Validação geral do documento.

        Args:
            report: Relatório de integridade Zotero.

        Returns:
            Lista de ValidationIssue para o relatório geral.
        """
        issues: list[ValidationIssue] = []

        # Issue para campos perdidos (Req 25.2)
        if report.has_lost_fields:
            affected_names = [p.name for p in report.affected_sources]
            affected_str = ", ".join(affected_names)
            issues.append(
                ValidationIssue(
                    severity="error",
                    category="zotero_integrity",
                    message=(
                        f"{report.lost_fields} campo(s) Zotero perdido(s) durante a integração. "
                        f"Fonte: {report.total_source_count}, Final: {report.final_count}. "
                        f"Documentos afetados: {affected_str}"
                    ),
                    location="Verificação de integridade Zotero",
                    suggestion=(
                        "Verifique se todos os parágrafos com citações foram "
                        "corretamente transferidos para o documento final."
                    ),
                )
            )

        # Issues para campos não preserváveis (Req 3.4)
        for np_field in report.non_preservable_fields:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="zotero_non_preservable",
                    message=(
                        f"Campo Zotero ({np_field.field_type}) não preservado: "
                        f"{np_field.reason}. Texto: \"{np_field.result}\""
                    ),
                    location=(
                        f"{np_field.source_document.name}, parágrafo {np_field.paragraph_index}"
                    ),
                    suggestion=(
                        "O texto visível da citação foi mantido, mas o campo "
                        "Zotero precisará ser reinserido manualmente."
                    ),
                )
            )

        # Issue informativa de contagem (Req 25.3) — sempre incluída como summary
        issues.append(
            ValidationIssue(
                severity="warning" if report.has_lost_fields else "warning",
                category="zotero_count_summary",
                message=(
                    f"Campos Zotero — Fonte: {report.total_source_count}, "
                    f"Final: {report.final_count}"
                ),
                location="Resumo de integridade Zotero",
            )
        )

        return issues

    def update_validation_report(
        self,
        validation_report: ValidationReport,
        integrity_report: IntegrityReport,
    ) -> ValidationReport:
        """Atualiza o relatório de validação com informações de integridade Zotero.

        Adiciona as issues de integridade Zotero ao relatório de validação
        existente e atualiza as estatísticas de campos Zotero.

        Args:
            validation_report: Relatório de validação existente.
            integrity_report: Relatório de integridade Zotero.

        Returns:
            Relatório de validação atualizado.
        """
        issues = self.generate_validation_issues(integrity_report)
        validation_report.issues.extend(issues)

        # Atualizar estatísticas
        validation_report.statistics.total_zotero_fields = (
            integrity_report.final_count
        )

        return validation_report
