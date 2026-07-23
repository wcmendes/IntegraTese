"""Modelos de validação e estatísticas do documento.

Contém as dataclasses para reportar problemas de conformidade,
agregar estatísticas de processamento e gerar relatórios de validação.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Optional


@dataclass
class ValidationIssue:
    """Representa um problema de conformidade encontrado no documento.

    Classificado por severidade (erro ou aviso), categoria do problema,
    mensagem descritiva, localização no documento e sugestão de correção.
    """

    severity: Literal["error", "warning"]
    category: str  # "word_count", "missing_source", "heading_case", etc.
    message: str
    location: Optional[str] = None  # "Artigo 2, parágrafo 15" ou similar
    suggestion: Optional[str] = None


@dataclass
class DocumentStatistics:
    """Estatísticas agregadas do documento processado.

    Contém contagens de elementos, contagem de palavras por seção
    e tempo total de processamento.
    """

    total_paragraphs: int = 0
    total_zotero_fields: int = 0
    total_images: int = 0
    total_tables: int = 0
    total_equations: int = 0
    total_footnotes: int = 0
    word_counts: dict[str, int] = field(default_factory=dict)  # seção -> contagem
    processing_time_seconds: float = 0.0


@dataclass
class ValidationReport:
    """Relatório completo de validação de conformidade do documento.

    Agrega todas as issues encontradas e estatísticas do documento,
    oferecendo métodos para filtragem por severidade e exportação.
    """

    issues: list[ValidationIssue] = field(default_factory=list)
    statistics: DocumentStatistics = field(default_factory=DocumentStatistics)

    def critical_errors(self) -> list[ValidationIssue]:
        """Retorna apenas os problemas classificados como erro."""
        return [i for i in self.issues if i.severity == "error"]

    def warnings(self) -> list[ValidationIssue]:
        """Retorna apenas os problemas classificados como aviso."""
        return [i for i in self.issues if i.severity == "warning"]

    def has_errors(self) -> bool:
        """Verifica se há erros críticos no relatório."""
        return any(i.severity == "error" for i in self.issues)

    def to_text(self) -> str:
        """Gera relatório em formato texto para exibição em console.

        Returns:
            String formatada com resumo e detalhes dos problemas encontrados.
        """
        lines: list[str] = []
        lines.append("=" * 60)
        lines.append("RELATÓRIO DE VALIDAÇÃO — IntegraTese")
        lines.append("=" * 60)
        lines.append("")

        errors = self.critical_errors()
        warns = self.warnings()

        lines.append(f"Erros: {len(errors)}  |  Avisos: {len(warns)}")
        lines.append("")

        if errors:
            lines.append("--- ERROS ---")
            for issue in errors:
                loc = f" [{issue.location}]" if issue.location else ""
                lines.append(f"  ✗ [{issue.category}]{loc} {issue.message}")
                if issue.suggestion:
                    lines.append(f"    → {issue.suggestion}")
            lines.append("")

        if warns:
            lines.append("--- AVISOS ---")
            for issue in warns:
                loc = f" [{issue.location}]" if issue.location else ""
                lines.append(f"  ⚠ [{issue.category}]{loc} {issue.message}")
                if issue.suggestion:
                    lines.append(f"    → {issue.suggestion}")
            lines.append("")

        # Estatísticas
        stats = self.statistics
        lines.append("--- ESTATÍSTICAS ---")
        lines.append(f"  Parágrafos: {stats.total_paragraphs}")
        lines.append(f"  Campos Zotero: {stats.total_zotero_fields}")
        lines.append(f"  Imagens: {stats.total_images}")
        lines.append(f"  Tabelas: {stats.total_tables}")
        lines.append(f"  Equações: {stats.total_equations}")
        lines.append(f"  Notas de rodapé: {stats.total_footnotes}")
        lines.append(f"  Tempo de processamento: {stats.processing_time_seconds:.2f}s")
        lines.append("")

        if stats.word_counts:
            lines.append("  Contagem de palavras por seção:")
            for section, count in stats.word_counts.items():
                lines.append(f"    {section}: {count}")

        lines.append("=" * 60)
        return "\n".join(lines)
