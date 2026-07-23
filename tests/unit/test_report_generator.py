"""Testes unitários para o gerador de relatórios de validação.

Testa as funcionalidades de:
- Geração de relatório em texto plano para console
- Geração de relatório HTML navegável com âncoras
- Agrupamento de issues por categoria
- Resumo executivo com totais
- Links de navegação internos
- Salvamento de arquivo HTML com timestamp
- Relatórios vazios (sem issues)
- Relatórios com múltiplas categorias

Requisitos validados: 46.1, 46.2, 46.3, 46.4
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from integratese.models.validation import (
    DocumentStatistics,
    ValidationIssue,
    ValidationReport,
)
from integratese.validator.report import (
    generate_html_report,
    generate_text_report,
    save_html_report,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def empty_report() -> ValidationReport:
    """Relatório sem issues."""
    return ValidationReport(
        issues=[],
        statistics=DocumentStatistics(
            total_paragraphs=100,
            total_zotero_fields=15,
            total_images=5,
            total_tables=3,
            total_equations=2,
            total_footnotes=8,
            word_counts={},
            processing_time_seconds=1.5,
        ),
    )


@pytest.fixture
def report_with_errors() -> ValidationReport:
    """Relatório com erros críticos e avisos."""
    return ValidationReport(
        issues=[
            ValidationIssue(
                severity="error",
                category="word_count",
                message="Resumo geral excede 500 palavras",
                location="Resumo Geral",
                suggestion="Reduza o texto para no máximo 500 palavras",
            ),
            ValidationIssue(
                severity="error",
                category="word_count",
                message="Resumo do Artigo 1 excede 250 palavras",
                location="Artigo 1, Resumo",
            ),
            ValidationIssue(
                severity="error",
                category="missing_source",
                message="Tabela sem indicação de fonte",
                location="Artigo 2, Tabela 3",
                suggestion="Adicione a indicação de fonte abaixo da tabela",
            ),
            ValidationIssue(
                severity="warning",
                category="image_dpi",
                message="Imagem com resolução de 150 DPI (mínimo: 300)",
                location="Artigo 1, Figura 2",
                suggestion="Substitua por imagem com resolução mínima de 300 DPI",
            ),
            ValidationIssue(
                severity="warning",
                category="heading_case",
                message="Título de Seção Primária não está em maiúsculas",
                location="Artigo 2, seção 'Introdução'",
            ),
            ValidationIssue(
                severity="warning",
                category="image_dpi",
                message="Imagem com resolução de 200 DPI (mínimo: 300)",
                location="Artigo 3, Figura 1",
            ),
        ],
        statistics=DocumentStatistics(
            total_paragraphs=450,
            total_zotero_fields=82,
            total_images=12,
            total_tables=8,
            total_equations=5,
            total_footnotes=20,
            word_counts={
                "Resumo Geral": 520,
                "Abstract": 350,
                "Artigo 1 - Resumo": 260,
                "Artigo 2 - Resumo": 180,
                "Introdução Geral": 1500,
                "Conclusão Geral": 800,
            },
            processing_time_seconds=3.45,
        ),
    )


@pytest.fixture
def report_warnings_only() -> ValidationReport:
    """Relatório apenas com avisos (sem erros)."""
    return ValidationReport(
        issues=[
            ValidationIssue(
                severity="warning",
                category="url_check",
                message="URL inacessível: https://example.com/broken",
                location="Artigo 1, Referência 5",
            ),
        ],
        statistics=DocumentStatistics(
            total_paragraphs=200,
            total_zotero_fields=30,
            total_images=7,
            total_tables=4,
            total_equations=0,
            total_footnotes=10,
            word_counts={"Resumo Geral": 300},
            processing_time_seconds=2.1,
        ),
    )


# ---------------------------------------------------------------------------
# Tests: generate_text_report
# ---------------------------------------------------------------------------


class TestGenerateTextReport:
    def test_relatorio_vazio_contem_cabecalho(self, empty_report: ValidationReport):
        text = generate_text_report(empty_report)
        assert "RELATÓRIO DE VALIDAÇÃO" in text
        assert "IntegraTese" in text

    def test_relatorio_vazio_mostra_zero_problemas(self, empty_report: ValidationReport):
        text = generate_text_report(empty_report)
        assert "Total de problemas: 0" in text
        assert "Erros críticos:     0" in text
        assert "Avisos:             0" in text

    def test_relatorio_vazio_status_aprovado(self, empty_report: ValidationReport):
        text = generate_text_report(empty_report)
        assert "APROVADO" in text

    def test_relatorio_com_erros_status_reprovado(self, report_with_errors: ValidationReport):
        text = generate_text_report(report_with_errors)
        assert "REPROVADO" in text

    def test_relatorio_com_erros_mostra_resumo(self, report_with_errors: ValidationReport):
        text = generate_text_report(report_with_errors)
        assert "Total de problemas: 6" in text
        assert "Erros críticos:     3" in text
        assert "Avisos:             3" in text

    def test_relatorio_mostra_erros_por_categoria(self, report_with_errors: ValidationReport):
        text = generate_text_report(report_with_errors)
        assert "[word_count]" in text
        assert "[missing_source]" in text
        assert "ERROS CRÍTICOS" in text

    def test_relatorio_mostra_avisos_por_categoria(self, report_with_errors: ValidationReport):
        text = generate_text_report(report_with_errors)
        assert "[image_dpi]" in text
        assert "[heading_case]" in text
        assert "AVISOS" in text

    def test_relatorio_mostra_mensagens(self, report_with_errors: ValidationReport):
        text = generate_text_report(report_with_errors)
        assert "Resumo geral excede 500 palavras" in text
        assert "Tabela sem indicação de fonte" in text

    def test_relatorio_mostra_localizacao(self, report_with_errors: ValidationReport):
        text = generate_text_report(report_with_errors)
        assert "Resumo Geral" in text
        assert "Artigo 2, Tabela 3" in text

    def test_relatorio_mostra_sugestoes(self, report_with_errors: ValidationReport):
        text = generate_text_report(report_with_errors)
        assert "Reduza o texto para no máximo 500 palavras" in text
        assert "Sugestão:" in text

    def test_relatorio_mostra_estatisticas(self, report_with_errors: ValidationReport):
        text = generate_text_report(report_with_errors)
        assert "Parágrafos:" in text
        assert "450" in text
        assert "Campos Zotero:" in text
        assert "82" in text
        assert "3.45s" in text

    def test_relatorio_mostra_contagem_palavras(self, report_with_errors: ValidationReport):
        text = generate_text_report(report_with_errors)
        assert "CONTAGEM DE PALAVRAS" in text
        assert "Resumo Geral: 520 palavras" in text
        assert "Artigo 1 - Resumo: 260 palavras" in text

    def test_relatorio_sem_word_counts_omite_secao(self, empty_report: ValidationReport):
        text = generate_text_report(empty_report)
        assert "CONTAGEM DE PALAVRAS" not in text

    def test_relatorio_apenas_avisos_sem_secao_erros(self, report_warnings_only: ValidationReport):
        text = generate_text_report(report_warnings_only)
        assert "ERROS CRÍTICOS" not in text
        assert "AVISOS" in text
        assert "APROVADO" in text

    def test_relatorio_contem_timestamp(self, empty_report: ValidationReport):
        text = generate_text_report(empty_report)
        assert "Gerado em:" in text


# ---------------------------------------------------------------------------
# Tests: generate_html_report
# ---------------------------------------------------------------------------


class TestGenerateHtmlReport:
    def test_html_valido_com_doctype(self, empty_report: ValidationReport):
        html = generate_html_report(empty_report)
        assert html.startswith("<!DOCTYPE html>")
        assert "</html>" in html

    def test_html_contem_charset_utf8(self, empty_report: ValidationReport):
        html = generate_html_report(empty_report)
        assert 'charset="UTF-8"' in html

    def test_html_contem_titulo(self, empty_report: ValidationReport):
        html = generate_html_report(empty_report)
        assert "<title>Relatório de Validação — IntegraTese</title>" in html

    def test_html_contem_navegacao(self, report_with_errors: ValidationReport):
        html = generate_html_report(report_with_errors)
        assert "<nav>" in html
        assert "Navegação Rápida" in html

    def test_html_navegacao_links_erros(self, report_with_errors: ValidationReport):
        html = generate_html_report(report_with_errors)
        assert 'href="#erro-word-count"' in html
        assert 'href="#erro-missing-source"' in html

    def test_html_navegacao_links_avisos(self, report_with_errors: ValidationReport):
        html = generate_html_report(report_with_errors)
        assert 'href="#aviso-image-dpi"' in html
        assert 'href="#aviso-heading-case"' in html

    def test_html_navegacao_link_resumo(self, empty_report: ValidationReport):
        html = generate_html_report(empty_report)
        assert 'href="#resumo"' in html

    def test_html_navegacao_link_estatisticas(self, empty_report: ValidationReport):
        html = generate_html_report(empty_report)
        assert 'href="#estatisticas"' in html

    def test_html_navegacao_link_palavras_quando_existem(
        self, report_with_errors: ValidationReport
    ):
        html = generate_html_report(report_with_errors)
        assert 'href="#palavras"' in html

    def test_html_sem_link_palavras_quando_vazio(self, empty_report: ValidationReport):
        html = generate_html_report(empty_report)
        assert 'href="#palavras"' not in html

    def test_html_resumo_executivo(self, report_with_errors: ValidationReport):
        html = generate_html_report(report_with_errors)
        assert 'id="resumo"' in html
        assert "Resumo Executivo" in html
        assert "6" in html  # total
        assert "3" in html  # errors

    def test_html_resumo_status_reprovado(self, report_with_errors: ValidationReport):
        html = generate_html_report(report_with_errors)
        assert "REPROVADO" in html
        assert "failed" in html  # CSS class

    def test_html_resumo_status_aprovado(self, empty_report: ValidationReport):
        html = generate_html_report(empty_report)
        assert "APROVADO" in html

    def test_html_secao_erros_criticos(self, report_with_errors: ValidationReport):
        html = generate_html_report(report_with_errors)
        assert "Erros Críticos" in html
        assert 'id="erro-word-count"' in html
        assert 'id="erro-missing-source"' in html

    def test_html_secao_avisos(self, report_with_errors: ValidationReport):
        html = generate_html_report(report_with_errors)
        assert "Avisos" in html
        assert 'id="aviso-image-dpi"' in html
        assert 'id="aviso-heading-case"' in html

    def test_html_issues_com_mensagem(self, report_with_errors: ValidationReport):
        html = generate_html_report(report_with_errors)
        assert "Resumo geral excede 500 palavras" in html
        assert "Tabela sem indicação de fonte" in html

    def test_html_issues_com_localizacao(self, report_with_errors: ValidationReport):
        html = generate_html_report(report_with_errors)
        assert "Artigo 2, Tabela 3" in html
        assert "Artigo 1, Figura 2" in html

    def test_html_issues_com_sugestao(self, report_with_errors: ValidationReport):
        html = generate_html_report(report_with_errors)
        assert "Reduza o texto para no máximo 500 palavras" in html

    def test_html_estatisticas(self, report_with_errors: ValidationReport):
        html = generate_html_report(report_with_errors)
        assert 'id="estatisticas"' in html
        assert "Parágrafos" in html
        assert "450" in html
        assert "Campos Zotero" in html
        assert "82" in html

    def test_html_contagem_palavras(self, report_with_errors: ValidationReport):
        html = generate_html_report(report_with_errors)
        assert 'id="palavras"' in html
        assert "Resumo Geral" in html
        assert "520 palavras" in html

    def test_html_sem_erros_omite_secao_erros(self, report_warnings_only: ValidationReport):
        html = generate_html_report(report_warnings_only)
        # A seção com heading "Erros Críticos" não deve existir
        assert "<h2>Erros Cr\u00edticos</h2>" not in html
        assert "<h2>Avisos</h2>" in html

    def test_html_sem_issues_omite_secoes_erros_e_avisos(self, empty_report: ValidationReport):
        html = generate_html_report(empty_report)
        # Nenhuma seção de erros ou avisos como h2 de conteúdo
        assert "<h2>Erros Cr\u00edticos</h2>" not in html
        assert "<h2>Avisos</h2>" not in html
        assert 'id="aviso-' not in html

    def test_html_escape_caracteres_especiais(self):
        """Verifica que caracteres especiais HTML são escapados."""
        report = ValidationReport(
            issues=[
                ValidationIssue(
                    severity="error",
                    category="test",
                    message='Texto com <script>alert("xss")</script>',
                    location='Local com "aspas" & símbolos',
                ),
            ],
            statistics=DocumentStatistics(),
        )
        html = generate_html_report(report)
        assert "<script>" not in html
        assert "&lt;script&gt;" in html
        assert "&amp;" in html

    def test_html_contem_css_embutido(self, empty_report: ValidationReport):
        html = generate_html_report(empty_report)
        assert "<style>" in html
        assert "font-family" in html

    def test_html_contem_footer(self, empty_report: ValidationReport):
        html = generate_html_report(empty_report)
        assert "<footer>" in html
        assert "IntegraTese" in html

    def test_html_agrupamento_por_categoria_com_contagem(
        self, report_with_errors: ValidationReport
    ):
        html = generate_html_report(report_with_errors)
        # word_count tem 2 erros
        assert "word_count (2 problema(s))" in html
        # image_dpi tem 2 avisos
        assert "image_dpi (2 problema(s))" in html


# ---------------------------------------------------------------------------
# Tests: save_html_report
# ---------------------------------------------------------------------------


class TestSaveHtmlReport:
    def test_salva_arquivo_html(self, report_with_errors: ValidationReport):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = save_html_report(report_with_errors, Path(tmpdir))
            assert path.exists()
            assert path.suffix == ".html"
            assert "relatorio_validacao_" in path.name

    def test_arquivo_contem_html_valido(self, report_with_errors: ValidationReport):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = save_html_report(report_with_errors, Path(tmpdir))
            content = path.read_text(encoding="utf-8")
            assert "<!DOCTYPE html>" in content
            assert "</html>" in content

    def test_cria_diretorio_se_nao_existe(self, empty_report: ValidationReport):
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "subdir" / "reports"
            path = save_html_report(empty_report, output_dir)
            assert path.exists()
            assert output_dir.exists()

    def test_nome_arquivo_contem_timestamp(self, empty_report: ValidationReport):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = save_html_report(empty_report, Path(tmpdir))
            # Formato: relatorio_validacao_YYYYMMDD_HHMMSS.html
            name = path.stem
            assert name.startswith("relatorio_validacao_")
            # O timestamp tem 15 chars (YYYYMMDD_HHMMSS)
            timestamp_part = name.replace("relatorio_validacao_", "")
            assert len(timestamp_part) == 15  # 8 + 1 + 6

    def test_arquivo_utf8(self, empty_report: ValidationReport):
        """Verifica que o arquivo é salvo em UTF-8."""
        empty_report.issues.append(
            ValidationIssue(
                severity="warning",
                category="test",
                message="Caracteres especiais: ção, ã, é, ü",
            )
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            path = save_html_report(empty_report, Path(tmpdir))
            content = path.read_text(encoding="utf-8")
            assert "ção" in content
