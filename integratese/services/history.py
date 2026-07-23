"""Rastreador de histórico de execuções do IntegraTese.

Registra cada execução do integrador (sucesso ou falha) em arquivo JSON,
mantendo as últimas 50 entradas para consulta posterior.
"""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

logger = logging.getLogger(__name__)


@dataclass
class ExecutionRecord:
    """Registro de uma execução do integrador.

    Attributes:
        timestamp: Data e hora em formato ISO 8601.
        mode: Modo de operação utilizado.
        sources: Lista de caminhos dos documentos fonte processados.
        metadata_path: Caminho do arquivo de metadados utilizado.
        output_path: Caminho do documento final gerado.
        config: Configurações principais da execução.
        result: Resultado da execução (sucesso ou falha).
        error_message: Mensagem de erro, se aplicável.
        duration_seconds: Duração total do processamento em segundos.
    """

    timestamp: str
    mode: Literal["tese", "artigo", "dry_run", "preview", "template_revista"]
    sources: list[str]
    metadata_path: Optional[str] = None
    output_path: Optional[str] = None
    config: dict = field(default_factory=dict)
    result: Literal["success", "failure"] = "success"
    error_message: Optional[str] = None
    duration_seconds: float = 0.0


class HistoryTracker:
    """Rastreia e persiste histórico de execuções do integrador.

    Armazena registros em arquivo JSON no diretório de trabalho,
    mantendo no máximo `max_entries` registros. Entradas mais
    antigas são removidas automaticamente ao atingir o limite.

    Attributes:
        history_file: Caminho do arquivo JSON de histórico.
        max_entries: Número máximo de entradas a manter (default: 50).
    """

    DEFAULT_FILENAME = ".integrador_historico.json"

    def __init__(
        self,
        directory: Path | None = None,
        max_entries: int = 50,
    ) -> None:
        """Inicializa o HistoryTracker.

        Args:
            directory: Diretório onde o arquivo de histórico será armazenado.
                       Se None, usa o diretório de trabalho atual.
            max_entries: Número máximo de entradas a manter.
        """
        if max_entries < 1:
            raise ValueError("max_entries deve ser pelo menos 1")
        self.max_entries = max_entries
        if directory is None:
            directory = Path.cwd()
        self.history_file = directory / self.DEFAULT_FILENAME

    def record_execution(self, execution: ExecutionRecord) -> None:
        """Registra uma nova execução no histórico.

        Adiciona o registro ao final da lista e remove entradas
        mais antigas se o limite de max_entries for ultrapassado.

        Args:
            execution: Registro da execução a ser armazenado.
        """
        history = self._load_history()
        history.append(asdict(execution))

        # Manter apenas as entradas mais recentes
        if len(history) > self.max_entries:
            history = history[-self.max_entries:]

        self._save_history(history)
        logger.info(
            f"Execução registrada: {execution.mode} - {execution.result} "
            f"({execution.duration_seconds:.2f}s)"
        )

    def get_history(self, limit: int = 50) -> list[ExecutionRecord]:
        """Recupera o histórico de execuções.

        Args:
            limit: Número máximo de entradas a retornar (mais recentes primeiro).

        Returns:
            Lista de registros de execução, do mais recente ao mais antigo.
        """
        history = self._load_history()
        # Retornar em ordem reversa (mais recente primeiro)
        entries = history[-limit:] if limit < len(history) else history
        entries = list(reversed(entries))

        records: list[ExecutionRecord] = []
        for entry in entries:
            try:
                records.append(ExecutionRecord(**entry))
            except (TypeError, KeyError) as e:
                logger.warning(f"Entrada inválida no histórico ignorada: {e}")
                continue

        return records

    def cleanup(self, max_entries: int | None = None) -> int:
        """Remove entradas antigas excedentes do histórico.

        Args:
            max_entries: Número máximo de entradas a manter.
                        Se None, usa self.max_entries.

        Returns:
            Número de entradas removidas.
        """
        if max_entries is None:
            max_entries = self.max_entries

        history = self._load_history()
        original_count = len(history)

        if len(history) > max_entries:
            history = history[-max_entries:]
            self._save_history(history)

        removed = original_count - len(history)
        if removed > 0:
            logger.info(f"Histórico limpo: {removed} entradas removidas")
        return removed

    def _load_history(self) -> list[dict]:
        """Carrega o histórico do arquivo JSON.

        Returns:
            Lista de dicionários com registros de execução.
        """
        if not self.history_file.exists():
            return []

        try:
            content = self.history_file.read_text(encoding="utf-8")
            data = json.loads(content)
            if isinstance(data, list):
                return data
            logger.warning(f"Formato inválido no histórico: esperado lista, obtido {type(data).__name__}")
            return []
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"Erro ao carregar histórico: {e}")
            return []

    def _save_history(self, history: list[dict]) -> None:
        """Salva o histórico no arquivo JSON.

        Args:
            history: Lista de dicionários com registros de execução.
        """
        try:
            self.history_file.parent.mkdir(parents=True, exist_ok=True)
            self.history_file.write_text(
                json.dumps(history, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError as e:
            logger.error(f"Erro ao salvar histórico: {e}")
