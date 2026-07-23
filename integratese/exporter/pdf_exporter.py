"""Exportador PDF via LibreOffice headless.

Converte documentos .docx para PDF utilizando o LibreOffice em modo headless
via subprocess. Preserva formatação, imagens e layout de página.

Requirements: 29.1, 29.2, 29.3
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from integratese.exceptions import ExportError


@dataclass
class ExportResult:
    """Resultado da exportação PDF.

    Attributes:
        success: Indica se a exportação foi bem-sucedida.
        output_path: Caminho do arquivo PDF gerado.
        error_message: Mensagem de erro caso a exportação falhe.
    """

    success: bool
    output_path: Optional[Path] = None
    error_message: Optional[str] = None


# Nomes possíveis do executável do LibreOffice por plataforma
_LIBREOFFICE_NAMES: list[str] = [
    "soffice",
    "libreoffice",
    "soffice.exe",
    "libreoffice.exe",
]

# Timeout padrão para conversão (em segundos)
_DEFAULT_TIMEOUT_SECONDS: int = 120


class PDFExporter:
    """Exportador de documentos .docx para PDF via LibreOffice headless.

    Utiliza o LibreOffice em modo headless para conversão de documentos
    Word para PDF, preservando formatação, margens, fontes e imagens.

    Requirements: 29.1, 29.2, 29.3
    """

    def __init__(self, timeout: int = _DEFAULT_TIMEOUT_SECONDS) -> None:
        """Inicializa o exportador.

        Args:
            timeout: Timeout em segundos para o processo de conversão.
        """
        self.timeout = timeout

    def check_libreoffice_available(self) -> bool:
        """Verifica se o LibreOffice está disponível no sistema.

        Tenta localizar o executável do LibreOffice (soffice ou libreoffice)
        no PATH do sistema.

        Returns:
            True se o LibreOffice está disponível, False caso contrário.
        """
        return self._find_libreoffice_path() is not None

    def export(self, docx_path: Path, output_path: Path) -> ExportResult:
        """Exporta um documento .docx para PDF.

        Utiliza LibreOffice headless para converter o documento Word em PDF,
        preservando toda a formatação, imagens e layout de página.

        Args:
            docx_path: Caminho do arquivo .docx de entrada.
            output_path: Caminho desejado para o arquivo PDF de saída.

        Returns:
            ExportResult com o resultado da operação.

        Raises:
            ExportError: Se o LibreOffice não está disponível ou se a
                conversão falha por erro fatal.
        """
        # Validar arquivo de entrada
        docx_path = Path(docx_path)
        output_path = Path(output_path)

        if not docx_path.exists():
            return ExportResult(
                success=False,
                error_message=f"Arquivo de entrada não encontrado: {docx_path}",
            )

        if not docx_path.suffix.lower() == ".docx":
            return ExportResult(
                success=False,
                error_message=f"Formato de entrada inválido: {docx_path.suffix}. Esperado: .docx",
            )

        # Verificar disponibilidade do LibreOffice
        libreoffice_path = self._find_libreoffice_path()
        if libreoffice_path is None:
            raise ExportError(
                "LibreOffice não encontrado no sistema. "
                "Instale o LibreOffice para habilitar a exportação PDF.",
                severity="error",
                suggestion="Instale o LibreOffice: https://www.libreoffice.org/download/",
            )

        # Criar diretório de saída se não existir
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Executar conversão
        return self._run_conversion(libreoffice_path, docx_path, output_path)

    def _find_libreoffice_path(self) -> Optional[str]:
        """Localiza o executável do LibreOffice no PATH do sistema.

        Returns:
            Caminho do executável ou None se não encontrado.
        """
        for name in _LIBREOFFICE_NAMES:
            path = shutil.which(name)
            if path is not None:
                return path
        return None

    def _run_conversion(
        self, libreoffice_path: str, docx_path: Path, output_path: Path
    ) -> ExportResult:
        """Executa a conversão PDF via subprocess.

        O LibreOffice em modo headless gera o PDF no diretório de saída
        especificado. O arquivo gerado terá o mesmo nome base do .docx
        com extensão .pdf, portanto fazemos o rename se necessário.

        Args:
            libreoffice_path: Caminho do executável do LibreOffice.
            docx_path: Caminho do arquivo .docx de entrada.
            output_path: Caminho desejado para o PDF de saída.

        Returns:
            ExportResult com o resultado da operação.
        """
        # O LibreOffice gera o PDF no --outdir com o nome base do input
        outdir = output_path.parent

        cmd = [
            libreoffice_path,
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(outdir),
            str(docx_path),
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
        except subprocess.TimeoutExpired:
            return ExportResult(
                success=False,
                error_message=(
                    f"Timeout na conversão PDF ({self.timeout}s). "
                    "O arquivo pode ser muito grande ou o LibreOffice está travado."
                ),
            )
        except OSError as e:
            return ExportResult(
                success=False,
                error_message=f"Erro ao executar LibreOffice: {e}",
            )

        if result.returncode != 0:
            stderr_msg = result.stderr.strip() if result.stderr else "Erro desconhecido"
            return ExportResult(
                success=False,
                error_message=f"LibreOffice retornou erro (código {result.returncode}): {stderr_msg}",
            )

        # O LibreOffice gera o arquivo com mesmo nome base + .pdf
        generated_pdf = outdir / (docx_path.stem + ".pdf")

        if not generated_pdf.exists():
            return ExportResult(
                success=False,
                error_message=(
                    "A conversão aparentemente concluiu, mas o arquivo PDF "
                    f"não foi encontrado em: {generated_pdf}"
                ),
            )

        # Se o caminho desejado é diferente do gerado, renomear
        if generated_pdf != output_path:
            try:
                generated_pdf.rename(output_path)
            except OSError:
                # Em sistemas onde rename entre volumes não funciona, copiar
                shutil.move(str(generated_pdf), str(output_path))

        return ExportResult(success=True, output_path=output_path)
