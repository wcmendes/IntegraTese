"""Gerador de relatórios de validação em texto e HTML.

Fornece funções para gerar relatórios de validação em formato texto
(para console) e HTML navegável (com âncoras, resumo executivo e links
internos por categoria).

Requisitos atendidos:
- 46.1: Relatório HTML com links internos (âncoras) para cada categoria
- 46.2: Seções: resumo executivo, erros críticos, avisos, contagens e estatísticas
- 46.3: Links de navegação no topo para saltar a cada seção
- 46.4: Salvar HTML no mesmo diretório do Documento_Final
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Optional

from integratese.models.validation import DocumentStatistics, ValidationIssue, ValidationReport


def generate_text_report(report: ValidationReport) -> str:
    """Gera relatório de validação em formato texto plano para console.

    Produz um relatório estruturado com:
    - Cabeçalho com título e timestamp
    - Resumo executivo (totais de erros e avisos)
    - Erros críticos agrupados por categoria
    - Avisos agrupados por categoria
    - Estatísticas do documento
    - Contagem de palavras por seção

    Args:
        report: Instância de ValidationReport com issues e estatísticas.

    Returns:
        String formatada para exibição em console.
    """
    lines: list[str] = []
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Cabeçalho
    lines.append("=" * 70)
    lines.append("  RELATÓRIO DE VALIDAÇÃO — IntegraTese")
    lines.append(f"  Gerado em: {timestamp}")
    lines.append("=" * 70)
    lines.append("")

    errors = report.critical_errors()
    warns = report.warnings()

    # Resumo executivo
    lines.append("─" * 70)
    lines.append("  RESUMO EXECUTIVO")
    lines.append("─" * 70)
    total = len(report.issues)
    lines.append(f"  Total de problemas: {total}")
    lines.append(f"  Erros críticos:     {len(errors)}")
    lines.append(f"  Avisos:             {len(warns)}")
    status = "✗ REPROVADO" if errors else "✓ APROVADO"
    lines.append(f"  Status:             {status}")
    lines.append("")

    # Erros por categoria
    if errors:
        lines.append("─" * 70)
        lines.append("  ERROS CRÍTICOS")
        lines.append("─" * 70)
        errors_by_category = _group_by_category(errors)
        for category, issues in sorted(errors_by_category.items()):
            lines.append(f"")
            lines.append(f"  [{category}] ({len(issues)} problema(s))")
            for issue in issues:
                loc = f" em {issue.location}" if issue.location else ""
                lines.append(f"    ✗ {issue.message}{loc}")
                if issue.suggestion:
                    lines.append(f"      → Sugestão: {issue.suggestion}")
        lines.append("")

    # Avisos por categoria
    if warns:
        lines.append("─" * 70)
        lines.append("  AVISOS")
        lines.append("─" * 70)
        warns_by_category = _group_by_category(warns)
        for category, issues in sorted(warns_by_category.items()):
            lines.append(f"")
            lines.append(f"  [{category}] ({len(issues)} problema(s))")
            for issue in issues:
                loc = f" em {issue.location}" if issue.location else ""
                lines.append(f"    ⚠ {issue.message}{loc}")
                if issue.suggestion:
                    lines.append(f"      → Sugestão: {issue.suggestion}")
        lines.append("")

    # Estatísticas
    stats = report.statistics
    lines.append("─" * 70)
    lines.append("  ESTATÍSTICAS DO DOCUMENTO")
    lines.append("─" * 70)
    lines.append(f"  Parágrafos:           {stats.total_paragraphs}")
    lines.append(f"  Campos Zotero:        {stats.total_zotero_fields}")
    lines.append(f"  Imagens:              {stats.total_images}")
    lines.append(f"  Tabelas:              {stats.total_tables}")
    lines.append(f"  Equações:             {stats.total_equations}")
    lines.append(f"  Notas de rodapé:      {stats.total_footnotes}")
    lines.append(f"  Tempo processamento:  {stats.processing_time_seconds:.2f}s")
    lines.append("")

    # Contagem de palavras
    if stats.word_counts:
        lines.append("─" * 70)
        lines.append("  CONTAGEM DE PALAVRAS POR SEÇÃO")
        lines.append("─" * 70)
        for section, count in stats.word_counts.items():
            lines.append(f"  {section}: {count} palavras")
        lines.append("")

    lines.append("=" * 70)
    return "\n".join(lines)


def generate_html_report(report: ValidationReport) -> str:
    """Gera relatório de validação em formato HTML navegável.

    Produz um documento HTML completo com:
    - Navegação por links internos (âncoras) para cada categoria
    - Resumo executivo com contagens totais
    - Seção de erros críticos agrupados por categoria
    - Seção de avisos agrupados por categoria
    - Estatísticas e contagens de elementos
    - Contagem de palavras por seção

    Args:
        report: Instância de ValidationReport com issues e estatísticas.

    Returns:
        String HTML completa para salvar em arquivo.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    errors = report.critical_errors()
    warns = report.warnings()
    errors_by_category = _group_by_category(errors)
    warns_by_category = _group_by_category(warns)

    html_parts: list[str] = []

    # Cabeçalho HTML
    html_parts.append(_html_head(timestamp))

    # Navegação
    html_parts.append(_html_nav(errors_by_category, warns_by_category, report.statistics))

    # Resumo executivo
    html_parts.append(_html_summary(errors, warns))

    # Erros críticos
    if errors:
        html_parts.append(_html_errors_section(errors_by_category))

    # Avisos
    if warns:
        html_parts.append(_html_warnings_section(warns_by_category))

    # Estatísticas
    html_parts.append(_html_statistics_section(report.statistics))

    # Contagem de palavras
    if report.statistics.word_counts:
        html_parts.append(_html_word_counts_section(report.statistics.word_counts))

    # Rodapé
    html_parts.append(_html_footer())

    return "\n".join(html_parts)


def save_html_report(report: ValidationReport, output_dir: Path) -> Path:
    """Salva o relatório HTML em arquivo no diretório especificado.

    O arquivo é nomeado com timestamp: relatorio_validacao_[YYYYMMDD_HHMMSS].html

    Args:
        report: Instância de ValidationReport com issues e estatísticas.
        output_dir: Diretório onde o arquivo HTML será salvo.

    Returns:
        Path do arquivo HTML gerado.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"relatorio_validacao_{timestamp}.html"
    filepath = output_dir / filename

    html_content = generate_html_report(report)
    filepath.write_text(html_content, encoding="utf-8")

    return filepath


# ---------------------------------------------------------------------------
# Funções auxiliares internas
# ---------------------------------------------------------------------------


def _group_by_category(issues: list[ValidationIssue]) -> dict[str, list[ValidationIssue]]:
    """Agrupa issues por categoria."""
    grouped: dict[str, list[ValidationIssue]] = defaultdict(list)
    for issue in issues:
        grouped[issue.category].append(issue)
    return dict(grouped)


def _html_head(timestamp: str) -> str:
    """Gera o cabeçalho HTML com estilos CSS embutidos."""
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Relatório de Validação — IntegraTese</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Segoe UI', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            background: #f8f9fa;
        }}
        h1 {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
            margin-bottom: 5px;
        }}
        .timestamp {{
            color: #7f8c8d;
            font-size: 0.9em;
            margin-bottom: 20px;
        }}
        nav {{
            background: #fff;
            border: 1px solid #ddd;
            border-radius: 6px;
            padding: 15px;
            margin-bottom: 25px;
        }}
        nav h2 {{
            font-size: 1em;
            color: #555;
            margin-bottom: 10px;
        }}
        nav ul {{
            list-style: none;
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
        }}
        nav a {{
            display: inline-block;
            padding: 4px 12px;
            background: #ecf0f1;
            border-radius: 4px;
            text-decoration: none;
            color: #2980b9;
            font-size: 0.9em;
        }}
        nav a:hover {{
            background: #3498db;
            color: #fff;
        }}
        nav a.error-link {{
            background: #fdecea;
            color: #c0392b;
        }}
        nav a.error-link:hover {{
            background: #e74c3c;
            color: #fff;
        }}
        .section {{
            background: #fff;
            border: 1px solid #ddd;
            border-radius: 6px;
            padding: 20px;
            margin-bottom: 20px;
        }}
        .section h2 {{
            color: #2c3e50;
            margin-bottom: 15px;
            padding-bottom: 8px;
            border-bottom: 1px solid #eee;
        }}
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-top: 10px;
        }}
        .summary-card {{
            text-align: center;
            padding: 15px;
            border-radius: 6px;
            border: 1px solid #ddd;
        }}
        .summary-card.errors {{
            background: #fdecea;
            border-color: #f5c6cb;
        }}
        .summary-card.warnings {{
            background: #fff3cd;
            border-color: #ffeaa7;
        }}
        .summary-card.total {{
            background: #e8f4fd;
            border-color: #bee5eb;
        }}
        .summary-card.status {{
            background: #d4edda;
            border-color: #c3e6cb;
        }}
        .summary-card.status.failed {{
            background: #fdecea;
            border-color: #f5c6cb;
        }}
        .summary-card .number {{
            font-size: 2em;
            font-weight: bold;
            display: block;
        }}
        .summary-card .label {{
            font-size: 0.85em;
            color: #666;
        }}
        .category-group {{
            margin-bottom: 15px;
        }}
        .category-group h3 {{
            font-size: 0.95em;
            color: #555;
            margin-bottom: 8px;
            padding: 5px 10px;
            background: #f8f9fa;
            border-radius: 4px;
        }}
        .issue {{
            padding: 8px 12px;
            margin-bottom: 6px;
            border-left: 3px solid;
            border-radius: 0 4px 4px 0;
            background: #fafafa;
        }}
        .issue.error {{
            border-color: #e74c3c;
        }}
        .issue.warning {{
            border-color: #f39c12;
        }}
        .issue .message {{
            font-weight: 500;
        }}
        .issue .location {{
            font-size: 0.85em;
            color: #7f8c8d;
        }}
        .issue .suggestion {{
            font-size: 0.85em;
            color: #27ae60;
            margin-top: 3px;
        }}
        .stats-table {{
            width: 100%;
            border-collapse: collapse;
        }}
        .stats-table td {{
            padding: 8px 12px;
            border-bottom: 1px solid #eee;
        }}
        .stats-table td:first-child {{
            font-weight: 500;
            color: #555;
        }}
        .stats-table td:last-child {{
            text-align: right;
            color: #2c3e50;
        }}
        footer {{
            text-align: center;
            color: #999;
            font-size: 0.8em;
            margin-top: 30px;
            padding-top: 15px;
            border-top: 1px solid #eee;
        }}
    </style>
</head>
<body>
    <h1>Relatório de Validação — IntegraTese</h1>
    <p class="timestamp">Gerado em: {escape(timestamp)}</p>"""


def _html_nav(
    errors_by_category: dict[str, list[ValidationIssue]],
    warns_by_category: dict[str, list[ValidationIssue]],
    statistics: DocumentStatistics,
) -> str:
    """Gera barra de navegação com links internos."""
    links: list[str] = []
    links.append('<a href="#resumo">Resumo Executivo</a>')

    for category in sorted(errors_by_category.keys()):
        anchor = f"erro-{_slugify(category)}"
        links.append(f'<a class="error-link" href="#{anchor}">{escape(category)}</a>')

    for category in sorted(warns_by_category.keys()):
        anchor = f"aviso-{_slugify(category)}"
        links.append(f'<a href="#{anchor}">{escape(category)}</a>')

    links.append('<a href="#estatisticas">Estatísticas</a>')

    if statistics.word_counts:
        links.append('<a href="#palavras">Contagem de Palavras</a>')

    nav_items = "\n            ".join(f"<li>{link}</li>" for link in links)
    return f"""
    <nav>
        <h2>Navegação Rápida</h2>
        <ul>
            {nav_items}
        </ul>
    </nav>"""


def _html_summary(errors: list[ValidationIssue], warns: list[ValidationIssue]) -> str:
    """Gera seção de resumo executivo."""
    total = len(errors) + len(warns)
    has_errors = len(errors) > 0
    status_text = "REPROVADO" if has_errors else "APROVADO"
    status_class = "status failed" if has_errors else "status"

    return f"""
    <div class="section" id="resumo">
        <h2>Resumo Executivo</h2>
        <div class="summary-grid">
            <div class="summary-card total">
                <span class="number">{total}</span>
                <span class="label">Total de Problemas</span>
            </div>
            <div class="summary-card errors">
                <span class="number">{len(errors)}</span>
                <span class="label">Erros Críticos</span>
            </div>
            <div class="summary-card warnings">
                <span class="number">{len(warns)}</span>
                <span class="label">Avisos</span>
            </div>
            <div class="summary-card {status_class}">
                <span class="number">{status_text}</span>
                <span class="label">Status</span>
            </div>
        </div>
    </div>"""


def _html_errors_section(errors_by_category: dict[str, list[ValidationIssue]]) -> str:
    """Gera seção de erros críticos agrupados por categoria."""
    groups = []
    for category in sorted(errors_by_category.keys()):
        issues = errors_by_category[category]
        anchor = f"erro-{_slugify(category)}"
        issue_items = "\n".join(_html_issue_item(issue, "error") for issue in issues)
        groups.append(f"""
        <div class="category-group" id="{anchor}">
            <h3>{escape(category)} ({len(issues)} problema(s))</h3>
            {issue_items}
        </div>""")

    content = "\n".join(groups)
    return f"""
    <div class="section">
        <h2>Erros Críticos</h2>
        {content}
    </div>"""


def _html_warnings_section(warns_by_category: dict[str, list[ValidationIssue]]) -> str:
    """Gera seção de avisos agrupados por categoria."""
    groups = []
    for category in sorted(warns_by_category.keys()):
        issues = warns_by_category[category]
        anchor = f"aviso-{_slugify(category)}"
        issue_items = "\n".join(_html_issue_item(issue, "warning") for issue in issues)
        groups.append(f"""
        <div class="category-group" id="{anchor}">
            <h3>{escape(category)} ({len(issues)} problema(s))</h3>
            {issue_items}
        </div>""")

    content = "\n".join(groups)
    return f"""
    <div class="section">
        <h2>Avisos</h2>
        {content}
    </div>"""


def _html_issue_item(issue: ValidationIssue, severity: str) -> str:
    """Gera item HTML para uma issue individual."""
    location_html = ""
    if issue.location:
        location_html = f'<div class="location">📍 {escape(issue.location)}</div>'

    suggestion_html = ""
    if issue.suggestion:
        suggestion_html = f'<div class="suggestion">💡 {escape(issue.suggestion)}</div>'

    return f"""        <div class="issue {severity}">
            <div class="message">{escape(issue.message)}</div>
            {location_html}
            {suggestion_html}
        </div>"""


def _html_statistics_section(statistics: DocumentStatistics) -> str:
    """Gera seção de estatísticas do documento."""
    return f"""
    <div class="section" id="estatisticas">
        <h2>Estatísticas do Documento</h2>
        <table class="stats-table">
            <tr><td>Parágrafos</td><td>{statistics.total_paragraphs}</td></tr>
            <tr><td>Campos Zotero</td><td>{statistics.total_zotero_fields}</td></tr>
            <tr><td>Imagens</td><td>{statistics.total_images}</td></tr>
            <tr><td>Tabelas</td><td>{statistics.total_tables}</td></tr>
            <tr><td>Equações</td><td>{statistics.total_equations}</td></tr>
            <tr><td>Notas de rodapé</td><td>{statistics.total_footnotes}</td></tr>
            <tr><td>Tempo de processamento</td><td>{statistics.processing_time_seconds:.2f}s</td></tr>
        </table>
    </div>"""


def _html_word_counts_section(word_counts: dict[str, int]) -> str:
    """Gera seção de contagem de palavras por seção."""
    rows = "\n".join(
        f"            <tr><td>{escape(section)}</td><td>{count} palavras</td></tr>"
        for section, count in word_counts.items()
    )
    return f"""
    <div class="section" id="palavras">
        <h2>Contagem de Palavras por Seção</h2>
        <table class="stats-table">
{rows}
        </table>
    </div>"""


def _html_footer() -> str:
    """Gera rodapé HTML e fecha tags."""
    return """
    <footer>
        Relatório gerado pelo IntegraTese — Sistema de Integração de Teses FUCAPE
    </footer>
</body>
</html>"""


def _slugify(text: str) -> str:
    """Converte texto em slug para uso como ID de âncora HTML."""
    import re
    slug = text.lower().strip()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    return slug or "item"
