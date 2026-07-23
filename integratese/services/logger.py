"""Logger de processamento detalhado do IntegraTese.

Registra operações de extração, alterações de estilo e sumário final
do processamento, com opção de salvar em arquivo com timestamp.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class ExtractionStats:
    """Estatísticas de extração de um documento fonte.

    Attributes:
        paragraphs: Número de parágrafos extraídos.
        zotero_fields: Número de campos Zotero encontrados.
        images: Número de imagens/figuras detectadas.
        tables: Número de tabelas detectadas.
        equations: Número de equações detectadas.
        footnotes: Número de notas de rodapé encontradas.
    """

    paragraphs: int = 0
    zotero_fields: int = 0
    images: int = 0
    tables: int = 0
    equations: int = 0
    footnotes: int = 0


@dataclass
class StyleChangeRecord:
    """Registro de uma alteração de estilo realizada.

    Attributes:
        document: Nome do documento fonte original.
        paragraph_index: Índice do parágrafo afetado.
        property_name: Nome da propriedade alterada.
        original_value: Valor original da propriedade.
        new_value: Novo valor aplicado.
    """

    document: str
    paragraph_index: int
    property_name: str
    original_value: str
    new_value: str


class ProcessingLogger:
    """Logger detalhado de processamento do IntegraTese.

    Registra todas as operações realizadas durante o processamento:
    extrações por documento, alterações de estilo e sumário final.
    O log pode ser salvo em arquivo com timestamp para auditoria.

    Attributes:
        entries: Lista de linhas de log acumuladas.
        extractions: Mapa de documento -> estatísticas de extração.
        style_changes: Lista de alterações de estilo realizadas.
        start_time: Hora de início do processamento.
    """

    def __init__(self) -> None:
        """Inicializa o ProcessingLogger."""
        self.entries: list[str] = []
        self.extractions: dict[str, ExtractionStats] = {}
        self.style_changes: list[StyleChangeRecord] = []
        self.start_time: Optional[datetime] = None
        self._operations: dict[str, int] = {}

    def start(self) -> None:
        """Marca o início do processamento."""
        self.start_time = datetime.now()
        self._log(f"Processamento iniciado: {self.start_time.isoformat()}")

    def log_extraction(self, doc: str, stats: ExtractionStats) -> None:
        """Registra estatísticas de extração de um documento fonte.

        Args:
            doc: Nome ou caminho do documento fonte.
            stats: Estatísticas de extração do documento.
        """
        self.extractions[doc] = stats
        self._log(
            f"Extração [{doc}]: "
            f"{stats.paragraphs} parágrafos, "
            f"{stats.zotero_fields} campos Zotero, "
            f"{stats.images} imagens, "
            f"{stats.tables} tabelas, "
            f"{stats.equations} equações, "
            f"{stats.footnotes} notas de rodapé"
        )
        self._increment_operation("extractions")

    def log_style_change(self, change: StyleChangeRecord) -> None:
        """Registra uma alteração de estilo realizada.

        Args:
            change: Registro da alteração de estilo.
        """
        self.style_changes.append(change)
        self._log(
            f"Estilo [{change.document}] par[{change.paragraph_index}] "
            f"{change.property_name}: '{change.original_value}' → '{change.new_value}'"
        )
        self._increment_operation("style_changes")

    def log_summary(self, duration: float, operations: dict | None = None) -> None:
        """Registra o sumário final do processamento.

        Args:
            duration: Duração total do processamento em segundos.
            operations: Dicionário com contagens de operações realizadas.
                       Se None, usa as operações acumuladas internamente.
        """
        if operations is not None:
            self._operations.update(operations)

        self._log("")
        self._log("=" * 60)
        self._log("SUMÁRIO DO PROCESSAMENTO")
        self._log("=" * 60)
        self._log(f"Duração total: {duration:.2f} segundos")
        self._log(f"Documentos processados: {len(self.extractions)}")
        self._log(f"Alterações de estilo: {len(self.style_changes)}")

        if self._operations:
            self._log("")
            self._log("Operações realizadas:")
            for op_name, count in sorted(self._operations.items()):
                self._log(f"  {op_name}: {count}")

        # Totais de extração
        if self.extractions:
            self._log("")
            self._log("Totais de extração:")
            total_paragraphs = sum(s.paragraphs for s in self.extractions.values())
            total_zotero = sum(s.zotero_fields for s in self.extractions.values())
            total_images = sum(s.images for s in self.extractions.values())
            total_tables = sum(s.tables for s in self.extractions.values())
            total_equations = sum(s.equations for s in self.extractions.values())
            total_footnotes = sum(s.footnotes for s in self.extractions.values())
            self._log(f"  Parágrafos: {total_paragraphs}")
            self._log(f"  Campos Zotero: {total_zotero}")
            self._log(f"  Imagens: {total_images}")
            self._log(f"  Tabelas: {total_tables}")
            self._log(f"  Equações: {total_equations}")
            self._log(f"  Notas de rodapé: {total_footnotes}")

        self._log("=" * 60)

    def save(self, output_dir: Path) -> Path:
        """Salva o log em arquivo texto com timestamp no nome.

        O arquivo é nomeado como: processamento_YYYYMMDD_HHMMSS.log

        Args:
            output_dir: Diretório onde o arquivo de log será salvo.

        Returns:
            Caminho do arquivo de log criado.
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_filename = f"processamento_{timestamp}.log"
        log_path = output_dir / log_filename

        output_dir.mkdir(parents=True, exist_ok=True)
        log_path.write_text("\n".join(self.entries), encoding="utf-8")

        logger.info(f"Log de processamento salvo: {log_path}")
        return log_path

    def get_entries(self) -> list[str]:
        """Retorna todas as entradas de log acumuladas.

        Returns:
            Lista de strings com cada linha de log.
        """
        return list(self.entries)

    def _log(self, message: str) -> None:
        """Adiciona uma entrada ao log interno.

        Args:
            message: Mensagem a ser registrada.
        """
        self.entries.append(message)
        logger.debug(message)

    def _increment_operation(self, name: str) -> None:
        """Incrementa o contador de uma operação.

        Args:
            name: Nome da operação.
        """
        self._operations[name] = self._operations.get(name, 0) + 1
