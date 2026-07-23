"""Gerenciador de backup para o IntegraTese.

Cria cópias de segurança do documento final antes de sobrescrevê-lo,
nomeando com sufixo de timestamp e mantendo no máximo 5 backups recentes.
"""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

import logging

logger = logging.getLogger(__name__)


class BackupManager:
    """Gerencia criação e limpeza de backups do documento final.

    Antes de gerar um novo documento final, cria uma cópia de segurança
    do arquivo existente com sufixo de timestamp. Mantém no máximo
    `max_keep` backups, removendo os mais antigos automaticamente.

    Attributes:
        max_keep: Número máximo de backups a manter (default: 5).
    """

    def __init__(self, max_keep: int = 5) -> None:
        """Inicializa o BackupManager.

        Args:
            max_keep: Número máximo de backups a manter.
        """
        if max_keep < 1:
            raise ValueError("max_keep deve ser pelo menos 1")
        self.max_keep = max_keep

    def create_backup(self, target: Path) -> Path:
        """Cria uma cópia de backup do arquivo alvo com sufixo de timestamp.

        O backup é nomeado como: nome_backup_YYYYMMDD_HHMMSS.ext
        Exemplo: tese_backup_20250115_143022.docx

        Args:
            target: Caminho do arquivo a ser copiado.

        Returns:
            Caminho do arquivo de backup criado.

        Raises:
            FileNotFoundError: Se o arquivo alvo não existe.
        """
        if not target.exists():
            raise FileNotFoundError(f"Arquivo alvo não encontrado: {target}")

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        stem = target.stem
        suffix = target.suffix
        backup_name = f"{stem}_backup_{timestamp}{suffix}"
        backup_path = target.parent / backup_name

        shutil.copy2(str(target), str(backup_path))
        logger.info(f"Backup criado: {backup_path}")

        return backup_path

    def cleanup_old_backups(self, directory: Path, max_keep: int | None = None) -> list[Path]:
        """Remove backups antigos mantendo apenas os mais recentes.

        Identifica backups pelo padrão *_backup_YYYYMMDD_HHMMSS.*
        e remove os mais antigos quando o total excede max_keep.

        Args:
            directory: Diretório onde os backups estão armazenados.
            max_keep: Número máximo de backups a manter. Se None, usa self.max_keep.

        Returns:
            Lista de caminhos dos backups removidos.
        """
        if max_keep is None:
            max_keep = self.max_keep

        # Encontrar todos os backups no diretório pelo padrão de nome
        backups = self._find_backups(directory)

        removed: list[Path] = []
        if len(backups) > max_keep:
            # Ordenar por timestamp no nome (mais antigo primeiro)
            backups_sorted = sorted(backups, key=lambda p: self._extract_timestamp(p))
            to_remove = backups_sorted[: len(backups_sorted) - max_keep]
            for backup_path in to_remove:
                backup_path.unlink()
                logger.info(f"Backup antigo removido: {backup_path}")
                removed.append(backup_path)

        return removed

    def _find_backups(self, directory: Path) -> list[Path]:
        """Encontra todos os arquivos de backup no diretório.

        Backups seguem o padrão: *_backup_YYYYMMDD_HHMMSS.*

        Args:
            directory: Diretório a ser pesquisado.

        Returns:
            Lista de caminhos de backup encontrados.
        """
        import re

        pattern = re.compile(r".*_backup_\d{8}_\d{6}\.\w+$")
        backups: list[Path] = []

        if not directory.exists():
            return backups

        for item in directory.iterdir():
            if item.is_file() and pattern.match(item.name):
                backups.append(item)

        return backups

    def _extract_timestamp(self, backup_path: Path) -> str:
        """Extrai a string de timestamp do nome do backup para ordenação.

        Args:
            backup_path: Caminho do arquivo de backup.

        Returns:
            String do timestamp (YYYYMMDD_HHMMSS) para ordenação.
        """
        import re

        match = re.search(r"_backup_(\d{8}_\d{6})", backup_path.name)
        if match:
            return match.group(1)
        return ""
