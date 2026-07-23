"""Hierarquia de exceções do IntegraTese.

Classificação por severidade:
- FATAL: Interrompe execução (nenhum arquivo fonte válido, metadados ausentes, template corrompido)
- ERROR: Registrado no relatório, continua processamento (arquivo corrompido, campo Zotero não preservável)
- WARNING: Registrado no relatório, não impede geração (imagem baixa resolução, estilo corrigido)
"""

from typing import Literal, Optional


class IntegradorError(Exception):
    """Base exception para erros do Integrador.

    Attributes:
        severity: Nível de severidade do erro (fatal, error, warning).
        location: Localização do erro no documento (ex: "Artigo 2, parágrafo 15").
        suggestion: Sugestão de correção para o usuário.
    """

    severity: Literal["fatal", "error", "warning"] = "error"

    def __init__(
        self,
        message: str,
        *,
        severity: Literal["fatal", "error", "warning"] = "error",
        location: Optional[str] = None,
        suggestion: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.severity = severity
        self.location = location
        self.suggestion = suggestion

    @property
    def is_fatal(self) -> bool:
        """Retorna True se o erro é fatal e deve interromper a execução."""
        return self.severity == "fatal"

    def __str__(self) -> str:
        parts = [super().__str__()]
        if self.location:
            parts.append(f"[{self.location}]")
        if self.suggestion:
            parts.append(f"Sugestão: {self.suggestion}")
        return " | ".join(parts)


class DocumentParseError(IntegradorError):
    """Erro ao fazer parsing de um documento .docx.

    Exemplos: arquivo corrompido, formato inválido, leitura impossível.
    """

    pass


class ZoteroTransferError(IntegradorError):
    """Erro na transferência ou preservação de campos Zotero.

    Exemplos: campo não transferível, referência interna quebrada.
    """

    pass


class ValidationError(IntegradorError):
    """Erro de validação de conformidade do documento.

    Exemplos: resumo excede limite de palavras, elemento sem fonte,
    metadados obrigatórios ausentes.
    """

    pass


class ExportError(IntegradorError):
    """Erro na exportação do documento final.

    Exemplos: LibreOffice não disponível, falha na conversão PDF.
    """

    pass


class AIProviderError(IntegradorError):
    """Erro na comunicação com provedor de IA.

    Exemplos: API key inválida, timeout, serviço indisponível.
    """

    pass
