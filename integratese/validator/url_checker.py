"""Verificador de URLs nas referências do documento.

Realiza verificação HTTP HEAD para cada URL encontrada nas listas de
referências dos artigos, com timeout de 10 segundos, 1 retry com backoff
de 2 segundos. Trata indisponibilidade de rede de forma graceful.

Requisitos: 41.1, 41.2, 41.3, 41.4
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Optional

import httpx

from integratese.models.validation import ValidationIssue

# Regex para detecção de URLs no texto
URL_PATTERN = re.compile(
    r"https?://[^\s<>\"'\)\]\},;]+",
    re.IGNORECASE,
)

# Configurações padrão
DEFAULT_TIMEOUT = 10.0  # segundos
DEFAULT_MAX_RETRIES = 1
DEFAULT_RETRY_BACKOFF = 2.0  # segundos entre retries
DEFAULT_USER_AGENT = "IntegraTese-URLChecker/1.0"


@dataclass
class URLCheckResult:
    """Resultado da verificação de uma URL individual."""

    url: str
    status_code: Optional[int] = None
    accessible: bool = False
    error_message: Optional[str] = None
    article: Optional[str] = None
    reference_text: Optional[str] = None


@dataclass
class URLCheckSummary:
    """Resumo da verificação de todas as URLs."""

    total_urls: int = 0
    accessible: int = 0
    inaccessible: int = 0
    skipped: bool = False
    skip_reason: Optional[str] = None
    results: list[URLCheckResult] = field(default_factory=list)


class URLChecker:
    """Verificador de acessibilidade de URLs nas referências.

    Realiza HTTP HEAD requests com timeout configurável e retry.
    Trata indisponibilidade de rede de forma graceful.
    """

    def __init__(
        self,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        retry_backoff: float = DEFAULT_RETRY_BACKOFF,
        user_agent: str = DEFAULT_USER_AGENT,
    ) -> None:
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_backoff = retry_backoff
        self.user_agent = user_agent

    def extract_urls(self, text: str) -> list[str]:
        """Extrai todas as URLs de um texto.

        Args:
            text: Texto onde buscar URLs.

        Returns:
            Lista de URLs encontradas (sem duplicatas, ordem preservada).
        """
        urls = URL_PATTERN.findall(text)
        # Remover pontuação final que pode ter sido capturada
        cleaned: list[str] = []
        seen: set[str] = set()
        for url in urls:
            url = url.rstrip(".,;:!?)")
            if url not in seen:
                seen.add(url)
                cleaned.append(url)
        return cleaned

    def check_url(self, url: str) -> URLCheckResult:
        """Verifica acessibilidade de uma URL via HTTP HEAD.

        Realiza até max_retries tentativas com timeout configurado e
        backoff entre retries. Se HEAD falhar, tenta GET como fallback
        (alguns servidores bloqueiam HEAD).

        Args:
            url: URL a ser verificada.

        Returns:
            URLCheckResult com status de acessibilidade.
        """
        result = URLCheckResult(url=url)

        for attempt in range(self.max_retries + 1):
            try:
                with httpx.Client(
                    timeout=self.timeout,
                    follow_redirects=True,
                    headers={"User-Agent": self.user_agent},
                ) as client:
                    # Tentar HEAD primeiro
                    response = client.head(url)

                    # Se HEAD retorna 405 (Method Not Allowed), tentar GET
                    if response.status_code == 405:
                        response = client.get(url)

                    result.status_code = response.status_code
                    result.accessible = response.status_code < 400
                    return result

            except httpx.TimeoutException:
                if attempt < self.max_retries:
                    time.sleep(self.retry_backoff)
                    continue
                result.error_message = (
                    f"Timeout após {self.timeout}s ({self.max_retries + 1} tentativas)"
                )
                result.accessible = False
                return result

            except httpx.ConnectError as e:
                if attempt < self.max_retries:
                    time.sleep(self.retry_backoff)
                    continue
                result.error_message = f"Erro de conexão: {e}"
                result.accessible = False
                return result

            except httpx.HTTPError as e:
                if attempt < self.max_retries:
                    time.sleep(self.retry_backoff)
                    continue
                result.error_message = f"Erro HTTP: {e}"
                result.accessible = False
                return result

        return result

    def check_references(
        self,
        references_by_article: dict[str, list[str]],
    ) -> URLCheckSummary:
        """Verifica URLs em todas as referências de todos os artigos.

        Args:
            references_by_article: Dicionário {nome_artigo: [textos_referências]}.

        Returns:
            URLCheckSummary com resultados agregados.
        """
        summary = URLCheckSummary()

        # Verificar conectividade básica antes de iniciar
        if not self._check_network_available():
            summary.skipped = True
            summary.skip_reason = (
                "Conectividade de rede indisponível. "
                "Verificação de URLs ignorada."
            )
            return summary

        all_results: list[URLCheckResult] = []

        for article_name, references in references_by_article.items():
            for ref_text in references:
                urls = self.extract_urls(ref_text)
                for url in urls:
                    result = self.check_url(url)
                    result.article = article_name
                    result.reference_text = (
                        ref_text[:100] + "..." if len(ref_text) > 100 else ref_text
                    )
                    all_results.append(result)

        summary.results = all_results
        summary.total_urls = len(all_results)
        summary.accessible = sum(1 for r in all_results if r.accessible)
        summary.inaccessible = summary.total_urls - summary.accessible

        return summary

    def _check_network_available(self) -> bool:
        """Verifica se há conectividade de rede básica.

        Tenta conectar a um endpoint confiável para determinar
        disponibilidade de rede.

        Returns:
            True se a rede está disponível, False caso contrário.
        """
        try:
            with httpx.Client(timeout=5.0) as client:
                client.head("https://www.google.com")
            return True
        except (httpx.HTTPError, httpx.TimeoutException, OSError):
            return False

    def generate_issues(self, summary: URLCheckSummary) -> list[ValidationIssue]:
        """Gera ValidationIssues a partir do resumo de verificação de URLs.

        Args:
            summary: Resultado da verificação de URLs.

        Returns:
            Lista de ValidationIssue para URLs inacessíveis ou verificação pulada.
        """
        issues: list[ValidationIssue] = []

        if summary.skipped:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="url_check",
                    message=summary.skip_reason or "Verificação de URLs ignorada.",
                    suggestion="Verifique a conectividade de rede e execute novamente.",
                )
            )
            return issues

        # Resumo geral
        if summary.total_urls > 0:
            issues.append(
                ValidationIssue(
                    severity="warning" if summary.inaccessible > 0 else "warning",
                    category="url_summary",
                    message=(
                        f"URLs verificadas: {summary.total_urls} total, "
                        f"{summary.accessible} acessíveis, "
                        f"{summary.inaccessible} inacessíveis."
                    ),
                )
            )

        # Issues individuais para URLs inacessíveis
        for result in summary.results:
            if not result.accessible:
                location = f"Artigo: {result.article}" if result.article else None
                if result.status_code:
                    msg = (
                        f"URL inacessível (HTTP {result.status_code}): {result.url}"
                    )
                else:
                    msg = f"URL inacessível ({result.error_message}): {result.url}"

                suggestion = None
                if result.reference_text:
                    suggestion = (
                        f"Referência: {result.reference_text}"
                    )

                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="url_inaccessible",
                        message=msg,
                        location=location,
                        suggestion=suggestion,
                    )
                )

        return issues
