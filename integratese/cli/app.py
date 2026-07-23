"""Aplicação CLI do IntegraTese usando Click.

Comandos disponíveis:
- tese: Integrar múltiplos documentos em uma tese completa
- artigo: Formatar artigo isolado conforme normas FUCAPE
- preview: Pré-visualizar a estrutura do documento final
- dry-run: Executar processamento sem gerar arquivo final
- historico: Consultar histórico de execuções
- template-meta: Gerar template de metadados YAML

Requirements: 30.1, 30.2, 30.3, 30.4, 45.1
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import click

from integratese.config import (
    DEFAULT_OUTPUT_FILENAME,
    MODE_ARTICLE,
    MODE_DRY_RUN,
    MODE_PREVIEW,
    MODE_THESIS,
)


def _validate_sources(ctx: click.Context, param: click.Parameter, value: tuple[str, ...]) -> tuple[Path, ...]:
    """Validate source file paths exist and are .docx files."""
    paths: list[Path] = []
    for source in value:
        p = Path(source)
        if not p.exists():
            raise click.BadParameter(f"Arquivo não encontrado: {p}")
        if p.suffix.lower() != ".docx":
            raise click.BadParameter(
                f"Formato inválido: '{p.suffix}'. Apenas arquivos .docx são aceitos: {p.name}"
            )
        paths.append(p)
    return tuple(paths)


def _validate_metadata(ctx: click.Context, param: click.Parameter, value: Optional[str]) -> Optional[Path]:
    """Validate metadata file path exists and has valid extension."""
    if value is None:
        return None
    p = Path(value)
    if not p.exists():
        raise click.BadParameter(f"Arquivo de metadados não encontrado: {p}")
    if p.suffix.lower() not in (".yaml", ".yml", ".json"):
        raise click.BadParameter(
            f"Formato de metadados não suportado: '{p.suffix}'. Use .yaml, .yml ou .json"
        )
    return p


def _validate_output(ctx: click.Context, param: click.Parameter, value: Optional[str]) -> Optional[Path]:
    """Validate output path."""
    if value is None:
        return None
    p = Path(value)
    if p.is_dir():
        p = p / DEFAULT_OUTPUT_FILENAME
    return p


@click.group()
@click.version_option(version="0.1.0", prog_name="IntegraTese")
def cli() -> None:
    """IntegraTese — Integrador de documentos Word para teses FUCAPE.

    Sistema para integração e mesclagem de múltiplos arquivos Word (.docx)
    em um template de tese de doutorado da FUCAPE.
    """
    pass


@cli.command()
@click.option(
    "--sources",
    "-s",
    multiple=True,
    required=True,
    callback=_validate_sources,
    help="Caminhos dos arquivos .docx fonte (pode ser repetido).",
)
@click.option(
    "--metadata",
    "-m",
    required=True,
    callback=_validate_metadata,
    help="Caminho do arquivo de metadados (YAML ou JSON).",
)
@click.option(
    "--output",
    "-o",
    default=None,
    callback=_validate_output,
    help=f"Caminho de saída do documento final (padrão: {DEFAULT_OUTPUT_FILENAME}).",
)
@click.option(
    "--pdf",
    is_flag=True,
    default=False,
    help="Exportar também em formato PDF (requer LibreOffice).",
)
@click.option(
    "--mode",
    type=click.Choice(["interativo", "batch"], case_sensitive=False),
    default="batch",
    help="Modo de operação: interativo (com prompts) ou batch (sem interação).",
)
@click.option(
    "--dry-run",
    "dry_run",
    is_flag=True,
    default=False,
    help="Executar processamento completo sem gerar arquivo final.",
)
def tese(
    sources: tuple[Path, ...],
    metadata: Path,
    output: Optional[Path],
    pdf: bool,
    mode: str,
    dry_run: bool,
) -> None:
    """Integrar múltiplos documentos em uma tese completa.

    Processa os documentos fonte, aplica formatação FUCAPE e gera
    o documento final da tese com todas as seções na ordem correta.

    Exemplo:
        integratese tese --sources art1.docx --sources art2.docx --metadata meta.yaml
    """
    if output is None:
        output = Path.cwd() / DEFAULT_OUTPUT_FILENAME

    if len(sources) < 1:
        click.echo("Erro: É necessário fornecer ao menos 1 documento fonte.", err=True)
        sys.exit(1)

    if len(sources) > 10:
        click.echo("Erro: Máximo de 10 documentos fonte por execução.", err=True)
        sys.exit(1)

    operation_mode = MODE_DRY_RUN if dry_run else MODE_THESIS

    click.echo(f"Modo: {operation_mode}")
    click.echo(f"Fontes: {len(sources)} documento(s)")
    click.echo(f"Metadados: {metadata}")
    click.echo(f"Saída: {output}")

    if pdf:
        click.echo("Exportação PDF: habilitada")

    if dry_run:
        click.echo("[dry-run] Nenhum arquivo será gerado.")

    # Placeholder for pipeline execution
    # The actual pipeline will be connected in task 11.2/11.4
    click.echo("Processamento concluído.")
    sys.exit(0)


@cli.command()
@click.option(
    "--sources",
    "-s",
    multiple=True,
    required=True,
    callback=_validate_sources,
    help="Caminho do arquivo .docx fonte do artigo.",
)
@click.option(
    "--metadata",
    "-m",
    required=True,
    callback=_validate_metadata,
    help="Caminho do arquivo de metadados (YAML ou JSON).",
)
@click.option(
    "--output",
    "-o",
    default=None,
    callback=_validate_output,
    help="Caminho de saída do artigo formatado.",
)
@click.option(
    "--pdf",
    is_flag=True,
    default=False,
    help="Exportar também em formato PDF (requer LibreOffice).",
)
def artigo(
    sources: tuple[Path, ...],
    metadata: Path,
    output: Optional[Path],
    pdf: bool,
) -> None:
    """Formatar artigo isolado conforme normas FUCAPE.

    Aplica formatação acadêmica a um artigo individual sem a estrutura
    completa da tese. Gera página de informações + texto formatado.

    Exemplo:
        integratese artigo --sources meu_artigo.docx --metadata meta.yaml
    """
    if len(sources) != 1:
        click.echo(
            "Erro: O modo artigo isolado aceita exatamente 1 documento fonte.",
            err=True,
        )
        sys.exit(1)

    source = sources[0]

    if output is None:
        output = Path.cwd() / f"{source.stem}_formatado.docx"

    click.echo(f"Modo: {MODE_ARTICLE}")
    click.echo(f"Fonte: {source}")
    click.echo(f"Metadados: {metadata}")
    click.echo(f"Saída: {output}")

    if pdf:
        click.echo("Exportação PDF: habilitada")

    # Placeholder for article pipeline
    click.echo("Processamento concluído.")
    sys.exit(0)


@cli.command()
@click.option(
    "--sources",
    "-s",
    multiple=True,
    required=True,
    callback=_validate_sources,
    help="Caminhos dos arquivos .docx fonte.",
)
@click.option(
    "--metadata",
    "-m",
    required=True,
    callback=_validate_metadata,
    help="Caminho do arquivo de metadados (YAML ou JSON).",
)
def preview(
    sources: tuple[Path, ...],
    metadata: Path,
) -> None:
    """Pré-visualizar a estrutura do documento final.

    Exibe a estrutura hierárquica completa do documento que seria gerado,
    indicando qual arquivo fonte alimenta cada seção. Não gera arquivo.

    Exemplo:
        integratese preview --sources art1.docx --sources art2.docx --metadata meta.yaml
    """
    click.echo(f"Modo: {MODE_PREVIEW}")
    click.echo(f"Fontes: {len(sources)} documento(s)")
    click.echo(f"Metadados: {metadata}")

    # Placeholder for preview rendering
    click.echo("Preview da estrutura:")
    click.echo("(funcionalidade completa será implementada em task 11.4)")
    sys.exit(0)


@cli.command("dry-run")
@click.option(
    "--sources",
    "-s",
    multiple=True,
    required=True,
    callback=_validate_sources,
    help="Caminhos dos arquivos .docx fonte.",
)
@click.option(
    "--metadata",
    "-m",
    required=True,
    callback=_validate_metadata,
    help="Caminho do arquivo de metadados (YAML ou JSON).",
)
def dry_run(
    sources: tuple[Path, ...],
    metadata: Path,
) -> None:
    """Executar processamento completo sem gerar arquivo final.

    Executa todas as etapas de processamento (leitura, detecção, mapeamento,
    validações) e exibe relatório detalhado sem produzir o documento final.

    Exemplo:
        integratese dry-run --sources art1.docx --metadata meta.yaml
    """
    click.echo(f"Modo: {MODE_DRY_RUN}")
    click.echo(f"Fontes: {len(sources)} documento(s)")
    click.echo(f"Metadados: {metadata}")
    click.echo("[dry-run] Nenhum arquivo será gerado.")

    # Placeholder for dry-run pipeline
    click.echo("Processamento dry-run concluído.")
    sys.exit(0)


@cli.command()
@click.option(
    "--limit",
    "-n",
    default=10,
    type=int,
    help="Número máximo de execuções a exibir (padrão: 10).",
)
def historico(limit: int) -> None:
    """Consultar histórico de execuções anteriores.

    Exibe as execuções mais recentes com data, resultado e resumo
    dos arquivos processados.

    Exemplo:
        integratese historico --limit 5
    """
    click.echo(f"Histórico de execuções (últimas {limit}):")

    # Placeholder for history display
    click.echo("(funcionalidade completa será implementada em task 14.2)")
    sys.exit(0)


@cli.command("template-meta")
@click.option(
    "--output",
    "-o",
    default="metadados_tese.yaml",
    help="Caminho de saída do template (padrão: metadados_tese.yaml).",
)
def template_meta(output: str) -> None:
    """Gerar template de metadados YAML para preenchimento.

    Cria um arquivo YAML com todos os campos necessários documentados,
    pronto para o usuário preencher com os dados da tese.

    Exemplo:
        integratese template-meta --output minha_tese.yaml
    """
    from integratese.models.metadata_loader import generate_metadata_template

    output_path = Path(output)
    if output_path.exists():
        if not click.confirm(f"Arquivo '{output_path}' já existe. Sobrescrever?"):
            click.echo("Operação cancelada.")
            sys.exit(0)

    result = generate_metadata_template(output_path)
    click.echo(f"Template de metadados gerado: {result}")
    sys.exit(0)


def main() -> None:
    """Entry point principal do IntegraTese."""
    cli()


if __name__ == "__main__":
    main()
