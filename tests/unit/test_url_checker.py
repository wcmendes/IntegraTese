"""Testes unitários para URLChecker.

Valida a verificação HTTP HEAD de URLs nas referências, tratamento de
timeout, retry, indisponibilidade de rede e geração de ValidationIssues.

Requisitos: 41.1, 41.2, 41.3, 41.4
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx
import pytest

from integratese.validator.url_checker import (
    DEFAULT_RETRY_BACKOFF,
    DEFAULT_TIMEOUT,
    URL_PATTERN,
    URLCheckResult,
    URLCheckSummary,
    URLChecker,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def checker() -> URLChecker:
    """Instância padrão do URLChecker."""
    return URLChecker(timeout=10.0, max_retries=1)


# ---------------------------------------------------------------------------
# Testes: URL_PATTERN (extração de URLs)
# ---------------------------------------------------------------------------


class TestURLPattern:
    """Testes para o padrão regex de extração de URLs."""

    def test_extracts_http_url(self):
        """Deve extrair URL com http://."""
        urls = URL_PATTERN.findall("Disponível em http://example.com/page")
        assert "http://example.com/page" in urls

    def test_extracts_https_url(self):
        """Deve extrair URL com https://."""
        urls = URL_PATTERN.findall("Acesso em https://doi.org/10.1234/abc")
        assert "https://doi.org/10.1234/abc" in urls

    def test_extracts_complex_url(self):
        """Deve extrair URLs com paths e parâmetros."""
        text = "Ver https://www.example.com/path/to/resource?param=value"
        urls = URL_PATTERN.findall(text)
        assert len(urls) >= 1
        assert "https://www.example.com/path/to/resource?param=value" in urls

    def test_does_not_extract_non_url(self):
        """Não deve extrair texto que não é URL."""
        urls = URL_PATTERN.findall("Texto simples sem URLs")
        assert urls == []

    def test_multiple_urls_in_text(self):
        """Deve extrair múltiplas URLs do mesmo texto."""
        text = "Ver http://a.com e https://b.com para mais"
        urls = URL_PATTERN.findall(text)
        assert len(urls) == 2


# ---------------------------------------------------------------------------
# Testes: extract_urls
# ---------------------------------------------------------------------------


class TestExtractURLs:
    """Testes para extração de URLs de texto."""

    def test_extract_single_url(self, checker: URLChecker):
        """Deve extrair uma URL simples."""
        urls = checker.extract_urls("Disponível em https://example.com")
        assert urls == ["https://example.com"]

    def test_extract_removes_trailing_punctuation(self, checker: URLChecker):
        """Deve remover pontuação final da URL."""
        urls = checker.extract_urls("Acesso em https://example.com.")
        assert urls == ["https://example.com"]

    def test_extract_removes_trailing_comma(self, checker: URLChecker):
        """Deve remover vírgula final."""
        urls = checker.extract_urls("https://example.com, acessado em 2024")
        assert urls == ["https://example.com"]

    def test_extract_deduplicates(self, checker: URLChecker):
        """Deve remover URLs duplicadas mantendo ordem."""
        text = "Ver https://a.com e https://a.com novamente"
        urls = checker.extract_urls(text)
        assert urls == ["https://a.com"]

    def test_extract_empty_text(self, checker: URLChecker):
        """Deve retornar lista vazia para texto sem URLs."""
        urls = checker.extract_urls("Texto sem links")
        assert urls == []

    def test_extract_doi_url(self, checker: URLChecker):
        """Deve extrair URLs de DOI."""
        urls = checker.extract_urls("https://doi.org/10.1016/j.jbusres.2020.01.001")
        assert len(urls) == 1
        assert "doi.org" in urls[0]


# ---------------------------------------------------------------------------
# Testes: check_url (mocked HTTP)
# ---------------------------------------------------------------------------


class TestCheckURL:
    """Testes para verificação individual de URL (HTTP mockado)."""

    @patch("integratese.validator.url_checker.httpx.Client")
    def test_accessible_url_returns_true(
        self, mock_client_class: MagicMock, checker: URLChecker
    ):
        """Deve retornar accessible=True para HTTP 200."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.head.return_value = mock_response
        mock_client_class.return_value = mock_client

        result = checker.check_url("https://example.com")

        assert result.accessible is True
        assert result.status_code == 200
        assert result.error_message is None

    @patch("integratese.validator.url_checker.httpx.Client")
    def test_404_returns_inaccessible(
        self, mock_client_class: MagicMock, checker: URLChecker
    ):
        """Deve retornar accessible=False para HTTP 404."""
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.head.return_value = mock_response
        mock_client_class.return_value = mock_client

        result = checker.check_url("https://example.com/notfound")

        assert result.accessible is False
        assert result.status_code == 404

    @patch("integratese.validator.url_checker.httpx.Client")
    def test_500_returns_inaccessible(
        self, mock_client_class: MagicMock, checker: URLChecker
    ):
        """Deve retornar accessible=False para HTTP 500."""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.head.return_value = mock_response
        mock_client_class.return_value = mock_client

        result = checker.check_url("https://example.com/error")

        assert result.accessible is False
        assert result.status_code == 500

    @patch("integratese.validator.url_checker.httpx.Client")
    def test_timeout_retries_and_reports_error(
        self, mock_client_class: MagicMock, checker: URLChecker
    ):
        """Deve fazer retry e reportar erro de timeout."""
        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.head.side_effect = httpx.TimeoutException("Timeout")
        mock_client_class.return_value = mock_client

        result = checker.check_url("https://slow.example.com")

        assert result.accessible is False
        assert result.status_code is None
        assert "Timeout" in result.error_message
        # Com max_retries=1, deve tentar 2 vezes
        assert mock_client.head.call_count == 2

    @patch("integratese.validator.url_checker.httpx.Client")
    def test_connect_error_retries(
        self, mock_client_class: MagicMock, checker: URLChecker
    ):
        """Deve fazer retry em erro de conexão."""
        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.head.side_effect = httpx.ConnectError("Connection refused")
        mock_client_class.return_value = mock_client

        result = checker.check_url("https://down.example.com")

        assert result.accessible is False
        assert "conexão" in result.error_message.lower() or "connect" in result.error_message.lower()

    @patch("integratese.validator.url_checker.httpx.Client")
    def test_head_405_falls_back_to_get(
        self, mock_client_class: MagicMock, checker: URLChecker
    ):
        """Deve tentar GET quando HEAD retorna 405."""
        mock_head_response = MagicMock()
        mock_head_response.status_code = 405
        mock_get_response = MagicMock()
        mock_get_response.status_code = 200

        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.head.return_value = mock_head_response
        mock_client.get.return_value = mock_get_response
        mock_client_class.return_value = mock_client

        result = checker.check_url("https://head-blocked.example.com")

        assert result.accessible is True
        assert result.status_code == 200
        mock_client.get.assert_called_once()

    @patch("integratese.validator.url_checker.httpx.Client")
    def test_redirect_followed(
        self, mock_client_class: MagicMock, checker: URLChecker
    ):
        """Deve seguir redirects (follow_redirects=True no client)."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.head.return_value = mock_response
        mock_client_class.return_value = mock_client

        result = checker.check_url("https://redirect.example.com")

        assert result.accessible is True
        # Verifica que o client foi criado com follow_redirects=True
        call_kwargs = mock_client_class.call_args[1]
        assert call_kwargs.get("follow_redirects") is True


# ---------------------------------------------------------------------------
# Testes: check_references
# ---------------------------------------------------------------------------


class TestCheckReferences:
    """Testes para verificação de referências em lote."""

    @patch.object(URLChecker, "_check_network_available", return_value=False)
    def test_skips_when_network_unavailable(
        self, mock_network: MagicMock, checker: URLChecker
    ):
        """Deve pular verificação quando rede indisponível (Req 41.4)."""
        refs = {"Artigo 1": ["Ver https://example.com"]}
        summary = checker.check_references(refs)

        assert summary.skipped is True
        assert summary.skip_reason is not None
        assert "rede" in summary.skip_reason.lower() or "indisponível" in summary.skip_reason.lower()

    @patch.object(URLChecker, "_check_network_available", return_value=True)
    @patch.object(URLChecker, "check_url")
    def test_checks_all_urls_in_references(
        self,
        mock_check_url: MagicMock,
        mock_network: MagicMock,
        checker: URLChecker,
    ):
        """Deve verificar todas as URLs encontradas nas referências."""
        mock_check_url.return_value = URLCheckResult(
            url="https://example.com", accessible=True, status_code=200
        )

        refs = {
            "Artigo 1": [
                "Silva, J. (2020). Título. https://example.com",
                "Santos, M. (2021). Artigo. https://doi.org/10.123",
            ],
            "Artigo 2": [
                "Costa, A. (2019). Texto. https://other.com",
            ],
        }

        summary = checker.check_references(refs)

        assert summary.total_urls == 3
        assert mock_check_url.call_count == 3

    @patch.object(URLChecker, "_check_network_available", return_value=True)
    @patch.object(URLChecker, "check_url")
    def test_summary_counts_accessible_and_inaccessible(
        self,
        mock_check_url: MagicMock,
        mock_network: MagicMock,
        checker: URLChecker,
    ):
        """Deve contar URLs acessíveis e inacessíveis (Req 41.3)."""
        mock_check_url.side_effect = [
            URLCheckResult(url="https://ok.com", accessible=True, status_code=200),
            URLCheckResult(url="https://fail.com", accessible=False, status_code=404),
        ]

        refs = {
            "Artigo 1": [
                "Ref1 https://ok.com",
                "Ref2 https://fail.com",
            ]
        }

        summary = checker.check_references(refs)

        assert summary.total_urls == 2
        assert summary.accessible == 1
        assert summary.inaccessible == 1

    @patch.object(URLChecker, "_check_network_available", return_value=True)
    @patch.object(URLChecker, "check_url")
    def test_article_name_attached_to_result(
        self,
        mock_check_url: MagicMock,
        mock_network: MagicMock,
        checker: URLChecker,
    ):
        """Deve associar nome do artigo ao resultado."""
        mock_check_url.return_value = URLCheckResult(
            url="https://example.com", accessible=True, status_code=200
        )

        refs = {"Artigo 1": ["Ref https://example.com"]}
        summary = checker.check_references(refs)

        assert summary.results[0].article == "Artigo 1"

    @patch.object(URLChecker, "_check_network_available", return_value=True)
    def test_empty_references(
        self, mock_network: MagicMock, checker: URLChecker
    ):
        """Deve lidar com dicionário de referências vazio."""
        summary = checker.check_references({})

        assert summary.total_urls == 0
        assert summary.skipped is False

    @patch.object(URLChecker, "_check_network_available", return_value=True)
    def test_references_without_urls(
        self, mock_network: MagicMock, checker: URLChecker
    ):
        """Deve lidar com referências que não contêm URLs."""
        refs = {"Artigo 1": ["Silva, J. (2020). Título do artigo. Revista, 5(2), 1-10."]}
        summary = checker.check_references(refs)

        assert summary.total_urls == 0


# ---------------------------------------------------------------------------
# Testes: generate_issues
# ---------------------------------------------------------------------------


class TestGenerateIssues:
    """Testes para geração de ValidationIssues."""

    def test_generates_skip_warning(self, checker: URLChecker):
        """Deve gerar aviso quando verificação foi pulada."""
        summary = URLCheckSummary(
            skipped=True,
            skip_reason="Rede indisponível.",
        )

        issues = checker.generate_issues(summary)

        assert len(issues) == 1
        assert issues[0].severity == "warning"
        assert issues[0].category == "url_check"
        assert "indisponível" in issues[0].message.lower() or "ignorada" in issues[0].message.lower()

    def test_generates_summary_issue(self, checker: URLChecker):
        """Deve gerar resumo de URLs verificadas (Req 41.3)."""
        summary = URLCheckSummary(
            total_urls=5,
            accessible=3,
            inaccessible=2,
            results=[
                URLCheckResult(url="https://a.com", accessible=False, status_code=404, article="Art 1"),
                URLCheckResult(url="https://b.com", accessible=False, error_message="Timeout", article="Art 2"),
            ],
        )

        issues = checker.generate_issues(summary)

        # Deve ter 1 resumo + 2 issues individuais
        assert len(issues) == 3
        # Resumo
        assert "5 total" in issues[0].message
        assert "3 acessíveis" in issues[0].message
        assert "2 inacessíveis" in issues[0].message

    def test_generates_individual_issue_with_status_code(self, checker: URLChecker):
        """Deve gerar issue individual com código HTTP."""
        summary = URLCheckSummary(
            total_urls=1,
            accessible=0,
            inaccessible=1,
            results=[
                URLCheckResult(
                    url="https://broken.com",
                    accessible=False,
                    status_code=404,
                    article="Artigo 2",
                    reference_text="Silva (2020). Título.",
                ),
            ],
        )

        issues = checker.generate_issues(summary)

        # Encontrar issue individual
        url_issues = [i for i in issues if i.category == "url_inaccessible"]
        assert len(url_issues) == 1
        assert "404" in url_issues[0].message
        assert "https://broken.com" in url_issues[0].message
        assert url_issues[0].location == "Artigo: Artigo 2"

    def test_generates_issue_with_timeout_error(self, checker: URLChecker):
        """Deve gerar issue com mensagem de timeout."""
        summary = URLCheckSummary(
            total_urls=1,
            accessible=0,
            inaccessible=1,
            results=[
                URLCheckResult(
                    url="https://slow.com",
                    accessible=False,
                    error_message="Timeout após 10s (2 tentativas)",
                    article="Artigo 1",
                ),
            ],
        )

        issues = checker.generate_issues(summary)

        url_issues = [i for i in issues if i.category == "url_inaccessible"]
        assert len(url_issues) == 1
        assert "Timeout" in url_issues[0].message

    def test_no_issues_when_all_accessible(self, checker: URLChecker):
        """Deve gerar apenas resumo quando todas URLs são acessíveis."""
        summary = URLCheckSummary(
            total_urls=3,
            accessible=3,
            inaccessible=0,
            results=[],
        )

        issues = checker.generate_issues(summary)

        # Apenas resumo, sem issues individuais
        assert len(issues) == 1
        assert issues[0].category == "url_summary"


# ---------------------------------------------------------------------------
# Testes: Configuração
# ---------------------------------------------------------------------------


class TestConfiguration:
    """Testes para configuração do checker."""

    def test_default_timeout_is_10_seconds(self):
        """Timeout padrão deve ser 10 segundos (Req 41.2)."""
        assert DEFAULT_TIMEOUT == 10.0
        checker = URLChecker()
        assert checker.timeout == 10.0

    def test_custom_timeout(self):
        """Deve aceitar timeout customizado."""
        checker = URLChecker(timeout=5.0)
        assert checker.timeout == 5.0

    def test_custom_retries(self):
        """Deve aceitar max_retries customizado."""
        checker = URLChecker(max_retries=3)
        assert checker.max_retries == 3

    def test_default_retries_is_1(self):
        """Retry padrão deve ser 1 (total 2 tentativas)."""
        checker = URLChecker()
        assert checker.max_retries == 1

    def test_default_retry_backoff_is_2_seconds(self):
        """Backoff padrão deve ser 2 segundos entre retries."""
        assert DEFAULT_RETRY_BACKOFF == 2.0
        checker = URLChecker()
        assert checker.retry_backoff == 2.0

    def test_custom_retry_backoff(self):
        """Deve aceitar retry_backoff customizado."""
        checker = URLChecker(retry_backoff=5.0)
        assert checker.retry_backoff == 5.0

    @patch("integratese.validator.url_checker.time.sleep")
    @patch("integratese.validator.url_checker.httpx.Client")
    def test_backoff_sleep_called_between_retries(
        self, mock_client_class: MagicMock, mock_sleep: MagicMock
    ):
        """Deve aplicar backoff de 2s entre tentativas."""
        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.head.side_effect = httpx.TimeoutException("Timeout")
        mock_client_class.return_value = mock_client

        checker = URLChecker(timeout=10.0, max_retries=1, retry_backoff=2.0)
        checker.check_url("https://slow.example.com")

        # Com 1 retry, sleep deve ser chamado 1 vez (entre tentativa 0 e 1)
        mock_sleep.assert_called_once_with(2.0)
